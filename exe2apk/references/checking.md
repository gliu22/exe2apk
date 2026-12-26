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
   the port's own map proves the step, not the tables made when a map, level or course is loaded (doors, waypoints,
   checkpoints, starting places). Compare those as well, made by the original's code or read again.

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

## 3. Everybody else, left alone

The robot plays the *player*. Whatever else acts by itself is only met in passing, so one that goes round an obstacle
for ever gets through every rule check: each step is right, the whole is not. Leave each to itself for a long time and
ask one question: **does it ever get anything done?**

    new Robot().alone("passer-by", mover, 1, 120, 1000, 30, 250).report()

| Kind | Left alone | What `done()` counts |
|---|---|---|
| Turn-based, role playing | wanderers, chasers, companions | places reached, prey caught |
| Action, platform | each enemy, boss, moving platform | rounds of its beat, attacks |
| Puzzle, board, cards | the computer against itself | moves made; `over()` when the game ends |
| Racing, sport | each opponent on every course | checkpoints, laps, shots |
| Strategy, simulation | each unit and worker, a whole side | orders finished, loads delivered, things built |
| Adventure, story | whoever walks, to every spot that can be clicked | spots reached |

Where nothing acts without the player, skip this.

- One `Robot.Mover` for **every kind and every reason to act** (wandering, chasing, fleeing, following, fetching): alone
  on many maps, then with somebody in the way. Where the maps are fixed, all of them, from many starting places.
- **Standing still can be right**: a guard, a turret. Pass 0 for `still` and count what it does instead. One that has
  truly finished says so with `over()`; `problem()` catches falling out of the level or into a wall.
- Set the patience above the longest honest wait, and look at a map with the last places marked before calling it a bug.
- Usual causes: a goal where nobody can stand, a table entry the port left out, a way round that ends where it began,
  something it wants and cannot take, two wishes that undo each other.
- **Then let the original do the same**: its code on the same maps, or a recording of it where the emulator cannot carry
  a whole walk. If only the port gets stuck, it is a mistake: find the step or table that differs. If both do, it is the
  original's own fault: keep or mend it on purpose, and write down which.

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

## 6. Every state shows on the thing itself

A rule check is content when somebody is frozen, and so is a word in a panel. A player looks at the figure. One port
kept every state right and showed none of them on the figures, through hundreds of checks; a player found that too.

    new Looks(60).alike("held", Looks.USUAL).look("hero", new HeroInAState(), "frozen", "asleep", "held").problems

`Looks` puts each state on each figure, compares only the piece of the screen round it, and reports a state that cannot
be seen, only stops the movement, wears off too soon, looks like another one, or stays after it has ended.

| Kind | States to go through |
|---|---|
| Turn-based, role playing | every good and ill effect, on the hero, companions, others and monsters |
| Action, platform | hurt, unbeatable for a moment, powered up, stunned, carrying something |
| Puzzle, board, cards | chosen, locked, threatened, hinted, face down, not allowed now |
| Racing, sport | damaged, off the course, boosted, out of fuel, has the ball |
| Strategy, simulation | selected, damaged, being built, without power, loaded, idle |
| Adventure, story | open or shut, taken, lit, already used |

- **Take the list from the original, not from the port**: every flag and timer that its drawing code tests, for each sort
  of figure, with what it does there (other colours, another frame, a mark above, nothing drawn). Whatever the port
  only shows in words is the first suspect.
- **`alike` is for what that code really treats alike**, with the address in a comment, not for making a report go away.
- Leave panels, badges and buttons out of the piece. Hold still whoever wanders in a state, or the walking counts as
  the look.
- Put the state on with a test hook here; that it shows when the blow has landed, not before, is for `early` above.
- It knows that something shows, not that it is right: `save` puts all looks into one picture. Compare that with the
  original's drawing code or a screenshot.

## 7. What is left when it ends

Endings are played rarely, checked last and hurt most: what somebody saved up for hours is gone, or comes back for
nothing. One port lost what a companion had stored whenever the hero fell. The notes said it twice, once each way, and
the check ended that game with nothing stored, so it passed.

    new Kept(new MyRun()).ends("falls, companion alive", "companion's bag", "best floor").problems

