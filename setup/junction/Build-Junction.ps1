# Build from the reviewed Blueprint export and the validated Build-Setup.ps1 payload.
# No game install or Steam action. Use a fresh destination for each build.
param(
    [string]$Plugin,
    [string]$SetupPackage,
    [string]$Destination,
    [ValidatePattern('^[A-Za-z0-9._-]{1,48}$')][string]$Revision
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$dist=[IO.Path]::GetFullPath("$PSScriptRoot\..\..\dist")
if(!$Plugin){$Plugin="$dist\workshop"}
if(!$SetupPackage){$SetupPackage="$dist\Clear-Setup-1.9.0"}
if(!$Destination){$Destination="$dist\workshop-junction"}
if(Test-Path -LiteralPath $Destination){throw "Choose a fresh -Destination. Already exists: $Destination"}
$Plugin=(Resolve-Path -LiteralPath $Plugin).Path
$SetupPackage=(Resolve-Path -LiteralPath $SetupPackage).Path
$meta=Get-Content -Raw -LiteralPath "$Plugin\WhiskerClear.uplugin" | ConvertFrom-Json
if($meta.Version -notin @('1.9.0','1.10.3') -or $meta.Name -ne 'Whisker Clear'){throw 'Review companion compatibility before packaging this plugin.'}
if((Get-Item -LiteralPath "$Plugin\WhiskerClear.pak").Length -lt 1){throw 'Empty Blueprint package.'}
$instructions=[IO.File]::ReadAllText("$Plugin\README.txt")
$old='Deep cuts require Play-With-Clear.cmd.'
if(!$instructions.Contains($old)){throw 'Review deep-cut instructions in the plugin README.'}
$new=@'
Deep cuts require the Windows companion.
Close Whiskerwood. Read Companion\README.md and run Companion\Setup.cmd
once from the installed Workshop item. Start the game normally in Steam.
This enables UE4SS for every launch and runs DLL and Lua updates from
the subscription. Only enable it if you trust the source.
Close the game and run Companion\Disable.cmd before unsubscribing.
'@
$manifest=Get-Content -LiteralPath "$SetupPackage\files.json" -Raw | ConvertFrom-Json
$runtime=@('dwmapi.dll','UE4SS.dll','UE4SS-settings.ini','FText_Constructor.lua','LICENSE')
$linked=@('main.lua','clearrefresh.dll')
$hashes=[ordered]@{}
foreach($file in $runtime+$linked){
    $hashes[$file]=(Get-FileHash -LiteralPath "$SetupPackage\payload\$file").Hash
    if($hashes[$file] -ne $manifest.$file){throw "Invalid setup payload file $file"}
}
if($hashes['clearrefresh.dll'] -ne '0C1C2CB412B2679FD9EA79C8011801257E134D3FD243D954C1C5CF3E6BF51A90' -or
   $hashes['UE4SS.dll'] -ne '1683F2F24E06AF25B309AEF22AE9D01B49C2FA0FD1604F2F83587ADEE4ED18FC'){
    throw 'Unexpected native build. Review before releasing.'
}
$out=(New-Item -ItemType Directory -Path $Destination).FullName
$companion="$out\Companion"
$payload="$companion\payload"
$scripts="$companion\WhiskerClearRefresh\Scripts"
New-Item -ItemType Directory -Path $payload,$scripts -Force | Out-Null
Copy-Item -LiteralPath "$Plugin\WhiskerClear.uplugin","$Plugin\WhiskerClear.pak" -Destination $out
[IO.File]::WriteAllText("$out\README.txt",$instructions.Replace($old,$new))
foreach($name in 'Setup.ps1','Setup.cmd','Disable.cmd','README.md'){
    Copy-Item -LiteralPath "$PSScriptRoot\$name" -Destination $companion
}
foreach($name in $runtime){Copy-Item -LiteralPath "$SetupPackage\payload\$name" -Destination $payload}
foreach($name in $linked){Copy-Item -LiteralPath "$SetupPackage\payload\$name" -Destination $scripts}
if($Revision){
    [IO.File]::AppendAllText("$scripts\main.lua",[Environment]::NewLine + "log(""Workshop revision $Revision"")" + [Environment]::NewLine)
    $hashes['main.lua']=(Get-FileHash -LiteralPath "$scripts\main.lua").Hash
}
$hashes | ConvertTo-Json | Set-Content -LiteralPath "$companion\files.json" -Encoding ASCII
Write-Output "Workshop package ready in $out"
