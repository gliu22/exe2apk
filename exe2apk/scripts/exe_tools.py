#!/usr/bin/env python3
"""Read an old 32-bit Windows game's exe. Run with: python3 -I exe_tools.py <command> ...

  info <exe>                               what kind of program it is, and what speaks for or against porting it
  listing <exe> <asm>                      make the code listing (see below)
  look <asm> <strings> <question>...       code with its texts, many questions in one go (an index is kept):
                                           s:FROM:TO a stretch, f:ADDR a function, c:ADDR callers, or any
                                           number's users, t:WORDS texts
  strings <exe> <encoding>                 every text in the data sections, the menus and the dialogs, as
                                           "address<TAB>text" (encodings: big5, cp932 for Japanese, gbk, cp1252)
  table <exe> <address> <records> <bytes in a record> <field>... [--text=ENCODING]
                                           equal records as JSON; see below
  unread <asm> <strings> <folder>...       functions whose addresses no note or source file mentions yet
  missing <strings> <folder>...            texts of the exe not found in the port's files

Make <asm> first, with listing. It runs LLVM's objdump:
  objdump -d --x86-asm-syntax=intel --no-show-raw-insn GAME.EXE > asm.txt
objdump refuses some old files ("RVA ... for load config table not found"); listing then blanks that one entry in a
temporary copy. Code and addresses stay the same.
"unread" only sees addresses written as 0x401234, so write them that way in notes and comments. "0 calls" is a function
reached only through a pointer (a window, a callback, a C++ method): find out who holds it with c:ADDR.

A field of "table" is name:offset:type. Types: u8 i8 u16 i16 u32 i32 x32 (hexadecimal) f32 f64, s24 (text of at most 24 bytes, ending at a
zero) and p (the address of a text). A wrong record size shows at once, as the fields drift: try three records first.
  table GAME.EXE 0x4a1000 30 52 name:0:s20 price:0x18:u16 power:0x1a:i8 > items.json
"""
import bisect, datetime, hashlib, json, math, os, re, shutil, struct, subprocess, sys, tempfile

NOTES = ('.md', '.txt', '.java', '.kt', '.py', '.json')
KINDS = {'u8': 'B', 'i8': 'b', 'u16': 'H', 'i16': 'h', 'u32': 'I', 'i32': 'i', 'f32': 'f', 'f64': 'd'}
# what a library or a word in the file tells; the first group needs other tools than these
OTHER = {b'MSVBVM': 'Visual Basic', b'Macromedia Director': 'Director', b'Shockwave Flash': 'Flash', b'UnityMain': 'Unity',
         b'RPG_RT': 'RPG Maker', b'RGSS': 'RPG Maker', b'KIRIKIRI': 'KiriKiri', b'NScripter': 'NScripter'}
HINTS = {'ddraw': 'flat pictures, or old 3D', 'd3d8': '3D card', 'd3d9': '3D card', 'opengl32': '3D card',
         'glide2x': '3D card', 'smackw32': 'Smacker films', 'binkw32': 'Bink films', 'mss32': 'Miles sound'}
GUARDS = {b'UPX': 'packed with UPX (upx -d unpacks it)', b'.aspack': 'packed with ASPack', b'.petite': 'packed with Petite',
          b'stxt': 'SafeDisc copy protection', b'.cms_': 'SecuROM copy protection', b'.securom': 'SecuROM copy protection'}


class Image:
    """The file as Windows would load it: sections as (name, address, bytes in the file, place in the file)."""
    def __init__(self, path):
        d = self.d = open(path, 'rb').read()
        pe = self.pe = struct.unpack_from('<I', d, 0x3c)[0] if len(d) > 64 else 0
        if d[:2] != b'MZ' or d[pe:pe + 4] != b'PE\0\0':
            kind = {b'NE': 'a 16-bit Windows program', b'LE': 'a DOS program (DOSBox)', b'LX': 'an OS/2 or DOS program'}
            sys.exit('not a 32-bit Windows program: ' + ('no program at all' if d[:2] != b'MZ' else
                     kind.get(d[pe:pe + 2], 'a DOS program (DOSBox)')) + '; it needs other tools')
        count, opt = struct.unpack_from('<H', d, pe + 6)[0], struct.unpack_from('<H', d, pe + 20)[0]
        self.base = struct.unpack_from('<I', d, pe + 52)[0]
        self.sections = []
        for i in range(count):
            name, _, va, size, off = struct.unpack_from('<8sIIII', d, pe + 24 + opt + 40 * i)
            self.sections.append((name.rstrip(b'\0'), self.base + va, size, off))

    def place(self, at):
        """Where an address lies in the file, or None when it is only filled in while the game runs."""
        for _, start, size, off in self.sections:
            if start <= at < start + size:
                return off + at - start
        return None

    def directory(self, n):
        """Place in the file and size of one of the header's tables, or (None, 0)."""
        va, size = struct.unpack_from('<2I', self.d, self.pe + 24 + 96 + 8 * n)
        return (self.place(self.base + va), size) if va else (None, 0)

    def text(self, off, most=4096, enc='latin-1'):
        return self.d[off:off + most].split(b'\0')[0].decode(enc, 'replace')


