# Whisker Clear Workshop companion

This optional Windows setup supports Whiskerwood 0.7.216.0 and the included UE4SS build. Exit Whiskerwood and run Setup.cmd once from the installed Workshop folder. Trust the author before enabling. The game will run Lua and native DLL code directly from this subscription, including future updates.

The script links ue4ss\Mods\WhiskerClearRefresh to the WhiskerClearRefresh folder beside Setup.cmd. It installs a local UE4SS runtime and enables the companion. Steam manages only the linked files. Close the game during updates and relaunch after the download finishes. A game or runtime upgrade may require revised setup.

Close the game and run Disable.cmd before unsubscribing. This disables the loader, unlinks the companion and restores any previous local companion and mod list. The inactive runtime stays installed. If the subscription is already gone, use Whiskerwood\Binaries\Win64\ue4ss\WhiskerClearJunction-v1\Disable.cmd inside the game's install folder. Do not recursively delete the junction.
