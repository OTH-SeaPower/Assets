# Copies the mod into the game's mod folder StreamingAssets\OverTheHorizonPack. The game has to be closed.
param([string]$Game = "C:\Program Files (x86)\Steam\steamapps\common\Sea Power")
$ErrorActionPreference = "Stop"
if (Get-Process "Sea Power" -ErrorAction SilentlyContinue) { throw "Close Sea Power first." }
$root = Split-Path $PSScriptRoot
$mods = "$Game\Sea Power_Data\StreamingAssets"
if (-not (Test-Path -LiteralPath $mods)) { throw "No Sea Power in $Game." }
# Its folder's name until it held more than the ROTHR. With both there, the game would have the same mod twice.
if (Test-Path -LiteralPath "$mods\ROTHR") { throw "The mod is still installed under its old name. Delete $mods\ROTHR and run this again, then switch on Over The Horizon Asset Pack in the game's list of mods." }
$target = "$mods\OverTheHorizonPack"
New-Item -ItemType Directory -Force $target | Out-Null
Copy-Item "$root\mod\*" $target -Recurse -Force
Copy-Item "$root\LICENSE" $target -Force
"Copied to $target"
