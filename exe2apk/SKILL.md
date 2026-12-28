---
name: exe2apk
description: Turn an old 32-bit Windows game (.exe, no source code) into a native Android app that plays like the original, by reading the program's code and rebuilding the game in Java. Use whenever someone wants to port, convert, remake, reverse engineer or decompile an old PC game for a phone, get pictures, sounds, texts or tables out of its files, give it phone controls, check a port against the original without a person playing it, or publish a port's code without the game.
---

# Port an old Windows game to Android

What costs most is guessing: rules guessed first get rebuilt, rules read from the exe mostly stay. So: unpack, read,
write down, build, compare with the original, and only then ask a person to play.

## Before anything

1. **`python3 -I scripts/exe_tools.py info GAME.EXE`** tells what kind of program it is. These scripts are for 32-bit
   programs with flat pictures. A 16-bit, .NET, Visual Basic, Director, Flash, Unity or RPG Maker game needs other tools;
   a 3D game its own drawing (OpenGL ES) and far more work. Of a copy-protected exe only nonsense can be listed: say so
   instead of going round the protection.
2. **Look for an easier way.** An existing engine (ScummVM, VCMI, RPG Maker players) or the exe in Winlator may do.
3. **Take the exe from the user's own disc or shop download**; a repackaged one may be patched. The app holds the
   game's art, so it is for its owner alone.
4. **Set up** with `python3 -I scripts/new_port.py <folder> <package> "<name>" GAME.EXE`, then `git init` there. All that
   comes out of the game goes into its `original/`, which git leaves out; the user's own copy stays as it is. `TODO.md`
   has three lists (not built, guessed, not checked); what is true of this one game goes into its `docs/game.md`, never
   into this skill.
5. **Count before promising.** Make `original/asm.txt` with `listing` (it needs LLVM's objdump) and `original/strings.txt`
   with `strings`; the last line of `unread` then tells how many functions there are in all. One or two thousand is a
   small game, many thousands a very long project. If the user still wants it, finish **one slice** first (one battle,
   one level) all the way to an APK, naming what is left out.

## The phases

After the first slice, go system by system: read, build, compare, next. "Done" is what holds when all systems are through.

| | Do | Read | Done when |
|---|---|---|---|
| 1 | Unpack code, texts, pictures, sounds, tables | `references/decoding.md` | one command makes every asset from the originals |
| 2 | Read the rules, each written down with its address | `references/decoding.md` | what `unread` still lists has been looked at |
| 3 | Build in large batches, an APK after each | `references/building.md` | every screen and system is there |
| 4 | Review without a person | `references/checking.md` | all reviews run and find nothing |
| 5 | A short test by a person | end of `checking.md` | what only a hand and an ear can judge |
| | Publish the code, only if asked | `references/publishing.md` | a fresh copy builds from its README |

Try screen size and touch on the real phone in the first days.

## What is here

- `scripts/exe_tools.py`: the kind of program; the code listing; code with its texts; callers; tables; what nobody has
  read yet. Called without arguments it explains itself, as the others do.
- `scripts/exe_run.py`: **runs the original's own code**, from one formula to a whole turn, to compare with the port.
- `scripts/pictures.py`, `convert_sounds.py`: parts for a picture converter; old WAVs.
- `scripts/new_port.py`: copies `assets/starter/`, a small app that is complete from the first day: the Android side, a
  desktop stand-in for the phone, a toy `Game` to replace, the original's random numbers, a place to compare with the
  original (`tools/cases.py`), and the reviews of `checking.md`. `bash build.sh test` runs
  them and makes an APK without Gradle (no JDK? JetBrains programs carry one in `Contents/jbr/Contents/Home`).
- `scripts/phone_check.sh`: installs, touches, pauses, kills and reopens the app. If `adb` is out of the sandbox's
  reach, give the user the command.

## Fit it to the game

| Kind | Read first | Compare with the original | Touch |
|---|---|---|---|
| Turn-based, role playing | order of a turn, rolls, formulas | whole blows and turns from the same seed | tap, two action buttons |
| Action, platform | frame length, speeds, hit boxes, input buffering | positions frame by frame | stick and buttons, no delay |
| Puzzle, board, cards | rules of a move, scoring, the opponent's search | whole games from the same seed | drag and tap, undo |
| Racing, sport | physics per frame, the opponents, the courses | times and positions for the same input | stick or tilt, large buttons |
| Strategy, simulation | update order, build tables, path finding | the state after many ticks | tap to preview, tap again to do |
| Adventure, story | the script format and its commands | every scene reachable | tap, long press for "look" |

## Habits

- **Read the original before the port or old notes**, or a review only agrees with your own mistake.
- **Mark every statement read, guessed or not decoded**, and tell the user in the app itself what is not built.
- **Keep odd behaviour, with its address in a comment.** Check the original before calling anything a bug.
- **A bug the user finds is a missing check.** Make a review catch it, then fix it, then look for others of its kind.
- **This advice comes from few games.** Where a game works differently, follow the game.
- **Say what was not tried.** "All checks pass" and "tried on a phone" are different claims.
