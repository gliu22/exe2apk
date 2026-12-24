#!/usr/bin/env python3
"""Read an old 32-bit Windows game's exe. Run with: python3 -I exe_tools.py <command> ...

  listing <exe> <asm>                      make the code listing (see below)
  look <asm> <strings> <question>...       many questions in one go, from an index kept beside <asm>; for a big exe:
                                           s:FROM:TO a stretch, f:ADDR a function, c:ADDR callers, t:WORDS texts
  strings <exe> <encoding>                 every text in the data sections, as "address<TAB>text"
                                           (encodings: big5, cp932 for Japanese, gbk, cp1252)
  show <asm> <strings> <from> <to>         a stretch of code, with the texts it uses written beside it
  callers <asm> <address>                  who calls or mentions an address
  unread <asm> <strings> <folder>...       functions whose addresses no note or source file mentions yet
  missing <strings> <folder>...            texts of the exe not found in the port's files

Make <asm> first, with listing. It runs LLVM's objdump:
  objdump -d --x86-asm-syntax=intel --no-show-raw-insn GAME.EXE > asm.txt
objdump refuses some old files ("RVA ... for load config table not found"); listing then blanks that one entry in a
temporary copy. Code and addresses stay the same.
"unread" only sees addresses written as 0x401234, so write them that way in notes and comments.
"""
import bisect, json, os, re, struct, subprocess, sys, tempfile

NOTES = ('.md', '.txt', '.java', '.kt', '.py', '.json')


def strings(path, enc):
    d = open(path, 'rb').read()
    pe = struct.unpack_from('<I', d, 0x3c)[0]
    if d[:2] != b'MZ' or d[pe:pe + 4] != b'PE\0\0':
        sys.exit('not a Windows PE file (a 16-bit game needs other tools)')
    count, opt = struct.unpack_from('<H', d, pe + 6)[0], struct.unpack_from('<H', d, pe + 20)[0]
    base = struct.unpack_from('<I', d, pe + 24 + 28)[0]
    for i in range(count):
        name, _, va, size, off = struct.unpack_from('<8sIIII', d, pe + 24 + opt + 40 * i)
        if name.rstrip(b'\0') in (b'.text', b'.rsrc', b'.reloc'):
            continue
        for m in re.finditer(rb'[^\0]{2,}', d[off:off + size]):
            try:
                t = m.group().decode(enc)
            except UnicodeDecodeError:
                continue
            if all(c.isprintable() or c in '\r\n\t\u3000' for c in t):
                print('%x\t%s' % (base + va + m.start(), t.replace('\r', '').replace('\n', '\\n').replace('\t', ' ')))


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


def listing(path, asm):
    def run(name):
        with open(asm, 'w') as out:
            p = subprocess.run(['objdump', '-d', '--x86-asm-syntax=intel', '--no-show-raw-insn', name], stdout=out,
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
        starts = sorted({v for t in code if t.startswith('call 0x') for v in numbers(t)})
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
            word = '0x%x' % a
            for i, t in enumerate(code):
                if word in t and a in numbers(t):
                    k = bisect.bisect_right(starts, addrs[i]) - 1
                    print('  in %x: %s' % (starts[k] if k >= 0 else addrs[0], line(i)))
        elif kind == 't':
            for a, t in texts.items():
                if re.search(rest, t, re.I):
                    print('  %x  %s' % (a, t[:90]))
        else:
            sys.exit('unknown question ' + q)


def show(asm, strs, lo, hi):
    addrs, code = read_asm(asm)
    texts = read_strings(strs)
    for i in range(bisect.bisect_left(addrs, int(lo, 16)), bisect.bisect_right(addrs, int(hi, 16))):
        said = ''.join('   ; "%s"' % texts[v][:70] for v in numbers(code[i]) if v in texts)
        print('%x  %s%s' % (addrs[i], code[i], said))


def callers(asm, target):
    addrs, code = read_asm(asm)
    want = int(target, 16)
    for a, t in zip(addrs, code):
        if want in numbers(t):
            print('%x  %s' % (a, t))


def read_folders(folders):
    for top in folders:
        for where, _, files in os.walk(top):
            for f in files:
                if f.endswith(NOTES):
                    yield open(os.path.join(where, f), encoding='utf-8', errors='replace').read()


def unread(asm, strs, *folders):
    addrs, code = read_asm(asm)
    texts = read_strings(strs)
    calls = {}
    for t in code:
        if t.startswith('call 0x'):
            for v in numbers(t):
                calls[v] = calls.get(v, 0) + 1
    starts = sorted(v for v in calls if addrs[0] <= v <= addrs[-1])
    seen = sorted(int(x, 16) for s in read_folders(folders) for x in re.findall(r'0x([0-9a-fA-F]{6,8})\b', s))
    left = 0
    for s, e in zip(starts, starts[1:] + [addrs[-1] + 1]):
        i = bisect.bisect_left(seen, s)
        if i < len(seen) and seen[i] < e:
            continue
        body = code[bisect.bisect_left(addrs, s):bisect.bisect_left(addrs, e)]
        said = [texts[v] for t in body for v in numbers(t) if v in texts]
        left += 1
        print('%x  %d lines, %d calls  %s' % (s, len(body), calls[s], ' | '.join(x[:30] for x in said[:4])))
    print('%d of %d functions not mentioned (the last ones are usually the C library)' % (left, len(starts)))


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
    todo = {'listing': listing, 'look': look, 'strings': strings, 'show': show, 'callers': callers, 'unread': unread, 'missing': missing}
    if len(sys.argv) < 3 or sys.argv[1] not in todo:
        sys.exit(__doc__)
    todo[sys.argv[1]](*sys.argv[2:])
