package net.animatek.bitwig.gridsearch;

import bitwig.obf.dwF; // a widget
import bitwig.obf.uU; // a Grid module in the catalogue: category, name, file
import bitwig.obf.eqp; // a key
import bitwig.obf.eqs; // a key press
import bitwig.obf.eqv; // the keys (Enter, Up, Down...)
import bitwig.obf.dqz; // a window's pointer and key event dispatcher
import bitwig.obf.wV; // the Grid's module catalogue
import bml.api.Arg;
import bml.api.At;
import bml.api.Bml;
import bml.api.Hook;
import com.bitwig.base.geom.fph; // a layout axis (beI = horizontal, Gef = vertical)
import com.bitwig.flt.widget.core.device.MOm; // The Grid's editor canvas
import com.bitwig.flt.widget.core.device.KSR; // The Grid's editor (holds the canvas)
import com.bitwig.base.geom.Yk; // a position

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Grid: Module Search. A key (assigned by the user, Enter in Animatek's set) opens a small module
 * browser at the mouse over The Grid, in the style of Bitwig's browser ({@link BrowserPopup}): a
 * search field, the Grid's categories on the left and the modules on the right. Enter, or a
 * double-click on a row, inserts the module in the cell that was under the mouse.
 *
 * <p>Insertion is the Grid's own: the same call its right-click Insert menu makes, so Undo and
 * placement are Bitwig's.
 */
public final class GridModuleSearch {
    static final String ACTION_ID = "grid_module_search_open";
    static final String LABEL = "Grid: Search Modules at Mouse";
    static final Bml.Mod MOD = Bml.mod("grid-module-search");

    private static final int MAX_ROWS = 12;
    private static final long WIDTH = 340;

    /** The mouse in window coordinates, from the last pointer move (Bitwig's UI thread). */
    private static volatile double mouseX = Double.NaN, mouseY = Double.NaN;

    private GridModuleSearch() { }

    /**
     * A window's pointer-moved handler: the position comes in the window's coordinates, the same ones
     * a widget's {@code kKc()} position is in. Only remembered here; read when the key is pressed.
     */
    @Hook(target = dqz.class, method = "beI(Ldwe;DDDDDDJLeqw;ZLeqB;ZZDI)V", at = At.ENTRY, id = "pointer-moved")
    public static void pointerMoved(@Arg(1) double x, @Arg(2) double y) {
        mouseX = x;
        mouseY = y;
    }

    /** The search popup on screen, if any: Enter and the arrows go to it. */
    static volatile BrowserPopup current;
    /** When the popup last closed: the Enter that inserts must not open it again (Enter as the key). */
    static volatile long closedAt;

    /**
     * A key press, before Bitwig dispatches it. While the search popup is open, Enter inserts the
     * selected module and Up / Down move the selection; the field still gets the key, which does it no
     * harm (Enter commits its text, the arrows move its caret).
     */
    @Hook(target = dqz.class, method = "beI(Leqs;)V", at = At.ENTRY, id = "key-pressed")
    public static void keyPressed(@Arg(0) eqs press) {
        BrowserPopup popup = current;
        if (popup == null || press == null) return;
        try {
            if (!popup.open()) {
                current = null;
                return;
            }
            eqp key = press.BBg(); // the key
            eqp key2 = press.scr();
            if (key == eqv.jOe || key2 == eqv.jOe) popup.commit();         // Enter
            else if (key == eqv.EQo || key2 == eqv.EQo) popup.move(-1);    // Up
            else if (key == eqv.vYz || key2 == eqv.vYz) popup.move(1);     // Down
        } catch (Throwable t) {
            MOD.log("KEY_ERROR", t);
        }
    }

    /** The action: the search popup over the Grid the key was pressed in. */
    static void open(Object from) {
        if (current != null && current.open()) return; // already open
        if (System.currentTimeMillis() - closedAt < 400) return; // the Enter that just inserted
        MOm grid = from instanceof MOm m ? m : from instanceof KSR editor ? editor.ymo : null; // the canvas
        if (grid == null || !grid.vTn()) { // not a Grid, or not shown
            MOD.log("OPEN_SKIPPED not on a Grid: " + (from == null ? "null" : from.getClass().getName()));
            return;
        }
        try {
            Yk at = grid.kKc(); // the canvas's position in its window
            double x = mouseX - at.MgQ(), y = mouseY - at.Anf(); // the mouse on the canvas
            if (Double.isNaN(x) || !grid.Heb(x, y)) { // the mouse isn't over the canvas
                MOD.log("OPEN_SKIPPED mouse not over the Grid (" + x + "," + y + ")");
                return;
            }
            int cellX = (int) Math.floor(grid.sCA((long) x, fph.beI)); // as the Insert menu computes it
            int cellY = (int) Math.floor(grid.sCA((long) y, fph.Gef));
            List<Entry> catalogue = catalogue(grid);
            if (catalogue.isEmpty()) {
                MOD.log("OPEN_SKIPPED empty catalogue");
                return;
            }
            current = new BrowserPopup(grid, catalogue, cellX, cellY, x, y);
            current.show();
            MOD.log("OPEN at " + x + "," + y + " cell=" + cellX + "," + cellY + " modules=" + catalogue.size());
        } catch (Throwable t) {
            MOD.log("OPEN_ERROR", t);
        }
    }

    /** Every module the Grid's Insert menu offers. */
    private static List<Entry> catalogue(MOm grid) {
        List<Entry> out = new ArrayList<>();
        wV source = grid.Heb; // the module catalogue the Insert menu reads
        if (source == null) return out;
        Object value = source.ymo().getValue();
        if (!(value instanceof List<?> items)) return out;
        for (Object item : items) {
            if (item instanceof uU module) {
                String name = module.tWW();     // its name
                String category = module.beI(); // its category (Insert submenu)
                if (name != null) out.add(new Entry(module, name, category == null ? "" : category));
            }
        }
        return out;
    }

    /** A module of the catalogue, with its texts lower-cased for searching. */
    record Entry(uU module, String name, String category) {
        String nameLc() { return name.toLowerCase(Locale.ROOT); }
        String categoryLc() { return category.toLowerCase(Locale.ROOT); }
    }

    /**
     * The modules matching {@code query}, best first, like NME's Quick Add: name starts with the
     * query, a word of the name starts with it, the name contains it, then the category. Several
     * words must all match (name or category).
     */
    static List<Entry> filter(List<Entry> all, String query) {
        String q = query == null ? "" : query.trim().toLowerCase(Locale.ROOT);
        List<Entry> out = new ArrayList<>();
        if (q.isEmpty()) {
            out.addAll(all);
            out.sort((a, b) -> {
                int c = a.category().compareToIgnoreCase(b.category());
                return c != 0 ? c : a.name().compareToIgnoreCase(b.name());
            });
            return out;
        }
        String[] words = q.split("\\s+");
        List<int[]> scored = new ArrayList<>();
        for (int i = 0; i < all.size(); i++) {
            Entry e = all.get(i);
            String name = e.nameLc(), cat = e.categoryLc();
            boolean every = true;
            for (String w : words) {
                if (!name.contains(w) && !cat.contains(w)) { every = false; break; }
            }
            if (!every) continue;
            int score;
            if (name.startsWith(q)) score = 0;
            else if (wordStarts(name, q)) score = 1;
            else if (name.contains(q)) score = 2;
            else if (name.contains(words[0])) score = 3;
            else score = 4; // only the category
            scored.add(new int[] { score, i });
        }
        scored.sort((a, b) -> {
            if (a[0] != b[0]) return Integer.compare(a[0], b[0]);
            Entry x = all.get(a[1]), y = all.get(b[1]);
            int c = Integer.compare(x.name().length(), y.name().length());
            return c != 0 ? c : x.name().compareToIgnoreCase(y.name());
        });
        for (int[] s : scored) out.add(all.get(s[1]));
        return out;
    }

    private static boolean wordStarts(String text, String q) {
        int i = text.indexOf(q);
        while (i > 0) {
            if (!Character.isLetterOrDigit(text.charAt(i - 1))) return true;
            i = text.indexOf(q, i + 1);
        }
        return false;
    }

    /** Inserts a module in a cell, as the Grid's Insert menu does. */
    static void insert(MOm grid, Entry entry, int cellX, int cellY) {
        try {
            grid.QDQ().beI(entry.module().dvk().getAbsolutePath(), cellX, cellY, null); // the Grid's insert
            MOD.log("INSERT " + entry.name() + " at " + cellX + "," + cellY);
        } catch (Throwable t) {
            MOD.log("INSERT_ERROR " + entry.name(), t);
        }
    }
}
