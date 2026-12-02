package net.animatek.bitwig.gridsearch;

import bitwig.obf.SZB; // a colour
import bitwig.obf.dLf; // a mouse press, as a gesture receives it
import bitwig.obf.dtt; // a mouse gesture
import bitwig.obf.dwF; // a widget
import bitwig.obf.egG; // a theme colour
import bitwig.obf.eqw; // the held modifier keys
import bitwig.obf.eqx; // a mouse button
import com.bitwig.graphics.iiG; // a font
import com.bitwig.graphics.ijY; // Bitwig's drawing surface

import java.util.List;

/**
 * The browser's body, painted like Bitwig's browser: the Grid's categories on the left (with how
 * many modules match), the modules on the right, the selected one highlighted in the theme's
 * accent. Colours and font are the theme's, so it follows the theme (Animatek's or Bitwig's).
 */
final class BrowserView extends dwF {
    // Sizes in layout units (scaled with the UI, wGt).
    private static final long CATEGORY_WIDTH = 132;
    private static final long ROW = 22;
    private static final long PAD = 10;

    private final BrowserPopup popup;
    private int top; // the first module row shown

    BrowserView(BrowserPopup popup) {
        this.popup = popup;
    }

    @Override
    public dwF neH() {
        return this; // Bitwig's typed self
    }

    // A fixed size (layout units): preferred, minimum and maximum.
    static final long WIDTH = 500, HEIGHT = 410;

    private com.bitwig.base.geom.ofb size() {
        return new com.bitwig.base.geom.ofb(wGt(WIDTH), wGt(HEIGHT));
    }

    @Override public com.bitwig.base.geom.ofb iK_() { return size(); }
    @Override public com.bitwig.base.geom.ofb mO_() { return size(); }
    @Override public com.bitwig.base.geom.ofb nm_() { return size(); }

    void resetScroll() {
        top = 0;
    }

    /** Scrolls so the row is shown. */
    void reveal(int index) {
        int visible = visibleRows();
        if (index < top) top = index;
        if (index >= top + visible) top = index - visible + 1;
    }

    private int visibleRows() {
        return (int) Math.max(1, (cBV() - wGt(PAD)) / wGt(ROW)); // cBV(): height
    }

    // ---------- Painting ----------

    @Override
    public void beI(ijY g) {
        try {
            paint(g);
        } catch (Throwable t) {
            GridModuleSearch.MOD.log("PAINT_ERROR", t);
        }
    }

    private SZB colour(String name, SZB fallback) {
        egG c = jo_().Q1().beI(name); // the theme's colour by name
        return c == null ? fallback : c.beI(this);
    }

    private void fill(ijY g, double x, double y, double w, double h, SZB c) {
        g.Gef(x, y, w, h); // a rectangle
        g.sCA(c);          // the colour
        g.scr();           // fill
    }

    private void paint(ijY g) {
        iiG font = kL_().beI(fxI(), this); // the widget's font, as a label's
        SZB text = mWG().beI(this);        // the theme's text colour
        double ascent = font.beI().beI();  // the font's ascent
        double w = rtK(), h = cBV();       // width, height
        double catW = wGt(CATEGORY_WIDTH), row = wGt(ROW), pad = wGt(PAD);
        SZB accent = colour("Accent (default)", text);
        SZB subtle = text.beI(0.45F);

        g.ZRB(); // save
        g.beI(font);
        fill(g, 0, 0, w, h, colour("Grey 1", text.beI(0.03F)));        // the results' background
        fill(g, 0, 0, catW, h, colour("Grey 2", text.beI(0.06F)));     // the categories' column
        fill(g, catW, 0, 1, h, colour("List Separator", text.beI(0.12F)));

        // Categories
        List<String> cats = popup.categories;
        double y = pad / 2;
        for (String c : cats) {
            if (y + row > h) break;
            boolean on = c.equals(popup.category);
            int count = popup.counts.getOrDefault(c, 0);
            boolean empty = count == 0 && !popup.query.isBlank();
            if (on) {
                fill(g, 0, y, catW, row, colour("Dark tree background (selected)", text.beI(0.12F)));
                fill(g, 0, y, wGt(2), row, accent);
            }
            double base = y + (row + ascent) / 2 - 1;
            g.beI(pad, base, c, empty ? text.beI(0.3F) : on ? text : text.beI(0.8F));
            if (!popup.query.isBlank() || !BrowserPopup.ALL.equals(c)) {
                String n = Integer.toString(count);
                double nw = font.beI(n).BBg(); // its advance
                g.beI(catW - pad - nw, base, n, empty ? text.beI(0.25F) : subtle);
            }
            y += row;
        }

        // Modules
        double left = catW + 1;
        List<GridModuleSearch.Entry> results = popup.results;
        if (results.isEmpty()) {
            String hint = popup.query.isBlank() ? "Type to search modules" : "No module matches";
            double hw = font.beI(hint).BBg();
            g.beI(left + (w - left - hw) / 2, h / 2, hint, text.beI(0.4F));
            if (popup.query.isBlank()) {
                String sub = "or pick a category";
                double sw = font.beI(sub).BBg();
                g.beI(left + (w - left - sw) / 2, h / 2 + row * 0.9, sub, text.beI(0.25F));
            }
        } else {
            int visible = visibleRows();
            y = pad / 2;
            boolean showCategory = BrowserPopup.ALL.equals(popup.category);
            for (int i = top; i < results.size() && i < top + visible; i++) {
                GridModuleSearch.Entry e = results.get(i);
                boolean on = i == popup.selected;
                if (on) fill(g, left, y, w - left, row, accent.beI(0.55F));
                double base = y + (row + ascent) / 2 - 1;
                g.beI(left + pad, base, e.name(), on ? text : text.beI(0.88F));
                if (showCategory) {
                    double cw = font.beI(e.category()).BBg();
                    g.beI(w - pad - cw, base, e.category(), on ? text.beI(0.8F) : subtle);
                }
                y += row;
            }
            if (results.size() > visible) { // a thin scroll bar
                double track = h - pad;
                double barH = Math.max(wGt(12), track * visible / results.size());
                double barY = pad / 2 + (track - barH) * top / Math.max(1, results.size() - visible);
                fill(g, w - wGt(3), barY, wGt(2), barH, text.beI(0.25F));
            }
        }
        g.jTs(); // restore
    }

    // ---------- Mouse ----------

    /** A press: a category is chosen; a module is selected, and inserted on a double-click. */
    @Override
    public dtt Gef(eqx button, double x, double y, eqw mods, int clicks) {
        if (button != eqx.beI) return null; // the main button only
        return new dtt() {
            private boolean done;

            @Override
            public void beI(dLf press) { // the real press
                if (done) return;
                done = true;
                try {
                    clicked(x, y, clicks);
                } catch (Throwable t) {
                    GridModuleSearch.MOD.log("CLICK_ERROR", t);
                }
            }
        };
    }

    private void clicked(double x, double y, int clicks) {
        double row = wGt(ROW), pad = wGt(PAD);
        int index = (int) Math.floor((y - pad / 2) / row);
        if (x < wGt(CATEGORY_WIDTH)) {
            if (index >= 0 && index < popup.categories.size()) popup.chooseCategory(popup.categories.get(index));
            return;
        }
        int i = top + index;
        if (index < 0 || i >= popup.results.size()) return;
        if (clicks >= 1 && i == popup.selected) popup.pick(popup.results.get(i)); // a double-click
        else popup.select(i);
    }
}
