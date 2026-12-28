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

From the command line, to try one function:  python3 -I exe_run.py GAME.EXE asm.txt 0x401230 3 12

It stops with an error at anything it does not know (rarer floating point, a Windows call) instead of guessing. The
message names the call; hook it by address or name, or start at a smaller function:
    exe.hook('timeGetTime', lambda e: 0)          # Windows functions clear their own arguments: pops = 4 for each
An empty pointer mostly means an object that was never set up: call its constructor first, or put a hook's address there.
The listing comes from "exe_tools.py listing". Your own script must lie beside this file (new_port.py copies it to the
port's tools/) and run without -I, or Python does not find exe_run.
"""
import math, re, shutil, struct, subprocess, sys

M32 = 0xffffffff
R32 = ('eax', 'ecx', 'edx', 'ebx', 'esp', 'ebp', 'esi', 'edi')
R16 = ('ax', 'cx', 'dx', 'bx', 'sp', 'bp', 'si', 'di')
R8 = {'al': ('eax', 0), 'cl': ('ecx', 0), 'dl': ('edx', 0), 'bl': ('ebx', 0),
      'ah': ('eax', 8), 'ch': ('ecx', 8), 'dh': ('edx', 8), 'bh': ('ebx', 8)}
SIZE = {'byte': 1, 'word': 2, 'dword': 4}
STACK, HEAP, FS, END, WINDOWS = 0x7f000000, 0x70000000, 0x7e000000, 0x7ffffff0, 0x6f000000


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
        # each Windows function gets an address of its own, so that a call to it can be named and hooked
        self.windows, self.came = {}, 0
        at = struct.unpack_from('<I', d, pe + 24 + 104)[0]
        while at and self.r32(base + at + 12):
            names, slot = self.r32(base + at) or self.r32(base + at + 16), self.r32(base + at + 16)
            while self.r32(base + names):
                v = self.r32(base + names)
                self.windows[WINDOWS + 16 * len(self.windows)] = '%s %d' % (self.text(base + self.r32(base + at + 12)), v & 0xffff) \
                    if v >> 31 else self.text(base + v + 2)
                self.w32(base + slot, WINDOWS + 16 * (len(self.windows) - 1))
                names, slot = names + 4, slot + 4
            at += 20
        self.list(open(asm, encoding='utf-8', errors='replace'))
        self.ready = {}
        self.r = dict.fromkeys(R32, 0)
        self.heap = HEAP
        # floating-point stack, status and control word; doubles, as Microsoft's C sets them
        self.st, self.sw, self.cw = [], 0, 0x27f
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
        if at >> 12 not in self.pages:
            return
        out = subprocess.run([shutil.which('llvm-objdump') or 'objdump', '-d', '--x86-asm-syntax=intel', '--no-show-raw-insn', '--start-address=0x%x' % at,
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

    def text(self, at):
        """The bytes up to a zero, as text."""
        end = at
        while self.r8(end):
            end += 1
        return self.read(at, end - at).decode('latin-1')

    def alloc(self, n):
        """Fresh zeroed memory for a record."""
        at = self.heap
        self.heap += (n + 31) & ~15
        self.write(at, bytes(n))
        return at

    def hook(self, address, fn, pops=0):
        """Call fn(exe) in place of the function there; what it returns becomes eax. pops: the number after its ret."""
        if isinstance(address, str):
            address = {name: at for at, name in self.windows.items()}[address]
        def run(exe):
            value, back, r = fn(exe), exe.r32(exe.r['esp']), exe.r
            r['esp'] = r['esp'] + pops & M32
            exe.w32(r['esp'], back)
            return value
        self.hooks[address] = run if pops else fn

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

    def rounded(self, v, n):
        """A float as a whole number of n bytes, rounded the way the control word says; too large ones as the chip does."""
        way = (round, math.floor, math.ceil, math.trunc)[self.cw >> 10 & 3]
        v = way(v) if math.isfinite(v) else 1 << 80
        return v if -(1 << 8 * n - 1) <= v < 1 << 8 * n - 1 else 1 << 8 * n - 1

    def floating(self, at, t, op, rest):
        st, memory = self.st, 'ptr' in rest
        # st(k) in the operands, or none; "st" alone is the top
        k = int((re.search(r'\((\d)\)', rest) or [0, 0])[1])
        if op in ('fldcw', 'fnstcw', 'fnstsw', 'fstsw'):
            _, get, put = self.operand(rest)
            if op == 'fldcw':
                return lambda: setattr(self, 'cw', get())
            return lambda: put(self.cw if op == 'fnstcw' else self.sw)
        if op == 'fild':
            get = self.fmem(rest, True)
            return lambda: st.append(get())
        if op in ('fist', 'fistp'):
            n, _, put = self.operand(rest.replace('qword', 'dword'))
            n = 8 if 'qword' in rest else n
            where = self.address(re.search(r'\[(.*)\]', rest).group(1), 0)
            return lambda: self.put(where(), self.rounded(st.pop() if op == 'fistp' else st[-1], n), n)
        if op == 'fld':
            get = self.fmem(rest, False)[0] if memory else lambda: st[-1 - k]
            return lambda: st.append(get())
        if op in NUMBERS:
            return lambda: st.append(NUMBERS[op])
        if op in ('fst', 'fstp'):
            put = self.fmem(rest, False)[1] if memory else lambda v: st.__setitem__(-1 - k, v)

            def store():
                put(st[-1])
                if op == 'fstp':
                    st.pop()
            return store
        if op in ONE:
            return lambda: st.append(ONE[op](st.pop()))
        if op == 'fpatan':
            return lambda: st.append((lambda x, y: math.atan2(y, x))(st.pop(), st.pop()))
        if op == 'fxch':
            def swap():
                st[-1], st[-1 - k] = st[-1 - k], st[-1]
            return swap
        # fiadd takes a whole number from memory, faddp drops the top afterwards
        whole = op.startswith('fi')
        name = 'f' + op[2:] if whole else op
        drop = name.endswith('p') and name[:-1] in FLOAT
        name = name[:-1] if drop else name
        if name in FLOAT:
            f = FLOAT[name]
            get = (self.fmem(rest, True) if whole else self.fmem(rest, False)[0]) if memory else lambda: st[-1 - k]
            if not memory and rest.endswith(', st'):
                def into():
                    st[-1 - k] = f(st[-1 - k], st[-1])
                    if drop:
                        st.pop()
                return into

            def calc():
                b = get()
                st[-1] = f(st[-1], b)
            return calc
        drops = {'fcom': 0, 'fcomp': 1, 'fcompp': 2, 'fucom': 0, 'fucomp': 1, 'fucompp': 2, 'ftst': 0}
        if name in drops:
            get = ((self.fmem(rest, True) if whole else self.fmem(rest, False)[0]) if memory
                   else (lambda: 0.0) if name == 'ftst' else lambda: st[-1 - (k if rest else 1)])

            def compare():
                a, b = st[-1], get()
                self.sw = 0x100 if a < b else 0x4000 if a == b else 0 if a > b else 0x4500
                del st[len(st) - drops[name]:]
            return compare
        raise NotImplementedError('at 0x%x: %s' % (at, t))

    # ----- instructions -----
    def compile(self, at):
        """One instruction as a function; it returns where to go, or None for the next one."""
        if at not in self.code:
            self.relist(at)
        t = self.code.get(at)
        if t is None:
            raise RuntimeError('0x%x calls %s' % (self.came, 'the Windows function %s: hook it by that name' % self.windows[at]
                               if at in self.windows else 'through an empty pointer' if at < 0x1000 else '0x%x, which holds no code' % at))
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
        if op in ('loop', 'loope', 'loopne'):
            to = int(parts[0], 16)

            def loop():
                r['ecx'] = r['ecx'] - 1 & M32
                return to if r['ecx'] and (op == 'loop' or self.z == (op == 'loope')) else None
            return loop
        if op in ('pushal', 'popal'):
            def every():
                if op == 'pushal':
                    was = dict(r)
                    for name in R32:
                        push(was[name])
                else:
                    for name in reversed(R32):
                        v = pop()
                        if name != 'esp':
                            r[name] = v
            return every
        if op == 'sahf':
            def sahf():
                v = r['eax'] >> 8
                self.c, self.p, self.z, self.s = (bool(v >> i & 1) for i in (0, 2, 6, 7))
            return sahf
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
        if op in ('shld', 'shrd'):
            count = self.operand(parts[2])[1]

            def double():
                c = count() & 31
                if c:
                    a, b = (get(), get2()) if op == 'shld' else (get2(), get())
                    both = a << 8 * n | b
                    self.c = bool(both >> (16 * n - c if op == 'shld' else c - 1) & 1)
                    put(self.result(both >> (8 * n - c if op == 'shld' else c), n))
            return double
        if op in ('rcl', 'rcr'):
            count = get2 if len(parts) > 1 else lambda: 1

            def through():
                # the carry is one bit more
                bits, v = 8 * n + 1, get() | int(self.c) << 8 * n
                c = (count() & 31) % bits
                c = c if op == 'rcl' else -c % bits
                v = (v << c | v >> bits - c) & (1 << bits) - 1
                self.c = bool(v >> 8 * n)
                put(v)
            return through
        if op.startswith('cmov') and op[4:] in ALL:
            return lambda: put(get2() if self.test(op[4:]) else get())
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
            if to is None:
                at = self.after(at)
            else:
                self.came, at = at, to
        raise RuntimeError('still running after %d instructions, now at 0x%x' % (self.limit, at))


CC = {'e': lambda x: x.z, 'ne': lambda x: not x.z, 's': lambda x: x.s, 'o': lambda x: x.o, 'p': lambda x: x.p,
      'b': lambda x: x.c, 'be': lambda x: x.c or x.z, 'l': lambda x: x.s != x.o, 'le': lambda x: x.z or x.s != x.o,
      'ae': lambda x: not x.c, 'a': lambda x: not (x.c or x.z), 'ge': lambda x: x.s == x.o,
      'g': lambda x: not x.z and x.s == x.o}
FLOAT = {'fadd': lambda a, b: a + b, 'fsub': lambda a, b: a - b, 'fsubr': lambda a, b: b - a,
         'fmul': lambda a, b: a * b, 'fdiv': lambda a, b: a / b, 'fdivr': lambda a, b: b / a}
ONE = {'fchs': lambda a: -a, 'fabs': abs, 'fsqrt': math.sqrt, 'fsin': math.sin, 'fcos': math.cos}
NUMBERS = {'fld1': 1.0, 'fldz': 0.0, 'fldpi': math.pi, 'fldln2': math.log(2), 'fldl2e': 1 / math.log(2)}
ALL = set(CC) | {'ns', 'no', 'np'}


if __name__ == '__main__':
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    v = Exe(sys.argv[1], sys.argv[2]).call(int(sys.argv[3], 0), *(int(a, 0) for a in sys.argv[4:]))
    print('eax = %d (0x%x), low byte %d' % (signed(v, 4), v, v & 0xff))
