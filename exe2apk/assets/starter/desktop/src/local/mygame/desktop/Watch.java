package local.mygame.desktop;

import java.awt.Rectangle;
import java.awt.image.BufferedImage;
import java.lang.reflect.InvocationHandler;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import local.mygame.core.Platform;

/**
 * Stands between the game and its device, notes everything drawn, and finds what a person would see at a glance:
 * writing off the screen or over other writing, things that should stand still but jump, and results that show before
 * the picture that causes them.
 *
 *   Watch w = new Watch(desktop, desktop::image);
 *   Game game = new Game(w.platform);
 *   w.begin(); game.render(); w.layout(width, height)     problems with the writing on this one screen
 *   w.still(60, () -> { game.tick(33); game.render(); })  things that jump while nobody does anything
 *   w.early(40, 90, () -> game.castAt(x, y), () -> { game.tick(33); game.render(); })  results shown before their cause
 */
public final class Watch implements InvocationHandler {
    static final class Drawn {
        String picture, text;
        int sx, sy, sw, sh;
        Rectangle at;
        int colour;
        boolean covers;

        /** What it is, for a report. */
        String name() { return text != null ? '"' + text + '"' : picture != null ? picture : "box " + Integer.toHexString(colour); }
        /** What it is, which part of its sheet, and where. */
        String exactly() { return name() + " " + sx + "," + sy + " at " + at.x + "," + at.y + "," + at.width + "," + at.height; }
    }

    public final Platform platform;
    private final Platform to;
    private final Function<String, BufferedImage> pictures;
    private List<Drawn> drawn = new ArrayList<>();
    private Rectangle clip;
    /** The rectangles outside the present one; an empty one stands for the whole screen. */
    private final java.util.ArrayDeque<Rectangle> clips = new java.util.ArrayDeque<>();
    /** Writing that follows a moving thing and may be cut by the edge of the screen. */
    final java.util.Set<String> mayLeave = new java.util.HashSet<>();

    Watch(Platform to, Function<String, BufferedImage> pictures) {
        this.to = to;
        this.pictures = pictures;
        platform = (Platform) Proxy.newProxyInstance(Platform.class.getClassLoader(), new Class<?>[]{Platform.class}, this);
    }

    @Override public Object invoke(Object proxy, Method m, Object[] a) throws Throwable {
        Drawn d = new Drawn();
        switch (m.getName()) {
            case "drawImage":
                d.picture = (String) a[0];
                d.sx = (Integer) a[1];
                d.sy = (Integer) a[2];
                d.sw = (Integer) a[3];
                d.sh = (Integer) a[4];
                d.at = new Rectangle((Integer) a[5], (Integer) a[6], (Integer) a[7], (Integer) a[8]);
                drawn.add(d);
                break;
            case "fillRect":
                d.at = new Rectangle((Integer) a[0], (Integer) a[1], (Integer) a[2], (Integer) a[3]);
                d.colour = (Integer) a[4];
                d.covers = d.colour >>> 24 > 200;
                drawn.add(d);
                break;
            case "drawText":
                d.text = (String) a[0];
                int size = (Integer) a[3];
                // the letters themselves: a little less than the full height of the line
                d.at = new Rectangle((Integer) a[1], (Integer) a[2] - size * 3 / 4, to.textWidth(d.text, size), size * 3 / 4);
                d.covers = false;
                if (clip != null && !clip.contains(d.at)) d.at = d.at.intersection(clip);
                if (!d.text.trim().isEmpty() && !d.at.isEmpty()) drawn.add(d);
                break;
            case "playSound":
                heard.add((String) a[0]);
                break;
            case "clip":
                Rectangle r = new Rectangle((Integer) a[0], (Integer) a[1], (Integer) a[2], (Integer) a[3]);
                clips.push(clip == null ? new Rectangle() : clip);
                clip = clip == null ? r : clip.intersection(r);
                break;
            case "unclip":
                clip = clips.pop();
                if (clip.isEmpty()) clip = null;
                break;
            default:
                break;
        }
        try {
            return m.invoke(to, a);
        } catch (InvocationTargetException e) {
            throw e.getCause();
        }
    }

