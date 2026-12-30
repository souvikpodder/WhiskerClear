param(
    [string]$ProjectDir = "D:\Whiskerwood-Project",
    [string]$UECmd = "D:\UE5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe",
    [switch]$SkipCook,
    [switch]$StageOnly
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$ProjectDir = (Resolve-Path -LiteralPath $ProjectDir).Path
$BuildDir = Join-Path $ProjectDir "Intermediate\WhiskerClear"
$ProjectFile = Join-Path $BuildDir "Whiskerwood.uproject"
$LoomExe = Join-Path $BuildDir "Plugins\Loom\Binaries\ThirdParty\Loom\Win64\loom.exe"
$InstalledDir = Join-Path $env:LOCALAPPDATA "Whiskerwood\Saved\mods\WhiskerClear"
$StageDir = Join-Path $RepoRoot "dist\workshop"

function Invoke-WhiskerCommandlet([string]$Name, [string[]]$Options) {
    Write-Host "Running $Name..."
    & $UECmd $ProjectFile "-run=$Name" -unattended -nop4 -nosplash -notraceserver @Options
    if ($LASTEXITCODE -ne 0) { throw "$Name failed with exit code $LASTEXITCODE" }
}

& python (Join-Path $PSScriptRoot "prepare_project.py") $ProjectDir
if ($LASTEXITCODE -ne 0) { throw "Failed to prepare the editor project" }

if (!(Test-Path -LiteralPath (Join-Path $BuildDir "Content\Mods\WhiskerClear\PAL_WhiskerClear.uasset"))) {
    $Label = Join-Path $PSScriptRoot "create_label.py"
    Invoke-WhiskerCommandlet "PythonScript" @("-nullrhi", "-script=$Label")
}
Invoke-WhiskerCommandlet "LoomBuild" @("-nullrhi")
& $LoomExe check --project $BuildDir --json
if ($LASTEXITCODE -ne 0) { throw "Loom validation failed" }

$Tests = Join-Path $PSScriptRoot "test_blueprints.py"
Invoke-WhiskerCommandlet "PythonScript" @("-nullrhi", "-script=$Tests")
if ($SkipCook) { return }

Invoke-WhiskerCommandlet "WWModCook" @("-Mod=WhiskerClear")
# A mod-only project can put unrelated engine files in its first chunk.
# Pack just the cooked asset pairs and verify the game's expected mount point.
$UnrealPak = Join-Path (Split-Path -Parent $UECmd) "UnrealPak.exe"
$AssetDir = Join-Path $BuildDir "Saved\Cooked\Windows\Whiskerwood\Content\Mods\WhiskerClear"
$Mount = "../../../Whiskerwood/Content/Mods/WhiskerClear/"
$Response = Join-Path $BuildDir "ModFiles.txt"
# UnrealPak refuses to overwrite a previous output, including a failed build.
$Pak = Join-Path $BuildDir ("WhiskerClear-" + [guid]::NewGuid().ToString("N") + ".pak")
$Files = foreach ($Source in Get-ChildItem -LiteralPath (Join-Path $RepoRoot "mod") -Filter "*.lm" -File) {
    foreach ($Ext in ".uasset", ".uexp") {
        $Asset = Get-Item -LiteralPath (Join-Path $AssetDir ($Source.BaseName + $Ext))
        if ($Asset.Length -eq 0) { throw "Empty asset $Asset" }
        '"{0}" "{1}{2}" -compress' -f $Asset.FullName, $Mount, $Asset.Name
    }
}
[IO.File]::WriteAllLines($Response, [string[]]$Files, [Text.UTF8Encoding]::new($false))
& $UnrealPak $Pak "-Create=$Response" -compressionformats=Oodle -compressmethod=Kraken -compresslevel=4 -patchpaddingalign=2048
if ($LASTEXITCODE -ne 0) { throw "UnrealPak failed" }
$Listing = & $UnrealPak $Pak -List
if ($LASTEXITCODE -ne 0 -or !($Listing -match [regex]::Escape('mount point "' + $Mount + '"')) -or
    @($Listing -match ' offset: ').Count -ne $Files.Count) {
    throw "Unexpected pak contents or mount point"
}
& $UnrealPak $Pak -Test
if ($LASTEXITCODE -ne 0) { throw "Pak integrity check failed" }

New-Item -ItemType Directory -Force -Path $StageDir | Out-Null
Move-Item -LiteralPath $Pak -Destination (Join-Path $StageDir "WhiskerClear.pak") -Force
Copy-Item -LiteralPath (Join-Path $RepoRoot "mod\WhiskerClear.uplugin") -Destination $StageDir -Force
Copy-Item -LiteralPath (Join-Path $RepoRoot "mod\README.txt") -Destination $StageDir -Force
Write-Host "Staged Steam Workshop payload at $StageDir"
Get-ChildItem -LiteralPath $StageDir | Format-Table Name, Length, LastWriteTime

if (!$StageOnly) {
    if (Get-Process -Name "Whiskerwood-Win64-Shipping" -ErrorAction SilentlyContinue) {
        throw "Build staged. Close Whiskerwood before installing the new package."
    }
    New-Item -ItemType Directory -Force -Path $InstalledDir | Out-Null
    foreach ($File in "WhiskerClear.pak", "WhiskerClear.uplugin") {
        Copy-Item -LiteralPath (Join-Path $StageDir $File) -Destination $InstalledDir -Force
    }
    Write-Host "Installed WhiskerClear at $InstalledDir"
}
