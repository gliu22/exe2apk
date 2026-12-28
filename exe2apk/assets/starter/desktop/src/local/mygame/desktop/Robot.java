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
    private boolean whole;
    /** Each kind of problem: how often, and the first place it was seen. */
    final Map<String, Integer> count = new TreeMap<>();
    final Map<String, String> first = new TreeMap<>();

    private void note(String what, long seed, int step) { note(what, "", seed, step); }

    private void note(String what, String detail, long seed, int step) {
        // numbers differ from game to game; without them the same trouble counts as one
        String kind = what.replaceAll("-?\\d+", "N");
        count.merge(kind, 1, Integer::sum);
        first.putIfAbsent(kind, "seed " + seed + ", action " + step + ": " + what + detail);
    }

    private void crash(String who, Throwable e, long seed, int step) {
        StackTraceElement[] t = e.getStackTrace();
        String where = "";
        for (int i = 0; i < t.length && where.isEmpty(); i++)
            if (t[i].getClassName().contains(".core.")) where = " in " + t[i].getMethodName();
        note(who + "crash: " + e + where, seed, step);
    }

    Robot play(Player p, long firstSeed, int howMany, int most, int stuckAfter) {
        whole = true;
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
                crash("", e, seed, step);
            }
        }
        return this;
    }

    /** Whatever acts by itself: an enemy, a passer-by, a companion, a car, a worker, the computer's side of a board. */
    interface Mover {
        /** A new map, level, course or board with this one alone on it; the same seed must give the same. */
        void start(long seed);

        /** Its own turn, or a little time; nobody else does anything. */
        void act();

        /** Where it is and what it is doing, as text; for the computer's side, the board. */
        String at();

        /** What it wants now, for the report; "" when it wants nothing. */
        default String goal() { return ""; }

        /**
         * How many times it has done what it is there for, as a number that only grows: goals reached, rounds of a
         * beat, shots, checkpoints, loads brought home, moves made. A changed mind does not count.
         */
        long done();

        /** Whether it has rightly finished: caught its prey, crossed the line, ended the game. */
        default boolean over() { return false; }

        /** What is wrong right now, or null: outside the level, inside a wall, a number out of range... */
        default String problem() { return null; }
    }

    /**
     * Leaves one of them to itself on many maps. Found: one that stays exactly the same for `still` turns (0: it may),
     * and one that is busy but gets nothing done for `patience` turns, such as going round and round something.
     */
    Robot alone(String who, Mover m, long firstSeed, int howMany, int turns, int still, int patience) {
        for (long seed = firstSeed; seed < firstSeed + howMany; seed++) {
            int step = 0;
            try {
                m.start(seed);
                games++;
                String at = m.at();
                long done = m.done();
                int same = 0, idle = 0;
                for (step = 1; step <= turns && !m.over(); step++) {
                    actions++;
                    m.act();
                    String now = m.at(), bad = m.problem();
                    long did = m.done();
                    same = now.equals(at) ? same + 1 : 0;
                    idle = did > done ? 0 : idle + 1;
                    at = now;
                    done = did;
                    if (bad == null && !m.over()) {
                        if (still > 0 && same >= still) bad = "stands still";
                        else if (idle >= patience) bad = "gets nothing done";
                    }
                    if (bad != null) {
                        note(who + " " + bad, " at " + at + (m.goal().isEmpty() ? "" : ", wanting " + m.goal()), seed, step);
                        break;
                    }
                }
                if (m.over()) ended++;
            } catch (RuntimeException | StackOverflowError e) {
                crash(who + " ", e, seed, step);
            }
        }
        return this;
    }

    boolean report() {
        System.out.println("robot: " + games + " games, " + actions + " actions, " + ended + " ended by the rules"
                + (whole && ended == 0 ? " (does over() tell of every ending? then no ending was tried)" : ""));
        for (String k : count.keySet()) System.out.println("  FOUND " + count.get(k) + " x " + first.get(k));
        return count.isEmpty();
    }
}
