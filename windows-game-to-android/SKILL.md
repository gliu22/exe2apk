---
name: windows-game-to-android
description: Turn an old Windows game (.exe, no source code) into a native Android app that plays like the original, by reading the program's code and rebuilding the game in Java. Use whenever someone wants to port, convert, remake, reverse engineer or decompile an old PC game for a phone, asks how to get an exe game onto Android, wants the pictures, sounds or tables out of a game's own files, or wants an existing port reviewed against the original without a person playing it. Also covers phone controls for such games and publishing the code without the game's own files.
---

# Port an old Windows game to Android

Made from a finished port of a late-1990s game: 32-bit exe, no source. What cost most there was guessing. Rules that
were guessed first were nearly all rebuilt; rules read from the exe first mostly stayed. So the order is: unpack, read,
write down, build, compare with the original, and only then ask a person to play.

## Before anything

- **Look for an easier way first.** An existing engine (ScummVM, OpenRCT2-style remakes, RPG Maker players) or running
  the exe in Winlator may do. Rewrite for real touch controls, a full screen or new languages. This skill fits 32-bit
  Windows programs; for a 16-bit, .NET, Unity or Flash game use tools made for that kind and keep only the method.
- **Count before promising.** `unread` with an empty `docs/` gives the number of functions. A few hundred is a small
  game; several thousand (one strategy game had 4314) is a very long project. Say so, say what an existing engine
  already does, and if the user still wants the rewrite, finish one slice first (one battle, one level) as an APK.
- **Is the copy good?** Take the exe from the user's own disc or shop download, not from a repackaged one: it may be
  patched, and then every rule read from it is in doubt. GOG installers unpack with `innoextract` (`-t` tests one).
- **Rights.** The user needs their own copy. The app holds the game's art and music, so it is for them alone. For a
  public repository read `references/publishing.md`; do that before the first commit, not after.
- **Set up once:** a permanent folder under git, the original kept read-only in a separate folder that git ignores,
  and one `TODO.md` with three lists: not built, guessed, not checked.
- **Settle a few things at the start**, from the request where possible: which exe is the main one (get every version
  and patch), which languages, what should differ from the original. Then don't ask about what the exe can answer.

## The phases

| | Do | Read | Done when |
|---|---|---|---|
| 1 | Unpack: code listing, texts, pictures, sounds, tables | `references/decoding.md` | one script rebuilds every asset from the originals |
| 2 | Read the rules and write them down, each with its address | `references/decoding.md` | what `exe_tools.py unread` still lists has been looked at, or is library code |
| 3 | Build, in large batches, an APK after each | `references/building.md` | every screen and system of the original is there |
| 4 | Review without a person | `references/checking.md` | all six reviews run and find nothing |
| 5 | A short test by a person | end of `references/checking.md` | the things only a hand and an ear can judge |

Phases 2 to 4 overlap: read a system, build it, compare it, go on. Start phase 3 early with one level and basic
movement, so that screen size and touch are tried on the real phone in the first days.

## What is here

- `scripts/exe_tools.py`: the code listing; texts of an exe; stretches of code with the texts they use; who calls what; **what nobody has
  read yet**; texts the port lacks.
- `scripts/exe_run.py`: **runs the original's own calculations** on any computer, common floating point too, to
  compare with the port.
- `scripts/read_table.py`, `pictures.py`, `convert_sounds.py`: tables out of the exe; parts for a picture converter and a
  sheet of all pictures; old WAVs to ones Android plays.
- `scripts/phone_check.sh`: installs, touches, pauses, kills and reopens the app on an emulator or phone. The sandbox
  often cannot reach `adb`; then give the user the command.
- `assets/starter/`: a small complete project. Copy it; `bash build.sh test` makes an APK and runs its checks without
  Gradle (no JDK? JetBrains programs carry one in `Contents/jbr/Contents/Home`). It has the Android side, a desktop stand-in for the phone, a picture watcher (`Watch`), a robot player
  (`Robot`) and a toy `Game` to replace. Rename `local.mygame` first.

## Fit it to the game

The method is the same for every kind; what to read first and what to check is not. Decide the kind on day one:

| Kind | Read first | Compare with the original | Touch |
|---|---|---|---|
| Turn-based, role playing | order of a turn, random rolls, formulas | formulas, chances, item and enemy tables | stick or tap, two action buttons |
| Action, platform, shooting | the frame's length, speeds, gravity, hit boxes, input buffering | positions frame by frame for the same input | stick and buttons, no delay at all |
| Puzzle, board, cards | rules of a move, scoring, the opponent's search | whole games from the same seed | drag and tap, undo |
| Strategy, simulation | update order, build and economy tables, path finding | the state after many ticks | tap and drag, pinch, a way to undo a slip |
| Adventure, story | the script format and its commands | every scene reachable, every text shown | tap, long press for "look" |

Write a page of `docs/game.md` with the kind, the words this game uses for its things, its screen size and speed, the
exe's checksum and the addresses found so far. Everything about one game goes there and never into this skill.

## Habits that paid

- **Read the original before the port's code or old notes.** Reading the port first turns a review into agreeing with
  your own mistake.
- **Mark every statement read, guessed or not decoded.** A guess that looks like a fact is the most expensive kind.
- **Keep odd behaviour, with its address in a comment**, so nobody repairs it later. When the port does something
  strange, check the original before calling it a bug: often it was made that way.
- **Don't trust that a text in the exe is shown.** Some lines are prepared and never displayed.
- **A bug the user finds is a missing check.** Ask which review should have caught it, make that review catch it, and
  only then fix it. Then look for others of the same kind.
- **Say what was not tried.** "All checks pass" and "tried on a phone" are different claims.
- Work in large batches and keep one list. Start a new conversation for each phase: the notes carry the knowledge.
