package local.mygame.desktop;

import java.awt.Rectangle;
import java.awt.image.BufferedImage;
import java.io.File;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import local.mygame.core.Game;
import local.mygame.core.Rolls;

/** Every check that needs no phone. Usage: Checks <assets> <folder for pictures> original|rules|screens|order|looks|endings|starts|saves|robot */
public final class Checks {
    private static int failed;

    static void check(boolean ok, String what) {
        System.out.println((ok ? "PASS " : "FAIL ") + what);
        if (!ok) failed++;
    }

    static void none(List<String> problems, String what) {
        for (String s : problems) System.out.println("  " + s);
        check(problems.isEmpty(), what);
    }

    public static void main(String[] a) throws Exception {
        File assets = new File(a[0]), out = new File(a[1]);
        if (a[2].equals("original")) original();
        if (a[2].equals("rules")) rules(assets);
        if (a[2].equals("screens")) screens(assets, out);
        if (a[2].equals("order")) order(assets);
        if (a[2].equals("looks")) looks(assets, out);
        if (a[2].equals("endings")) endings(assets);
        if (a[2].equals("starts")) starts(assets);
        if (a[2].equals("saves")) saves(assets);
        if (a[2].equals("robot")) check(new Robot().play(new Walker(assets), 1, 200, 500, 400).report(), "the robot finds nothing wrong");
        if (a[2].equals("robot")) check(new Robot().alone("the hero", new Alone(assets), 1, 50, 1000, 30, 100).report(), "whoever is left alone gets something done");
        System.exit(failed == 0 ? 0 : 1);
    }

    /** The port's answers beside the original's own, asked by tools/cases.py: one line for each rule it knows. */
    static void original() throws Exception {
        Cases c = new Cases(new File("original/cases"));
        c.rule("roll", a -> {
            Rolls r = new Rolls(a[0]);
            return new int[]{r.next(), r.seed};
        });
        none(c.problems(), "the port answers as the original does");
    }

    /** One check per rule, each with the address in the original it was read from. */
    static void rules(File assets) {
        Desktop d = new Desktop(assets, Game.W, Game.H, 1);
        Game g = new Game(d, new Rolls(1));
        g.setPad(2);
        for (int i = 0; i < 300; i++) g.tick(16);
        check(g.heroX() == 13, "the hero stops at the wall");
        d.fillRect(0, 0, 100, 100, 0xFF000000);
        d.clip(10, 10, 50, 50);
        d.clip(40, 40, 50, 50);
        d.unclip();
        d.fillRect(0, 0, 30, 30, 0xFFFFFFFF);
        d.unclip();
        d.fillRect(80, 80, 10, 10, 0xFFFFFFFF);
        check(d.frame.getRGB(5, 5) == 0xFF000000 && d.frame.getRGB(20, 20) == -1 && d.frame.getRGB(85, 85) == -1, "one clip inside another ends as on the phone");
    }

    /** Every screen, at the widths of real phones: pictures to look at, and the watcher's own findings. */
    static void screens(File assets, File out) throws Exception {
        for (int width : new int[]{640, 800, 936}) {
            Desktop d = new Desktop(assets, width, Game.H, 2);
            Watch w = new Watch(d, d::image);
            Game g = new Game(w.platform, new Rolls(1));
            g.setViewWidth(width);
            w.begin();
            g.render();
            d.savePng(new File(out, "play-" + width + ".png"));
            none(w.layout(width, Game.H), "writing fits at width " + width);
            none(w.still(60, () -> { g.tick(33); g.render(); }), "nothing jumps at width " + width);
        }
    }

    /** Every action that has a picture: its result must not show before the picture has played. */
    static void order(File assets) {
        Desktop d = new Desktop(assets, Game.W, Game.H, 1);
        d.store("game", "8,5,9,5,0");
        Watch w = new Watch(d, d::image);
        Game g = new Game(w.platform, new Rolls(1));
        List<String> early = w.early(20, 40, () -> g.setPad(2), () -> { g.tick(33); g.setPad(-1); g.render(); }, "box ff60c0f0");
        for (String s : w.story) System.out.println("  " + s);
        none(early, "a coin is counted when its spark has played");
        none(w.follows("over: box 80ffffff", "shows: \"Coins 1\""), "first the spark, then the number");
        check(g.coins() == 1 && w.story.stream().anyMatch(s -> s.contains(" plays: ")), "the coin was taken and the spark was seen");
    }

    /** Every state on everything that can have it. Take the names from the game's own list, so that a new one is not forgotten. */
    static void looks(File assets, File out) throws Exception {
        Looks l = new Looks(40).look("hero", new Hero(assets), "frozen");
        l.save(new File(out, "looks.png"));
        none(l.problems, "every state shows on the figure itself: " + l.seen + " looked at");
    }

    static final class Hero implements Looks.Figure {
        private final File assets;
        private Desktop d;
        private Game g;

        Hero(File assets) { this.assets = assets; }

        @Override public Rectangle start(String state) {
            d = new Desktop(assets, Game.W, Game.H, 1);
            g = new Game(d, new Rolls(1));
            if (state.equals("frozen")) g.freeze(60000);
            // the hero's tile and a little above it, without the line of writing at the top
            return new Rectangle(40 + g.heroX() * 40, 60 + g.heroY() * 40, 40, 50);
        }

        @Override public BufferedImage next() {
            g.tick(33);
            g.render();
            return d.frame;
        }

