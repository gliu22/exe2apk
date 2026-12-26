---
name: exe2apk
description: Turn an old Windows game (.exe, no source code) into a native Android app that plays like the original, by reading the program's code and rebuilding the game in Java. Use whenever someone wants to port, convert, remake, reverse engineer or decompile an old PC game for a phone, asks how to get an exe game onto Android, wants the pictures, sounds or tables out of a game's own files, or wants an existing port reviewed against the original without a person playing it. Also covers phone controls for such games and publishing the code without the game's own files.
---

# Port an old Windows game to Android

What costs most is guessing: rules guessed first get rebuilt, rules read from the exe mostly stay. So: unpack, read,
write down, build, compare with the original, and only then ask a person to play.

## Before anything

- **Look for an easier way.** An existing engine (ScummVM, VCMI, RPG Maker players) or the exe in Winlator may do. This
  skill is for 32-bit programs with flat pictures; a 16-bit, .NET, Unity, Flash, Director or Visual Basic game needs
  other tools, and a 3D game its own drawing (OpenGL ES) and far more work. A copy-protected exe gives a listing of
  nonsense: say so instead of going round the protection.
- **Count before promising.** `exe_tools.py unread` with an empty `docs/` gives the number of functions. Hundreds is a
  small game, thousands a very long project. Say so, and if the user still wants it, finish **one slice** first (one
  battle, one level) all the way to an APK, naming what is left out.
- **Is the copy good?** Take the exe from the user's own disc or shop download; a repackaged one may be patched. GOG
  installers unpack with `innoextract`.
- **Rights.** The app holds the game's art, so it is for its owner alone. Before publishing any code read
  `references/publishing.md`.
- **Set up:** a folder under git, the original read-only outside it or ignored, `TODO.md` with three lists (not built,
  guessed, not checked), and `docs/game.md` with the exe's SHA-256, the game's own words, screen size, speed and the
  addresses found. What is true of one game goes there, never into this skill.

## The phases

| | Do | Read | Done when |
|---|---|---|---|
| 1 | Unpack code, texts, pictures, sounds, tables | `references/decoding.md` | one command makes every asset from the originals |
| 2 | Read the rules, each written down with its address | `references/decoding.md` | what `unread` still lists has been looked at |
| 3 | Build in large batches, an APK after each | `references/building.md` | every screen and system is there |
| 4 | Review without a person | `references/checking.md` | all reviews run and find nothing |
| 5 | A short test by a person | end of `checking.md` | what only a hand and an ear can judge |

Go system by system: read, build, compare, next. Try screen size and touch on the real phone in the first days.

## What is here

- `scripts/exe_tools.py`: the code listing; stretches of code with their texts; callers; what nobody has read yet.
- `scripts/exe_run.py`: **runs the original's own code**, from one formula to a whole turn, to compare with the port.
- `scripts/read_table.py`, `pictures.py`, `convert_sounds.py`: tables, parts for a picture converter, old WAVs.
- `scripts/phone_check.sh`: installs, touches, pauses, kills and reopens the app. If `adb` is out of the sandbox's
  reach, give the user the command.
- `assets/starter/`: a complete small app; copy it and rename `local.mygame`. `bash build.sh test` checks it and makes an
  APK without Gradle (no JDK? JetBrains programs carry one in `Contents/jbr/Contents/Home`). It holds the Android side,
  a desktop stand-in for the phone, a picture watcher (writing, jumps, results shown before their cause), a robot
  player, a check that whatever else acts by itself gets something done, one that every state (frozen, chosen, damaged)
  shows on the figure itself, one of what each ending keeps,
  one of what differs between new games, one that a save loses nothing, and a toy `Game` to replace.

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
