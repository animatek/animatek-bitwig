package net.animatek.bitwig.gridsearch;

import bml.actions.ActionProvider;
import bml.actions.Actions;
import com.bitwig.flt.widget.core.device.KSR; // The Grid's editor (canvas and its frame)
import com.bitwig.flt.widget.core.device.MOm; // The Grid's editor canvas

/**
 * The action, through Framework: Actions and Menus. Bound only on the Grid's editor, so its key
 * (Enter) keeps doing what Bitwig does everywhere else.
 */
public final class GridModuleSearchActions implements ActionProvider {
    @Override
    public void declare(Actions actions) {
        actions.action(GridModuleSearch.ACTION_ID, GridModuleSearch.LABEL)
               .category("search")
               .bindOn(KSR.class, MOm.class)
               .onRun(context -> GridModuleSearch.open(context.widget()));
    }
}
