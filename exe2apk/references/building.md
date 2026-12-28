# Building the port

    core/      the whole game in plain Java; knows nothing of Android
    android/   one view and one activity: draw, touch, sound, save
    desktop/   plays the game on a computer: checks, pictures, robot
    tools/     from the original's files to the app's assets
    docs/      the rules as read
    original/  the exe, its listing and texts, cases to compare with; git leaves it out

`scripts/new_port.py` makes these folders. `Platform.java` is the thin line between the game and any device.

- **Keep the rules apart from the show.** The rules finish an action at once and leave a list of events (moved, struck,
  hurt); the screen plays them one after another. Then the rules can be compared with the original, and the robot
  checks that the screen has caught up with them.
- **Each event is shown at the original's moment**, all of it: places, shapes, what is there at all, marks, bars, scores,
  new things, texts and result sounds. If a port has no event list, note what is visible before an action, compare after
  it, and go on showing the old look until the picture's end. A delay added to each effect by hand forgets some.
- **Hand in the random numbers** (`Rolls`), so that a check can set the seed and a game can be replayed; in the app
  itself the seed comes from where the original takes it. Looks use a generator of their own. For a turn-based game the
  save can be the seed and the list of orders.
- Frames decoded in Java: give `Platform` a `readBytes` and a `drawSprite` that takes the pixels, cut to their painted
  part, and keep the device's bitmap with the sprite. `Watch` then goes by the sprite instead of a file name.
- Draw in the original's screen units and scale at the end. Keep the height and let the width grow; a wide phone gives
  room for buttons beside the original picture. Draw under the camera cutout.
- Redraw tiny numbers and labels larger: 11 pixels of a 600-pixel screen cannot be read on a phone.
- Split the code by system from the start. Put texts in one table if there will be more than one language, and reword
  those about mouse, keys or colours.
- Keep the signing key: with another one Android refuses the update, and removing the app deletes the saves.
- Save on pause, and at every quiet moment where losing progress would hurt; old saves must load after the format
  changes. The back button opens the menu.
- Avoid lambdas and inner classes in `core/` and `android/`: `d8` of build-tools 34 may refuse them.
- Never stop the drawing thread to wait for a picture, as the original does: Android closes an app that does not answer.

## Controls on a phone

- Keyboard game: steer with one thumb at the lower left, act with the other on large buttons at the lower right.
- Mouse game: the first tap shows what would happen (path, damage), the second tap or a button does it; drag to choose a
  side; hold for what the right button showed. Targets as large as a finger.
- Track every finger by its number: the second thumb lands before the first lifts.
- Go through the original's inputs one by one: each needs a place to touch or a reason to leave it out.
- What the player checks all the time belongs on the screen; the rest behind one menu button.

## Batches

1. Title, one level or battle, touch, full screen, saving.
2. The core of play exactly as read, with animation and sounds.
3. All content, all levels, the computer's side.
4. Every menu, options, ending; other languages.

An opponent of your own is fine for a first slice; say that it is not the original's. Before changing a difficulty the
user dislikes, compare the numbers with the original's.
