param([switch]$CheckOnly)
$ErrorActionPreference='Stop'
$kit=(Resolve-Path "$PSScriptRoot\..\..").Path
$game=Get-Content "$kit\GameInstallDirectory.txt" | Where-Object { $_ -match '^[a-zA-Z]:\\' } | Select-Object -First 1
$bin="$game\Binaries\Win64"
$ue="$bin\ue4ss"
$mods="$ue\Mods"
$loader="$bin\dwmapi.dll"
$cfg="$mods\mods.txt"
$installed="$env:LOCALAPPDATA\Whiskerwood\Saved\mods\WhiskerClear"
if(Get-Process Whiskerwood* -ErrorAction SilentlyContinue){throw 'Game running'}
if((Get-FileHash "$bin\Whiskerwood-Win64-Shipping.exe").Hash -ne 'BC0B67A8F63D4538F721EC3EC4468D70F21CEEB395B34D5C9759174DB6B1501E' -or (Get-FileHash "$ue\UE4SS.dll").Hash -ne '1683F2F24E06AF25B309AEF22AE9D01B49C2FA0FD1604F2F83587ADEE4ED18FC'){throw 'Unexpected version'}

if((Get-Content $cfg -Raw).Trim() -ne 'WhiskerMineProbe : 0' -or (Test-Path $loader)){throw 'Unexpected loader state'}
$old=[IO.File]::ReadAllBytes($cfg)
if(!(Test-Path "$loader.disabled")){throw 'Missing disabled loader'}
foreach($file in @('WhiskerClear.pak','WhiskerClear.uplugin')){
 if((Get-FileHash "$installed\$file").Hash -ne (Get-FileHash "$PSScriptRoot\dist\workshop\$file").Hash){throw "Update installed $file"}
}
foreach($file in @('main.lua','clearrefresh.dll')){
 if((Get-FileHash "$mods\WhiskerClearRefresh\Scripts\$file").Hash -ne (Get-FileHash "$PSScriptRoot\native\Scripts\$file").Hash){throw "Update companion $file"}
}
if($CheckOnly){Write-Output 'Ready. Loader remains off.';return}
try {
 Set-Content -Encoding Ascii $cfg @('WhiskerMineProbe : 0','WhiskerClearRefresh : 1')
 Rename-Item -LiteralPath "$loader.disabled" -NewName 'dwmapi.dll'
 Write-Output 'Leave this window open until Whiskerwood exits.'
 Start-Process 'steam://rungameid/2489330'
 $limit=(Get-Date).AddMinutes(4)
 do {Start-Sleep -Seconds 2;$p=Get-Process Whiskerwood-Win64-Shipping -ErrorAction SilentlyContinue} until ($p -or (Get-Date) -gt $limit)
 if($p){Wait-Process -Id $p.Id -ErrorAction SilentlyContinue}
} finally {
 try {if(Test-Path $loader){Rename-Item -LiteralPath $loader -NewName 'dwmapi.dll.disabled'}}
 finally {[IO.File]::WriteAllBytes($cfg,$old)}
 Write-Output 'UE4SS disabled.'
}
