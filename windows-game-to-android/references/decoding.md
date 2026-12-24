# Unpacking and reading the original

## Unpack

| What | How |
|---|---|
| Code | `python3 -I scripts/exe_tools.py listing GAME.EXE asm.txt` (needs LLVM's objdump, as on a Mac) |
| Texts | `python3 -I scripts/exe_tools.py strings GAME.EXE <encoding> > strings.txt` (cp1252, cp932, big5, gbk...) |
| Pictures | find the code that opens the file, read its unpacking loop, build a converter from `scripts/pictures.py` |
| Sounds | old WAVs are often MS ADPCM, which Android may not play: make plain 16-bit WAV (`scripts/convert_sounds.py`) |
| Music | MIDI plays on Android as it is; CD tracks become OGG and are far larger |
| Tables | find where the code reads them, note the size of a record and each field, then `scripts/read_table.py` |

- If the game keeps its files in a few archives of simple formats, let the Java code read the player's own files
  directly and skip the converter: nothing of the game goes into the APK. Then decode every file, not a sample: a few
  odd ones often have a shorter header. A sheet of pictures is still needed.
- Write down the SHA-256 of the exe. Another version has other addresses, and everything noted would be silently wrong.
- Look at a sheet of all converted pictures: a wrong palette or a one-pixel shift shows at once.
- One script rebuilds all assets from the originals. Never mend an asset by hand. Rebuild into an empty folder now and
  then and compare: things added by hand on the way are missing from the script, and nobody remembers them.
- The listing falls out of step where data lies between code. If a function starts with nonsense, list again from its
  exact address with `--start-address`.
- Two builds of the same game help: what differs between them is usually only text.

### What picture files of that time look like

A short mark or none, a count of frames, then width and height for each, then the pixels: plain, run lengths, or LZSS.
Mostly 8-bit palette numbers, with the palette in the same file, in a file of its own or in the exe. One number, often 0
or 255, is see-through. Sprites also carry an offset saying which point stands on the spot: without it they jump.
Rows may run from the bottom, padded to four bytes. Colours 0 to 63 instead of 255 come out far too dark. Archives
start with a list of names, places and sizes. Read the loader rather than trying variants until a picture looks right.

## Read the rules

One document per system, each line with its address written as `0x401230`, because `unread` looks for that form.

    python3 -I scripts/exe_tools.py look asm.txt strings.txt s:401230:4015a0 c:401230 t:damage
    python3 -I scripts/exe_tools.py show asm.txt strings.txt 0x401230 0x4015a0
    python3 -I scripts/exe_tools.py callers asm.txt 0x401230
    python3 -I scripts/exe_tools.py unread asm.txt strings.txt docs/ core/
    python3 -I scripts/exe_tools.py missing strings.txt core/

For a big exe use `look`, with many questions in one call: `show` and `callers` read the whole listing again each time.
The game's own data tables name things: their line order often gives the numbers of creatures, spells and items.

A good order. Leave out what the game does not have:

1. The main loop: the list of game states, how long a frame is, and **the exact order of things in one turn or tick**.
   Most late bugs were order.
2. The random number function, its seed and the helpers over it. Everything else leans on them.
3. The record of each kind of thing that lives in the game: every field, its offset and size, signed or not.
4. The formulas: movement, hits, scores, costs, growth, with their rounding and ranges.
5. The content tables: what exists, what each entry does, and where or how often it appears.
6. How a level, board or scene is loaded or made.
7. What the computer's side decides, and in which order it tries things.
8. Winning, losing, saving, difficulty, special cases.
9. Every screen: positions, frames, which sound, what each key and button does, in every state.
10. Animation: number of frames, time per frame, how a picture is hung on its spot, and **what waits for what**.

- Compilers divide by multiplying: `imul` by 0x55555556 is a third, 0x66666667 with `sar 2` a tenth. Mind how negative
  numbers round. Then prove the formula with `exe_run.py` instead of trusting the reading.
- Watch the size of each number. A signed byte turns 128 into a negative one, and the original's quirks live there.
- End each document with "not decoded".