`Kept` brings about each ending as a player would, opens the program again and compares what the next game finds. All
that is not named must be gone, and an ending with nothing at stake is reported too.

| Kind | Endings | What may be kept |
|---|---|---|
| Turn-based, role playing | fallen, gone home, won, given up; companions alive or not | gear, money, level, unlocks |
| Action, platform | a life lost, the last life, stage done, continued | score, power-ups, stage, record |
| Puzzle, board, cards | solved, failed, given up, drawn | levels opened, hints, streak, statistics |
| Racing, sport | won, lost, wrecked, broken off | money, parts, damage, places, best times |
| Strategy, simulation | won, lost, left | veterans, supplies, next mission, date |
| Adventure, story | each ending, game over | endings seen, gallery, what a new game starts with |

- **Fill the table by running the original's own ending** with `exe_run.py`: a marked thing in every place, then once
  for each mix of who is alive. It is one routine and takes seconds; hook away price, sorting and pictures. Where it
  cannot run, read the code again, not the notes.
- **Ask who is asked.** The code may test only the companion, only the hero, or neither. "Everything is lost" is a
  summary, not a rule.
- `have()` names every place a thing can be, and settings, records and a game that could be continued.
- **For every other check that says "nothing happens": was there something that could have happened?**

## 8. New games and saves

**A new game.** What is drawn anew each time, and what never changes? Both mistakes look fine in a single game. One port
built each floor from the same seed in every game; its checks handed in seeds of their own, so none of them noticed.

    new Fresh(new MyStart(), 12, "course 1", "course 2").varies("weather").fixed("prices").chosen("course").problems()

There is no rule such as "two games must differ": **the original decides, thing by thing**. Read where it sets its seed
(from the clock, once, for each level, or never) and what it draws after that.

| The original | The port's new games |
|---|---|
| draws it anew: random maps, a shuffle, loot | must differ |
| has it ready-made: designed levels, a story | must be alike |
| goes by a number: a level, a typed seed | alike for the same number, others for another |
| mixes them: a fixed map, random enemies | look at each part by itself |

- Open the game as the phone does, with no seed handed in, both after a restart and as a second game in the same run.
- Go further than the first screen: the second level, a level come back to, one reached after a save was loaded.
- A thing nobody has decided about is reported. Look it up, do not guess.
- Checks made on one fixed map may only pass there. Once maps vary, run the others on many of them as well.

**A save.** `Saved.lost(before, after, ...)` compares every field, also those nobody thought of when writing the save.
Name the ones that rightly differ, each with its reason. Do it in the middle of things: every kind of possession, state
and open window.

- **What the original saves must all come back.** Some save only at certain places, or only the level reached: then that
  is the rule, and what it leaves out is right to be gone.
- **What the port adds must bring back everything.** Phones end programs without a word, so most ports need a save the
  original did not have. Test it by dropping the game and opening another on the same storage, without calling `save()`
  first; and check that going back to it is no way to undo a loss, unless the original has that too.
- Play both on after loading, with the same random numbers: what differs later was lost earlier.

## 9. The app on an emulator

    bash scripts/phone_check.sh build/mygame.apk local.mygame

Random touches, home and back, killed and reopened, three screen sizes, crashes from the log. Then look at the pictures.

## 10. A reader who has not seen your notes

Give a fresh agent the listing, the addresses and the question "what are the rules here?", not your document or the port.
Where its answer differs, read the code a third time. Then `unread` and `missing`: what was forgotten.

Let it also look for **notes that contradict each other**. A rule told in two documents is sooner or later told in two
ways, and the port follows one of them. Search the notes for each address and each rule named more than once, settle a
difference by the code, then keep the rule in one place and let the others point to it.

## 11. From nothing

Copy the sources to an empty folder, make all assets, build, and compare with the working project.

# What still needs a person

About fifteen minutes on the real phone. Ask by name: do the controls do what the thumb meant; is the smallest text
readable; does anything change before you see its cause; do sounds come with the action; is the speed right, is it fun,
is it fair?
