# Copies the ROTHR into the game's mod folder StreamingAssets\ROTHR. The game has to be closed.
param([string]$Game = "C:\Program Files (x86)\Steam\steamapps\common\Sea Power")
$ErrorActionPreference = "Stop"
if (Get-Process "Sea Power" -ErrorAction SilentlyContinue) { throw "Close Sea Power first." }
$root = Split-Path $PSScriptRoot
$mods = "$Game\Sea Power_Data\StreamingAssets"
if (-not (Test-Path -LiteralPath $mods)) { throw "No Sea Power in $Game." }
New-Item -ItemType Directory -Force "$mods\ROTHR" | Out-Null
Copy-Item "$root\mods\rothr\*" "$mods\ROTHR" -Recurse -Force
Copy-Item "$root\LICENSE" "$mods\ROTHR" -Force
# Up to 0.1.0 the ROTHR brought the code itself; beside Woodpecker everything would be done twice.
if (Test-Path "$mods\ROTHR\ROTHR.dll") { Remove-Item "$mods\ROTHR\ROTHR.dll" }
"Copied to $mods\ROTHR"
