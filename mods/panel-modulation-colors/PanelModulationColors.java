package net.animatek.bitwig;

import bitwig.obf.SZB; // Bitwig color
import bitwig.obf.Sdu; // mapping source panel item
import bitwig.obf.aWl; // mapping source panel item widget factory
import bitwig.obf.dsq; // native SVG icon widget
import bitwig.obf.dwF; // base widget
import bml.api.Arg;
import bml.api.At;
import bml.api.Hook;
import bml.api.Return;
import com.bitwig.flt.widget.core.device.bfQ; // native modulation mapping button

import java.util.Collections;
import java.util.Map;
import java.util.WeakHashMap;

public final class PanelModulationColors {
    private static final String PREFIX = "animatek-modsource-color-";
    private static final Map<dsq, SZB> COLORS = Collections.synchronizedMap(new WeakHashMap<>());

    private PanelModulationColors() {}

    @Hook(id = "read-panel-color", target = aWl.class, method = "beI(LSdu;LaRT;)LdwF;",
          at = At.WRAP_RETURN, allReturns = true)
    public static dwF readPanelColor(@Return dwF widget, @Arg(0) Sdu item) {
        String helpId = item.XUO(); // panel item's help ID, used as metadata by the editor
        if (!(widget instanceof bfQ button) || helpId == null || !helpId.startsWith(PREFIX)) {
            return widget;
        }
        String hex = helpId.substring(PREFIX.length());
        if (hex.length() == 6 && hex.chars().allMatch(c -> Character.digit(c, 16) >= 0)) {
            int rgb = Integer.parseInt(hex, 16);
            SZB color = new SZB(((rgb >> 16) & 255) / 255f, ((rgb >> 8) & 255) / 255f, (rgb & 255) / 255f);
            dsq icon = button.frp(); // SVG child of the native button
            COLORS.put(icon, color);
            icon.sCA(color); // apply the choice before the first repaint
        }
        return widget;
    }

    @Hook(id = "apply-panel-color", target = bfQ.class, method = "ogS()V", at = At.REPLACE_CALL,
          callOwner = dsq.class, call = "sCA(LSZB;)V")
    public static void applyPanelColor(dsq icon, SZB themeColor) {
        icon.sCA(COLORS.getOrDefault(icon, themeColor)); // keep the theme for all untagged controls
    }
}
