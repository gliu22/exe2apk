#!/usr/bin/env python3
"""Run single calculations of an old 32-bit Windows game on any computer, to compare a port with the original.

It carries out the instructions of an objdump listing in plain Python: whole numbers and the common floating-point
(x87) instructions, no Windows, nothing to install. Good for
formulas, rolls and tables, and for whole turns once drawing, sound and Windows calls are hooked away.

    from exe_run import Exe
    exe = Exe('GAME.EXE', 'asm.txt')
    exe.w32(0x4a5000, seed)                       # the game's own random seed, found by reading its rand()
    power = exe.call(0x401230, 3, 12)             # cdecl arguments; ecx=... for a C++ object
    who = exe.alloc(0x90); exe.w8(who + 0x12, 2)  # build a record in memory and pass its address
    exe.hook(0x402340, lambda e: 0)               # skip a call that draws or plays something
    exe.hook(0x402400, lambda e: 1, pops=8)       # the same where the function ends in "ret 8"
    exe.hook(0x403000, Exe.ftol)                  # the C library's float to integer (fldcw, fistp): always hook it

From the command line, to try one function:  python3 -I exe_run.py GAME.EXE asm.txt 0x401230 3 12

It stops with an error at anything it does not know (rarer floating point, a Windows call) instead of guessing. Hook that
call, or start at a smaller function. Make the listing with:
    objdump -d --x86-asm-syntax=intel --no-show-raw-insn GAME.EXE > asm.txt
"""
import re, struct, subprocess, sys

M32 = 0xffffffff
R32 = ('eax', 'ecx', 'edx', 'ebx', 'esp', 'ebp', 'esi', 'edi')
R16 = ('ax', 'cx', 'dx', 'bx', 'sp', 'bp', 'si', 'di')
R8 = {'al': ('eax', 0), 'cl': ('ecx', 0), 'dl': ('edx', 0), 'bl': ('ebx', 0),
      'ah': ('eax', 8), 'ch': ('ecx', 8), 'dh': ('edx', 8), 'bh': ('ebx', 8)}
SIZE = {'byte': 1, 'word': 2, 'dword': 4}
STACK, HEAP, FS, END = 0x7f000000, 0x70000000, 0x7e000000, 0x7ffffff0


def signed(v, n):
    v &= (1 << 8 * n) - 1
    return v - (1 << 8 * n) if v >> (8 * n - 1) else v


