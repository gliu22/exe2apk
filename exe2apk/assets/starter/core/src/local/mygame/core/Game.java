package local.mygame.core;

import java.util.Random;

/**
 * A stand-in: a square that walks to where it is tapped and picks up coins. It is here so that the app, the checks
 * and the robot all run on day one. Replace the inside; the public methods are what GameView and the checks call.
 */
public final class Game {
    /** The original's own screen size: change it to your game's. Everything is drawn in these units. */
    public static final int W = 640, H = 480;
    public static final int COLS = 14, ROWS = 8;
    private static final int TILE = 40, STEP_MS = 120, SPARK_MS = 400;

    private final Platform p;
    /** One source of random numbers, handed in, so a check can use the original's own generator or replay a game. */
    private final Random rnd;
    private int vw = W, x = 2, y = 2, goalX = 2, goalY = 2, coinX = 9, coinY = 5, coins, pad = -1, wait;
    /**
     * The rules are worked out at once, the picture takes time: what it changes is shown as it was until it has played.
     * Here a spark plays on the coin, and only then is the coin gone and counted.
     */
    private int spark, shownCoins, shownX, shownY;
    /** A state: for so long the hero cannot move, and is drawn in ice blue. */
    private int frozen;
    /** The most coins of any game: it outlives the game, the coins do not. */
    private int best;

    public Game(Platform p) { this(p, new Random()); }

    public Game(Platform p, Random rnd) {
        this.p = p;
        this.rnd = rnd;
        String s = p.fetch("game");
        if (s != null) {
            String[] v = s.split(",");
            goalX = x = Integer.parseInt(v[0]);
            goalY = y = Integer.parseInt(v[1]);
            coinX = Integer.parseInt(v[2]);
            coinY = Integer.parseInt(v[3]);
            coins = Integer.parseInt(v[4]);
            // added later: a save of an older version ends here and must still load
            if (v.length > 5) frozen = Integer.parseInt(v[5]);
        }
        String b = p.fetch("best");
        if (b != null) best = Integer.parseInt(b);
        settle();
    }

    public void save() { p.store("game", x + "," + y + "," + coinX + "," + coinY + "," + coins + "," + frozen); }

    private void settle() {
        shownCoins = coins;
        shownX = coinX;
        shownY = coinY;
    }

    public void setViewWidth(int width) { vw = Math.max(W, width); }
    public int viewWidth() { return vw; }
    public int heroX() { return x; }
    public int heroY() { return y; }
    public int coins() { return coins; }
    public int best() { return best; }

    /** This game is over: its save goes, the record stays. */
    public void finish() {
        best = Math.max(best, coins);
        p.store("best", "" + best);
        p.store("game", null);
    }

    public void freeze(int ms) { frozen = ms; }

    public void walkTo(int column, int row) {
        goalX = column;
        goalY = row;
    }

    public void tick(int ms) {
        if (spark > 0 && (spark -= ms) <= 0) settle();
        if (frozen > 0) {
            frozen -= ms;
            return;
        }
        wait -= ms;
        if (wait > 0) return;
        int dx = Integer.signum(goalX - x), dy = Integer.signum(goalY - y);
        if (pad >= 0) {
            dx = pad == 0 || pad == 4 ? 0 : pad < 4 ? 1 : -1;
            dy = pad == 2 || pad == 6 ? 0 : pad > 2 && pad < 6 ? 1 : -1;
        }
        int nx = Math.max(0, Math.min(COLS - 1, x + dx)), ny = Math.max(0, Math.min(ROWS - 1, y + dy));
        if (nx == x && ny == y) return;
        x = nx;
        y = ny;
        wait = STEP_MS;
        if (x == coinX && y == coinY) {
            settle();
            spark = SPARK_MS;
            coins++;
            coinX = rnd.nextInt(COLS);
            coinY = rnd.nextInt(ROWS);
        }
    }

    public void render() {
        p.fillRect(0, 0, vw, H, 0xFF101820);
        int left = (vw - COLS * TILE) / 2, top = 70;
        for (int i = 0; i < COLS * ROWS; i++)
            p.fillRect(left + i % COLS * TILE, top + i / COLS * TILE, TILE - 1, TILE - 1, 0xFF22303C);
        p.fillRect(left + shownX * TILE + 14, top + shownY * TILE + 14, 11, 11, 0xFFE8C040);
        p.fillRect(left + x * TILE + 6, top + y * TILE + 4, 27, 31, frozen > 0 ? 0xFFD8F4FF : 0xFF60C0F0);
        if (spark > 0) {
            int r = 4 + 14 * (SPARK_MS - spark) / SPARK_MS;
            p.fillRect(left + shownX * TILE + 19 - r, top + shownY * TILE + 19 - r, 2 * r, 2 * r, 0x80FFFFFF);
        }
        p.drawText("Coins " + shownCoins, 12, 30, 18, 0xFFFFFFFF);
        p.drawText("Tap a tile to walk", vw - 12 - p.textWidth("Tap a tile to walk", 18), 30, 18, 0xFFB0C0D0);
    }

    // ----- touch: every finger has its own number, so one thumb can steer while the other presses -----
    public void fingerDown(int id, int sx, int sy, boolean first) {
        int left = (vw - COLS * TILE) / 2, cx = Math.floorDiv(sx - left, TILE), cy = Math.floorDiv(sy - 70, TILE);
        if (cx < 0 || cy < 0 || cx >= COLS || cy >= ROWS) return;
        goalX = cx;
        goalY = cy;
    }

    public void fingerMove(int id, int sx, int sy) { }
    public void fingerUp(int id) { }
    public void fingersGone() { }

    /** A direction held on a keyboard: 0 is up, then clockwise; -1 for none. */
    public void setPad(int direction) {
        pad = direction;
        goalX = x;
        goalY = y;
    }

    /** The phone's back button: close a window or open the menu; false when there is nothing left and the app may end. */
    public boolean back() { return false; }

    public void actionKey() { }
    public void textEntered(String text) { }
}
