"""Checks of the skill's Python tools against answers worked out another way. Run: python3 tests/test_tools.py"""
import contextlib, io, math, os, random, struct, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'exe2apk', 'scripts'))
import convert_sounds, exe_tools  # noqa: E402
from exe_run import Exe, signed  # noqa: E402

BASE, DATA, RSRC = 0x400000, 0x402000, 0x403000


def program():
    """A tiny Windows program: a data section with two records, and a text table in the resources."""
    data = struct.pack('<8sHbxI', b'sword', 300, -3, DATA + 64) + struct.pack('<8sHbxI', b'shield', 25, 7, DATA + 72)
    data = data.ljust(64, b'\0') + b'sharp\0\0\0heavy\0'
    word = '\u4f60\u597d'
    body = struct.pack('<H', len(word)) + word.encode('utf-16-le')
    folder = lambda ident, to: struct.pack('<IIHHHHII', 0, 0, 0, 0, 0, 1, ident, to)
    rsrc = (folder(6, 1 << 31 | 24) + folder(1, 1 << 31 | 48) + folder(1041, 72)
            + struct.pack('<4I', RSRC - BASE + 88, len(body), 0, 0) + body)
    parts, off, head, out = [(b'.text', 0x1000, b'\xc3'), (b'.data', 0x2000, data), (b'.rsrc', 0x3000, rsrc)], 0x400, b'', b''
    for name, va, b in parts:
        b = b.ljust(512, b'\0')
        head += struct.pack('<8sIIIIIIHHI', name, len(b), va, len(b), off + len(out), 0, 0, 0, 0, 0)
        out += b
    opt = bytearray(224)
    struct.pack_into('<HBB', opt, 0, 0x10b, 6, 0)
    struct.pack_into('<I', opt, 28, BASE)
    struct.pack_into('<I', opt, 92, 16)
    struct.pack_into('<2I', opt, 96 + 16, RSRC - BASE, len(rsrc))
    start = b'MZ'.ljust(0x3c, b'\0') + struct.pack('<I', 64) + b'PE\0\0' + struct.pack('<HHIIIHH', 0x14c, len(parts), 0, 0, 0, 224, 2)
    return (start + bytes(opt) + head).ljust(0x400, b'\0') + out


