package local.mygame.desktop;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * What a new game is made of, compared over several new games. The original decides which things are drawn anew each
 * time, which are always the same, and which go by a number the player chooses; both mistakes are reported, a map that
 * should change and does not, and a level that should not change and does.
 *
 *   Fresh f = new Fresh(new MyStart(), 12, "course 1", "course 2");
 *   f.varies("floor 1", "floor 2").fixed("shop's list").chosen("course");     // each read from the original's code
 *   f.problems()
 */
public final class Fresh {
    interface Start {
        /**
         * Open the program the way the phone does, HANDING IN NO SEED, begin a new game with this choice and tell what
         * it made, by name, as text. Always the same names. A check that hands in seeds cannot see one that is fixed.
         */
        Map<String, String> made(String choice);
    }

    private final Map<String, List<Map<String, String>>> seen = new LinkedHashMap<>();
    private final Set<String> names, told = new LinkedHashSet<>();
    private final List<String> found = new ArrayList<>();

    /** So many new games for each choice; no choices when the game has none. */
    Fresh(Start start, int times, String... choices) {
        for (String choice : choices.length == 0 ? new String[]{""} : choices) {
            List<Map<String, String>> games = new ArrayList<>();
            for (int i = 0; i < times; i++) games.add(new LinkedHashMap<>(start.made(choice)));
            seen.put(choice, games);
        }
        names = seen.values().iterator().next().get(0).keySet();
        for (List<Map<String, String>> games : seen.values())
            for (Map<String, String> g : games)
                if (!g.keySet().equals(names)) throw new RuntimeException("made() must always name the same things: " + names + " " + g.keySet());
    }

    /** Drawn anew for each game. */
    Fresh varies(String... things) {
        for (String t : things)
            for (String choice : seen.keySet())
                if (values(t, choice).size() == 1) found.add(t + " is the same in every new game" + of(choice) + ", the original makes it anew");
        return this;
    }

    /** The same in every game, whatever is chosen. */
    Fresh fixed(String... things) {
        for (String t : things) {
            Set<String> all = new LinkedHashSet<>();
            for (String choice : seen.keySet()) all.addAll(values(t, choice));
            if (all.size() > 1) found.add(t + " changes from game to game, in the original it is always the same");
        }
        return this;
    }

    /** The same for the same choice (a level, a course, a typed number), another for another. */
    Fresh chosen(String... things) {
        if (seen.size() < 2) throw new RuntimeException("chosen() needs two choices or more");
        for (String t : things) {
            Set<String> all = new LinkedHashSet<>();
            for (String choice : seen.keySet()) {
                Set<String> v = values(t, choice);
                if (v.size() > 1) found.add(t + " changes though the choice is the same" + of(choice));
                all.addAll(v);
            }
            if (all.size() == 1) found.add(t + " is the same whatever is chosen");
        }
        return this;
    }

    /** What was found wrong, and every thing of which nobody has said what the original does. */
    List<String> problems() {
        List<String> out = new ArrayList<>(found);
        for (String n : names) if (!told.contains(n)) out.add(n + ": not said whether the original makes it anew");
        return out;
    }

    private Set<String> values(String thing, String choice) {
        if (!names.contains(thing)) throw new RuntimeException("made() does not name " + thing);
        told.add(thing);
        Set<String> v = new LinkedHashSet<>();
        for (Map<String, String> g : seen.get(choice)) v.add(g.get(thing));
        return v;
    }

    private static String of(String choice) { return choice.isEmpty() ? "" : " of " + choice; }
}
