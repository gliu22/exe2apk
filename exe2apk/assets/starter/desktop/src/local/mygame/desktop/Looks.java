package local.mygame.desktop;

import java.awt.Color;
import java.awt.Graphics2D;
import java.awt.Rectangle;
import java.awt.image.BufferedImage;
import java.io.File;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import javax.imageio.ImageIO;

/**
 * Whether what the rules know can be seen on the thing itself. A rule check is content when somebody is frozen, and so
 * is a word in a panel; a player looks at the figure. So each state is put on each figure in turn, only the piece of
 * the screen round the figure is compared, and every state must look unlike the usual and unlike the others.
 *
 *   Looks l = new Looks(60).alike("held", Looks.USUAL);          the original shows no difference there
 *   l.look("hero", new HeroInAState(), "frozen", "asleep", "held");
 *   l.save(new File("looks.png"));  l.problems                   look at the picture as well
 */
public final class Looks {
    /** The name of having no state at all. */
    static final String USUAL = "as usual";

    interface Figure {
        /**
         * Begin afresh, always the same (seed, place, view, neighbours), and put the figure into this state for longer
         * than it is watched; USUAL for none. A state that makes it wander or the screen follow needs it held in place.
         * Returns where the figure is, in pixels of the picture that next() gives: the figure and what floats above it,
         * no panel, badge or button.
         */
        Rectangle start(String state);

        /** Let one frame of time pass, draw everything and return the screen. */
        BufferedImage next();

        /** End the state as the rules do. */
        void end();
    }

    final List<String> problems = new ArrayList<>();
    /** How many figures in how many states were compared: print it, a review of nothing also finds nothing. */
    int seen;
    private final int frames;
    /** So many pixels must differ, by so much in red, green and blue together. */
    int least = 12, by = 48;
    private final Set<String> alike = new HashSet<>();
    private final Set<String> wide = new HashSet<>();
    private final Map<String, int[][]> strips = new LinkedHashMap<>();
    private final Map<String, Integer> widths = new LinkedHashMap<>();

    /** Watch each state for so many frames and judge the second half, which should hold the longest movement once. */
    Looks(int frames) { this.frames = frames; }

    /** Two states the original itself does not tell apart, read from its drawing code. */
    Looks alike(String a, String b) {
        alike.add(a + "|" + b);
        alike.add(b + "|" + a);
        return this;
    }

    /** States that rightly change everything round the figure as well, such as a blinded hero's dark screen. */
    Looks wide(String... states) {
        wide.addAll(Arrays.asList(states));
        return this;
    }

    Looks look(String who, Figure f, String... states) {
        Map<String, List<int[]>> all = new LinkedHashMap<>();
        List<String> names = new ArrayList<>();
        names.add(USUAL);
        names.addAll(Arrays.asList(states));
        for (String s : names) {
            Rectangle at = f.start(s);
            List<int[]> first = watch(who + " " + s, f, at), late = watch(who + " " + s, f, at);
            all.put(s, late);
            strips.put(who + ": " + s, late.toArray(new int[0][]));
            widths.put(who + ": " + s, at.width);
            if (s.equals(USUAL)) continue;
            seen++;
            List<int[]> usual = all.get(USUAL);
            if (late.get(0).length != usual.get(0).length) {
                problems.add(who + ", " + s + ": the piece of the screen has another size than " + USUAL);
                continue;
            }
            // where the edge of the piece is another, the view or the figure has moved, and that is not a look
            if (!wide.contains(s) && late.stream().allMatch(l -> usual.stream().allMatch(u -> edge(l, u, at.width)))) {
                problems.add(who + ", " + s + ": everything round it is changed as well; hold the view and the figure still, or name it in wide()");
                continue;
            }
            if (!alike.contains(s + "|" + USUAL) && !news(late, usual)) {
                problems.add(who + ", " + s + ": " + (news(first, usual) ? "shows at first, then looks " + USUAL + " while it lasts"
                        : news(usual, late) ? "only stops moving, nothing else shows" : "cannot be seen"));
            }
            f.end();
            watch(who + " " + s, f, at);
            if (news(watch(who + " " + s, f, at), usual)) problems.add(who + ", " + s + ": does not look " + USUAL + " again after it has ended");
        }
        for (int i = 1; i < names.size(); i++)
            for (int j = i + 1; j < names.size(); j++) {
                String a = names.get(i), b = names.get(j);
                List<int[]> x = all.get(a), y = all.get(b);
                // two that cannot be seen at all are already told
                if (alike.contains(a + "|" + b) || !news(x, all.get(USUAL)) || !news(y, all.get(USUAL))) continue;
                if (!news(x, y) && !news(y, x)) problems.add(who + ": " + a + " and " + b + " look the same");
            }
        return this;
    }

    /** Half the frames, each different picture once. */
    private List<int[]> watch(String what, Figure f, Rectangle at) {
        List<int[]> out = new ArrayList<>();
        for (int i = 0; i < Math.max(1, frames / 2); i++) {
            BufferedImage b = f.next();
            if (at.isEmpty() || !new Rectangle(b.getWidth(), b.getHeight()).contains(at))
                throw new RuntimeException(what + " is not wholly on the screen: " + at);
            int[] now = b.getRGB(at.x, at.y, at.width, at.height, null, 0, at.width);
            if (out.stream().noneMatch(o -> Arrays.equals(o, now))) out.add(now);
        }
        return out;
    }

    /** Whether among these is a picture that is like none of those. */
    private boolean news(List<int[]> these, List<int[]> those) {
        for (int[] a : these) {
            boolean known = false;
            for (int[] b : those) if (a.length == b.length && same(a, b)) known = true;
            if (!known) return true;
        }
        return false;
    }

    private boolean same(int[] a, int[] b) {
        int n = 0;
        for (int i = 0; i < a.length; i++) if (differ(a[i], b[i]) && ++n >= least) return false;
        return true;
    }

    /** Whether more than a third of the outermost pixels differ. */
    private boolean edge(int[] a, int[] b, int w) {
        int n = 0, all = 0;
        for (int i = 0; i < a.length; i++) {
            if (i >= w && i < a.length - w && i % w != 0 && i % w != w - 1) continue;
            all++;
            if (differ(a[i], b[i])) n++;
        }
        return n * 3 > all;
    }

    private boolean differ(int u, int v) {
        return u != v && Math.abs((u >> 16 & 255) - (v >> 16 & 255)) + Math.abs((u >> 8 & 255) - (v >> 8 & 255)) + Math.abs((u & 255) - (v & 255)) >= by;
    }

    /** One row for each figure and state, with up to eight of its pictures: whether it is the right look, only eyes can tell. */
    void save(File out) throws Exception {
        int w = 0, h = 0;
        for (String k : strips.keySet()) {
            w = Math.max(w, widths.get(k));
            h = Math.max(h, strips.get(k)[0].length / widths.get(k));
        }
        BufferedImage b = new BufferedImage(200 + 8 * (w + 4), strips.size() * (h + 4), BufferedImage.TYPE_INT_RGB);
        Graphics2D g = b.createGraphics();
        g.setColor(Color.WHITE);
        int y = 0;
        for (String k : strips.keySet()) {
            int[][] s = strips.get(k);
            int wide = widths.get(k), n = Math.min(8, s.length);
            g.drawString(k, 4, y + 14);
            for (int i = 0; i < n; i++) b.setRGB(200 + i * (w + 4), y, wide, s[0].length / wide, s[i * s.length / n], 0, wide);
            y += h + 4;
        }
        ImageIO.write(b, "png", out);
    }
}
