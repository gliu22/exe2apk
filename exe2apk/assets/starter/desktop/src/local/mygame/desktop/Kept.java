package local.mygame.desktop;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * What is left when a game ends. Every way it can end gets its turn, each time with something of every sort at stake,
 * and what the next game finds is compared with a table read from the original's code. A test that ends a game with
 * empty hands passes whatever the rule is, so one with nothing to lose is reported as well.
 *
 *   Kept k = new Kept(new MyRun());
 *   k.ends("falls, companion alive", "companion's bag", "best floor");     what the original keeps; all else must go
 *   k.ends("walks home", "companion's bag", "worn gear", "money=0", "best floor");
 *   k.problems, k.table()
 */
public final class Kept {
    interface Run {
        /** A new game on an empty save. When full, with something in every place, each unlike what a new game has. */
        void start(boolean full);

        /**
         * Everything that could be kept, by name, as text: things in every pocket, money, level, unlocks, records,
         * settings, and a game that could be continued. Always the same names.
         */
        Map<String, String> have();

        /** Bring this ending about as a player would, close the program, open it again and begin the next game. */
        void end(String how);
    }

    final List<String> problems = new ArrayList<>();
    /** What each ending left, as seen, not as wanted. */
    private final Map<String, Map<String, String>> left = new LinkedHashMap<>();
    private final Run run;

    Kept(Run run) { this.run = run; }

    /**
     * After this ending the things named are as they were, or have the value after "=" (halved, mended), and all others
     * are as in a first game.
     */
    Kept ends(String how, String... kept) {
        run.start(false);
        Map<String, String> first = new LinkedHashMap<>(run.have());
        run.start(true);
        Map<String, String> before = new LinkedHashMap<>(run.have());
        run.end(how);
        Map<String, String> after = new LinkedHashMap<>(run.have());
        left.put(how, after);
        if (!first.keySet().equals(before.keySet()) || !first.keySet().equals(after.keySet()))
            throw new RuntimeException("have() must always name the same things: " + first.keySet() + " " + before.keySet() + " " + after.keySet());
        Map<String, String> wanted = new LinkedHashMap<>(first);
        for (String k : kept) {
            int eq = k.indexOf('=');
            String name = eq < 0 ? k : k.substring(0, eq);
            if (!first.containsKey(name)) throw new RuntimeException("have() does not name " + name);
            wanted.put(name, eq < 0 ? before.get(name) : k.substring(eq + 1));
        }
        for (String name : first.keySet()) {
            String was = before.get(name), is = after.get(name), want = wanted.get(name), fresh = first.get(name);
            // a new line in the ranking is made by the ending itself and needs nothing before it
            if (was.equals(fresh) && want.equals(fresh)) problems.add(how + ": nothing at stake, " + name + " is " + was + " as in a first game");
            else if (!is.equals(want)) problems.add(how + ": " + name + (is.equals(fresh) ? " is lost" : want.equals(fresh) ? " is kept" : " is changed")
                    + ", it was " + was + ", is " + is + " and should be " + want);
        }
        return this;
    }

    /** One line for each ending: compare it with the original's own code or a played game. */
    List<String> table() {
        List<String> out = new ArrayList<>();
        for (Map.Entry<String, Map<String, String>> e : left.entrySet()) out.add(e.getKey() + " -> " + e.getValue());
        return out;
    }
}
