# Whisker Clear 1.9.0 companion for Windows

Local test package for Whiskerwood 0.7.216.0 and UE4SS 4.0.0-86-g5ae7451e. The Blueprint mod must be installed separately. Extract everything to a private folder outside the game and Workshop directories. Close Whiskerwood, run Setup.cmd once, then launch through Steam. The script checks the installed game and finds Steam libraries automatically. If needed use PowerShell with the exact game folder.

    .\Setup.ps1 -Action Check -Win64 'D:\SteamLibrary\steamapps\common\Whiskerwood\Whiskerwood\Binaries\Win64'

Use Enable instead of Check to apply. Only run this package if you trust its source. It installs a native loader for every launch, even when Clear is unsubscribed. Windows may require a signed script under local policy. Do not change security policy to run it.

Close the game and run Disable.cmd before game updates, before using the session launcher or when removing Clear. It turns off the loader and restores the previous supported configuration. Inactive files and a backup remain. Run the matching setup again after checking compatibility. This package is intentionally limited to clean installations and the tested disabled configuration. It refuses other active loaders or custom mod lists. It never downloads or runs executable updates from a Workshop folder.

Steam maintains subscribed Blueprint files independently. Native updates need a separately verified release. The Lua companion checks the native bridge before enabling depth. This cannot protect against a loader failure during game startup. Use a disposable save for experimental terrain deletion. UE4SS is bundled under the included LICENSE in payload.
