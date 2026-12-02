package net.animatek.bitwig.gridsearch;

import bitwig.obf.dAc; // a focusable widget
import bitwig.obf.dvv; // a modal popup
import bitwig.obf.dXL; // a vertical or horizontal group of widgets
import bitwig.obf.edI; // a text editor's buffer
import bitwig.obf.eeo; // a text buffer's change listener
import bitwig.obf.eey; // a one-line text editor
import bitwig.obf.dwF; // a widget
import com.bitwig.flt.widget.core.device.MOm; // The Grid's editor canvas
import com.bitwig.flt.widget.core.device.Tln; // The Grid's module palette (its category order)

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * The module browser: Bitwig's modal popup over the Grid with a search field and, under it,
 * {@link BrowserView} (the Grid's categories on the left, the modules on the right), in the style
 * of Bitwig's browser. (A free-standing popup at the mouse, dMh, never painted its content when
 * opened from the key, so it is the modal, centred over the Grid.)
 *
 * <p>It opens empty, with a hint. Typing searches every category (each category shows how many of
 * its modules match); clicking a category lists its modules, or narrows the search to it. Up and
 * Down choose a module, Enter or a double-click inserts it. Escape closes it.
 */
final class BrowserPopup implements eeo {
    static final String ALL = "All";

    private final MOm grid;
    private final List<GridModuleSearch.Entry> catalogue;
    private final int cellX, cellY;
    private final double mouseX, mouseY;
    private final dvv popup = dvv.qzt(); // Bitwig's modal popup
    private final edI buffer = new edI(20); // the field's text
    private final eey field = eey.Anf(buffer); // a one-line editor on it
    private final BrowserView view = new BrowserView(this);

    /** Categories in the Grid palette's order, "All" first. */
    final List<String> categories = new ArrayList<>();
    /** How many modules of each category match the search (all of them without one). */
    final Map<String, Integer> counts = new LinkedHashMap<>();
    String category = ALL;
    String query = "";
    List<GridModuleSearch.Entry> results = List.of();
    int selected;
    private boolean done;

    BrowserPopup(MOm grid, List<GridModuleSearch.Entry> catalogue, int cellX, int cellY, double mouseX, double mouseY) {
        this.grid = grid;
        this.catalogue = catalogue;
        this.cellX = cellX;
        this.cellY = cellY;
        this.mouseX = mouseX;
        this.mouseY = mouseY;
        categories.add(ALL);
        List<String> present = new ArrayList<>();
        for (GridModuleSearch.Entry e : catalogue) if (!present.contains(e.category())) present.add(e.category());
        String[] order = Tln.Gef; // the palette's categories, in its order
        if (order != null) for (String c : order) if (present.remove(c)) categories.add(c);
        categories.addAll(present); // any the palette doesn't list
    }

    void show() {
        buffer.beI(this); // told on every change
        dXL column = dXL.sSO(); // vertical
        column.IvP(field);
        view.K_(); // Bitwig's initialisation of a widget
        column.IvP(view);
        recompute();
        popup.neH("Add Module"); // title
        popup.BBg((dwF) column); // content
        popup.Bqd(false); // no primary button: Enter and a double-click insert
        popup.Ml2(false); // no Cancel: Escape closes it
        popup.sCA((dAc) field); // typing goes to the field
        popup.MgQ(grid); // shown over the Grid
    }

    /** Still on screen (Escape and a click outside close it without telling us). */
    boolean open() {
        return !done && field.vTn();
    }

    // ---- State ----

    private void recompute() {
        List<GridModuleSearch.Entry> matches = query.isBlank() ? catalogue : GridModuleSearch.filter(catalogue, query);
        counts.clear();
        for (String c : categories) counts.put(c, 0);
        for (GridModuleSearch.Entry e : matches) counts.merge(e.category(), 1, Integer::sum);
        counts.put(ALL, matches.size());
        if (query.isBlank() && ALL.equals(category)) {
            results = List.of(); // empty until something is typed or a category chosen
        } else if (ALL.equals(category)) {
            results = matches;
        } else {
            List<GridModuleSearch.Entry> in = new ArrayList<>();
            for (GridModuleSearch.Entry e : matches) if (e.category().equals(category)) in.add(e);
            if (query.isBlank()) in.sort((a, b) -> a.name().compareToIgnoreCase(b.name()));
            results = in;
        }
        selected = 0;
        view.resetScroll();
        view.OCx(); // repaint
    }

    void chooseCategory(String c) {
        category = (c.equals(category) && !ALL.equals(c)) ? ALL : c; // a second click goes back to All
        recompute();
        popup.sCA((dAc) field); // keep typing in the field
    }

    void select(int index) {
        if (results.isEmpty()) return;
        selected = Math.max(0, Math.min(results.size() - 1, index));
        view.reveal(selected);
        view.OCx();
    }

    /** Up / Down. */
    void move(int delta) {
        select(selected + delta);
    }

    /** Enter: the selected module. */
    void commit() {
        if (results.isEmpty()) return;
        pick(results.get(selected));
    }

    void pick(GridModuleSearch.Entry e) {
        if (done) return;
        done = true;
        if (GridModuleSearch.current == this) GridModuleSearch.current = null;
        GridModuleSearch.closedAt = System.currentTimeMillis();
        try {
            popup.kh_(); // close
        } catch (Throwable t) {
            GridModuleSearch.MOD.log("CLOSE_ERROR", t);
        }
        GridModuleSearch.insert(grid, e, cellX, cellY);
    }

    // ---- The field's text ----

    private void textChanged() {
        try {
            query = buffer.unz();
            recompute();
        } catch (Throwable t) {
            GridModuleSearch.MOD.log("SEARCH_ERROR", t);
        }
    }

    @Override public void beI(int offset, int length) { textChanged(); } // inserted
    @Override public void Gef(int offset, int length) { textChanged(); } // removed
    @Override public void sCA(int offset, int length) { textChanged(); } // replaced
}
