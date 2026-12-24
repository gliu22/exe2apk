# Reviewing without a person

A list of rule checks finds what somebody thought of. Hundreds can pass while a flame jumps on its stand, a list is
longer than its window and an ally ignores an enemy; all of that has happened. These six reviews look for what nobody
thought of. Run all that apply after each batch; put them into the build so they cannot be forgotten.

## 1. The original's own arithmetic

`scripts/exe_run.py` carries out the exe's instructions, so both games can be given the same numbers and the same
random seed, thousands of times; ten thousand comparisons take seconds, in several processes at once. It also does
the common floating point, in double precision; for whole movements over time compare with a recording instead.

1. Pick a function that only calculates. Find its arguments, the record fields it reads and the seed's address.
2. In Python, fill records with random values, including the extremes, and write `name inputs seed result` lines.
3. In the port's checks, give the same inputs and a `Random` whose `nextInt` is the original's generator. For
   Microsoft's C library: `s = s * 214013 + 2531011; return (s >> 16 & 32767) % n;`
4. Compare every line. Print the first few that differ: usually a rounding, a signed byte, or one roll too many.
5. Field names come from the code that reads them, not from memory. If lines differ only where a certain skill or
   spell is on, two fields are probably swapped, in the script as easily as in the port. Keep a Java `float` where the
   original stores a `dword ptr` float, and compare the seed afterwards too. Write down what was hooked away: that
   part is not compared.
6. Change one input on purpose and see the comparison fail. A check that cannot fail proves nothing.

A roll in the wrong order shows up here and nowhere else. Hook calls that draw or play sounds.

## 2. The robot player

`Robot` plays whole games and reports crashes, impossible states, turns that never end, being stuck and saves that lose
something, each with a seed. Teach it one game through `Robot.Player`:

- Mostly sensible: go for the goal, deal with what is near, look after what runs out. Some nonsense: random
  taps, a menu in the middle of a move.
- Start at every level and with every choice of character or side, not only at the beginning; a robot that loses early
  sees little. Print how far it got, and don't call a system tested if the robot never reached it.
- **Act only through touches, or wait exactly as the touch code does.** Calling the game's inner methods skips the
  guards against acting in mid-step and reports bugs no player can cause. That happened on the first try.
- `problem()`: a number above its most or below zero, something inside a wall, two things in one place, a list longer
  than it may be, an ally or enemy that has done nothing for too long, an enemy that can hit from where it can't be hit.

Replay a finding from its seed and trace it before calling it a bug.

## 3. The picture watcher

`Watch` stands between game and screen. `layout` finds writing off the screen or over other writing. `still` runs
frames in which nothing happens and finds pictures that jump: it slides each new frame over the last and sees where
they fit best. Tried on a real port, it found a known jumping flame, and nothing once that was mended.

Run both on every screen, in every language, at widths 640 to 1100, with the longest names and fullest lists. It knows
nothing of taste, so also **look at a picture of every screen**, at twice the size: an effect that stays after its use,
an empty panel or an ugly gap is seen at once and never by a rule.

## 4. The app on an emulator

    bash scripts/phone_check.sh build/mygame.apk local.mygame

Random touches, home and back, killed and reopened, three screen sizes, crashes from the log. Compare the pictures.

## 5. A reader who has not seen your notes

Give a fresh agent one system: the listing, the addresses, and the question "what are the rules here?" Not your
document, and not the port. Compare its answer with both. Where they differ, read the code a third time.
Then `exe_tools.py unread` and `missing`: what was forgotten can't be found by checking what is there.

## 6. From nothing

Copy the sources to an empty folder, make all assets from the originals, build, and compare every file with the
working project. This finds hand-made changes that would be lost.

If the original can run (Winlator, a virtual machine, an old PC), record it too, and compare screens, sounds and speed
side by side.

# What still needs a person

About fifteen minutes for each large batch, on the real phone. Ask for these by name, one line each:

- Do the controls do what the thumb meant? Are the buttons in reach?
- Is the smallest text readable at arm's length, and the darkest scene bright enough?
- Do sounds come with the action, not after it? Is the music right for the place?
- Is the speed right? Is it fun, and is it fair?
