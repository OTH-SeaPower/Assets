# Over The Horizon Pack for Sea Power: Naval Combat in the Missile Age

An asset pack of over-the-horizon radars to use with Woodpecker.

Land Units:
* AN/TPS-71 ROTHR Transmitter Array Installation
* AN/TPS-71 ROTHR Receiver Array Installation
* 29B6 Container Transmitter Installation
* 29B6 Container Receiver Installation

## AN/TPS-71 ROTHR

AN/TPS-71 is a Relocatable Over-The-Horizon Radar capable of detecting aircraft and ships at distances approaching 3000km (1,600 nmi) in a fixed 64° sector. The radar has a large blindspot that renders it unable to detect contacts at ranges within roughly 930km (500 nmi). Layer your defenses accordingly.

It takes two sites, a transmitter and a receiver, located 92 to 185 km (50 to 100 nmi) apart.

**What you need:** the mod loader Keel (Workshop 3835527459) and the mod [Woodpecker](https://github.com/OTH-SeaPower/Code), which has the code; this one brings the radar itself. Both are folders in
`Sea Power_Data\StreamingAssets`, and both have to be switched on. The Dynamic Campaign Mod, or its fork Pacific 2027, is optional, but without it the radar has nothing to do.

**In missions:** place `AN/TPS-71 ROTHR Transmitter` and `AN/TPS-71 ROTHR Receiver` as land units. They are buildings to defend or to attack: the radar itself works in campaigns only. In a single mission, this is largely a vestigial unit.

**For DCM Campaigns:** The radar is sold as one order, 120 points and 7 days for both sites, in the Defences tab of any base whose side includes the US. `PLAN` there puts the transmitter at this base and
lets you choose the receiver's base and the sector; nothing is paid until `ORDER`. Under it stands a list of the bases that can hold the receiver. The direction is permanent. If a receiver without a transmitter is there already, only the transmitter is bought, for 60.
A site that is destroyed can be rebuilt alone for 60, a transmitter with its old direction. To look elsewhere, sell the transmitter and buy another. A radar from before directions were permanent has one last aim.
A radar is one transmitter and one receiver, like the real ones, so every sector takes a pair of its own. A receiver left over is a spare: it takes over when one in reach of the same transmitter is knocked out. The
campaign map's fog of war lifts where a radar sees, thinner where it sees only large ships, and by half over land in a land war, for the aircraft it sees there. The map also shows both its sites and the line between them. A dashed outline in the radar's colour is a sector you are planning, or one that sees nothing yet. With the fog switched off in the map's layers, every sector has its outline. Sell the sites before removing the mod: a saved campaign keeps naming them.

In a campaign's battles, both sites stand on the flattest open ground within 15 nmi of their base, away from towns, water, the airfield and its other defences, and
face the radar's aim. A site keeps its place whatever else is bought there. Where there is no room, as on an atoll, and in a landing whose troops are already ashore, it stands where DCM puts it.

**DCM Campaign Intel Window:** The Land Based Radar tab, next to Satellites, has every radar with its aim, what is in the sectors, and a chart where overlapping
sectors shade darker, with the enemy bases watched once, twice or not at all. Ships and aircraft it sees are contacts, by `ROTHR, <base>`. A warship group nobody knew of also gets a report, graded B2: at most the 3 biggest at a time, and one per group in 12 hours. No reports on convoys or aircraft; submarines stay unseen.

It gives a place, not an identity: contacts are unidentified, their number is shown as `?`, and reports name no port and no commander. Only a
very strong echo says more: 8 or more ships (12 or more aircraft) get a rough number, a carrier or battlecruiser is a "very large surface contact".
The campaign's commanders and odds still take an unknown number as 1.

**Hour, season, sun and thunderstorms** (campaigns only): what it sees depends on the ionosphere.
The tab says in plain words how it is now and hour by hour for the next day; the hole in the campaign map's fog changes along with it.

- By day the lowest layer soaks up part of the signal, most at noon. After sunset that ends and it is at its best. Late at night the ionosphere
  thins out, the radar has to go down in frequency, and there the noise is loud: weakest just before dawn, and all night in winter.
- When the frequency that still comes back is under the radar's 5 MHz, nothing comes back from close by and the blind zone grows.
- Thunderstorms of the campaign's own weather near the receiver drown out weak echoes: a storm system right over it can cost 40 to 45 %
  of the reach by day, less at night; past 200 nmi it is next to nothing.
- Sunspots: the more, the better. 1972 and 1985 have the measured numbers of their months, 2027 has NOAA's forecast.
- Good and bad days come from the campaign's seed, like its storms, so a campaign always has the same ones. Magnetic storms weaken the
  ionosphere for up to three days, most towards the poles. A solar flare blacks out the daylight side for an hour or two, without a warning
  in the forecast.
- At night only destroyers and larger stand out from the sea. Echoes come and go, so not every sweep finds everything.
- Positions are off by about 8 nmi by day and 14 at night, all of a radar's contacts in much the same direction, drifting over hours.

**72-hour forecast** (same tab, over and under the chart): the storms in it are the campaign's own, so they come as shown.

- `Coverage`: brighter where it sees more, from large ships to bombers to fighters.
- `Detection Area Conditions`: how well the sky sends the signal back, good, fair, poor or none. What counts is the part under the white dashes,
  half way to the targets.
- `Array / Local Area Conditions`: the weather around the receivers, close up. Thunderstorms inside the ring count.
- Switches: `Storms` (bright within 240 nmi of a receiver, where they count), `Rain` (does nothing to the radar), `Night`, `Without storms`
  (white line: how far it would see without them).
- Click an hour under the chart, or `Play` and `Now`. The mouse on the chart reads the place under it. Contacts stay where they are now.

## 29B6 Container

The Russian over-the-horizon radar, for campaigns from 2013 on and sides that include Russia (`Soviet` in the campaigns' files, in 2027 too). It covers a sector of 240° from roughly 900 to 3,000 km. Its two sites stand 15 to 306 km (8 to 165 nmi) apart: the real ones were 300 km apart until 2018 and are 15 km apart since. Everything else works as for the ROTHR.

The models follow satellite pictures and photos of the sites near Kovylkino, at real size but with fewer masts, so that they fit into a campaign's battles. The blind zone, the sensitivity and the price are estimates.

Where the model of the ionosphere comes from is in [Woodpecker's README](https://github.com/OTH-SeaPower/Code#where-the-data-model-comes-from).

## In this repository

| Path | What |
|---|---|
| `mods/rothr/` | The mod, ready to copy: units, sensor, texts, models, and `oth/*.ini`, which tell Woodpecker about the radars ([how](https://github.com/OTH-SeaPower/Code/blob/main/docs/radar-files.md)). No code |
| `tools/models/` | `python tools/models/make_units.py` makes the ROTHR's models, texture and unit files, `make_container.py` the Container's. Change them there, not by hand. `view_in_blender.py` opens them in Blender |
| `tools/deploy.ps1` | Copies the mod into the game, which has to be closed |

What changed: [CHANGELOG.md](CHANGELOG.md).

**Licence:** MIT ([LICENSE](LICENSE)): use, change and share it, and keep the copyright notice.
