<a href="assets/icon.jpg"><img src="assets/icon.jpg" width="160" align="right" alt="Whisker Clear cover"></a>

# Whisker Clear

Remove wild trees, bushes and exposed terrain in Whiskerwood. Drag to select an area, scroll to set its depth and confirm with Enter. Use a separate save. Terrain editing is experimental and has no undo.

This repository contains source code. [Subscribe on Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3866371890). Building the companion requires separately supplied UE4SS files and a matching compiled clearrefresh.dll. The packaging scripts verify the pinned builds.

### Windows Workshop setup

For the combined Workshop package, close the game and run **Companion\Setup.cmd** once from the installed item. This enables UE4SS on every launch and links Clear's Lua and native DLL directly to the subscription. Only enable this for an author you trust. Steam can replace executable code in future updates. Wait for downloads to finish, then launch normally. Run **Companion\Disable.cmd** before unsubscribing. See [compatibility and recovery](setup/junction/README.md).

Build the combined package with [Build-Junction.ps1](setup/junction/Build-Junction.ps1) after building both the Blueprint package and the [runtime package](setup/Build-Setup.ps1). Use a fresh destination. Avoid duplicate local and Workshop copies of Clear.

## Gameplay

Open Clear beside Bulldoze | Drag a two-by-two footprint
--- | ---
[![Open Clear beside Bulldoze](assets/gallery/01-Open-Clear.jpg)](assets/gallery/01-Open-Clear.jpg) | [![Drag a two-by-two footprint](assets/gallery/02-Surface.jpg)](assets/gallery/02-Surface.jpg)

Scroll to select three layers | Result after removing 12 blocks
--- | ---
[![Scroll to select three layers](assets/gallery/03-Depth.jpg)](assets/gallery/03-Depth.jpg) | [![Result after removing 12 blocks](assets/gallery/04-Result.jpg)](assets/gallery/04-Result.jpg)

### Controls

A standalone mod for Whiskerwood **0.7.216.0**. Save a separate copy of your colony first. There is no undo.

1. Click the **gold cleaning icon** beside the trash can on the bottom toolbar, or press **Alt + C** or **F7**. The label **Whisker Clear** appears above the icon on hover.
2. Click a wild tree, bush or an exposed terrain block. A plain click replaces your selection.
3. **Shift-click** to add targets or deselect individual ones. Objects have X markers and terrain has block outlines.
4. Review the selection and click **Delete** or press **Enter**. **Esc**, **Cancel**, right-click, Alt + C or F7 exits without deleting.

Alt + C is fixed. Change the additional F7 shortcut under **Settings > Keybindings > Whisker Clear**. Choose a free key. The current Bulldoze key, Enter, Esc and Delete are reserved. **Settings > Mods > Whisker Clear - Enable tool** toggles the button and shortcut. Turning it off discards your selection.

## Experimental terrain edits

**Clear 1.9.0** supports 3D terrain selection. Use [Play-With-Clear.cmd](Play-With-Clear.cmd) for deep cuts and in-place refresh of cliffs, grass and snow.

Drag over the ground between opposite corners. Each column starts at its own surface, so even on a hillside the initial selection removes just one layer. Scroll down to add depth or up to reduce it, during the drag or after releasing. A 3 × 2 footprint starts with six blocks. At two layers it selects twelve. For a single column, click one terrain block and scroll.

Check the outlines and target count. **Shift-drag** adds to the selection. If an obstruction blocks a new drag, earlier selections remain. Reduce the area or depth and review again before pressing **Enter** to delete. **Esc** cancels.

**Use a separate test save.** For in-place cliff and route updates on this PC, close Whiskerwood and double-click [Play-With-Clear.cmd](Play-With-Clear.cmd). Leave its console open until the game exits. It checks the game, UE4SS and installed files, enables the companion for one session and restores the disabled loader on exit. If interrupted, check that the loader is disabled before starting Steam again.

