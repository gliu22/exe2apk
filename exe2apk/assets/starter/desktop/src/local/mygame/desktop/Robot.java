package local.mygame.desktop;

import java.util.Map;
import java.util.Random;
import java.util.TreeMap;

/**
 * Plays many games without a person and reports what went wrong, with the numbers needed to see it again.
 *
 * Teach a Player one game. It should do sensible things most of the time (go for the goal, deal with what is near,
 * look after what runs out) and something silly now and then: taps on nothing, a menu in the middle of a move.
 */
public final class Robot {
    interface Player {
        /** Begin a new game; the same seed must give the same game. */
        void start(long seed);

        /** Do one thing and let its time pass. */
        void act(Random r);

        /** What is wrong right now, or null: a number above its most, something inside a wall, two things in one place... */
        String problem();

        /** Everything that shows progress, as text. The robot is stuck when it stays the same for too long. */
        String state();

        /** Save, begin again from the save, and return the new state; null when it cannot save here. */
        String reload();

        /** Whether this game has ended by the rules. */
        boolean over();
    }

    int games, actions, ended;
    /** Each kind of problem: how often, and the first place it was seen. */
    final Map<String, Integer> count = new TreeMap<>();
    final Map<String, String> first = new TreeMap<>();

    private void note(String what, long seed, int step) {
        // numbers differ from game to game; without them the same trouble counts as one
        String kind = what.replaceAll("-?\\d+", "N");
        count.merge(kind, 1, Integer::sum);
        first.putIfAbsent(kind, "seed " + seed + ", action " + step + ": " + what);
    }

    Robot play(Player p, long firstSeed, int howMany, int most, int stuckAfter) {
        for (long seed = firstSeed; seed < firstSeed + howMany; seed++) {
            Random r = new Random(seed);
            int same = 0, step = 0;
            String before = "";
            try {
                p.start(seed);
                games++;
                for (step = 1; step <= most && !p.over(); step++) {
                    actions++;
                    p.act(r);
                    String bad = p.problem(), now = p.state();
                    if (bad != null) {
                        note(bad, seed, step);
                        break;
                    }
                    same = now.equals(before) ? same + 1 : 0;
                    before = now;
                    if (same == stuckAfter) {
                        note("stuck: nothing changes", seed, step);
                        break;
                    }
                    if (r.nextInt(200) == 0) {
                        String kept = p.reload();
                        if (kept != null && !kept.equals(now)) {
                            note("a save does not bring everything back", seed, step);
                            System.out.println("  before: " + now + "\n  after:  " + kept);
                            break;
                        }
                    }
                }
                if (p.over()) ended++;
            } catch (RuntimeException | StackOverflowError e) {
                StackTraceElement[] t = e.getStackTrace();
                String where = "";
                for (int i = 0; i < t.length && where.isEmpty(); i++)
                    if (t[i].getClassName().contains(".core.")) where = " in " + t[i].getMethodName();
                note("crash: " + e + where, seed, step);
            }
        }
        return this;
    }

    /** Somebody who moves by themselves: an enemy, a passer-by, a companion, a ball, a car. */
    interface Mover {
        /** A new map with this one alone on it, somewhere at random. */
        void start(long seed);

        /** Its own turn, or a little time; nobody else does anything. */
        void act();

        /** Where it is. */
        String at();

        /** What it is making for now; it has arrived when this changes. */
        String goal();
    }

    /**
     * Lets one mover walk by itself on many maps. Found: one that stands still for `still` turns, and one that keeps
     * moving but has the same goal for `patience` turns, going round and round something.
     */
    Robot alone(String who, Mover m, long firstSeed, int howMany, int turns, int still, int patience) {
        for (long seed = firstSeed; seed < firstSeed + howMany; seed++) {
            m.start(seed);
            games++;
            String at = m.at(), goal = m.goal();
            for (int step = 1, stood = 0, since = 0; step <= turns; step++) {
                actions++;
                m.act();
                stood = m.at().equals(at) ? stood + 1 : 0;
                since = m.goal().equals(goal) ? since + 1 : 0;
                at = m.at();
                goal = m.goal();
                if (stood == still || since == patience) {
                    note(who + (stood == still ? " stands still" : " never gets there") + " at " + at + ", making for " + goal, seed, step);
                    break;
                }
            }
        }
        return this;
    }

    boolean report() {
        System.out.println("robot: " + games + " games, " + actions + " actions, " + ended + " ended by the rules");
        for (String k : count.keySet()) System.out.println("  FOUND " + count.get(k) + " x " + first.get(k));
        return count.isEmpty();
    }
}
