#!/usr/bin/env python3
"""Read a table of equal records out of a 32-bit exe as JSON, once the code has shown where it is and how it is laid out.

    python3 -I read_table.py GAME.EXE <address> <number of records> <bytes in a record> <field>...

A field is name:offset:type. Types: u8 i8 u16 i16 u32 i32 f32 f64, s24 (text of at most 24 bytes, ending at a zero)
and p (the address of a text). For texts give the encoding with --text=cp1252 (or cp932, big5, gbk...).

    python3 -I read_table.py GAME.EXE 0x4a1000 30 52 name:0:s20 price:0x18:u16 power:0x1a:i8 > items.json

A wrong size shows at once: the fields drift from record to record. Try the first three records before the rest.
"""
import json, struct, sys

KINDS = {'u8': 'B', 'i8': 'b', 'u16': 'H', 'i16': 'h', 'u32': 'I', 'i32': 'i', 'f32': 'f', 'f64': 'd'}


def sections(d):
    pe = struct.unpack_from('<I', d, 0x3c)[0]
    if d[:2] != b'MZ' or d[pe:pe + 4] != b'PE\0\0':
        sys.exit('not a Windows PE file')
    count, opt = struct.unpack_from('<H', d, pe + 6)[0], struct.unpack_from('<H', d, pe + 20)[0]
    base = struct.unpack_from('<I', d, pe + 52)[0]
    for i in range(count):
        _, _, va, size, off = struct.unpack_from('<8sIIII', d, pe + 24 + opt + 40 * i)
        yield base + va, size, off


def main():
    enc = 'cp1252'
    args = []
    for a in sys.argv[1:]:
        if a.startswith('--text='):
            enc = a[7:]
        else:
            args.append(a)
    if len(args) < 5:
        sys.exit(__doc__)
    d = open(args[0], 'rb').read()
    where, count, size = (int(a, 0) for a in args[1:4])
    parts = list(sections(d))

    def place(at):
        for start, n, off in parts:
            if start <= at < start + n:
                return off + at - start
        return None

    def text(off, most):
        return d[off:off + most].split(b'\0')[0].decode(enc, 'replace')

    out = []
    for i in range(count):
        at, row = place(where + i * size), {}
        if at is None:
            sys.exit('record %d lies outside the data stored in the exe (filled in while the game runs?)' % i)
        for f in args[4:]:
            name, offset, kind = f.split(':')
            p = at + int(offset, 0)
            if kind in KINDS:
                row[name] = struct.unpack_from('<' + KINDS[kind], d, p)[0]
            elif kind == 'p':
                q = place(struct.unpack_from('<I', d, p)[0])
                row[name] = None if q is None else text(q, 4096)
            elif kind[0] == 's':
                row[name] = text(p, int(kind[1:]))
            else:
                sys.exit('unknown type ' + kind)
        out.append(row)
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
    print()


if __name__ == '__main__':
    main()
