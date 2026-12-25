# Reviewing without a person

Rule checks find what somebody thought of. These reviews look for the rest. Run all that apply after each batch and put
them into the build. **Break something on purpose and see each one fail**: a check that cannot fail proves nothing. Split
long ones into parts that run at the same time.

## 1. The original's own code

`scripts/exe_run.py` carries out the exe's instructions, so both games get the same records and the same seed.

1. Begin with a formula, then **run whole actions**: a blow with its reply, a turn's order, a path. A game that can
   resolve a fight unseen has one function asked before all drawing and sound: hook it to say "nobody watches". Hook the
   allocator, Windows calls and the C library's float-to-integer as well.
2. In Python, fill records with random values, extremes included, and write one line per case: kind, records, question,
   answer. **The answer holds everything that may change, and the seed afterwards**: an extra or misplaced roll shows
   there and nowhere else.
3. A checker in the port's own package rebuilds each case and compares. Microsoft's C library:
   `s = s * 214013 + 2531011; return s >> 16 & 32767;`
4. Look at what the differing cases share. If it is hard to explain, suspect your setup first: a link field where "none"
   is -1, not 0, or two fields swapped.
5. New seeds after every fix, and more of the rare kinds: the last errors showed in one case of a thousand.
6. Write down what was hooked away or left out: that is not compared. **So is everything handed in**: a step compared on
   the port's own map proves the step, not the map's tables (doors, regions, waypoints). Compare those as well, made by
   the original's code or read again.

Keep a Java `float` where the original stores a `dword ptr` float. The emulator calculates in double precision; compare
long movements with a recording instead.

## 2. The robot player

`Robot` plays whole games and reports crashes, impossible states, being stuck and saves that lose something, each with a
seed. Teach it one game through `Robot.Player`:

- Mostly sensible, with some nonsense: random taps, a menu in the middle of a move.
- Every side, level and size gets its turn. Print how far it got.
- **Act only through touches.** Calling inner methods reports bugs no player can cause and misses dead buttons.
- `problem()`: numbers out of range, two things in one place, someone who has done nothing for too long, a screen that
  disagrees with the rules once all is shown.

Replay a finding from its seed before calling it a bug.

## 3. Everybody walks alone

The robot plays the *player*. Whoever else moves is only met in passing, so an enemy, a passer-by, a companion or a
rival who goes round one obstacle for ever gets through every rule check: each step is right, the walk is not.

    new Robot().alone("passer-by", mover, 1, 120, 1000, 30, 250).report()

- One `Robot.Mover` for **every kind of mover and every reason to move**: wandering, chasing, fleeing, following,
  fetching. Alone on many maps for a long time, then with somebody standing in a doorway.
- It finds who stands still and who keeps one goal too long. Set the patience above the longest honest walk, and look at
  a map with the last cells marked before calling it a bug: pacing between two rooms is not a circle.
- Usual causes: a goal or waypoint on a cell nobody can stand on, a table entry the port left out, a way round that ends
  where it began, two things it wants and cannot take.
- **Then let the original's code walk on the same maps.** If only the port gets stuck, it is a mistake: find the step or
  table that differs. If both do, it is the original's own fault: keep or mend it on purpose, and write down which.

## 4. The picture watcher

`Watch.layout` finds writing off the screen or over other writing; `Watch.still` finds pictures that jump while nothing
happens. Run both on every screen and language, at the narrowest and widest phone, with the longest names.

They know nothing of taste: also **look at a picture of every screen**, and at a film strip of each kind of action, one
picture every 100 ms.

## 5. Cause before result

The reviews above can all pass while a right result shows at the wrong moment: a score that rises before the stones
burst, a ship gone before the shot arrives, a figure changed before the light that changes it. That got through hundreds
of checks once, and a player found it.

    w.early(20, 40, () -> game.act(...), () -> { game.tick(50); game.render(); }, "name of what may change first")
    w.follows("sound shot", "over: shot", "gone: ship", "shows: \"100\"")

`early` plays one action, tells lasting changes from the action's own passing pictures, and reports each change shown
before its picture is over. `w.story` is the same action as a list by frame. **The original's order decides**: compare
the story with the order written down while reading.

- Where the original stops for its pictures, `early` should find nothing but what may rightly change first, such as the
  one who acts and buttons that turn grey. Where the game never stops, a change in the middle of a picture is often
  right: use `follows` with the order read from the code.
- Run it on **every** action with a picture: by the player and by the computer, near and far, at every kind of target,
  when it works, fails and ends something, and for every reward.
- The view must not move, so add a test hook that pins it. Give it enough quiet frames for a whole idle movement.

## 6. The app on an emulator

    bash scripts/phone_check.sh build/mygame.apk local.mygame

Random touches, home and back, killed and reopened, three screen sizes, crashes from the log. Then look at the pictures.

## 7. A reader who has not seen your notes

Give a fresh agent the listing, the addresses and the question "what are the rules here?", not your document or the port.
Where its answer differs, read the code a third time. Then `unread` and `missing`: what was forgotten.

## 8. From nothing

Copy the sources to an empty folder, make all assets, build, and compare with the working project.

# What still needs a person

About fifteen minutes on the real phone. Ask by name: do the controls do what the thumb meant; is the smallest text
readable; does anything change before you see its cause; do sounds come with the action; is the speed right, is it fun,
is it fair?