    /** Forget the last screen; call before render. */
    void begin() { drawn = new ArrayList<>(); }

    /** Writing that leaves the screen or lies over other writing, on what was drawn since begin(). */
    List<String> layout(int width, int height) {
        List<String> out = new ArrayList<>();
        List<Drawn> seen = new ArrayList<>();
        for (Drawn d : drawn) {
            if (d.text != null) {
                seen.add(d);
                continue;
            }
            // a window drawn later hides the writing under it
            if (d.covers || solid(d)) seen.removeIf(t -> d.at.contains(t.at));
        }
        for (int i = 0; i < seen.size(); i++) {
            Drawn a = seen.get(i);
            // wholly outside is something the game did not bother to leave out; a name over someone at the edge may stick out
            if (!a.at.intersects(new Rectangle(width, height)) || mayLeave.contains(a.text)) continue;
            if (a.at.x < 0 || a.at.y < 0 || a.at.x + a.at.width > width || a.at.y + a.at.height > height)
                out.add("off the screen: \"" + a.text + "\" at " + a.at.x + "," + a.at.y + " width " + a.at.width);
            for (int j = i + 1; j < seen.size(); j++) {
                Drawn b = seen.get(j);
                Rectangle r = a.at.intersection(b.at);
                // the same words a pixel or two away are a shadow
                boolean shadow = a.text.equals(b.text) && Math.abs(a.at.x - b.at.x) < 4 && Math.abs(a.at.y - b.at.y) < 4;
                if (!shadow && r.width > 2 && r.height > 2) out.add("over each other: \"" + a.text + "\" and \"" + b.text + "\"");
            }
        }
        return out;
    }

    private boolean solid(Drawn d) {
        if (d.picture == null || d.at.width < 60 || d.at.height < 30) return false;
        BufferedImage b = pictures.apply(d.picture);
        int hit = 0;
        for (int i = 0; i < 64; i++) {
            int x = d.sx + d.sw * (2 * (i % 8) + 1) / 16, y = d.sy + d.sh * (2 * (i / 8) + 1) / 16;
            if (x < b.getWidth() && y < b.getHeight() && b.getRGB(x, y) >>> 24 > 200) hit++;
        }
        return hit >= 60;
    }

    /**
     * Run some frames in which nothing is asked of the game, and follow each picture by its sheet and turn in the
     * drawing order. A burning fire changes its shape but not its place. So when a picture changes, slide the new one
     * over the old one and find where they agree best: if that is clearly better a few rows or columns off, it jumped.
     */
    List<String> still(int frames, Runnable next) {
        Map<String, Drawn> last = new LinkedHashMap<>();
        Map<String, Integer> times = new LinkedHashMap<>(), worst = new LinkedHashMap<>();
        for (int f = 0; f < frames; f++) {
            begin();
            next.run();
            Map<String, Integer> turn = new LinkedHashMap<>();
            for (Drawn d : drawn) {
                if (d.picture == null || d.at.width < 8 || d.at.height < 8 || d.sw != d.at.width || d.sh != d.at.height) continue;
                String key = d.picture + " #" + turn.merge(d.picture, 1, Integer::sum);
                times.merge(key, 1, Integer::sum);
                Drawn b = last.put(key, d);
                if (b == null || b.at.equals(d.at) && b.sx == d.sx && b.sy == d.sy) continue;
                int off = offset(b, d);
                if (off > 2) worst.merge(key, off, Math::max);
            }
        }
        List<String> out = new ArrayList<>();
        for (String k : worst.keySet()) out.add("jumps: " + k + ", by about " + worst.get(k) + " at " + last.get(k).at.x + "," + last.get(k).at.y);
        for (String k : times.keySet())
            if (times.get(k) < frames && !worst.containsKey(k)) out.add("comes and goes: " + k + ", " + times.get(k) + " of " + frames + " frames");
        return out;
    }

