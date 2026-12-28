# Reviewing without a person

Rule checks find what somebody thought of. These reviews look for the rest. Run all that apply after each batch and keep
them in the build. Three things hold for every one:

- **Break something on purpose and see it fail.** A check that cannot fail proves nothing. Of every check that says
  "nothing happens", ask whether there was something that could have happened.
- **The original decides**, not taste and not the port: what a review expects is read from the exe, with its address.
- **Report what was looked at** (games, states, endings). A review of nothing also finds nothing.

The classes named here are in the starter's `desktop/` folder; each explains its use at the top, and `Checks.java` has a
small example. Reviews 3, 6 and 7 need a list made for the game. Take yours from the original; this shows where to look:

| Kind | 3: left alone, and what counts as done | 6: states | 7: endings, and what they may keep |
|---|---|---|---|
| Turn-based, role playing | wanderers, chasers, companions: places reached, prey caught | every good and ill effect, on the hero, companions, others, monsters | fallen, gone home, won, given up, companions alive or not: gear, money, level, unlocks |
| Action, platform | each enemy, boss, moving platform: rounds of its beat, attacks | hurt, unbeatable for a moment, powered up, stunned, carrying | a life lost, the last life, stage done, continued: score, power-ups, stage, record |
| Puzzle, board, cards | the computer against itself: moves made | chosen, locked, threatened, hinted, face down, not allowed now | solved, failed, given up, drawn: levels opened, hints, streak, statistics |
| Racing, sport | each opponent on every course: checkpoints, laps, shots | damaged, off the course, boosted, out of fuel, has the ball | won, lost, wrecked, broken off: money, parts, damage, places, best times |
| Strategy, simulation | each unit and worker, a whole side: orders finished, loads delivered, things built | selected, damaged, being built, without power, loaded, idle | won, lost, left: veterans, supplies, next mission, date |
| Adventure, story | whoever walks, to every spot that can be clicked: spots reached | open or shut, taken, lit, already used | each ending, game over: endings seen, gallery, what a new game starts with |

## 1. The original's own code

`exe_run.py` carries out the exe's instructions, so both games get the same records and the same seed. In the port,
`tools/cases.py` asks the original and writes `original/cases/<rule>.txt`; `Checks.original()` gives the port the same
numbers in every build. Begin with the random numbers themselves, which are prepared there.

1. Go from a formula to **whole actions**: a blow with its reply, a turn's order, a path. A game that can resolve a fight
   unseen has one function asked before all drawing and sound: hook it to say "nobody watches". Hook the allocator and
   Windows calls as well; the error names the one that stopped it. An empty pointer is an object that was never set up:
   run its constructor first.
2. For each case fill the records with random values, extremes included. **The answer holds everything that may change,
   and the seed afterwards**: an extra or misplaced roll shows there and nowhere else.
3. Look at what the differing cases share. If it is hard to explain, suspect your setup first: a link field where "none"
   is -1, not 0, or two fields swapped.
4. New seeds after every fix, and more of the rare kinds: the last errors showed in one case of a thousand.
5. Write down what was hooked away or left out: that is not compared. **So is everything handed in**: a step compared on
   the port's own map proves the step, not the tables made when a map, level or course is loaded (doors, waypoints,
   checkpoints, starting places). Compare those as well, made by the original's code or read again.

Keep a Java `float` where the original stores a `dword ptr` float. `exe_run.py` calculates in double precision; compare
long movements with a recording instead.

## 2. The robot player

`Robot.play` plays whole games and reports crashes, impossible states, being stuck and saves that lose something, each
with a seed. Teach it one game through `Robot.Player`:

- Mostly sensible, with some nonsense: random taps, a menu in the middle of a move.
- Every side, level and size gets its turn. Print how far it got.
- **Act only through touches.** Calling inner methods reports bugs no player can cause and misses dead buttons.
- `problem()`: numbers out of range, two things in one place, someone who has done nothing for too long, a screen that
  disagrees with the rules once all is shown.

Replay a finding from its seed before calling it a bug.

## 3. Everybody else, left alone

The robot plays the *player*; whatever else acts by itself is only met in passing. One that goes round an obstacle for
ever passes every rule check, since each step is right. `Robot.alone` leaves each to itself for a long time and asks one
question: **does it ever get anything done?** Skip this where nothing acts without the player.

- One `Robot.Mover` for **every kind and every reason to act** (wandering, chasing, fleeing, following, fetching): alone
  on many maps, then with somebody in the way. Where the maps are fixed, all of them, from many starting places.
- **Standing still can be right**: a guard, a turret. Pass 0 for `still` and count what it does instead. One that has
  truly finished says so with `over()`; `problem()` catches falling out of the level or into a wall.
- Set the patience above the longest honest wait, and look at a map with the last places marked before calling it a bug.
- Usual causes: a goal where nobody can stand, a table entry the port left out, a way round that ends where it began,
  something it wants and cannot take, two wishes that undo each other.
- **Then let the original do the same**: its code on the same maps, or a recording of it where `exe_run.py` cannot carry
  a whole walk. If only the port gets stuck, find the step or table that differs. If both do, it is the original's own
  fault: keep or mend it on purpose, and write down which.

