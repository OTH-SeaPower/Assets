# Over The Horizon Asset Pack

Radar sites for Sea Power: units, models and texts, no code. The code mod is [OTH-SeaPower/Code](https://github.com/OTH-SeaPower/Code), cloned as `Code` beside this folder. Its tests read `mod/`.

- `mod/` is what players get, and nothing else.
- Models, textures and unit files are made by `tools/models/rothr.py` and `container.py`. Change the script, not the files it makes.
- After a change to a script in `tools/models/`: `python -m unittest discover tests`. Faces that overlap get fixed in the script; only what nobody can see, or what waits for a later fix, goes into `overlaps_accepted.json`, with the reason.
- After a change in `mod/`, run the code mod's tests: `powershell -File ../Code/tools/run-tests.ps1`.
- The files in `mod/oth/` keep their names for good: saved campaigns know a radar by them. What goes in them: [radar-files.md](https://github.com/OTH-SeaPower/Code/blob/main/docs/radar-files.md).
- A unit's name in `mod/language_en/land_units_names.ini` has to match `FullName` in its radar's file, with ` Transmitter` or ` Receiver` after it.
- `tools/deploy.ps1` writes into the installed game. The game has to be closed, and whoever plays has to have saved: ask first.
- A change that players notice gets a line in [CHANGELOG.md](CHANGELOG.md).
- Never commit to `main`. Every change is a branch and a pull request, and the user says yes to each merge.
- If something in the game can look different, a test sheet in `tests/manual/` comes with it. A row nobody has looked at says `Open, must pass` or `Open, before release`. Must pass: a clean log, saves that still load, and what the change was for. No merge before these have been played, unless the user says so for that row.
- Every merge gets the next version, `MAJOR.MINOR.PATCH.COSMETIC`, as an annotated tag on `main`: `git fetch origin`, `git tag -a v0.1.0.1 origin/main -m "Over The Horizon Asset Pack 0.1.0.1"`, `git push origin v0.1.0.1`. A tag is not a release. The pull request says the last version, the next one, and why.
  - `MAJOR`: only when the user says so
  - `MINOR`: a new radar or unit
  - `PATCH`: a fix to a model, a unit's values or a text in the game
  - `COSMETIC`: nothing in `mod/` changes
- The code mod's `.agents/rules/` has more on both, and on writing scripts (`ponytail.md`).
- Commits and pull requests carry no line crediting Claude or another agent.