    private final List<String> heard = new ArrayList<>();
    /** What early() saw: each thing with the frame it came, went or sounded. Print it to read an action like a story. */
    final List<String> story = new ArrayList<>();

    /**
     * One action, and whether its result shows before the picture that causes it. A quiet stretch before the action
     * and one at its end tell what lasts: what is seen only afterwards came, what is seen only before went, and what
     * is seen in neither is the action's own picture. A lasting change is early when it shows at once although a
     * picture is still to play, or while a picture that began before it is still playing. Choose an action in
     * which the view does not move. mayLead gives the beginnings of the names of what may change first: the one who
     * acts, buttons that turn grey.
     */
    List<String> early(int quiet, int frames, Runnable act, Runnable next, String... mayLead) {
        List<Map<String, String>> seen = new ArrayList<>();
        List<List<String>> sounds = new ArrayList<>();
        for (int f = 0; f < quiet + frames + quiet; f++) {
            if (f == quiet) act.run();
            begin();
            if (f != quiet) heard.clear();
            next.run();
            Map<String, String> now = new LinkedHashMap<>();
            for (Drawn d : drawn) now.put(d.exactly(), d.name());
            seen.add(now);
            sounds.add(new ArrayList<>(heard));
        }
        java.util.Set<String> before = new java.util.HashSet<>(), after = new java.util.HashSet<>();
        for (int f = 0; f < quiet; f++) {
            before.addAll(seen.get(f).keySet());
            after.addAll(seen.get(quiet + frames + f).keySet());
        }
        // the action's own pictures, by sheet: the first and last frame of each unbroken stretch
        Map<String, int[]> open = new LinkedHashMap<>();
        List<Object[]> plays = new ArrayList<>();
        Map<String, Integer> came = new LinkedHashMap<>(), went = new LinkedHashMap<>();
        for (int f = 0; f < frames; f++) {
            for (Map.Entry<String, String> e : seen.get(quiet + f).entrySet()) {
                boolean b = before.contains(e.getKey()), a = after.contains(e.getKey());
                if (a && !b) came.merge(e.getValue(), f, Math::min);
                if (a || b) continue;
                int[] s = open.get(e.getValue());
                if (s == null || s[1] < f - 1) {
                    open.put(e.getValue(), s = new int[]{f, f});
                    plays.add(new Object[]{e.getValue(), s});
                }
                s[1] = f;
            }
        }
        for (int f = 0; f < quiet + frames; f++)
            for (Map.Entry<String, String> e : seen.get(f).entrySet())
                if (!after.contains(e.getKey())) went.merge(e.getValue(), Math.max(0, f + 1 - quiet), Math::max);
        // what is only drawn in another way afterwards went when the new came; what is never seen before is no loss
        went.keySet().removeIf(k -> came.containsKey(k) || seen.subList(0, quiet).stream().noneMatch(m -> m.containsValue(k)));
        story.clear();
        for (int f = 0; f <= frames; f++) {
            if (f < frames) for (String s : sounds.get(quiet + f)) story.add(f + " sound " + s);
            for (Object[] p : plays) if (((int[]) p[1])[1] == f - 1) story.add(f + " over: " + p[0]);
            for (Object[] p : plays) if (((int[]) p[1])[0] == f) story.add(f + " plays: " + p[0] + ", until frame " + ((int[]) p[1])[1]);
            for (String k : came.keySet()) if (came.get(k) == f) story.add(f + " shows: " + k);
            for (String k : went.keySet()) if (went.get(k) == f) story.add(f + " gone: " + k);
        }
        List<String> out = new ArrayList<>(), lead = java.util.Arrays.asList(mayLead);
        for (Map<String, Integer> change : List.of(came, went))
            for (String k : change.keySet()) {
                int f = change.get(k);
                for (Object[] p : plays) {
                    int[] s = (int[]) p[1];
                    if (lead.stream().anyMatch(l -> k.startsWith(l) || ((String) p[0]).startsWith(l)) || p[0].equals(k) || s[1] <= f + 1 || f > 1 && s[0] >= f) continue;
                    out.add("early: " + k + (change == came ? " shows" : " is gone") + " at frame " + f + ", but " + p[0] + " plays from " + s[0] + " to " + s[1]);
                    break;
                }
            }
        return out;
    }

