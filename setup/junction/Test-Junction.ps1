$ErrorActionPreference='Stop'
# Only a test fixture. No real game files, Steam or native code execution.
$base=[IO.Path]::GetFullPath("$PSScriptRoot\..\..\dist")
$fixture=New-Item -ItemType Directory -Path "$base\Junction test $([guid]::NewGuid().ToString('N'))"
& "$PSScriptRoot\Build-Junction.ps1" -Destination "$fixture\A" -Revision A
& "$PSScriptRoot\Build-Junction.ps1" -Destination "$fixture\B" -Revision B
$post="$fixture\A\Companion"
$bin=New-Item -ItemType Directory -Path "$fixture\Win64"
$exe="$bin\Whiskerwood-Win64-Shipping.exe"
Set-Content -LiteralPath $exe -Value 'dummy'
$hash=(Get-FileHash $exe).Hash
$script="$post\Setup.ps1"
[IO.File]::WriteAllText($script,[IO.File]::ReadAllText($script).Replace('BC0B67A8F63D4538F721EC3EC4468D70F21CEEB395B34D5C9759174DB6B1501E',$hash))
$mod="$bin\ue4ss\Mods\WhiskerClearRefresh"
& $script -Win64 $bin -Action Check
& $script -Win64 $bin -Action Enable
& $script -Win64 $bin -Action Enable
& $script -Win64 $bin -Action Disable
if((Test-Path $mod) -or (Test-Path "$bin\dwmapi.dll")){throw 'new setup rollback failed'}
New-Item -ItemType Directory -Path "$mod\Scripts" -Force |Out-Null
Set-Content "$mod\Scripts\main.lua" 'oldContents'
Set-Content "$bin\ue4ss\Mods\mods.txt" 'WhiskerMineProbe : 0'
& $script -Win64 $bin -Action Enable
Rename-Item -LiteralPath "$post\WhiskerClearRefresh" -NewName 'old-revision'
Copy-Item -LiteralPath "$fixture\B\Companion\WhiskerClearRefresh" -Destination $post -Recurse
Copy-Item -LiteralPath "$fixture\B\Companion\files.json" -Destination $post -Force
if(!(Select-String -LiteralPath "$mod\Scripts\main.lua" -Pattern 'Workshop revision B')){throw 'revision propagation failed'}
& $script -Win64 $bin -Action Check
& $script -Win64 $bin -Action Disable
if((Get-Content "$mod\Scripts\main.lua") -ne 'oldContents' -or (Get-Content "$bin\ue4ss\Mods\mods.txt") -ne 'WhiskerMineProbe : 0'){throw 'backup restore failed'}
& $script -Win64 $bin -Action Enable
Rename-Item -LiteralPath $post -NewName 'Workshop-gone'
& "$bin\ue4ss\WhiskerClearJunction-v1\Setup.ps1" -Win64 $bin -Action Disable
if((Get-Content "$mod\Scripts\main.lua") -ne 'oldContents' -or (Test-Path "$bin\dwmapi.dll")){throw 'offline rollback failed'}
'Passed all offline tests'
