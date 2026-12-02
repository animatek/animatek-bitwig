# Grid: Module Search

> **Built against**: Bitwig 6.1.7 (Linux x64)
>
> **Mod ID**: grid-module-search
>
> **Prerequisites**: **Framework: Actions and Menus** 0.8.0-dev.1 or later.

## What does this do?

Adding a module to The Grid means dragging it from the module list or digging through the
right-click Insert menu. **Grid: Module Search** gives The Grid a small module browser, in the style of Bitwig's own
browser and as quick as Reaktor's or Animatek NME's Quick Add: press a key with the mouse over the
Grid, type a few letters, press Enter, and the module lands in the cell under the mouse.

The browser has a search field on top, the Grid's categories on the left (I/O, Display, Phase,
Data, Oscillator...) with how many modules of each match, and the modules on the right. It opens
empty: the modules appear as you type, or when you pick a category. Colours and font come from the
theme.

## How do you use it?

1. In Settings > Shortcuts, find **Grid: Search Modules at Mouse** (Search category) and give it a
   key. Enter is the natural one, but Bitwig already uses Enter (OK, Confirm text...) and its
   **Reassign** button would take it away from them: install **Shortcuts: Share a Key** from the
   Patchbay Launcher and use its **Add** button instead. The action is bound only on the Grid
   editor, so Enter keeps doing what Bitwig does everywhere else. A free key such as Alt+Enter
   works without it.
2. Click the Grid once (it needs keyboard focus), point at an empty cell and press the key.
3. Type: the list filters as you type (name first, then category; several words must all match).
   Click a category to list its modules, or to narrow the search to it; click it again for All.
4. Up and Down choose a module; Enter or a double-click inserts it. Escape closes the browser.

## Things to note

* The module goes where the mouse was when the popup opened, through the same call as the Grid's
  right-click Insert menu. Undo is Bitwig's own.
* The browser opens centred over the Grid; the module still goes to the cell under the mouse.
* The Grid editor needs keyboard focus (click on it once) for the key to reach it.
