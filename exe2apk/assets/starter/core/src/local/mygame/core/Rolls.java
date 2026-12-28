package local.mygame.core;

/**
 * The original's random numbers, so that the same seed gives the same game in both. This is the rand() of Microsoft's C
 * library; put the original's own here if it has another, and its helpers with their addresses.
 */
public final class Rolls {
    /** Everything there is to know about what comes next: a save may keep it. */
    public int seed;

    /** From the clock. Most originals do the same once, at the start; some for each level, some never. */
    public Rolls() { this((int) System.nanoTime()); }

    public Rolls(int seed) { this.seed = seed; }

    /** 0 to 32767 */
    public int next() {
        seed = seed * 214013 + 2531011;
        return seed >> 16 & 32767;
    }

    /** 0 to n - 1 */
    public int below(int n) { return next() % n; }
}
