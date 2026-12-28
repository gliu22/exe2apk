#!/usr/bin/env python3
"""Convert a folder of WAV files to plain 16-bit WAV for Android.

Usage: convert_sounds.py <folder of WAVs> <output folder>

Old games often keep sounds as Microsoft ADPCM (4 bits per sample), which
Android does not reliably play. Reads that and 8 or 16-bit PCM, mono or
stereo; the names come out in small letters. A file of another kind is named
and left out.
"""
import os, struct, sys

ADAPT = [230, 230, 230, 230, 307, 409, 512, 614, 768, 614, 512, 409, 307, 230, 230, 230]


def chunks(d):
    p = 12
    while p + 8 <= len(d):
        tag, size = d[p:p + 4], struct.unpack_from('<I', d, p + 4)[0]
        yield tag, d[p + 8:p + 8 + size]
        p += 8 + size + (size & 1)


def decode(d):
    fmt = data = None
    for tag, body in chunks(d):
        if tag == b'fmt ':
            fmt = body
        elif tag == b'data':
            data = body
    tag, channels, rate, _, align, bits = struct.unpack_from('<HHIIHH', fmt, 0)
    if tag == 1 and bits == 16:
        return rate, channels, data
    if tag == 1 and bits == 8:
        return rate, channels, b''.join(struct.pack('<h', (v - 128) * 256) for v in data)
    if tag != 2 or channels not in (1, 2):
        raise ValueError('unsupported WAV format %d, %d channels' % (tag, channels))
    ncoef = struct.unpack_from('<H', fmt, 20)[0]
    coef = [struct.unpack_from('<hh', fmt, 22 + 4 * i) for i in range(ncoef)]
    out = []

    def clamp(v):
        return -32768 if v < -32768 else 32767 if v > 32767 else v

    many = range(channels)
    for b in range(0, len(data) - 7 * channels + 1, align):
        block = data[b:b + align]
        pair = [coef[block[c]] for c in many]
        # the head holds, for every channel in turn, the coefficients, the step and the last two samples
        head = struct.unpack_from('<%dh' % (3 * channels), block, channels)
        delta, s1, s2 = (list(head[i * channels:(i + 1) * channels]) for i in range(3))
        out += s2 + s1
        c = 0
        for byte in block[7 * channels:]:
            for nib in (byte >> 4, byte & 15):
                pred = int((s1[c] * pair[c][0] + s2[c] * pair[c][1]) / 256)
                s = clamp(pred + (nib - 16 if nib >= 8 else nib) * delta[c])
                s2[c], s1[c] = s1[c], s
                out.append(s)
                delta[c] = max(16, (ADAPT[nib] * delta[c]) >> 8)
                c = (c + 1) % channels
    return rate, channels, struct.pack('<%dh' % len(out), *out)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, dst = sys.argv[1:]
    os.makedirs(dst, exist_ok=True)
    names = []
    for name in sorted(os.listdir(src)):
        if not name.upper().endswith('.WAV'):
            continue
        try:
            rate, channels, pcm = decode(open(os.path.join(src, name), 'rb').read())
        except (ValueError, TypeError, struct.error) as e:
            print('NOT CONVERTED %s: %s' % (name, e))
            continue
        out = os.path.splitext(name)[0].lower()
        head = (b'RIFF' + struct.pack('<I', 36 + len(pcm)) + b'WAVEfmt '
                + struct.pack('<IHHIIHH', 16, 1, channels, rate, rate * channels * 2, channels * 2, 16)
                + b'data' + struct.pack('<I', len(pcm)))
        open(os.path.join(dst, out + '.wav'), 'wb').write(head + pcm)
        names.append((out, len(pcm) / 2 / channels / rate))
    return names


if __name__ == '__main__':
    for n, secs in main():
        print('%s %.2fs' % (n, secs))
