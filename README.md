# Corporate Task Forces

A Cyberpunk 2077 mod by RedFalcon (in design, nothing playable yet).

The idea: Gang Retaliation's revenge loop, applied to the corps. Hurt a corp and it sends a task force after V. The task
force leaders are named, remember V, survive, get promoted and come back.

## Decided

- **Standalone.** Its own code; Gang Retaliation is not required. Code borrowed from Gang Retaliation needs
  NovaAntonsito's permission first (that mod is co-owned).
- **Named task force leaders** fill the role Nemeses have in Gang Retaliation.
- **As little Lua as possible** (same rule as Gang Retaliation): game logic, state and UI in redscript, data in
  TweakXL. Lua (Cyber Engine Tweaks) only for what only it can do, such as a settings or debug window.

## Ideas (2026-12-18, not designed yet)

1. **Corp awareness meter.** Each corp tracks how aware it is of V. The meter drives how strong attacks are and how
   often they come.
2. **Secret public awareness.** A hidden level the player never sees, moved by citizen deaths (up) and by helping
   citizens (down, or a separate good-deeds track). High enough, it brings vigilante justice or bounty hunters.
3. **Unaffiliated corpos fill corp ranks.** A suit is a suit: UnaffiliatedCorpo looks (Suit, Suited Guard, ...) can pad
   out any corp's task force. The sheet's Look Style column makes that pick possible.

## Still open

- What raises a corp's heat. Leaning (RedFalcon, 2026-12-18, not pinned down): direct attacks on its people, plus the
  results of gigs, quests and similar jobs that hit it. Still to settle: hacking its assets, and which jobs count.
- Which corps are in the first version. Arasaka, Militech and Kang Tao have the deepest rosters. Gang Retaliation
  already uses Militech and Barghest as raid and hunt forces against gang Nemeses, so that overlap needs a decision.

## Research (`research/`)

Everything here comes from the game files, offline (WolvenKit CLI + TweakDB), with no game running.

| File | What it is |
|---|---|
| `corp_records.csv` | Every TweakDB character record with a corp faction (1,250): combat / robot / non-combat, rarity, record-name prefix decoded (district copy, gig, quest, street story...), location, and the plain generic record it copies. |
| `corp_template_looks.csv` | Every look on the 94 body templates the combat records use (1,327 looks). |
| `corp_appearances.xlsx` | The look sheet, laid out like Gang Retaliation's `roster_appearances.xlsx`: one row per template + look, with automatic faces (head mesh + skin), duplicate marking, and blank chrome / promotion / face_id / notes columns to fill in. Sheets `LookSets` and `Records`. |
| `corp_vehicles.csv` | 260 corp and security-force vehicle records, with owner, kind (car / bike / AV / tank / drone) and use. |
| `build_corp_looks.py` | Extracts templates, appearance files and head meshes and works out each look's face (writes `faces/`). |
| `write_corp_sheet.py` | Writes `corp_appearances.xlsx` from that; a re-run keeps the filled-in columns. |
| `export_corp_vehicles.py` | Writes `corp_vehicles.csv` from TweakDB. |
| `add_faction_records.py` | Appends another faction's records to `corp_records.csv` with the survey's rules (used for NCPD, 2026-12-18; `Police_Aggressive` counts as combat). Run `mark_fighters.py` after it. |
| `add_psycho_records.py` | Writes `psycho_records.csv`: the NPCs of all 17 Cyberpsycho Sightings (faction `Cyberpsycho`, every record combat or not). A separate file, so GR Spawn Studio's data is unaffected; the look builder and sheet writer read it too. |
| `extra_records.csv` | Hand-added records the surveys miss (same columns as `psycho_records.csv`), read by the look builder and sheet writer, every row combat or not. Since 2026-12-19: the three Trauma Team looks AMM lists (N54 news `trauma_team_pilot` / `trauma_team_paramedic`, Unaffiliated in TweakDB; `q101_pilot`, Militech in TweakDB). |
| `mark_fighters.py` | Adds `has_weapon` and `excluded` (why a record isn't a real fighter) to `corp_records.csv`; excluded rows are skipped everywhere. |
| `sheet_removed.csv` | Look-sheet rows RedFalcon ruled out (Duplicate = Yes / "Do Not Use"), kept out of every rebuild. |
| `corp_jobs.xlsx` / `.csv` | Which corp is tied to which quest, gig, minor activity and cyberpsycho sighting: job id, English name, journal type, contact, how it's linked (fighters / journal text / dialogue), mention counts, the best evidence line. `hurts_or_helps` is RedFalcon's column. Built by `build_corp_jobs.py` from the game's journals and English text, extracted to C:\TEMP\ctf_jobs. |
| `tweakdb_flats.py` | Offline TweakDB value reader used by the above. |

GR Spawn Studio reads `corp_records.csv`, `corp_template_looks.csv` and `corp_vehicles.csv` (its "Corp record" source
and the "Corp: ..." car sets), through `Working/GRSpawnStudio/build/make_data.py`.

## Notes

Research findings and decisions, by session: [NOTES.md](NOTES.md).

## License

All rights reserved; see [LICENSE](LICENSE).
