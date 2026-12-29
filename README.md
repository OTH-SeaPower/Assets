# Over-The-Horizon Radar Installation Asset Pack

Land Units:
* AN/TPS-71 ROTHR Transmitter Array
* AN/TPS-71 ROTHR Receiver Array
* 29B6 Container Transmitter
* 29B6 Container Receiver

**Requires:** nothing but Sea Power

The sites are simply Ground Installations to be placed in a mission as a defense or attack objective.

## Installations

**AN/TPS-71 ROTHR**

AN/TPS-71 (Relocatable Over-The-Horizon Radar) is capable of detecting aircraft and ships at distances approaching 3000km (1,600 nmi) in a fixed sector. The radar has a large blindspot that renders it unable to detect contacts at ranges within roughly 930km (500 nmi).

**29B6 Container**

Russian over-the-horizon radar, for campaigns from 2013 on and sides that include Russia (`Soviet` in the campaigns' files, in 2027 too). It covers a sector of 240° from roughly 900 to 3,000 km. Everything else works as for the ROTHR.

Both installations take two sites, a transmitter and a receiver, that must be located a certain distance apart: 92 to 185 km (50 to 100 nmi) for the ROTHR, 15 to 306 km (8 to 165 nmi) for the Container.

In a campaign's battles, both sites stand on the flattest open ground within 15 nmi of their respective bases, away from any towns, water, the airfield and its other defences, and face the radar's aim. A site keeps its place whatever else is bought there. Where there is no room, as on an atoll, and in a landing whose troops are already ashore, it stands where DCM puts it.

## In this repository

| Path | What |
|---|---|
| `mod/` | What players get, and nothing else: units, sensors, texts, and `oth/*.ini`, which tell Woodpecker about the radars ([how](https://github.com/OTH-SeaPower/Code/blob/main/docs/radar-files.md)). No code |
| `mod/assets/oth/` | The models and textures, a folder for each radar, and `shared/` for what they have in common |
| `tools/models/` | A script for each radar makes its models, texture and unit files: `python tools/models/rothr.py`, `container.py`. Change them there, not by hand. `common.py` has what they share, `view_in_blender.py` opens a model in Blender. `overlaps.py` finds faces that lie in the same place and would flicker; `overlaps_accepted.json` lists those that may stay, and why |
| `tests/` | `python -m unittest discover tests` checks the models for new overlaps, as GitHub does. `manual/` has the sheets for tests in the game |
| `tools/deploy.ps1` | Copies the mod into the game, as `StreamingAssets\OverTheHorizonPack`. The game has to be closed |

What changed: [CHANGELOG.md](CHANGELOG.md).

**Licence:** MIT ([LICENSE](LICENSE)): use, change and share it, and keep the copyright notice.