class Exe:
    def __init__(self, path, asm, limit=2000000):
        self.pages, self.hooks, self.limit = {}, {}, limit
        d = open(path, 'rb').read()
        pe = struct.unpack_from('<I', d, 0x3c)[0]
        count, opt = struct.unpack_from('<H', d, pe + 6)[0], struct.unpack_from('<H', d, pe + 20)[0]
        base = struct.unpack_from('<I', d, pe + 52)[0]
        for i in range(count):
            _, _, va, size, off = struct.unpack_from('<8sIIII', d, pe + 24 + opt + 40 * i)
            self.write(base + va, d[off:off + size])
        self.path, self.code, self.next = path, {}, {}
        self.list(open(asm, encoding='utf-8', errors='replace'))
        self.ready = {}
        self.r = dict.fromkeys(R32, 0)
        self.heap = HEAP
        self.st, self.sw = [], 0      # floating-point stack and status; doubles, as Microsoft's C sets them
        self.z = self.s = self.c = self.o = self.p = self.back = False

    def list(self, lines):
        last = None
        for line in lines:
            m = re.match(r'\s*([0-9a-f]+)(?::\s|\t)\s*(.*)', line)
            if m:
                at = int(m.group(1), 16)
                self.code[at] = re.sub(r'\s+', ' ', m.group(2).split('<')[0]).strip()
                if last is not None:
                    self.next[last] = at
                last = at

    def relist(self, at):
        """A listing falls out of step after data in the middle of code: list again from where a call really lands."""
        out = subprocess.run(['objdump', '-d', '--x86-asm-syntax=intel', '--no-show-raw-insn', '--start-address=0x%x' % at,
                              '--stop-address=0x%x' % (at + 0x600), self.path], capture_output=True, text=True).stdout
        self.list(out.split('\n'))

    def after(self, at):
        """The address of the next instruction; a stretch listed by relist ends somewhere, so list on from there."""
        if at not in self.next:
            self.relist(at)
        if at not in self.next:
            raise RuntimeError('nothing is listed after 0x%x' % at)
        return self.next[at]

    # ----- memory -----
    def write(self, at, data):
        for i, b in enumerate(data):
            a = (at + i) & M32
            self.pages.setdefault(a >> 12, bytearray(4096))[a & 4095] = b

    def read(self, at, n):
        return bytes(self.pages[a >> 12][a & 4095] if a >> 12 in self.pages else 0
                     for a in ((at + i) & M32 for i in range(n)))

    def get(self, at, n): return int.from_bytes(self.read(at, n), 'little')
    def put(self, at, v, n): self.write(at, (v & ((1 << 8 * n) - 1)).to_bytes(n, 'little'))
    def r8(self, at): return self.get(at, 1)
    def r16(self, at): return self.get(at, 2)
    def r32(self, at): return self.get(at, 4)
    def w8(self, at, v): self.put(at, v, 1)
    def w16(self, at, v): self.put(at, v, 2)
    def w32(self, at, v): self.put(at, v, 4)

    def alloc(self, n):
        """Fresh zeroed memory for a record."""
        at = self.heap
        self.heap += (n + 31) & ~15
        self.write(at, bytes(n))
        return at

    def hook(self, address, fn, pops=0):
        """Call fn(exe) in place of the function there; what it returns becomes eax. pops: the number after its ret."""
        def run(exe):
            value, back, r = fn(exe), exe.r32(exe.r['esp']), exe.r
            r['esp'] = r['esp'] + pops & M32
            exe.w32(r['esp'], back)
            return value
        self.hooks[address] = run if pops else fn

    def ftol(self):
        """For hook(): truncate the top of the floating-point stack into edx:eax, as the C library's _ftol does."""
        v = int(self.st.pop())
        self.r['edx'] = v >> 32 & M32
        return v

    def arg(self, n):
        """Inside a hook: the nth argument on the stack, from 0."""
        return self.r32(self.r['esp'] + 4 + 4 * n)

    # ----- operands -----
    def operand(self, t, size=None):
        """(size, read, write) for one operand as the listing writes it."""
        t = t.strip()
        r = self.r
        if t in R32:
            return 4, (lambda: r[t]), (lambda v: r.__setitem__(t, v & M32))
        if t in R16:
            full = R32[R16.index(t)]
            return 2, (lambda: r[full] & 0xffff), (lambda v: r.__setitem__(full, r[full] & 0xffff0000 | v & 0xffff))
        if t in R8:
            full, sh = R8[t]
            return 1, (lambda: r[full] >> sh & 0xff), (lambda v: r.__setitem__(full, r[full] & ~(0xff << sh) | (v & 0xff) << sh))
        m = re.fullmatch(r'(?:(byte|word|dword) ptr )?(?:([cdefgs]s):)?\[(.*)\]', t)
        if m:
            n, where = SIZE.get(m.group(1), size), self.address(m.group(3), FS if m.group(2) == 'fs' else 0)
            return n, (lambda: self.get(where(), n)), (lambda v: self.put(where(), v, n))
        if re.fullmatch(r'-?(0x[0-9a-f]+|\d+)', t):
            v = int(t, 0)
            return None, (lambda: v), None
        raise NotImplementedError('operand ' + t)

    def address(self, t, base):
        regs, fixed = [], base
        for sign, part in re.findall(r'([+-]?)\s*([^+-]+)', t):
            part = part.strip()
            k, _, name = part.rpartition('*')
            if name in R32:
                regs.append((name, int(k or 1)))
            else:
                fixed += -int(part, 0) if sign == '-' else int(part, 0)
        r = self.r
        if len(regs) == 1:
            (a, k), = regs
            return lambda: r[a] * k + fixed & M32
        return lambda: sum(r[a] * k for a, k in regs) + fixed & M32

    # ----- flags -----
    def result(self, v, n):
        v &= (1 << 8 * n) - 1
        self.z, self.s, self.p = v == 0, bool(v >> (8 * n - 1)), bin(v & 0xff).count('1') % 2 == 0
        return v

    def add(self, a, b, n, carry=0):
        full = (1 << 8 * n) - 1
        a, b = a & full, b & full
        self.c = a + b + carry > full
        self.o = not -(1 << 8 * n - 1) <= signed(a, n) + signed(b, n) + carry < 1 << 8 * n - 1
        return self.result(a + b + carry, n)

    def sub(self, a, b, n, carry=0):
        full = (1 << 8 * n) - 1
        a, b = a & full, b & full
        self.c = a < b + carry
        self.o = not -(1 << 8 * n - 1) <= signed(a, n) - signed(b, n) - carry < 1 << 8 * n - 1
        return self.result(a - b - carry, n)

    def logic(self, v, n):
        self.c = self.o = False
        return self.result(v, n)

    def test(self, cc):
        if cc[0] == 'n' and cc != 'ne' and cc[1:] in CC:
            return not CC[cc[1:]](self)
        return CC[cc](self)

    # ----- floating point -----
    def fmem(self, t, whole):
        m = re.fullmatch(r'(word|dword|qword) ptr \[(.*)\]', t.strip())
        if not m:
            raise NotImplementedError('floating-point operand ' + t)
        n, where = {'word': 2, 'dword': 4, 'qword': 8}[m.group(1)], self.address(m.group(2), 0)
        if whole:
            return lambda: float(signed(self.get(where(), n), n))
        kind = '<f' if n == 4 else '<d'
        return (lambda: struct.unpack(kind, self.read(where(), n))[0]), (lambda v: self.write(where(), struct.pack(kind, v)))

    def floating(self, at, t, op, rest):
        st = self.st
        if op == 'fild':
            get = self.fmem(rest, True)
            return lambda: st.append(get())
        if op == 'fld' and 'ptr' in rest:
            get = self.fmem(rest, False)[0]
            return lambda: st.append(get())
        if op == 'fld':
            k = int((re.search(r'\((\d)\)', rest) or [0, 0])[1])
            return lambda: st.append(st[-1 - k])
        if op in ('fld1', 'fldz'):
            return lambda: st.append(1.0 if op == 'fld1' else 0.0)
        if op in ('fst', 'fstp') and 'ptr' in rest:
            put = self.fmem(rest, False)[1]
            return lambda: put(st.pop() if op == 'fstp' else st[-1])
        if op in ('fchs', 'fabs'):
            return lambda: st.append(-st.pop() if op == 'fchs' else abs(st.pop()))
        if op in FLOAT and ('ptr' in rest or rest == 'st(0), st'):
            get, f = self.fmem(rest, False)[0] if 'ptr' in rest else (lambda: st[-1]), FLOAT[op]

            def calc():
                b = get()
                st[-1] = f(st[-1], b)
            return calc
        if op in ('fcom', 'fcomp') and 'ptr' in rest:
            get = self.fmem(rest, False)[0]

            def compare():
                a, b = st.pop() if op == 'fcomp' else st[-1], get()
                self.sw = 0x100 if a < b else 0x4000 if a == b else 0
            return compare
        if op == 'fnstsw' and rest == 'ax':
            return lambda: self.r.__setitem__('eax', self.r['eax'] & 0xffff0000 | self.sw)
        raise NotImplementedError('at 0x%x: %s' % (at, t))

    # ----- instructions -----
    def compile(self, at):
        """One instruction as a function; it returns where to go, or None for the next one."""
        if at not in self.code:
            self.relist(at)
        t = self.code.get(at)
        if t is None:
            raise RuntimeError('0x%x holds no code (a Windows call or a wrong address?)' % at)
        op, _, rest = t.partition(' ')
        parts = [p.strip() for p in rest.split(',')] if rest else []
        r = self.r

        def push(v):
            r['esp'] = r['esp'] - 4 & M32
            self.w32(r['esp'], v)

        def pop():
            v = self.r32(r['esp'])
            r['esp'] = r['esp'] + 4 & M32
            return v

        if op[0] == 'f':
            return self.floating(at, t, op, rest)
        if op in ('nop', 'int3', 'wait'):
            return lambda: None
        if op in ('rep', 'repe', 'repne'):
            return self.string(rest.split(' ')[0], op)
        if op[:-1] in ('movs', 'stos', 'scas', 'cmps', 'lods') and op[-1] in 'bwd' and 'xmm' not in rest:
            return self.string(op, None)
        if op == 'jmp' or op == 'call':
            if re.fullmatch('0x[0-9a-f]+', parts[0]):
                to = int(parts[0], 16)
                target = lambda: to
            else:
                target = self.operand(parts[0], 4)[1]
            if op == 'jmp':
                return target
            after = self.after(at)

            def call():
                to = target()
                push(after)
                return to
            return call
        if op == 'ret':
            drop = int(parts[0], 0) if parts else 0

            def ret():
                to = pop()
                r['esp'] = r['esp'] + drop & M32
                return to
            return ret
        if op[0] == 'j' and op[1:] in ALL:
            cc, to = op[1:], int(parts[0], 16)
            return lambda: to if self.test(cc) else None
        if op == 'jecxz':
            to = int(parts[0], 16)
            return lambda: to if r['ecx'] == 0 else None
        if op == 'push':
            n, get, _ = self.operand(parts[0], 4)
            return lambda: push(get())
        if op == 'pop':
            _, _, put = self.operand(parts[0], 4)
            return lambda: put(pop())
        if op == 'leave':
            def leave():
                r['esp'] = r['ebp']
                r['ebp'] = pop()
            return leave
        if op == 'cdq':
            return lambda: r.__setitem__('edx', M32 if r['eax'] >> 31 else 0)
        if op == 'cwde':
            return lambda: r.__setitem__('eax', signed(r['eax'], 2) & M32)
        if op in ('cld', 'std'):
            return lambda: setattr(self, 'back', op == 'std')
        if op == 'lea':
            where, put = self.address(re.search(r'\[(.*)\]', parts[1]).group(1), 0), self.operand(parts[0])[2]
            return lambda: put(where())
        n, get, put = self.operand(parts[0]) if parts else (None, None, None)
        if len(parts) > 1:
            n2, get2, put2 = self.operand(parts[1], n)
            n = n or n2
        if op == 'mov':
            return lambda: put(get2())
        if op == 'movzx':
            return lambda: put(get2())
        if op == 'movsx':
            return lambda: put(signed(get2(), n2))
        if op == 'xchg':
            def xchg():
                a, b = get(), get2()
                put(b)
                put2(a)
            return xchg
        if op in ('add', 'sub', 'adc', 'sbb'):
            f = self.add if op in ('add', 'adc') else self.sub
            if op in ('adc', 'sbb'):
                return lambda: put(f(get(), get2(), n, int(self.c)))
            return lambda: put(f(get(), get2(), n))
        if op == 'cmp':
            return lambda: setattr(self, 'last', self.sub(get(), get2(), n))
        if op == 'test':
            return lambda: setattr(self, 'last', self.logic(get() & get2(), n))
        if op in ('and', 'or', 'xor'):
            f = {'and': int.__and__, 'or': int.__or__, 'xor': int.__xor__}[op]
            return lambda: put(self.logic(f(get(), get2()), n))
        if op in ('inc', 'dec'):
            def step():
                keep = self.c
                put((self.add if op == 'inc' else self.sub)(get(), 1, n))
                self.c = keep
            return step
        if op == 'neg':
            return lambda: put(self.sub(0, get(), n))
        if op == 'not':
            return lambda: put(~get())
        if op in ('shl', 'shr', 'sar', 'rol', 'ror'):
            count = get2 if len(parts) > 1 else lambda: 1
            return lambda: self.shift(op, get, put, n, count() & 31)
        if op == 'imul' and len(parts) > 1:
            other = self.operand(parts[2])[1] if len(parts) > 2 else None

            def imul():
                v = signed(get2(), n) * (signed(other(), n) if other else signed(get(), n))
                self.c = self.o = v != signed(v, n)
                put(v)
            return imul
        if op in ('mul', 'imul'):
            def mul():
                v = (signed(get(), n) * signed(r['eax'], n)) if op == 'imul' else get() * (r['eax'] & (1 << 8 * n) - 1)
                self.pair(v & M32, v >> 32 & M32) if n == 4 else self.narrow(v, n)
                self.c = self.o = v != (signed(v, n) if op == 'imul' else v & (1 << 8 * n) - 1)
            return mul
        if op in ('div', 'idiv'):
            def div():
                if n == 4:
                    top = r['edx'] << 32 | r['eax']
                elif n == 2:
                    top = (r['edx'] & 0xffff) << 16 | r['eax'] & 0xffff
                else:
                    top = r['eax'] & 0xffff
                by = get()
                if op == 'idiv':
                    top, by = signed(top, 2 * n), signed(by, n)
                if by == 0:
                    raise ZeroDivisionError('division by zero at 0x%x' % at)
                q = abs(top) // abs(by) * (1 if (top < 0) == (by < 0) else -1)
                rest = top - q * by
                if n == 4:
                    self.pair(q, rest)
                elif n == 2:
                    r['eax'] = r['eax'] & 0xffff0000 | q & 0xffff
                    r['edx'] = r['edx'] & 0xffff0000 | rest & 0xffff
                else:
                    r['eax'] = r['eax'] & 0xffff0000 | (rest & 0xff) << 8 | q & 0xff
            return div
        if op.startswith('set') and op[3:] in ALL:
            cc = op[3:]
            return lambda: put(int(self.test(cc)))
        raise NotImplementedError('at 0x%x: %s' % (at, t))

    def pair(self, low, high):
        self.r['eax'], self.r['edx'] = low & M32, high & M32

    def narrow(self, v, n):
        if n == 1:
            self.r['eax'] = self.r['eax'] & 0xffff0000 | v & 0xffff
        else:
            self.r['eax'] = self.r['eax'] & 0xffff0000 | v & 0xffff
            self.r['edx'] = self.r['edx'] & 0xffff0000 | v >> 16 & 0xffff

    def shift(self, op, get, put, n, k):
        if k == 0:
            return
        v, bits = get(), 8 * n
        if op in ('rol', 'ror'):
            k = k % bits if op == 'rol' else -k % bits
            v = (v << k | v >> (bits - k)) & (1 << bits) - 1
            self.c = bool(v & 1) if op == 'rol' else bool(v >> bits - 1)
            return put(v)
        if op == 'shl':
            self.c = bool(v << k >> bits & 1)
            v <<= k
            self.o = bool(v >> bits - 1 & 1) != self.c
        else:
            v = signed(v, n) if op == 'sar' else v
            self.c, self.o = bool(v >> k - 1 & 1), op == 'shr' and bool(v >> bits - 1 & 1)
            v >>= k
        put(self.result(v, n))

    def string(self, op, rep):
        n, r = {'b': 1, 'w': 2, 'd': 4}[op[-1]], self.r
        kind = op[:-1]

        def once():
            step = -n if self.back else n
            if kind in ('movs', 'cmps', 'lods'):
                a = self.get(r['esi'], n)
                r['esi'] = r['esi'] + step & M32
            else:
                a = r['eax'] & (1 << 8 * n) - 1
            if kind == 'lods':
                r['eax'] = r['eax'] & ~((1 << 8 * n) - 1) | a
                return
            if kind in ('scas', 'cmps'):
                self.sub(a, self.get(r['edi'], n), n)
            else:
                self.put(r['edi'], a, n)
            r['edi'] = r['edi'] + step & M32

        def run():
            while r['ecx']:
                once()
                r['ecx'] -= 1
                if kind in ('scas', 'cmps') and self.z == (rep == 'repne'):
                    break
        return run if rep else once

    # ----- running -----
    def call(self, address, *args, **regs):
        """Call a function; its answer is eax as an unsigned number (use signed(v, 4) or v & 0xff as needed)."""
        r = self.r
        r['esp'] = STACK
        r.update({k: v & M32 for k, v in regs.items()})
        for v in reversed(args):
            r['esp'] -= 4
            self.w32(r['esp'], v)
        r['esp'] -= 4
        self.w32(r['esp'], END)
        at = address
        for _ in range(self.limit):
            if at in self.hooks:
                r['eax'] = (self.hooks[at](self) or 0) & M32
                at = self.r32(r['esp'])
                r['esp'] += 4
            if at == END:
                return r['eax']
            do = self.ready.get(at)
            if do is None:
                do = self.ready[at] = self.compile(at)
            to = do()
            at = self.after(at) if to is None else to
        raise RuntimeError('still running after %d instructions, now at 0x%x' % (self.limit, at))


CC = {'e': lambda x: x.z, 'ne': lambda x: not x.z, 's': lambda x: x.s, 'o': lambda x: x.o, 'p': lambda x: x.p,
      'b': lambda x: x.c, 'be': lambda x: x.c or x.z, 'l': lambda x: x.s != x.o, 'le': lambda x: x.z or x.s != x.o,
      'ae': lambda x: not x.c, 'a': lambda x: not (x.c or x.z), 'ge': lambda x: x.s == x.o,
      'g': lambda x: not x.z and x.s == x.o}
FLOAT = {'fadd': lambda a, b: a + b, 'fsub': lambda a, b: a - b, 'fsubr': lambda a, b: b - a,
         'fmul': lambda a, b: a * b, 'fdiv': lambda a, b: a / b, 'fdivr': lambda a, b: b / a}
ALL = set(CC) | {'ns', 'no', 'np'}


if __name__ == '__main__':
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    v = Exe(sys.argv[1], sys.argv[2]).call(int(sys.argv[3], 0), *(int(a, 0) for a in sys.argv[4:]))
    print('eax = %d (0x%x), low byte %d' % (signed(v, 4), v, v & 0xff))