class Tools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.exe = os.path.join(cls.folder.name, 'game.exe')
        cls.asm = os.path.join(cls.folder.name, 'asm.txt')
        with open(cls.exe, 'wb') as f:
            f.write(program())

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def file(self, name, text):
        path = os.path.join(self.folder.name, name)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text)
        return path

    def said(self, tool, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            tool(*args)
        return out.getvalue()

    def run_code(self, code, *args, **regs):
        lines = ''.join('  %x:\t%s\n' % (0x401000 + i, t) for i, t in enumerate(code.split('; ') + ['ret']))
        e = Exe(self.exe, self.file('asm.txt', lines))
        at = e.alloc(64)
        for i, v in enumerate(args):
            e.write(at + 8 * i, struct.pack('<d', v) if isinstance(v, float) else struct.pack('<q', v))
        e.r['ebx'] = at
        e.answer = e.call(0x401000, **regs)
        e.at = at
        return e

    def real(self, code, *args):
        e = self.run_code(code + '; fstp qword ptr [ebx + 0x20]', *args)
        self.assertEqual(e.st, [], 'something is left on the stack after ' + code)
        return struct.unpack('<d', e.read(e.at + 32, 8))[0]

    def test_real_numbers(self):
        two = 'fld qword ptr [ebx]; fld qword ptr [ebx + 0x8]; '
        for code, want in (('faddp st(1), st', 9.5), ('fmulp st(1), st', 17.5), ('fsubp st(1), st', 4.5), ('fsubrp st(1), st', -4.5),
                           ('fdivp st(1), st', 2.8), ('fdivrp st(1), st', 2.5 / 7), ('fsub st, st(1); fstp st(1)', -4.5),
                           ('fsubr st, st(1); fstp st(1)', 4.5), ('fxch st(1); fsubp st(1), st', -4.5), ('fpatan', math.atan2(7, 2.5)),
                           ('fstp st(0); fsqrt', math.sqrt(7)), ('fstp st(0); fsin', math.sin(7)), ('fadd st(1), st; fstp st(0)', 9.5),
                           ('fmul qword ptr [ebx]; fstp st(1)', 17.5)):
            self.assertAlmostEqual(self.real(two + code, 7.0, 2.5), want, msg=code)
        self.assertEqual(self.real('fld qword ptr [ebx]; fiadd dword ptr [ebx + 0x8]', 1.5, -4), -2.5)
        self.assertEqual(self.real('fld qword ptr [ebx]; fidivr dword ptr [ebx + 0x8]', 4.0, 10), 2.5)

    def test_rounding_goes_by_the_control_word(self):
        for bits, want in ((0, [2, -2, 4]), (1, [2, -3, 3]), (2, [3, -2, 4]), (3, [2, -2, 3])):
            for v, w in zip((2.5, -2.5, 3.5), want):
                e = self.run_code('fldcw word ptr [ebx + 0x8]; fld qword ptr [ebx]; fistp dword ptr [ebx + 0x10]; mov eax, dword ptr [ebx + 0x10]',
                                  v, 0x27f | bits << 10)
                self.assertEqual(signed(e.answer, 4), w, (bits, v))

    def test_comparing(self):
        for a, b in ((1.0, 2.0), (2.0, 1.0), (2.0, 2.0)):
            for how in ('fcom', 'fucom'):
                for tail in ('fnstsw ax; sahf; setb cl; sete ch', ):
                    e = self.run_code('fld qword ptr [ebx + 0x8]; fld qword ptr [ebx]; %spp; %s' % (how, tail), a, b, ecx=0)
                    self.assertEqual((e.r['ecx'] & 255, e.r['ecx'] >> 8, e.st), (int(a < b), int(a == b), []))

    def test_wide_shifts(self):
        r = random.Random(1)
        for _ in range(200):
            a, b, k = r.getrandbits(32), r.getrandbits(32), r.randrange(1, 32)
            left = self.run_code('shld eax, edx, cl', eax=a, edx=b, ecx=k)
            self.assertEqual((left.answer, left.c), ((a << k | b >> 32 - k) & 0xffffffff, bool(a >> 32 - k & 1)))
            right = self.run_code('shrd eax, edx, cl', eax=a, edx=b, ecx=k)
            self.assertEqual((right.answer, right.c), ((a >> k | b << 32 - k) & 0xffffffff, bool(a >> k - 1 & 1)))
            # halving a 64-bit number, as the C library does it
            half = self.run_code('shr edx, 0x1; rcr eax, 0x1', eax=a, edx=b)
            self.assertEqual(half.r['edx'] << 32 | half.r['eax'], (b << 32 | a) >> 1)
            twice = self.run_code('shl eax, 0x1; rcl edx, 0x1', eax=a, edx=b)
            self.assertEqual(twice.r['edx'] << 32 | twice.r['eax'], (b << 32 | a) << 1 & (1 << 64) - 1)

    def test_loops_and_moves(self):
        self.assertEqual(self.run_code('add eax, 0x3; loop 0x401000', eax=0, ecx=5).answer, 15)
        self.assertEqual(self.run_code('cmp eax, ecx; cmovl eax, ecx', eax=3, ecx=8).answer, 8)
        e = self.run_code('pushal; mov eax, 0x9; mov esi, 0x9; popal', eax=1, esi=2)
        self.assertEqual((e.answer, e.r['esi']), (1, 2))

    def test_strings_and_table(self):
        said = self.said(exe_tools.strings, self.exe, 'cp1252')
        self.assertIn('%x\tsword' % DATA, said)
        self.assertIn('%x\t\u4f60\u597d' % (RSRC + 90), said)
        said = self.said(exe_tools.table, self.exe, hex(DATA), '2', '16', 'name:0:s8', 'price:8:u16', 'luck:10:i8', 'about:12:p')
        self.assertEqual(exe_tools.json.loads(said), [{'name': 'sword', 'price': 300, 'luck': -3, 'about': 'sharp'},
                                                      {'name': 'shield', 'price': 25, 'luck': 7, 'about': 'heavy'}])

    def test_info(self):
        self.assertIn('nothing speaks against', self.said(exe_tools.info, self.exe))
        broken = os.path.join(self.folder.name, 'packed.exe')
        d = bytearray(program())
        d[0x400:0x600] = random.Random(1).randbytes(512)
        d[d.index(b'.text'):d.index(b'.text') + 5] = b'UPX0\0'
        with open(broken, 'wb') as f:
            f.write(d)
        said = self.said(exe_tools.info, broken)
        self.assertIn('packed with UPX', said)
        self.assertIn('looks packed', said)

    def test_a_function_only_reached_through_a_pointer_is_unread_too(self):
        body = ['mov eax, 0x1'] * 25
        code = ['call 0x401010', 'ret'] + ['nop'] * 14 + body[:7] + ['ret'] + ['nop'] * 8 + body + ['ret']
        asm = self.file('far.txt', ''.join('  %x:\t%s\n' % (0x401000 + i, t) for i, t in enumerate(code)))
        notes = os.path.join(self.folder.name, 'docs')
        os.makedirs(notes, exist_ok=True)
        self.file('docs/rules.md', 'the blow, 0x401010')
        said = self.said(exe_tools.unread, asm, self.file('s.txt', ''), notes)
        self.assertIn('401020  26 lines, 0 calls', said)
        self.assertNotIn('401010', said)

    def test_a_folder_that_is_not_there_is_no_result(self):
        with self.assertRaises(SystemExit):
            exe_tools.unread(self.file('one.txt', '  401000:\tret\n'), self.file('s.txt', ''), 'dosc')

    def test_a_call_that_cannot_be_followed_says_from_where(self):
        with self.assertRaisesRegex(RuntimeError, '0x401000 calls through an empty pointer'):
            self.run_code('call dword ptr [ebx]')

    def test_stereo_sound(self):
        # two channels, steps of the smallest size: each sample moves by nibble * step from where the head left it
        fmt = struct.pack('<HHIIHHHHH2h', 2, 2, 22050, 0, 16, 4, 0, 5, 1, 256, 0)
        data = bytes([0, 0]) + struct.pack('<6h', 16, 16, 100, -100, 100, -100) + bytes([0x1F, 0x00])
        wav = b'RIFF\0\0\0\0WAVEfmt ' + struct.pack('<I', len(fmt)) + fmt + b'data' + struct.pack('<I', len(data)) + data
        rate, channels, pcm = convert_sounds.decode(wav)
        self.assertEqual((rate, channels), (22050, 2))
        self.assertEqual(struct.unpack('<8h', pcm), (100, -100, 100, -100, 116, -116, 116, -116))


if __name__ == '__main__':
    unittest.main(warnings='ignore')
