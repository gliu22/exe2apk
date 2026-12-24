# Building the port

    core/      the whole game in plain Java; knows nothing of Android
    android/   one view and one activity: draw, touch, sound, save
    desktop/   plays the game on a computer: checks, pictures, robot
    tools/     from the original's files to the app's assets
    docs/      the rules as read

`core/.../Platform.java` is the thin line between the game and any device. Because of it, hundreds of checks run in
seconds and the robot can play thousands of turns.

- **Hand in the random numbers.** `Game(Platform, Random)`: a check can give it the original's own generator, and a
  robot's game can be played again from its seed.
- Draw in the original's own screen units and scale at the end. Keep the height and let the width grow, so a long phone
  screen is filled without stretching. Draw under the camera cutout.
- Pixel art without smoothing; new controls and lettering drawn two or three times larger and smoothed.
- Split the code by system from the start. One file of many thousand lines makes every change slower.
- All text in one table with a column per language, even with one language. List early every text about the mouse, keys
  or 256 colours: it must be reworded for a phone. Words painted into pictures are found only by looking at them.
- Keep the signing key and back it up. With another key Android refuses the update, and removing the app deletes saves.
- Save when the app is paused, since Android may close it at any time. Old saves must load after the format changes.
- The build uses the SDK's own tools, so avoid lambdas and inner classes in `core/` and `android/` if `d8` complains.

## Controls on a phone

- A game played with keys: steer with one thumb at the lower left, act with the other on large buttons at the lower
  right, and show what will be acted on. A game played with a mouse: tap and drag, with targets as large as a finger
  and a way to take back a slip. The right mouse button and hovering need a replacement each.
- Track every finger by its number. The second thumb lands before the first lifts, all the time.
- Let the player move and resize the controls. Everything else goes behind one menu button, with one button per action.
- Go through the original's keys one by one: each needs a place to touch or a reason to leave it out.
- What the player checks all the time belongs on the screen, not behind a button.

## Batches

| | Contents | On the phone, look at |
|---|---|---|
| 1 | title, one level, basic movement, touch, full screen, saving | size, touch, music |
| 2 | the core of play exactly as read: order, timing, animation, sounds | does it feel right |
| 3 | all content from the tables | variety, fairness |
| 4 | every level, or the original's way of making them | getting lost or blocked |
| 5 | the computer's side and other characters | anyone stuck or silent |
| 6 | every menu, options, scores, ending | each button once |
| 7 | other languages, touch help | small text |
| 8 | the full review in `checking.md` | a whole game |

Before changing a difficulty the user dislikes, compare the numbers with the original's and tell them the result.
