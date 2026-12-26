package local.mygame.desktop;

import java.lang.reflect.Array;
import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.IdentityHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Compares a game with itself after it was shut and opened again, field by field and all the way down, so that it
 * also finds what nobody thought of when the save was written: a list made by hand forgets the same things twice.
 *
 *   Saved.lost(before, after, "rnd", "Monster.path")     fields that rightly differ, "name" or "Class.name"
 */
public final class Saved {
    private static final int MOST = 40;
    private final Set<String> allowed, unused, out = new LinkedHashSet<>();
    private final Map<Object, Object> met = new IdentityHashMap<>();

    private Saved(String... mayDiffer) {
        allowed = new LinkedHashSet<>(Arrays.asList(mayDiffer));
        unused = new LinkedHashSet<>(allowed);
    }

    /** One line for each thing that did not come back, and for each allowed name that is no field at all. */
    static List<String> lost(Object before, Object after, String... mayDiffer) {
        Saved s = new Saved(mayDiffer);
        s.compare(before.getClass().getSimpleName(), before, after);
        List<String> l = new ArrayList<>(s.out);
        for (String u : s.unused) l.add("there is no field " + u + " to leave out");
        return l;
    }

    private void compare(String at, Object a, Object b) {
        if (a == b || out.size() >= MOST) return;
        if (a == null || b == null) {
            out.add(at + " was " + brief(a) + ", is " + brief(b));
            return;
        }
        if (met.put(a, b) != null && !plain(a)) return;
        if (plain(a) || plain(b)) {
            if (!a.equals(b)) out.add(at + " was " + brief(a) + ", is " + brief(b));
        } else if (a.getClass() != b.getClass()) {
            out.add(at + " was a " + a.getClass().getSimpleName() + ", is a " + b.getClass().getSimpleName());
        } else if (a.getClass().isArray()) {
            if (Array.getLength(a) != Array.getLength(b)) out.add(at + " had " + Array.getLength(a) + " places, has " + Array.getLength(b));
            else for (int i = 0; i < Array.getLength(a); i++) compare(at + "[" + i + "]", Array.get(a, i), Array.get(b, i));
        } else if (a instanceof Map) {
            compareMaps(at, (Map<?, ?>) a, (Map<?, ?>) b);
        } else if (a instanceof Collection) {
            compareLists(at, (Collection<?>) a, (Collection<?>) b);
        } else if (a.getClass().getName().startsWith("java")) {
            // a Random and the like: what is inside cannot be read, so say so instead of passing it
            out.add(at + " is a " + a.getClass().getSimpleName() + " and cannot be compared: leave it out by name, or save its seed");
        } else {
            fields(at, a, b);
        }
    }

    private void compareMaps(String at, Map<?, ?> a, Map<?, ?> b) {
        for (Object k : a.keySet()) if (!plain(k)) {
            out.add(at + " goes by things without a plain name: compare it by hand");
            return;
        }
        if (!a.keySet().equals(b.keySet())) out.add(at + " had " + a.keySet() + ", has " + b.keySet());
        else for (Object k : a.keySet()) compare(at + "[" + k + "]", a.get(k), b.get(k));
    }

    private void compareLists(String at, Collection<?> a, Collection<?> b) {
        if (a.size() != b.size()) {
            out.add(at + " had " + a.size() + ", has " + b.size());
            return;
        }
        if (a instanceof Set) {
            for (Object o : a) if (!plain(o)) {
                out.add(at + " is a set of things without a plain name: compare it by hand");
                return;
            }
            if (!a.equals(b)) out.add(at + " had " + brief(a) + ", has " + brief(b));
            return;
        }
        Object[] x = a.toArray(), y = b.toArray();
        for (int i = 0; i < x.length; i++) compare(at + "[" + i + "]", x[i], y[i]);
    }

    private void fields(String at, Object a, Object b) {
        for (Class<?> c = a.getClass(); c != null && !c.getName().startsWith("java"); c = c.getSuperclass())
            for (Field f : c.getDeclaredFields()) {
                String full = c.getSimpleName() + "." + f.getName();
                if (allowed.contains(f.getName()) || allowed.contains(full)) {
                    unused.remove(f.getName());
                    unused.remove(full);
                    continue;
                }
                if (Modifier.isStatic(f.getModifiers()) || f.isSynthetic()) continue;
                try {
                    f.setAccessible(true);
                    compare(at + "." + f.getName(), f.get(a), f.get(b));
                } catch (IllegalAccessException e) {
                    throw new RuntimeException(e);
                }
            }
    }

    private static boolean plain(Object o) {
        return o instanceof Number || o instanceof String || o instanceof Boolean || o instanceof Character || o instanceof Enum;
    }

    private static String brief(Object o) {
        String s = String.valueOf(o);
        return s.length() > 60 ? s.substring(0, 60) + "..." : s;
    }
}
