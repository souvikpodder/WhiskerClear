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
$scripts="$runtime\Mods\WhiskerClearRefresh\Scripts"
$state="$runtime\WhiskerClearSetup-v1"
$proxy='E051C3EAC03F01D9DA907E62EDF0CAB5E6C64109B9CD570248D15C85F4CEC06C'
$originalLua='8F727E203D2D768F023C029B044BA4394F8B5CB98BCE8B273301A1EF95BEB48F'
$payload="$PSScriptRoot\payload"
$hashes=Get-Content -LiteralPath "$PSScriptRoot\files.json" -Raw | ConvertFrom-Json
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
    if(Test-Path -LiteralPath "$state\main.lua"){
        Assert-FileHash "$state\main.lua" $originalLua
        if((Get-FileHash -LiteralPath "$scripts\main.lua").Hash -ne $originalLua){
            Assert-FileHash "$scripts\main.lua" $hashes.'main.lua'
            Copy-Item -LiteralPath "$state\main.lua" -Destination "$scripts\main.lua" -Force
        }
    }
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
foreach($name in 'dwmapi.dll','UE4SS.dll','UE4SS-settings.ini','FText_Constructor.lua','LICENSE','main.lua','clearrefresh.dll'){
    Assert-FileHash "$payload\$name" $hashes.$name
}
Assert-FileHash "$payload\dwmapi.dll" $proxy
if(Test-Path -LiteralPath $state){
    Assert-FileHash $on $proxy
    Assert-FileHash "$scripts\main.lua" $hashes.'main.lua'
    Assert-FileHash "$scripts\clearrefresh.dll" $hashes.'clearrefresh.dll'
    Assert-FileHash "$runtime\UE4SS.dll" $hashes.'UE4SS.dll'
    Assert-FileHash $cfg (Get-FileHash -LiteralPath "$state\enabled.txt").Hash
    Write-Output 'Already enabled. Launch through Steam.'
    return
}
if(Test-Path -LiteralPath $on){throw 'Existing active loader detected. Leaving it untouched.'}
if(Test-Path -LiteralPath $off){Assert-FileHash $off $proxy}
$existing=Test-Path -LiteralPath $runtime
if($existing){
    foreach($name in 'UE4SS.dll','UE4SS-settings.ini'){Assert-FileHash "$runtime\$name" $hashes.$name}
    Assert-FileHash "$runtime\UE4SS_Signatures\FText_Constructor.lua" $hashes.'FText_Constructor.lua'
    if(@(Get-ChildItem -LiteralPath "$runtime\UE4SS_Signatures" -Filter '*.lua').Count -ne 1){throw 'Unexpected signature set.'}
    if(Get-ChildItem -LiteralPath "$runtime\Mods" -Recurse -Filter 'enabled.txt'){throw 'Other mods enabled. Use a clean or supported setup.'}
    $config=[IO.File]::ReadAllText($cfg)
    if($config.Trim() -notin '','WhiskerMineProbe : 0'){throw 'Custom mods.txt found. No changes made.'}
    if(Test-Path -LiteralPath $scripts){
        Assert-FileHash "$scripts\clearrefresh.dll" $hashes.'clearrefresh.dll'
        $luaHash=(Get-FileHash -LiteralPath "$scripts\main.lua").Hash
        if($luaHash -notin $originalLua,$hashes.'main.lua'){throw 'Existing companion differs.'}
    }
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
    if(Test-Path -LiteralPath "$scripts\main.lua"){
        if((Get-FileHash -LiteralPath "$scripts\main.lua").Hash -eq $originalLua){
            Copy-Item -LiteralPath "$scripts\main.lua" -Destination $state
        }
    }
    New-Item -ItemType Directory -Path $scripts -Force | Out-Null
    foreach($name in 'main.lua','clearrefresh.dll'){
        Copy-Item -LiteralPath "$payload\$name" -Destination $scripts -Force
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