## 4. The picture watcher

`Watch.layout` finds writing off the screen or over other writing; `Watch.still` finds pictures that jump while nothing
happens. Run both on every screen and language, at the narrowest and widest phone, with the longest names.

They know nothing of taste: also **look at a picture of every screen**, and at a film strip of each kind of action, one
picture every 100 ms.

## 5. Cause before result

A right result can show at the wrong moment: a score that rises before the stones burst, a ship gone before the shot
arrives. `Watch.early` plays one action, tells lasting changes from the action's own passing pictures, and reports each
change shown before its picture is over. `Watch.follows` compares the action's `story` with the order written down while
reading.

- Where the original stops for its pictures, `early` should find nothing but what may rightly change first, such as the
  one who acts and buttons that turn grey. Where the game never stops, a change in the middle of a picture is often
  right: use `follows`.
- Run it on **every** action with a picture: by the player and by the computer, near and far, at every kind of target,
  when it works, fails and ends something, and for every reward.
- The view must not move, so add a test hook that pins it. Give it enough quiet frames for a whole idle movement.

## 6. Every state shows on the thing itself

A rule check is content when somebody is frozen, and so is a word in a panel; a player looks at the figure. `Looks` puts
each state on each figure, compares only the piece of the screen round it, and reports a state that cannot be seen, only
stops the movement, wears off too soon, looks like another one, or stays after it has ended.

- The list comes from the original's drawing code (item 11 in `decoding.md`), for each sort of figure. Whatever the port
  only shows in words is the first suspect.
- **`alike` is for what that code really treats alike**, not for making a report go away.
- Leave panels, badges and buttons out of the piece. Hold still whoever wanders in a state, or the walking counts as
  the look. Put the state on with a test hook; *when* it shows is for `early`.
- It knows that something shows, not that it is right: `save` puts all looks into one picture. Compare that with the
  original's drawing code or a screenshot.

## 7. What is left when it ends

Endings are played rarely, checked last and hurt most: what somebody saved up for hours is gone, or comes back for
nothing. `Kept` brings about each ending as a player would, with something in every place, opens the program again and
compares what the next game finds. All that is not named must be gone.

- **Fill the table by running the original's own ending** with `exe_run.py`: a marked thing in every place, then once
  for each mix of who is alive. It is one routine and takes seconds; hook away price, sorting and pictures. Where it
  cannot run, read the code again, not the notes: "everything is lost" is a summary, not a rule. The code may test only
  the companion, only the hero, or neither.
- `have()` names every place a thing can be, and settings, records and a game that could be continued.

## 8. New games and saves

**A new game.** What is drawn anew each time, and what never changes? Both mistakes look fine in a single game, and a
check that hands in its own seed cannot see that the app always uses the same one. `Fresh` opens several and compares,
thing by thing, with what the original does:

| The original | The port's new games | Say |
|---|---|---|
| draws it anew: random maps, a shuffle, loot | must differ | `varies` |
| has it ready-made: designed levels, a story | must be alike | `fixed` |
| goes by a number: a level, a typed seed | alike for the same number, others for another | `chosen` |

- Look at each part by itself: a fixed map may have random enemies.
- Open the game as the phone does, both after a restart and as a second game in the same run. Go further than the first
  screen: the second level, a level come back to, one reached after a save was loaded.
- Checks made on one fixed map may only pass there. Once maps vary, run the others on many of them as well.

**A save.** `Saved.lost` compares every field, also those nobody thought of when writing the save. Name the ones that
rightly differ, each with its reason. Do it in the middle of things: every kind of possession, state and open window.

- **What the original saves must all come back.** Some save only at certain places, or only the level reached: then that
  is the rule, and what it leaves out is right to be gone.
- **What the port adds must bring back everything.** Phones end programs without a word, so most ports need a save the
  original did not have. Test it by dropping the game and opening another on the same storage, without calling `save()`
  first; and check that going back to it is no way to undo a loss, unless the original has that too.
- Play both on after loading, with the same random numbers: what differs later was lost earlier.

## 9. The app on a phone or an Android emulator

    bash scripts/phone_check.sh build/mygame.apk local.mygame

Random touches, home and back, killed and reopened, three screen sizes, crashes from the log. Then look at the pictures.
On the user's own phone the random touches play in the user's own game: ask first.

## 10. A reader who has not seen your notes

Give a fresh agent the listing, the addresses and the question "what are the rules here?", not your document or the port.
Where its answer differs, read the code a third time. Then `unread` and `missing`: what was forgotten.

Let it also look for **notes that contradict each other**. Search them for each address and each rule named more than
once, settle a difference by the code, then keep the rule in one place and let the others point to it.

## 11. From nothing

Copy the sources to an empty folder, make all assets, build, and compare with the working project.

# What still needs a person

About fifteen minutes on the real phone. Ask by name: do the controls do what the thumb meant; is the smallest text
readable; does anything change before you see its cause; do sounds come with the action; is the speed right, is it fun,
is it fair?
