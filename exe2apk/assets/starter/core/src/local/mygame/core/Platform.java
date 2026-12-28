package local.mygame.core;

import java.util.List;

/**
 * Everything the game needs from the device. The Android app and the
 * desktop test harness each provide one. All coordinates are in the game's
 * own screen units; the platform scales that to the real display.
 */
public interface Platform {
    /** Draw part of an image from assets/img/NAME.png. Source rect is in image pixels. */
    void drawImage(String name, int sx, int sy, int sw, int sh, int dx, int dy, int dw, int dh);

    void fillRect(int x, int y, int w, int h, int argb);

    /** Draw text with its left edge at x and its baseline at y. */
    void drawText(String text, int x, int y, int size, int argb);

    int textWidth(String text, int size);

    /** Lines of a text file under assets/. */
    List<String> readLines(String assetPath);

    /** Loop a music file under assets/, or stop the music when null; false when it cannot be played. */
    boolean playMusic(String assetPath);

    /** Whether a file is among the assets. */
    boolean hasAsset(String assetPath);

    /** Play a sound effect once: assets/audio/se/NAME.wav. */
    void playSound(String name);

    /** Keep a piece of saved data between runs under a name; null erases it. */
    void store(String key, String data);

    /** The data kept under a name, or null. */
    String fetch(String key);

    /** Ask for a line of text (a name); the answer comes back through Game.textEntered, or not at all. */
    void askText(String title, String initial, int maxLength);

    /** Darken the pictures drawn from now on: 1 as they are, 15 nearly black. Text and filled boxes are not affected. */
    void setShade(int level);

    /** Draw only inside this rectangle until unclip; one inside another leaves what both share. */
    void clip(int x, int y, int w, int h);

    void unclip();

    /** Loudness of sound effects, 0 to 1. */
    void setSoundVolume(float volume);

    /** A picture that will not be drawn for a while; the platform may free it. */
    void unloadImage(String name);

    void quit();
}