With the one-session launcher and no persistent setup, ordinary Steam launches leave UE4SS off. The base mod can still edit terrain but its visual fallback can leave stale cliffs and routes. Use the launcher for terrain. See [limitations](#limits).

1. Pause the test colony. Click an exposed block with Clear. No mining order or worker is needed. If Mine already has an order there, cancel that order before selecting the block.
2. Click a cliff face to select the top of that column. Drag out a rectangle to select surface blocks. Scroll down to extend the selection into the ground. Move back toward the start to shorten the preview. Hold **Shift** while starting a drag to add to the selection. Check the count and X markers before confirming with **Enter** or the **Delete** button. Clear removes each stack from the top down. There is no resource yield or undo.
3. Check the new surface from above and from the side, even while paused. Look for floating snow, black gaps and misplaced cliff faces. Clear never automatically saves or reloads. If the terrain, collision or paths look wrong, save to a separate slot and reload that copy. Discard it if the issue persists.

Clear checks for a matching surface height, open sky and dry ground with solid support below. It rejects active mining orders, nearby ladders, occupied tiles and changed selections. It writes only the selected cells and their column heights and requests a navigation update.

One confirmation accepts up to 1,024 terrain blocks. A larger selection stays open so you can Shift-click to remove targets before confirming.

### Without the companion

Clear looks for leftover ground instances from the active terrain tile set. It checks the rendered center, scale and height before hiding a matching surface at a deleted cell. When it finds no lower instance, it adds a recessed backing on the exposed solid cell. A combined surface can still remain visible if the game provides no separate instance to hide. The first three cuts report what Clear found in `modlog.txt`.

Temporary walls and floors share one nonblocking actor per affected solid cell. Clear checks up to eight of these every 0.2 seconds for changes from mining, backfilling and cutaway views. Ground searches run only on confirmed terrain edits. These visuals last for the session. The game builds the actual terrain again when you next load the colony.

## Limits

- Wild trees and bushes yield no resources. The tool rechecks targets on confirmation. If a harvesting job starts or a target changes type, the batch is cancelled.
- Crops, buildings, working ladders, Whiskers and loose item piles are excluded.
- Removing or disabling the mod does not undo cleared plants or terrain. If scenery lingers, save a separate copy and reload.

## Build

For local development, place this checkout under My-mods\WhiskerClear in the Whiskerwood modkit. The one-session launcher expects that layout, a configured GameInstallDirectory.txt, and an existing compatible runtime installation.

Use the official modkit with its custom Unreal Engine 5.8, Python 3.10+ and a configured game install directory. The scripts use the local patch 35 schema or its copy in modkit commit `f194eff`. The build script exposes the one-byte surface height to Blueprint arithmetic in the private editor project under `Intermediate/WhiskerClear`. The game executable and shared modkit are unchanged.

```powershell
.\scripts\build.ps1 -SkipCook
.\scripts\build.ps1 -StageOnly
.\scripts\build.ps1
```

The first command compiles and runs editor tests. The second also cooks and validates the local package in `dist/workshop`. The third additionally installs the package into the local Whiskerwood mods directory with the game closed.

## Verification

### Terrain handoff in 1.6.0

On the Whisker Clear map actor, `ClearCutCells` holds the confirmed local terrain indices. Read each as `x + width * (y + height * z)`, with a zero-based index and no world origin offset. The actor increments `ClearCutSequence` once after completing the batch. Cancellations, failed validation and non-terrain edits publish nothing.

The Windows companion can read the cells on the game thread, submit the redraw and set `ClearCutAck` to the sequence it consumed. Acknowledged cells are discarded at the next confirmed terrain edit. Until then, rapid edits accumulate in order. If adding a batch would take the backlog beyond 1,024 cells, the actor keeps the newest batch and drops the previous backlog. Existing fallback visuals remain available when the companion is absent. All three fields belong to this actor's lifetime and are independent of save data.

### Tests

The tests exercise compiled Blueprints with in-memory editor objects. They check the map click area, marker canvas, toolbar icon, shortcut handling, controller cursor events, confirmation, selection changes, batch cancellation, disabled state, single-block terrain removal, preserved column metadata, ladder and worker exclusions, cell data and render layers. The modkit has no live colony simulation.

In a test colony, check the button beside the trash can, rebind F7, and reopen the build menu. Shift-click several targets, move the camera and check that the X markers follow their targets. Cancel once, then confirm a new selection and reload the test colony to check persistence. Confirm a single block away from ladders. Reload the test copy, check the surface and the surrounding tiles, and verify that a Whisker can walk on the new surface.
