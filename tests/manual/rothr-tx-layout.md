# Test sheet: the ROTHR transmitter's building and shelters have changed places

[Pull request 3](https://github.com/OTH-SeaPower/Assets/pull/3): the building and the row of shelters stand as in the photo "Transmit Site" of the data sheet. The boxes that get hit, the fires and the explosions moved with them. About 10 minutes.

- **Build:** `main`, commit `e99653b`. Installed `rothr_tx.obj`: `8a67883d`, deployed 2026-12-27
- **Offline tests:** passed 2026-12-27 on all three campaigns, 468, 468 and 474 checks
- **Game, DCM:** 0.9.3-261116, 1.0.7
- **Start:** the mission `ROTHR_TEST_001`. Its transmitter looks south (heading 179), so the short array is at its west end and the building is north of the tall one
- **Settings:** none
- **Also new in the install:** the pack is called "Over The Horizon Asset Pack" in the game's list of mods, before "Over The Horizon Pack"
- **Not covered:** the receiver and the 29B6, whose files are the same as before, and campaigns

| ID | Do this | Right if | Result |
|---|---|---|---|
| 1 | Start the game, look at the main menu | The log has `Woodpecker ready` and no warning or error from Woodpecker | Passed 2026-12-27: `Woodpecker ready, with AN/TPS-71 ROTHR, 29B6 Container.`, and no warning or error from Woodpecker |
| 2 | Look at the game's list of mods | "Over The Horizon Asset Pack" is there once, and switched on | Passed 2026-12-27, from the log: `UPDATED  Over The Horizon Asset Pack`, once, and both sites are in the mission. The list itself wasn't mentioned |
| 3 | Start `ROTHR_TEST_001` and look at the transmitter from above | The shelters stand west of the white building, on the side of the short array | Passed 2026-12-27: "Looks good" |
| 4 | Go close to the building and the shelters | Nothing stands inside something else or floats, and all of it is on the gravel | Failed 2026-12-27, accepted for now: "Some of the 'pipes' (conduit) do overlap but not much we can do about that atm". Nothing else reported |
| 5 | Look at the two pipes from the gravel to the tall array | Would you keep them like this? One now starts at the building, one at the shelters | Passed 2026-12-27: "Keep as-is until I have a better way of managing these" |
| 6 | In the mission editor, give the other side something that can attack the site, and destroy the transmitter | The big explosion is at the white building, at the east end of the gravel | Passed 2026-12-27: "Explosion was fine looking" |
| 7 | Look at the wreck | The ruins of the building and the burnt shelters are where they stood before, and fires burn at them, not on empty ground | Passed 2026-12-27: "Wreck and fire seems fine for a 0.1.0 release" |

**Outcome:** "fine for a 0.1.0 release". The pipes stay as they are until there is a better way of managing them.