def info(path):
    d = open(path, 'rb').read()
    print('SHA-256  ' + hashlib.sha256(d).hexdigest())
    print('size     %d bytes' % len(d))
    e, pe = Image(path), struct.unpack_from('<I', d, 0x3c)[0]
    machine, _, stamp = struct.unpack_from('<HHI', d, pe + 4)
    if machine != 0x14c:
        sys.exit('not for 32-bit Intel processors (machine 0x%x): it needs other tools' % machine)
    print('made     %s, linker %d.%d' % (datetime.datetime.fromtimestamp(stamp, datetime.timezone.utc).date(), d[pe + 26], d[pe + 27]))
    bad = ['.NET: decompile it with ILSpy instead'] if e.directory(14)[0] is not None else []
    end = 0
    for name, at, size, off in e.sections:
        body = d[off:off + size]
        mess = -sum(n / len(body) * math.log2(n / len(body)) for n in map(body.count, range(256)) if n) if body else 0
        print('section  %-8s 0x%x  %d bytes, disorder %.1f of 8' % (name.decode('latin-1'), at, size, mess))
        bad += [said for word, said in GUARDS.items() if word in name.lower() or word in name]
        # plain code lies near 6.5; packed or encrypted code near 8
        if mess > 7.2 and name != b'.rsrc':
            bad.append('section %s looks packed or encrypted' % name.decode('latin-1'))
        end = max(end, off + size)
    if len(d) > end + 4096:
        print('behind   %d bytes after the program: an installer, or the game\'s data' % (len(d) - end))
    at = e.directory(1)[0]
    while at is not None and any(d[at:at + 20]):
        dll = e.text(e.place(e.base + struct.unpack_from('<I', d, at + 12)[0]))
        hint = HINTS.get(dll.lower().replace('.dll', ''))
        print('uses     ' + dll + (': ' + hint if hint else ''))
        at += 20
    bad += ['made with %s: use the tools and engines for that' % said for word, said in OTHER.items() if word in d]
    for b in dict.fromkeys(bad):
        print('PROBLEM  ' + b)
    if not bad:
        print('nothing speaks against reading it')


