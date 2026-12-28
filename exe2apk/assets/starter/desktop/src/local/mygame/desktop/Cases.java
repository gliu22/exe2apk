package local.mygame.desktop;

import java.io.File;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Set;
import java.util.TreeSet;

/**
 * The port beside the original: tools/cases.py asks the exe's own code and writes a file for each rule, one line for
 * each case, "numbers asked => numbers answered"; here the port gets the same numbers.
 *
 *   new Cases(folder).rule("blow", a -> ...the port's answer...).problems()
 */
public final class Cases {
    interface Rule { int[] answer(int[] asked); }

    private static final int SHOWN = 5;
    private final File folder;
    private final List<String> found = new ArrayList<>();
    private final Set<String> known = new TreeSet<>();

    Cases(File folder) { this.folder = folder; }

    Cases rule(String name, Rule rule) throws Exception {
        known.add(name + ".txt");
        File f = new File(folder, name + ".txt");
        if (!f.isFile()) {
            System.out.println("  NOT COMPARED: " + name + ", no cases from the original yet (tools/cases.py)");
            return this;
        }
        int cases = 0, wrong = 0;
        Set<String> answers = new TreeSet<>();
        for (String line : Files.readAllLines(f.toPath())) {
            String[] half = line.split("=>");
            int[] asked = numbers(half[0]), wanted = numbers(half[1]), got = rule.answer(asked);
            cases++;
            answers.add(half[1]);
            if (!Arrays.equals(wanted, got) && wrong++ < SHOWN)
                found.add(name + Arrays.toString(asked) + " is " + Arrays.toString(got) + ", in the original " + Arrays.toString(wanted));
        }
        System.out.println("  " + name + ": " + (cases - wrong) + " of " + cases + " agree, " + answers.size() + " different answers");
        if (answers.size() < 2) found.add(name + ": the original always gives the same answer, so this compares nothing");
        return this;
    }

    /** What differs, and every file of cases that nobody compares. */
    List<String> problems() {
        List<String> out = new ArrayList<>(found);
        String[] files = folder.list();
        if (files != null) for (String f : files) if (f.endsWith(".txt") && !known.contains(f)) out.add(f + " is never compared");
        return out;
    }

    private static int[] numbers(String s) {
        return s.trim().isEmpty() ? new int[0] : Arrays.stream(s.trim().split("\\s+")).mapToInt(Integer::parseInt).toArray();
    }
}