    /**
     * Whether the story just seen by early() goes in this order. Each piece is the beginning of an entry after its
     * frame number, such as "sound shot", "plays: shot", "over: shot", "gone: ship", "shows: wreck".
     * Two in the same frame are in order. This is the check for games in which
     * things rightly change while pictures still play: the order is the original's, read from its code.
     */
    List<String> follows(String... pieces) {
        List<String> out = new ArrayList<>();
        int last = -1;
        String before = "";
        for (String piece : pieces) {
            int at = -1;
            for (String s : story) {
                int space = s.indexOf(' ');
                if (at < 0 && s.substring(space + 1).startsWith(piece)) at = Integer.parseInt(s.substring(0, space));
            }
            if (at < 0) out.add("not seen: " + piece);
            else if (at < last) out.add("too early: " + piece + " at frame " + at + ", before " + before + " at frame " + last);
            else {
                last = at;
                before = piece;
            }
        }
        return out;
    }

    private static final int REACH = 12;
    private final Map<String, Integer> known = new LinkedHashMap<>();

    /** How far the second picture must slide to lie best on the first, or 0 when no place is clearly better than where it is. */
    private int offset(Drawn a, Drawn b) {
        String key = a.picture + a.sx + "," + a.sy + "," + a.sw + "," + a.sh + ">" + b.sx + "," + b.sy + "," + b.sw + "," + b.sh + "@"
                + (b.at.x - a.at.x) + "," + (b.at.y - a.at.y);
        Integer k = known.get(key);
        if (k != null) return k;
        double here = differs(a, b, 0, 0), best = here;
        int off = 0;
        for (int dx = -REACH; dx <= REACH; dx++) {
            for (int dy = -REACH; dy <= REACH; dy++) {
                double v = differs(a, b, dx, dy);
                if (v < best) {
                    best = v;
                    off = Math.max(Math.abs(dx), Math.abs(dy));
                }
            }
        }
        off = best < here * 0.8 ? off : 0;
        known.put(key, off);
        return off;
    }

    /** The mean difference of two pictures laid on the screen, the second moved by dx, dy. */
    private double differs(Drawn a, Drawn b, int dx, int dy) {
        BufferedImage p = pictures.apply(a.picture), q = pictures.apply(b.picture);
        Rectangle moved = new Rectangle(b.at.x + dx, b.at.y + dy, b.at.width, b.at.height), all = a.at.union(moved);
        long sum = 0;
        for (int y = all.y; y < all.y + all.height; y += 2)
            for (int x = all.x; x < all.x + all.width; x += 2) {
                int u = pixel(p, a, a.at, x, y), v = pixel(q, b, moved, x, y);
                sum += Math.abs((u >> 16 & 255) - (v >> 16 & 255)) + Math.abs((u >> 8 & 255) - (v >> 8 & 255)) + Math.abs((u & 255) - (v & 255));
            }
        // over a fixed area, so that a larger union is no advantage
        return sum / (double) (a.at.width * a.at.height);
    }

    private static int pixel(BufferedImage p, Drawn d, Rectangle at, int x, int y) {
        if (!at.contains(x, y)) return 0;
        int sx = d.sx + x - at.x, sy = d.sy + y - at.y;
        if (sx >= p.getWidth() || sy >= p.getHeight()) return 0;
        int v = p.getRGB(sx, sy);
        return v >>> 24 > 128 ? v : 0;
    }
}
