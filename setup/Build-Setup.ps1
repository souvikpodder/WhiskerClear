param([string]$Stage="$PSScriptRoot\..\..\..\Intermediate\WhiskerMineProbe\stage")
$ErrorActionPreference='Stop'
$out="$PSScriptRoot\..\dist\Clear-Setup-1.9.0"
$payload="$out\payload"
New-Item -ItemType Directory -Force $payload | Out-Null
foreach($f in 'Setup.cmd','Disable.cmd','Setup.ps1','README.md'){Copy-Item -LiteralPath "$PSScriptRoot\$f" -Destination $out -Force}
Copy-Item -LiteralPath "$Stage\dwmapi.dll","$Stage\ue4ss\UE4SS.dll","$Stage\ue4ss\UE4SS-settings.ini","$Stage\ue4ss\LICENSE","$Stage\ue4ss\UE4SS_Signatures\FText_Constructor.lua","$PSScriptRoot\..\native\Scripts\clearrefresh.dll" -Destination $payload -Force
$lua=[IO.File]::ReadAllText("$PSScriptRoot\..\native\Scripts\main.lua")
$needle='            mod.ClearNativeReady=true'
if(!$lua.Contains($needle)){throw 'Review the updated bridge before packaging.'}
# The pinned module verifies both loaded binaries before returning -1 for null inputs.
$guard='            assert(bridge(0,0,0)==-1,"unsupported game or UE4SS build")'
[IO.File]::WriteAllText("$payload\main.lua",$lua.Replace($needle,$guard+[Environment]::NewLine+$needle))
$hashes=[ordered]@{}
foreach($item in Get-ChildItem $payload -File){$hashes[$item.Name]=(Get-FileHash $item.FullName).Hash}
if($hashes['UE4SS.dll'] -ne '1683F2F24E06AF25B309AEF22AE9D01B49C2FA0FD1604F2F83587ADEE4ED18FC' -or
   $hashes['clearrefresh.dll'] -ne '0C1C2CB412B2679FD9EA79C8011801257E134D3FD243D954C1C5CF3E6BF51A90'){throw 'Unexpected native build'}
$hashes | ConvertTo-Json | Set-Content "$out\files.json" -Encoding ASCII
Compress-Archive -LiteralPath $out -DestinationPath "$out.zip" -Force
