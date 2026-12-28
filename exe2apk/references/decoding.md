# Unpacking and reading the original

## Unpack

From a disc image: an `.iso` opens with 7-Zip or `hdiutil attach`. A `.bin` or `.img` with a `.cue` or `.ccd` often has
2352 bytes in a sector: take 2048 from byte 16 of each (24 when byte 15 is 2) and you have the `.iso`; its audio tracks
are plain 16-bit stereo at 44100. Installers open with `innoextract` (GOG and others) or `unshield` (InstallShield
`.cab`); `info` says when data hangs behind a program. Use the newest patch the user has, and note which.

| What | How |
|---|---|
| Code | `python3 -I scripts/exe_tools.py listing GAME.EXE asm.txt` |
| Texts | `python3 -I scripts/exe_tools.py strings GAME.EXE <encoding> > strings.txt` (cp1252, cp932, big5, gbk...) |
| Pictures | read the loader's unpacking loop, then build a converter from `scripts/pictures.py` |
| Sounds | old WAVs are often ADPCM: make plain 16-bit WAV (`scripts/convert_sounds.py`, or in Java) |
| Music | MIDI and MP3 play as they are; CD tracks become OGG |
| Tables | find where the code reads them, note record size and fields, then `exe_tools.py table` |

- **Archives of simple formats need no converter.** Let the Java code decode the player's own files; a small `Pack`
  program copies only the needed ones into the assets.
- Decode **every** file, not a sample: a few odd ones have another header. Then look at a sheet of pictures, where a
  wrong palette or a shift shows at once.
- Never mend an asset by hand: the next rebuild loses it.
- Text tables may hold line breaks inside quotes; use a real CSV reader with the right separator.
- The listing falls out of step where data lies between code. If a function starts with nonsense, list again from its
  exact address with objdump's `--start-address`.
- Nonsense after a `jmp dword ptr [4*eax + 0x401abc]` is the jump table of a `switch`: read it with
  `table GAME.EXE 0x401abc <cases> 4 to:0:x32`.
- The rules may live in a DLL beside the exe, or in script files that the exe only carries out: then read that too.

Picture files of that time: a count of frames, sizes, then pixels, plain, run lengths or LZSS. Palette numbers, with the
palette in the file, beside it or in the exe; one number is see-through, others may mean shadow or outline. Sprites carry
an offset, without which they jump. Rows may run from the bottom, padded to four bytes. Colours up to 63 instead of 255
come out too dark. Read the loader rather than trying variants.

## Read the rules

One document per system and one place per rule, each line with its address written as `0x401230`, the form `unread`
looks for. `look` answers many questions in one call: a stretch, a function, callers, texts.

    python3 -I scripts/exe_tools.py look asm.txt strings.txt s:401230:4015a0 f:401230 c:401230 t:damage
    python3 -I scripts/exe_tools.py unread asm.txt strings.txt docs/ core/
    python3 -I scripts/exe_tools.py missing strings.txt core/

A good order, leaving out what the game does not have:

1. The main loop: game states, frame length, and **the exact order of things in one turn or tick**. Most late bugs
   were order.
2. The random number function (ask `look` for the users of a constant: `c:269ec3` Microsoft, `c:15a4e35` Borland C,
   `c:8088405` Delphi), the helpers over it, and **every place that sets its seed**: once from the clock, for each
   level, or never. Note for each thing in the game whether it is ready-made, drawn anew, or goes by a chosen number.
3. The record of each kind of thing: every field, offset, size, signed or not.
4. The formulas, with rounding and ranges.
5. The content tables. Their line order often gives the numbers of creatures, spells and items.
6. How a level or board is made.
7. What the computer's side decides, and in which order it tries things.
8. Winning, losing, saving (when it may, and every field that is written), difficulty, and **what each ending keeps and
   drops**, for every mix of who is still alive.
9. Every screen: positions, frames, sounds, what each input does in every state.
10. Animation: time per frame, how a picture hangs on its spot, and **what waits for what**.
    For every action write its order of events: sound, picture, change, text, numbers, reward. Many turn-based and puzzle
    games stop for a picture: the call comes back only when it has played, so what follows in the code is also *seen*
    afterwards. Games in real time change a thing on a certain frame: write down the frame.
11. **Which states show on a figure, and how**: every flag and timer that its drawing code tests (other colours, another
    frame, a mark above, nothing drawn).

- See who calls a function before writing it: one routine often serves two cases, such as a blow and the blow in return.
- Rolls whose result only changes a picture still use up a random number. Note them too.
- Compilers divide by multiplying: `imul` by M keeps the upper half, x * M / 2^32, with M above 0x7fffffff counted as
  M - 2^32; then x may be added or taken away once, and `sar s` halves s times. So 0x66666667 with `sar 2` is a tenth, with
  `sar 1` a fifth, 0x99999999 with `sar 1` minus a fifth. Work it out each time.
- Watch the size of each number: a signed byte turns 128 negative, and the original's quirks live there.
- Many special cases by number? Don't read them all: run the function once for each number and group the answers.
- A text in the exe may never be shown.
