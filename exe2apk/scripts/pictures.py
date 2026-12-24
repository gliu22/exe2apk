#!/usr/bin/env python3
"""Parts for converting a game's own picture files to PNG. Standard library only.

    from pictures import write_png, palette, paint, sheet, lzss, bmp_pixels

Read the game's loader for the header and the packing, then put a converter together from these. To look at everything
at once:  python3 pictures.py sheet <folder of PNGs> <out.png>
"""
import os, struct, sys, zlib


def write_png(path, w, h, rgba):
    """rgba: bytes, four for each pixel, rows from the top."""
    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data))
    rows = b''.join(b'\0' + rgba[y * w * 4:(y + 1) * w * 4] for y in range(h))
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(rows, 6)) + chunk(b'IEND', b''))


def read_png(path):
    """(w, h, rgba) of a PNG made by write_png."""
    d, p, data = open(path, 'rb').read(), 8, b''
    w, h, depth, kind = struct.unpack_from('>IIBB', d, 16)
    while p < len(d):
        n = struct.unpack_from('>I', d, p)[0]
        if d[p + 4:p + 8] == b'IDAT':
            data += d[p + 8:p + 8 + n]
        p += 12 + n
    raw = zlib.decompress(data)
    if (depth, kind) != (8, 6) or any(raw[y * (w * 4 + 1)] for y in range(h)):
        raise ValueError(path + ': not written by write_png')
    return w, h, b''.join(raw[y * (w * 4 + 1) + 1:(y + 1) * (w * 4 + 1)] for y in range(h))


def palette(data, order='RGB', dim=False):
    """256 colours from 3 or 4 bytes each. order is RGB or BGR; dim is for the old 0-63 values, which come out far too dark."""
    step = 4 if len(data) >= 1024 else 3
    out = []
    for i in range(min(256, len(data) // step)):
        c = data[i * step:i * step + 3]
        c = c if order == 'RGB' else c[::-1]
        out.append(tuple(v * 255 // 63 for v in c) if dim else tuple(c))
    return out + [(255, 0, 255)] * (256 - len(out))


def paint(pixels, colours, clear=None):
    """Palette numbers to rgba; the number in clear becomes see-through."""
    table = [bytes(c) + b'\xff' for c in colours]
    if clear is not None:
        table[clear] = b'\0\0\0\0'
    return b''.join(table[v] for v in pixels)


def lzss(d, size, start=0xFEE, fill=0, least=3):
    """The LZSS found in very many games: a 4096-byte window, flags read from the low bit, 1 = a plain byte, otherwise
    12 bits of place and 4 bits of length. start, fill (often 0x20) and least differ from game to game: read them."""
    window, at, out, p = bytearray([fill]) * 4096, start, bytearray(), 0
    while len(out) < size and p < len(d):
        flags = d[p]
        p += 1
        for bit in range(8):
            if len(out) >= size or p >= len(d):
                break
            if flags >> bit & 1:
                run = d[p:p + 1]
                p += 1
            else:
                a, b = d[p], d[p + 1]
                p += 2
                run, place = None, a | (b & 0xF0) << 4
            for k in range(1 if run else (b & 15) + least):
                v = run[0] if run else window[(place + k) & 4095]
                out.append(v)
                window[at] = v
                at = (at + 1) & 4095
    return bytes(out[:size])


def bmp_pixels(d, w, h):
    """Rows as Windows keeps them, from the bottom and padded to four bytes, turned to rows from the top."""
    line = (w + 3) & ~3
    return b''.join(d[y * line:y * line + w] for y in range(h - 1, -1, -1))


def sheet(files, out, width=1600):
    """All pictures beside each other on grey, to find a wrong palette, a shift or painted words at a glance."""
    x = y = tall = 0
    placed = []
    for f in files:
        w, h, px = read_png(f)
        if x and x + w > width:
            x, y, tall = 0, y + tall + 4, 0
        placed.append((x, y, w, h, px))
        width = max(width, w)
        x, tall = x + w + 4, max(tall, h)
    high = y + tall
    page = bytearray(b'\x60\x60\x60\xff' * (width * high))
    for x, y, w, h, px in placed:
        for r in range(h):
            for c in range(w):
                if px[(r * w + c) * 4 + 3]:
                    q = ((y + r) * width + x + c) * 4
                    page[q:q + 4] = px[(r * w + c) * 4:(r * w + c) * 4 + 3] + b'\xff'
    write_png(out, width, high, bytes(page))


if __name__ == '__main__':
    if len(sys.argv) != 4 or sys.argv[1] != 'sheet':
        sys.exit(__doc__)
    names = sorted(n for n in os.listdir(sys.argv[2]) if n.lower().endswith('.png'))
    sheet([os.path.join(sys.argv[2], n) for n in names], sys.argv[3])
    print(len(names), 'pictures')
