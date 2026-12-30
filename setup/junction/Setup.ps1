param(
    [ValidateSet('Check','Enable','Disable')][string]$Action='Check',
    [string]$Win64
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Resolve-WhiskerBin {
    $steam=Get-ItemPropertyValue 'HKCU:\Software\Valve\Steam' SteamPath
    $roots=@($steam)
    $vdf=Join-Path $steam 'steamapps\libraryfolders.vdf'
    if(Test-Path -LiteralPath $vdf){
        foreach($line in Get-Content -LiteralPath $vdf -Encoding UTF8){
            if($line -match '^\s*"path"\s+"([^"]+)"'){$roots+=$Matches[1].Replace('\\','\')}
        }
    }
    $found=@(foreach($root in $roots){
        $dir=Join-Path $root 'steamapps\common\Whiskerwood\Whiskerwood\Binaries\Win64'
        if(Test-Path -LiteralPath "$dir\Whiskerwood-Win64-Shipping.exe"){(Resolve-Path -LiteralPath $dir).Path}
    })
    $unique=@($found | Sort-Object -Unique)
    if($unique.Count -ne 1){throw 'Specify the correct game directory with -Win64.'}
    return $unique[0]
}
function Assert-FileHash([string]$file,[string]$expected) {
    if(!(Test-Path -LiteralPath $file -PathType Leaf) -or (Get-FileHash -LiteralPath $file).Hash -ne $expected){
        throw "Missing or incompatible file. Check your package and game version. $file"
    }
}
if(Get-Process Whiskerwood* -ErrorAction SilentlyContinue){throw 'Close Whiskerwood first.'}
if(!$Win64){$Win64=Resolve-WhiskerBin}
$bin=(Resolve-Path -LiteralPath $Win64).Path
$exe="$bin\Whiskerwood-Win64-Shipping.exe"
if(!(Test-Path -LiteralPath $exe -PathType Leaf)){throw "Game executable missing in $bin"}
$runtime="$bin\ue4ss"
$on="$bin\dwmapi.dll"
$off="$on.disabled"
$cfg="$runtime\Mods\mods.txt"
$mod="$runtime\Mods\WhiskerClearRefresh"
$scripts="$mod\Scripts"
$target="$PSScriptRoot\WhiskerClearRefresh"
$state="$runtime\WhiskerClearJunction-v1"
$proxy='E051C3EAC03F01D9DA907E62EDF0CAB5E6C64109B9CD570248D15C85F4CEC06C'
$payload="$PSScriptRoot\payload"
function Assert-ClearLink([string]$expected){
    $item=Get-Item -LiteralPath $mod -Force
    if($item.LinkType -ne 'Junction' -or @($item.Target).Count -ne 1 -or @($item.Target)[0] -ne $expected){
        throw "Unexpected directory or junction at $mod. No files removed."
    }
}
foreach($path in $runtime,"$runtime\Mods",$state,$cfg,$on,$off){
    if((Test-Path -LiteralPath $path) -and ((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)){
        throw "Unexpected link at $path"
    }
}
function Restore-ClearSetup {
    if(Test-Path -LiteralPath $on){
        Assert-FileHash $on $proxy
        if(Test-Path -LiteralPath $off){throw 'Conflicting disabled loader. Inspect Win64.'}
        Rename-Item -LiteralPath $on -NewName 'dwmapi.dll.disabled'
    }
    if(Test-Path -LiteralPath "$state\mods.txt"){
        if(Test-Path -LiteralPath "$state\enabled.txt"){
            $current=(Get-FileHash -LiteralPath $cfg).Hash
            if($current -ne (Get-FileHash -LiteralPath "$state\enabled.txt").Hash -and
               $current -ne (Get-FileHash -LiteralPath "$state\mods.txt").Hash){
                throw 'Loader off. mods.txt changed independently. Review the backup before restoring.'
            }
        }
        Copy-Item -LiteralPath "$state\mods.txt" -Destination $cfg -Force
    }
    if(Test-Path -LiteralPath "$state\target.txt"){
        $expected=[IO.File]::ReadAllText("$state\target.txt")
        if(Get-ChildItem -LiteralPath "$runtime\Mods" -Force -Filter WhiskerClearRefresh){
            Assert-ClearLink $expected
            # Nonrecursive. Only unlink the verified junction, never its Workshop contents.
            [IO.Directory]::Delete($mod,$false)
        }
        Rename-Item -LiteralPath "$state\target.txt" -NewName 'previous-target.txt'
    }
    if(Test-Path -LiteralPath "$state\original"){[IO.Directory]::Move("$state\original",$mod)}
    Rename-Item -LiteralPath $state -NewName ('WhiskerClearBackup-'+[guid]::NewGuid().ToString('N'))
    Write-Output 'UE4SS disabled. Inactive runtime files remain for reuse.'
}
if($Action -eq 'Disable'){
    if(Test-Path -LiteralPath $state){Restore-ClearSetup}
    elseif(Test-Path -LiteralPath $on){throw 'This setup does not own the active loader.'}
    else{Write-Output 'Already off.'}
    return
}
Assert-FileHash $exe 'BC0B67A8F63D4538F721EC3EC4468D70F21CEEB395B34D5C9759174DB6B1501E'
$hashes=Get-Content -LiteralPath "$PSScriptRoot\files.json" -Raw | ConvertFrom-Json
foreach($name in 'dwmapi.dll','UE4SS.dll','UE4SS-settings.ini','FText_Constructor.lua','LICENSE'){
    Assert-FileHash "$payload\$name" $hashes.$name
}
foreach($name in 'main.lua','clearrefresh.dll'){Assert-FileHash "$target\Scripts\$name" $hashes.$name}
if($target.StartsWith("$runtime\",[StringComparison]::OrdinalIgnoreCase)){throw 'Run setup from your Workshop folder.'}
Assert-FileHash "$payload\dwmapi.dll" $proxy
if(Test-Path -LiteralPath $state){
    Assert-ClearLink $target
    Assert-FileHash $on $proxy
    Assert-FileHash "$scripts\main.lua" $hashes.'main.lua'
    Assert-FileHash "$scripts\clearrefresh.dll" $hashes.'clearrefresh.dll'
    Assert-FileHash "$runtime\UE4SS.dll" $hashes.'UE4SS.dll'
    Assert-FileHash $cfg (Get-FileHash -LiteralPath "$state\enabled.txt").Hash
    Write-Output 'Already enabled. Launch through Steam.'
    return
}
if(Test-Path -LiteralPath "$runtime\WhiskerClearSetup-v1"){throw 'Disable the previous copy-based setup first.'}
if(Test-Path -LiteralPath $on){throw 'Existing active loader detected. Leaving it untouched.'}
if(Test-Path -LiteralPath $off){Assert-FileHash $off $proxy}
$existing=Test-Path -LiteralPath $runtime
if($existing){
    foreach($name in 'UE4SS.dll','UE4SS-settings.ini'){Assert-FileHash "$runtime\$name" $hashes.$name}
    Assert-FileHash "$runtime\UE4SS_Signatures\FText_Constructor.lua" $hashes.'FText_Constructor.lua'
    if(@(Get-ChildItem -LiteralPath "$runtime\UE4SS_Signatures" -Filter '*.lua').Count -ne 1){throw 'Unexpected signature set.'}
    if(Get-ChildItem -LiteralPath "$runtime\Mods" -Force -Attributes ReparsePoint){throw 'Existing links in Mods. No changes made.'}
    if(Get-ChildItem -LiteralPath "$runtime\Mods" -Recurse -Filter 'enabled.txt'){throw 'Other mods enabled. Use a clean or supported setup.'}
    $config=[IO.File]::ReadAllText($cfg)
    if($config.Trim() -notin '','WhiskerMineProbe : 0'){throw 'Custom mods.txt found. No changes made.'}
    if((Test-Path -LiteralPath $mod) -and !(Test-Path -LiteralPath $mod -PathType Container)){throw 'Existing file at mod path.'}
}
Write-Output "Supported game and payload verified in $bin"
if($Action -eq 'Check'){return}
if(!$existing){
    $temp=Join-Path $bin ('WhiskerClearStage-'+[guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path "$temp\UE4SS_Signatures","$temp\Mods" -Force | Out-Null
    foreach($name in 'UE4SS.dll','UE4SS-settings.ini','LICENSE'){Copy-Item -LiteralPath "$payload\$name" -Destination $temp}
    Copy-Item -LiteralPath "$payload\FText_Constructor.lua" -Destination "$temp\UE4SS_Signatures"
    [IO.File]::WriteAllText("$temp\Mods\mods.txt",'')
    Rename-Item -LiteralPath $temp -NewName 'ue4ss'
}
New-Item -ItemType Directory -Path $state | Out-Null
try {
    Copy-Item -LiteralPath $cfg -Destination $state
    Copy-Item -LiteralPath $PSCommandPath -Destination "$state\Setup.ps1"
    Set-Content -LiteralPath "$state\Disable.cmd" -Encoding ASCII -Value '@powershell.exe -NoProfile -File "%~dp0Setup.ps1" -Win64 "%~dp0..\.." -Action Disable || pause'
    if(Test-Path -LiteralPath $mod){[IO.Directory]::Move($mod,"$state\original")}
    [IO.File]::WriteAllText("$state\target.txt",$target)
    New-Item -ItemType Junction -Path $mod -Target $target | Out-Null
    Assert-ClearLink $target
    foreach($name in 'main.lua','clearrefresh.dll'){
        Assert-FileHash "$scripts\$name" $hashes.$name
    }
    $lines=@(Get-Content -LiteralPath $cfg) + 'WhiskerClearRefresh : 1'
    Set-Content -LiteralPath "$state\enabled.txt" -Value $lines -Encoding Ascii
    Copy-Item -LiteralPath "$state\enabled.txt" -Destination $cfg -Force
    if(!(Test-Path -LiteralPath $off)){[IO.File]::Copy("$payload\dwmapi.dll",$off)}
    Assert-FileHash $off $proxy
    Rename-Item -LiteralPath $off -NewName 'dwmapi.dll'
} catch {
    Restore-ClearSetup
    throw
}
Write-Output 'UE4SS and Clear refresh enabled for normal Steam launches. Run Disable.cmd with the game closed to turn off.'