def resources(e):
    """The texts of menus, dialogs and text tables, which Windows keeps apart from the data: (address, text)."""
    top, _ = e.directory(2)
    if top is None:
        return

    def entries(at):
        names, ids = struct.unpack_from('<2H', e.d, at + 12)
        return [struct.unpack_from('<2I', e.d, at + 16 + 8 * i) for i in range(names + ids)]

    def leaves(at):
        for _, to in entries(at):
            if to >> 31:
                yield from leaves(top + (to & 0x7fffffff))
            else:
                yield struct.unpack_from('<2I', e.d, top + to)
    for kind, to in entries(top):
        if kind not in (4, 5, 6) or not to >> 31:
            continue
        for va, size in leaves(top + (to & 0x7fffffff)):
            off = e.place(e.base + va)
            if off is None:
                continue
            words = struct.unpack_from('<%dH' % (size // 2), e.d, off)
            # a dialog begins with numbers; the newer form is marked by 1, 0xffff
            i = 0 if kind != 5 else 13 if words[:2] == (1, 0xffff) else 9
            while i < len(words):
                if kind == 6:       # each with its length in front
                    n, start = words[i], i + 1
                else:               # each ending at a zero, with numbers between them
                    start = n = i
                    while n < len(words) and words[n] and chr(words[n]).isprintable():
                        n += 1
                    n = n - i if n < len(words) and not words[n] else 0
                t = b''.join(struct.pack('<H', w) for w in words[start:start + n]).decode('utf-16-le', 'replace')
                if len(t) > 1:
                    yield e.base + va + 2 * start, t
                i = start + n if kind == 6 else i + n + 1


def strings(path, enc):
    e = Image(path)

    def show(at, t):
        if all(c.isprintable() or c in '\r\n\t\u3000' for c in t):
            print('%x\t%s' % (at, t.replace('\r', '').replace('\n', '\\n').replace('\t', ' ')))
    for name, at, size, off in e.sections:
        if name in (b'.text', b'.rsrc', b'.reloc'):
            continue
        for m in re.finditer(rb'[^\0]{2,}', e.d[off:off + size]):
            a, t = at + m.start(), m.group()
            # an address read as three letters
            if len(t) == 3 and a % 4 == 0 and not t.isalnum() and e.place(int.from_bytes(t, 'little')) is not None:
                continue
            try:
                show(a, t.decode(enc))
            except UnicodeDecodeError:
                continue
    for at, t in resources(e):
        show(at, t)


def table(path, *args):
    enc = ([a[7:] for a in args if a.startswith('--text=')] or ['cp1252'])[0]
    where, count, size, *fields = [a for a in args if not a.startswith('--')]
    where, count, size, e, out = int(where, 0), int(count, 0), int(size, 0), Image(path), []
    for i in range(count):
        at, row = e.place(where + i * size), {}
        if at is None:
            sys.exit('record %d lies outside the data stored in the exe (filled in while the game runs?)' % i)
        for f in fields:
            name, offset, kind = f.split(':')
            p = at + int(offset, 0)
            if kind in KINDS:
                row[name] = struct.unpack_from('<' + KINDS[kind], e.d, p)[0]
            elif kind == 'x32':
                row[name] = '%x' % struct.unpack_from('<I', e.d, p)[0]
            elif kind == 'p':
                q = e.place(struct.unpack_from('<I', e.d, p)[0])
                row[name] = None if q is None else e.text(q, enc=enc)
            elif re.fullmatch(r's\d+', kind):
                row[name] = e.text(p, int(kind[1:]), enc)
            else:
                sys.exit('unknown type ' + kind)
        out.append(row)
    print(json.dumps(out, ensure_ascii=False, indent=1))


def read_strings(path):
    out = {}
    for l in open(path, encoding='utf-8', errors='replace'):
        a, _, t = l.rstrip('\n').partition('\t')
        try:
            out[int(a, 16)] = t
        except ValueError:
            pass
    return out


def read_asm(path):
    addrs, code = [], []
    for l in open(path, encoding='utf-8', errors='replace'):
        m = re.match(r'\s*([0-9a-f]+):\s+(.*)', l)
        if m:
            addrs.append(int(m.group(1), 16))
            code.append(re.sub(r'\s+', ' ', m.group(2).split('<')[0]).strip())
    if not addrs:
        sys.exit('no instructions found in ' + path)
    return addrs, code


def numbers(t):
    return [int(x, 16) for x in re.findall(r'0x([0-9a-f]{6,8})\b', t)]


def functions(addrs, code):
    """Where functions begin, with the number of direct calls. One that is only reached through a pointer is known by its
    place: at a multiple of 16, after a return and the filling that compilers put between functions."""
    calls = {}
    for t in code:
        if t.startswith('call 0x'):
            for v in numbers(t):
                if addrs[0] <= v <= addrs[-1]:
                    calls[v] = calls.get(v, 0) + 1
    back = filled = False
    for a, t in zip(addrs, code):
        if t in ('nop', 'int3'):
            filled = True
            continue
        if back and filled and a % 16 == 0:
            calls.setdefault(a, 0)
        back, filled = t.split(' ')[0] == 'ret', False
    return calls


def listing(path, asm):
    tool = shutil.which('llvm-objdump') or shutil.which('objdump')
    if not tool:
        sys.exit("needs LLVM's objdump: on a Mac part of Apple's command line tools, on Linux the package llvm")

    def run(name):
        with open(asm, 'w') as out:
            p = subprocess.run([tool, '-d', '--x86-asm-syntax=intel', '--no-show-raw-insn', name], stdout=out,
                               stderr=subprocess.PIPE, text=True)
        return p.returncode, p.stderr
    code, said = run(path)
    if code and 'load config' in said:
        d = bytearray(open(path, 'rb').read())
        struct.pack_into('<2I', d, struct.unpack_from('<I', d, 0x3c)[0] + 24 + 96 + 80, 0, 0)
        with tempfile.TemporaryDirectory() as folder:
            name = os.path.join(folder, 'copy.exe')
            with open(name, 'wb') as f:
                f.write(d)
            code, said = run(name)
        print('objdump refused the load-config entry; listed from a copy without it')
    with open(asm) as f:
        lines = sum(1 for _ in f)
    if code or lines < 10:
        sys.exit('objdump failed: ' + said)
    print(lines, 'lines')


def look(asm, strs, *questions):
    cache, stamp = asm + '.index.json', [[os.path.getsize(p), os.path.getmtime(p)] for p in (asm, strs)]
    kept = json.load(open(cache)) if os.path.exists(cache) else {}
    if kept.get('stamp') != stamp:
        addrs, code = read_asm(asm)
        starts = sorted(functions(addrs, code))
        kept = {'stamp': stamp, 'addrs': addrs, 'code': code, 'starts': starts}
        with open(cache, 'w') as f:
            json.dump(kept, f)
    addrs, code, starts, texts = kept['addrs'], kept['code'], kept['starts'], read_strings(strs)

    def lines(lo, end):
        for i in range(bisect.bisect_left(addrs, lo), bisect.bisect_left(addrs, end)):
            if code[i] not in ('nop', 'int3'):
                print(line(i))

    def line(i):
        said = ''.join('   ; "%s"' % texts[v][:60] for v in numbers(code[i]) if v in texts)
        return '%x  %s%s' % (addrs[i], code[i], said)
    for q in questions:
        kind, _, rest = q.partition(':')
        print('=====', q)
        if kind == 's':
            lo, hi = (int(v, 16) for v in rest.split(':'))
            lines(lo, hi + 1)
        elif kind == 'f':
            a = int(rest, 16)
            k = bisect.bisect_right(starts, a)
            lines(a, starts[k] if k < len(starts) else addrs[-1] + 1)
        elif kind == 'c':
            a = int(rest, 16)
            word = re.compile(r'\b0x%x\b' % a)
            for i, t in enumerate(code):
                if word.search(t):
                    k = bisect.bisect_right(starts, addrs[i]) - 1
                    print('  in %x: %s' % (starts[k] if k >= 0 else addrs[0], line(i)))
        elif kind == 't':
            for a, t in texts.items():
                if re.search(rest, t, re.I):
                    print('  %x  %s' % (a, t[:90]))
        else:
            sys.exit('unknown question ' + q)


def read_folders(folders):
    """All notes and sources there; never the listing or the texts themselves, which mention everything."""
    for top in folders:
        if not os.path.isdir(top):
            sys.exit('no such folder: ' + top)
        for where, inside, files in os.walk(top):
            inside[:] = [i for i in inside if i not in ('original', 'build', '.git')]
            for f in files:
                if f.endswith(NOTES) and not f.endswith('.index.json') and not f.startswith(('asm', 'strings')):
                    yield open(os.path.join(where, f), encoding='utf-8', errors='replace').read()


def unread(asm, strs, *folders):
    addrs, code = read_asm(asm)
    texts = read_strings(strs)
    calls = functions(addrs, code)
    starts = sorted(calls)
    seen = sorted(int(x, 16) for s in read_folders(folders) for x in re.findall(r'0x([0-9a-fA-F]{6,8})\b', s))
    left, stubs = 0, 0
    for s, e in zip(starts, starts[1:] + [addrs[-1] + 1]):
        i = bisect.bisect_left(seen, s)
        if i < len(seen) and seen[i] < e:
            continue
        body = [t for t in code[bisect.bisect_left(addrs, s):bisect.bisect_left(addrs, e)] if t not in ('nop', 'int3')]
        if not calls[s] and len(body) < 20:
            stubs += 1
            continue
        said = [texts[v] for t in body for v in numbers(t) if v in texts]
        left += 1
        print('%x  %d lines, %d calls  %s' % (s, len(body), calls[s], ' | '.join(x[:30] for x in said[:4])))
    print('%d of %d functions not mentioned (the last ones are usually the C library), and %d short ones that nothing '
          'calls directly, mostly for setting up and clearing away' % (left, len(starts), stubs))


def missing(strs, *folders):
    bare = lambda s: re.sub(r'[\W_]', '', s).lower()
    port = bare('\n'.join(read_folders(folders)))
    n = 0
    for a, t in sorted(read_strings(strs).items()):
        k = bare(t)
        # short latin scraps are code read as text; two characters already make a word in some scripts
        if len(k) >= (4 if k.isascii() else 2) and k not in port:
            n += 1
            print('%x\t%s' % (a, t))
    print('%d texts not found' % n)


if __name__ == '__main__':
    todo = {'info': info, 'table': table, 'listing': listing, 'look': look, 'strings': strings, 'unread': unread, 'missing': missing}
    if len(sys.argv) < 3 or sys.argv[1] not in todo:
        sys.exit(__doc__)
    todo[sys.argv[1]](*sys.argv[2:])