        @Override public void end() { g.freeze(0); }
    }

    /** Every way a game can end, and what the next one finds. Each row is read from the original's code, not from the port. */
    static void endings(File assets) {
        Kept k = new Kept(new Whole(assets)).ends("gives up", "best=7");
        for (String s : k.table()) System.out.println("  " + s);
        none(k.problems, "what is left when a game ends is as in the original");
    }

    static final class Whole implements Kept.Run {
        private final File assets;
        private Desktop d;
        private Game g;

        Whole(File assets) { this.assets = assets; }

        @Override public void start(boolean full) {
            d = new Desktop(assets, Game.W, Game.H, 1);
            if (full) d.store("game", "8,5,9,5,6");
            g = new Game(d, new Rolls(1));
            if (!full) return;
            // on to the seventh coin
            g.setPad(2);
            g.tick(33);
            g.setPad(-1);
            g.save();
            d.store("best", "3");
            g = new Game(d, new Rolls(1));
        }

        @Override public Map<String, String> have() {
            Map<String, String> m = new LinkedHashMap<>();
            m.put("coins", "" + g.coins());
            m.put("place", g.heroX() + "," + g.heroY());
            m.put("best", "" + g.best());
            m.put("game to continue", d.fetch("game") == null ? "none" : "one");
            return m;
        }

        @Override public void end(String how) {
            g.finish();
            g = new Game(d, new Rolls(2));
        }
    }

    /** What each new game makes anew and what never changes. Which is which is read from the original's code. */
    static void starts(File assets) {
        none(new Fresh(new Opened(assets), 12).fixed("first coin").varies("second coin").problems(), "new games differ where the original's do, and only there");
    }

    static final class Opened implements Fresh.Start {
        private final File assets;

        Opened(File assets) { this.assets = assets; }

        @Override public Map<String, String> made(String choice) {
            Desktop d = new Desktop(assets, Game.W, Game.H, 1);
            // as GameView opens it: no random numbers handed in
            Game g = new Game(d);
            Map<String, String> m = new LinkedHashMap<>();
            m.put("first coin", coin(d, g));
            g.walkTo(9, 5);
            for (int i = 0; i < 100; i++) g.tick(33);
            m.put("second coin", coin(d, g));
            return m;
        }

        private static String coin(Desktop d, Game g) {
            g.save();
            String[] v = d.fetch("game").split(",");
            return v[2] + "," + v[3];
        }
    }

    /** Shut and opened again with something of every kind going on. Each field left out needs its reason here. */
    static void saves(File assets) {
        Desktop d = new Desktop(assets, Game.W, Game.H, 1);
        Game g = new Game(d, new Rolls(1));
        g.walkTo(9, 5);
        for (int i = 0; i < 100; i++) g.tick(33);
        g.freeze(5000);
        g.save();
        // p is the phone; rnd goes on with other numbers, which nobody can tell; wait is less than a step; spark is a picture
        none(Saved.lost(g, new Game(d, new Rolls(2)), "p", "rnd", "wait", "spark"), "everything is as it was after the program was shut");
        d.store("game", "8,5,9,5,6");
        check(new Game(d, new Rolls(1)).coins() == 6, "a save of the version before still loads");
    }

    /**
     * One of these for everything in the game that acts by itself. The toy has only its hero, sent on when it arrives;
     * a real one decides for itself, and act() lets it take its turn.
     */
    static final class Alone implements Robot.Mover {
        private final File assets;
        private Game g;
        private Random r;
        private int goalX, goalY, reached;

        Alone(File assets) { this.assets = assets; }

        @Override public void start(long seed) {
            g = new Game(new Desktop(assets, Game.W, Game.H, 1), new Rolls((int) seed));
            r = new Random(seed);
            goalX = g.heroX();
            goalY = g.heroY();
            reached = 0;
        }

        @Override public void act() {
            while (g.heroX() == goalX && g.heroY() == goalY) {
                goalX = r.nextInt(Game.COLS);
                goalY = r.nextInt(Game.ROWS);
            }
            g.walkTo(goalX, goalY);
            for (int i = 0; i < 5; i++) g.tick(33);
            if (g.heroX() == goalX && g.heroY() == goalY) reached++;
        }

        @Override public String at() { return g.heroX() + "," + g.heroY(); }

        @Override public String goal() { return goalX + "," + goalY; }

        @Override public long done() { return reached; }
    }

    /** The robot's knowledge of this one game. */
    static final class Walker implements Robot.Player {
        private final File assets;
        private Desktop d;
        private Game g;

        Walker(File assets) { this.assets = assets; }

        @Override public void start(long seed) {
            d = new Desktop(assets, Game.W, Game.H, 1);
            g = new Game(d, new Rolls((int) seed));
        }

        @Override public void act(Random r) {
            g.fingerDown(0, r.nextInt(Game.W), r.nextInt(Game.H), true);
            g.fingerUp(0);
            for (int i = 0; i < 40; i++) g.tick(33);
            if (r.nextInt(10) == 0) g.render();
        }

        @Override public String problem() {
            return g.heroX() < 0 || g.heroY() < 0 || g.heroX() > 13 || g.heroY() > 7 ? "the hero is outside the board" : null;
        }

        @Override public String state() { return g.heroX() + "," + g.heroY() + " coins " + g.coins(); }

        @Override public String reload() {
            g.save();
            g = new Game(d, new Rolls(1));
            return state();
        }

        @Override public boolean over() { return false; }
    }
}
