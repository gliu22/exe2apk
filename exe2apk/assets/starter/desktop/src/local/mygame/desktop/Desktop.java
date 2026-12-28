package local.mygame.desktop;

import java.awt.*;
import java.awt.image.BufferedImage;
import java.awt.image.RescaleOp;
import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import javax.imageio.ImageIO;
import local.mygame.core.Platform;

/** The game's device on a computer: draws into a picture, keeps saves in memory and complains about missing files. */
public final class Desktop implements Platform {
    final File assets;
    final int zoom;
    BufferedImage frame;
    Graphics2D g;
    /** What the game last asked for, for the checks to look at. */
    String music, asked;
    boolean quit;
    final List<String> sounds = new ArrayList<>();
    final Map<String, String> stored = new HashMap<>();
    private final Map<String, BufferedImage> images = new HashMap<>();
    private int shade = 1;
    private final ArrayDeque<Object> clips = new ArrayDeque<>();
    private static final Object NONE = new Object();

    Desktop(File assets, int width, int height, int zoom) {
        this.assets = assets;
        this.zoom = zoom;
        frame = new BufferedImage(width * zoom, height * zoom, BufferedImage.TYPE_INT_ARGB);
        g = frame.createGraphics();
        g.scale(zoom, zoom);
        g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
    }

    BufferedImage image(String name) {
        BufferedImage b = images.get(name);
        if (b != null) return b;
        try {
            b = ImageIO.read(new File(assets, "img/" + name + ".png"));
        } catch (Exception e) {
            throw new RuntimeException("missing picture " + name, e);
        }
        images.put(name, b);
        return b;
    }

    void savePng(File out) throws Exception { ImageIO.write(frame, "png", out); }

    @Override public void drawImage(String name, int sx, int sy, int sw, int sh, int dx, int dy, int dw, int dh) {
        BufferedImage b = image(name);
        if (sx < 0 || sy < 0 || sx + sw > b.getWidth() || sy + sh > b.getHeight())
            throw new RuntimeException("outside of picture " + name + ": " + sx + "," + sy + " " + sw + "x" + sh);
        if (shade != 1) {
            float k = (16 - shade) / 15f;
            b = new RescaleOp(new float[]{k, k, k, 1}, new float[4], null).filter(b.getSubimage(sx, sy, sw, sh), null);
            sx = sy = 0;
        }
        g.setRenderingHint(RenderingHints.KEY_INTERPOLATION, name.startsWith("hd_")
                ? RenderingHints.VALUE_INTERPOLATION_BILINEAR : RenderingHints.VALUE_INTERPOLATION_NEAREST_NEIGHBOR);
        g.drawImage(b, dx, dy, dx + dw, dy + dh, sx, sy, sx + sw, sy + sh, null);
    }

    @Override public void fillRect(int x, int y, int w, int h, int argb) {
        g.setColor(new Color(argb, true));
        g.fillRect(x, y, w, h);
    }

    @Override public void drawText(String text, int x, int y, int size, int argb) {
        g.setFont(new Font(Font.SANS_SERIF, Font.PLAIN, size));
        g.setColor(new Color(argb, true));
        g.drawString(text, x, y);
    }

    @Override public int textWidth(String text, int size) {
        return g.getFontMetrics(new Font(Font.SANS_SERIF, Font.PLAIN, size)).stringWidth(text);
    }

    @Override public List<String> readLines(String path) {
        try {
            return Files.readAllLines(new File(assets, path).toPath(), StandardCharsets.UTF_8);
        } catch (Exception e) {
            throw new RuntimeException("missing file " + path, e);
        }
    }

    @Override public boolean hasAsset(String path) { return new File(assets, path).isFile(); }

    @Override public boolean playMusic(String path) {
        if (path != null && !hasAsset(path)) throw new RuntimeException("missing music " + path);
        music = path;
        return true;
    }

    @Override public void playSound(String name) {
        if (!hasAsset("audio/se/" + name + ".wav")) throw new RuntimeException("missing sound " + name);
        sounds.add(name);
    }

    @Override public void store(String key, String data) {
        if (data == null) stored.remove(key);
        else stored.put(key, data);
    }

    @Override public String fetch(String key) { return stored.get(key); }
    @Override public void askText(String title, String initial, int maxLength) { asked = title; }
    @Override public void setShade(int level) { shade = Math.max(1, Math.min(15, level)); }

    @Override public void clip(int x, int y, int w, int h) {
        clips.push(g.getClip() == null ? NONE : g.getClip());
        g.clipRect(x, y, w, h);
    }

    @Override public void unclip() {
        Object before = clips.pop();
        g.setClip(before == NONE ? null : (Shape) before);
    }

    @Override public void setSoundVolume(float volume) { }
    @Override public void unloadImage(String name) { images.remove(name); }
    @Override public void quit() { quit = true; }
}
