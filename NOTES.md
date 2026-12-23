# Corporate Task Forces - working notes

Durable facts and decisions, newest session at the bottom. Tags: [verified] = checked in game or against the game
files; [from data] = read offline from the game files; [decided] = RedFalcon's call.

## 2026-12-16: idea, research data, GR Spawn Studio support

### Decisions [decided]
- Standalone mod (GR not required). Reusing Gang Retaliation code needs NovaAntonsito's OK first.
- Named task force leaders fill the Nemesis role.
- As little Lua as possible: logic, state and UI in redscript, data in TweakXL; CET Lua only where nothing else works.
- Still open: what raises a corp's heat; which corps are in v1 (overlap with GR's Militech/Barghest raid forces).

### Who has fighters [from data]
- Read offline from TweakDB (no game): all record names come from WolvenKit.Common.dll's embedded `tweakdbstr.kark`
  (Kraken-compressed), values from `r6/cache/tweakdb_ep1.bin` via `research/tweakdb_flats.py`.
- Fighter test = reactionPreset: `Ganger_Aggressive` = human combatant, `Mechanical_Aggressive` = robot, anything
  else non-combat.
- Arasaka 440 human records (~60 generic) + 53 robots; Militech 139 (~20 generic) + 73 robots; Kang Tao 28 + 25;
  UnaffiliatedCorpo 282 (~25 generic `security_*`, usable as any small corp's guards); Trauma Team 23; Zetatech 9,
  NetWatch 5, Biotechnica 2 (one gig each).
- "Arasaka Tyger Claws" = Tyger Claws looks wearing Arasaka gear (e.g. `gang__tyger_wa_gangster__lvl3_04`), not a
  separate faction.

### Record name prefixes [from data + RedFalcon]
- `<district>_<faction>_...` (e.g. `cpz_arasaka_...`) = district copy of a plain generic record; 90-100% use the same
  body template as their plain twin, so a roster should use the plain records.
- `<district>_<NN>_...` = a one-off gig/encounter. District codes: cpz Corpo Plaza, dtn Downtown, kab Kabuki, lch Little
  China, nid Northside, jpn Japantown, nok North Oak, hil Charter Hill, gle Glen, arr Arroyo, rcr Rancho Coronado, cvi
  Coastview, wwd West Wind. `bls_ina` = the whole Badlands (se1 east, se5 south).
- `sts_` street story, `ma_` minor activity, `sa_` side activity, `mws_` Mini-World Story, `ccl_` arena, `q/sq/mq`
  quests; `NPC_/shoot_/ttk_test/...` test records.

### Looks and faces (`research/corp_appearances.xlsx`) [from data]
- Same pipeline as the gang sheet: template -> look -> .app entry -> real head mesh + skin (compared by materials).
- 94 templates, 1,327 looks, 1,171 with a face, 323 faces. Face ids A1..A323 are numbered across ALL corps (per-corp
  numbering clashed on templates that mix corps); 122 faces appear under more than one corp.
- Unlike the gangs, a look name on two corp templates almost always uses the same .app entry, so it renders the same:
  base/ep1 template twins are true duplicates. The `review` column marks "duplicate of" / "same look as on" the main
  set (open-world `characters\entities` template first), leaving 760 rows to fill.
- Body (Big man / Big woman / Man / Robot / Woman / Unknown): body code in the record or look name, then the template
  name, then the most common code among the template's looks; mech/drone/android templates = Robot. Oda set to Man by
  hand. Same rules in GR Spawn Studio's make_data.py; keep them in step. Still Unknown: sts_ep1_08 hologram boss, Reed,
  q307 Zetatech guard.

### Vehicles (`research/corp_vehicles.csv`) [from data]
- The TweakDB `affiliation` flat is Unaffiliated on almost every vehicle, so owner comes from the record name or its
  .ent template. `model` = Vehicle.Turbo means unset.
- "Militech" in hellhound/behemoth/basilisk/manticore names is the maker, not the owner (NCPD drives them too); those
  rows are flagged maker_only.
- 260 records: Arasaka 20, Militech 21 (+24 Militech-made, no livery), Kang Tao 15, Zetatech 13, Trauma Team 9,
  NetWatch 6, "corpo" 5, Barghest 45, NCPD 85, MaxTac 20.

### GR Spawn Studio [deployed, not yet tried in game]
- Source "Corp record" (Faction / Type / Body / filter), auto faces and face filter from corp_appearances.xlsx, and a
  "Corp: <owner>" car set per vehicle owner in the Cars section.

### Not every "combat" record is a fighter [from data + decided]
- The reactionPreset test let through 235 records that aren't real fighters. `research/mark_fighters.py` adds
  `has_weapon` (primaryEquipment set) and `excluded` (the reason) to corp_records.csv; the look sheet and GR Spawn
  Studio skip excluded rows completely (RedFalcon: "remove ... completely from both GR studio and the excel").
- Excluded: test/dev records 139, base parent records without a weapon 27 (`arasaka_base_ma` ...; the drone/Minotaur
  "base" records are armed and stay), `ma_corpo_<weapon>_Base` 24 (spawn nothing, likely dev), civilian guards 17
  (`civilianguard_*` armed workers/office staff), story bosses 13 (Smasher, boss Oda), friendly to V 9, mq060 shopping
  androids 7, the sts_ep1_08 hologram 3, no weapon 1 (q307 Zetatech guard).
- Kept on purpose: gig / street-story workers and technicians, Trauma Team medics and pilots ("I may have a use for
  them").
- Result: 860 corp fighter records, 78 templates, 1,206 looks, 1,122 with a face. Face ids renumbered (A1..) because
  some templates dropped out; only Reed is still body Unknown.

### One block per faction in the look sheet [decided]
- RedFalcon checks one faction at a time, so each faction needs its own rows ("too complicated to track down"
  otherwise). Row faction = the faction of the RECORDS using the template (no longer guessed from the look name); a
  template shared by several corps gets one block per corp. find_in_studio always names a record of that faction.
  Duplicates ("duplicate of" / "same look as on") and name_also_on are judged inside the faction only.
- 1,581 rows. In the final mod the per-faction split isn't required if it isn't needed.
- Every column write_corp_sheet.py doesn't generate is RedFalcon's (Duplicate, chrome_level, promotionlevel, face_id,
  notes, anything added later): kept by faction + look_set + appearance, with his column order, widths and frozen
  pane.
- GR Spawn Studio files corp looks as lookSets["<look_set>@<faction>"] and picks the current corp record's faction.

## Base head + ruled-out rows (2026-12-17)
- RedFalcon spotted in ACM that a head .mesh sits in a folder named for the base head shape
  (`...\h0_001_ma_c__basehead\h0_001_ma_c__cyberware2.mesh`); the meshes in one folder look like sub-forms (cyberware /
  age variants). The look sheet now has `base_head` (that folder) and `auto_base_face_id` (B1.., base head + skin)
  next to `head_mesh` / `auto_face_id`, for him to compare. Only 7 merges (317 faces -> 310 base faces); the odd one is
  B47 = `h0_009_wa_c__old` + `__young`. If the idea holds, the gang sheet (roster_appearances.xlsx) gets the same.
- Rows he marks Duplicate = Yes or "Do Not Use..." in notes are dropped from the sheet and listed in
  `research/sheet_removed.csv` (faction, look_set, appearance, reason) so a rebuild doesn't bring them back (126 so far).
  GR Spawn Studio still shows them.
- Faction is his to relabel: a row whose faction isn't one of the template's record factions (he set 70 Arasaka
  civilian-guard / municipal rows to "Civilian") keeps that label and its values; find_in_studio still names the record.
- Verdict (RedFalcon): base head matches better; B47 is the odd one out. He fills face_id per row himself, as with the
  gangs.

## Biotechnica = Militech (2026-12-17)
- RedFalcon: "Biotechnica is guarded by Militech, so for all intents and purposes for this mod we can treat them as a
  part of Militech." `FACTION_AS = {"Biotechnica": "Militech"}` in write_corp_sheet.py and GRSpawnStudio's
  make_data.py (keep the two in step): the 10 Biotechnica records sit under Militech in the look sheet and the Studio;
  the Records sheet keeps the game's faction in `tweakdb_faction`. corp_records.csv itself is untouched.
- Only 3 of the 10 are fighters (sts_dtn_04_security / _officer / _droids, Downtown street story); every look they
  wear renders the same as on Militech's own sets. GR Spawn Studio leaves such merged-faction doubles out of the
  Militech list (make_data.py, 2026-12-17: "we dont need doubles at all ... in militech"); the look sheet still has
  the 12 sts_cct_dtn_04_security rows, marked "same look as on corpo__ep1_militech_ma".

## RedFalcon's faction labels + ruled-out looks drive GR Spawn Studio (2026-12-17)
- He split find_in_studio into `find_in_studio` (the record's faction = the block a row belongs to) and
  `find_in_studio2` (the record); both are generated now. `faction` is his label per row (Civilian, Generic, NCPD,
  or the corp) and is kept on rebuild; rows are matched by find_in_studio + look_set + appearance.
- He marked 800 rows Duplicate and 72 "Do Not Use": all dropped into `sheet_removed.csv` (column `record_faction`),
  921 rows in all; the sheet is down to 654 looks. A merged faction's (Biotechnica) ruled-out copy never removes
  its host faction's own kept row.
- GR Spawn Studio (make_data.py): look info keyed `<look_set>@<record faction>`; each corp record is listed under the
  label(s) its kept rows carry, with only those looks (`data.corpLooks`, picked via S.corpLooks); a record whose
  rows were all ruled out is left out (100 records). 757 corp records now: Arasaka 322, Militech 172, Generic 133,
  UnaffiliatedCorpo 37, KangTao 34, NCPD 24 (griffin drones + NCPD droids), TraumaTeam 23, Zetatech 8, Civilian 3,
  NetWatch 1.
- OneDrive note: Excel opens this sheet from the OneDrive web address; a save can sit in the cloud, and the local
  copy can stay an online-only placeholder that refuses reads ("Permission denied") - `attrib +P` on the file pulls it
  down.
- 2026-12-17: every kept corp combat record, the Civilian ones included, has the Ganger_Aggressive reaction preset and
  a weapon, so on paper they fight; GR Spawn Studio's new "Spawn hostile" checkbox (hostile to V only) checks it in game.

## Look Style column (2026-12-18)

RedFalcon added a `Look Style` column to corp_appearances.xlsx (Suit, Military, Guard, Suited Guard, Ruffian, Netrunner, Worker, Casualwear, Mercenary, Kendachi; 74 rows blank at first). It is RedFalcon's column (kept on rebuild like every non-generated column) and will drive design decisions (which looks a task force uses). New faction label seen: SoCal Patrol (9 rows, all Military). GR Spawn Studio does not read it yet.

## Ideas noted (2026-12-18) [idea, not designed]

RedFalcon, to note before forgetting (also in README "Ideas"):
1. A meter per corp tracking its awareness of V; it sets the level and rate of attacks.
2. A similar but SECRET public-awareness level, moved by citizen deaths (or helping citizens); high enough, it may lead to vigilante justice or bounty hunters.
3. UnaffiliatedCorpo looks can fill out the corps' ranks ("a suit is a suit"); the Look Style column is what makes that selection possible.
4. Corp awareness/heat source, leaning (not pinned down): direct attacks on the corp's people, plus the results of gigs, quests and similar jobs against it. Finding each job's real completion fact/journal path needs the WolvenKit extraction method (memory: reference-wolvenkit-quest-completion-facts), not guessing.

## Corp <-> job map (2026-12-18) [from data]

`research/corp_jobs.xlsx` (+ .csv), built by `build_corp_jobs.py`. Sources, extracted with WolvenKit.CLI to C:\TEMP\ctf_jobs and `convert serialize`d: both `cooked_journal.journal` files (base + ep1), the en-us onscreens (LocKey -> English) and every en-us subtitle file (dialogue; the file name carries the job id). Plus corp fighter records from corp_records.csv.

- One row per job + corp: 481 rows, 255 jobs. Link = fighters (corp combat records spawned by the job), journal (corp named in title/description/objectives/fixer texts/shards) or dialogue.
- Names: the journal title; map activities with no title (NCPD scanner etc.) use their first shard title, marked "shard:". 25 jobs still have no name (arena fights, district gigs, a few sts ambient ids).
- Translator markup `<kiroshi ... t="...">` is stripped first. Kiroshi itself is left out (RedFalcon: one mission, not a primary corp; hits were V's optics).
- Cyberpsychos: 9 of the 17 sightings name a corp (e.g. Lt. Mower = ex-Militech spec ops, On Deaf Ears = Biotechnica experiments, Letter of the Law = Zetatech, Ticket to the Major Leagues = Kang Tao).
- `hurts_or_helps` is left blank for RedFalcon. Main quests mention Arasaka/Militech constantly, so dialogue-only links are weak; fighters + journal links are the strong ones.

## Trauma Team looks seen in AMM (2026-12-18) [from data]

RedFalcon found these in AMM: `service__media_ma_guest_n54__tt_pilot`, `service__media_ma_guest_n54__tt_paramedic` (N54 media-guest look file `base\characters\appearances\service\service__media_ma.app`; no TweakDB character uses that template) and `gang__cyberpunk_ma__q101__pilot` (proxy mesh exists, but `gang__cyberpunk_ma.ent` does not list it; only record on that template: sts_cct_dtn_02_bouncer_melee_drunked). Not on any vanilla record, so not in our lists. To use them: our own ArchiveXL .ent listing those .app looks, spawned with Trauma Team records. Candidate Trauma Team looks for later.

## NCPD added (2026-12-18) [from data + decided]

RedFalcon: "can we put NCPD looks and cars into our lists?" Cars were already in corp_vehicles.csv (NCPD 85, MaxTac 20). Chosen: NCPD only (MaxTac stays inside NCPD; NC Prison and SoCal border patrol not added).
- `add_faction_records.py` appended 362 NCPD records to corp_records.csv (1,250 -> 1,612; old rows unchanged). Cops use `Police_Aggressive`, not Ganger_Aggressive: counted as combat (robot if the name/template is a drone, mech or android). 307 NCPD fighters kept after mark_fighters.py.
- build_corp_looks.py: 124 templates, 1,501 looks. Sheet: 260 new NCPD rows (888 total).
- write_corp_sheet.py now updates the workbook IN PLACE: RedFalcon's own extra sheets (the Look Style pivot "Sheet1") are kept and pivots are pointed at the new range with refresh-on-open. Before this, a rebuild would have dropped them.
- 26 rows RedFalcon deleted by hand (all "Do Not Use": Reed, Kurt workers/droid, VDB droids, sq024 TT) logged in sheet_removed.csv so rebuilds don't bring them back.
- GR Spawn Studio: 1,169 corp records (NCPD label 329 = 305 NCPD + 13 Militech griffins + 11 droids). Deployed 2026-12-18 (cmp-verified), untested in game.

## Cyberpsycho looks added (2026-12-18) [from data + decided]
RedFalcon: "add all the cyberpsycho mission appearances to the spreadsheet that arent already there ... catagorize them all as
Cyberpsycho and i will sort them out. Theres some good bounty hunter looks in there".
- What counts as a sighting: the journal lists 17 "Cyberpsycho Sighting: ..." jobs. 14 are typed CyberPsycho and 3 are typed
  Contract (ma_bls_ina_se1_22 Second Chances, ma_cct_dtn_03 On Deaf Ears, ma_wat_nid_03 Where the Bodies Hit the Floor).
- `research/add_psycho_records.py` -> `research/psycho_records.csv`:
  - 20 records on 11 templates, faction `Cyberpsycho`;
  - extra columns tweakdb_affiliation and sighting;
  - combat and non-combat records alike (the victims and bystanders are in it).
- Kept out:
  - 5 records already in corp_records.csv: ma_pac_cvi_08_psycho, ma_std_rcr_11_enforcer, ma_wat_kab_02 cyberpsycho/ncpd,
    ma_wat_kab_08_cyberpsycho;
  - 6 records on shared open-world templates (Tyger, Scav android, homeless man, civilianguard x2, municipal worker), whose
    templates hold dozens of unrelated looks.
- A separate CSV, so GR Spawn Studio's make_data.py (which reads corp_records.csv) is untouched: psychos are NOT in GRS.
  build_corp_looks.py and write_corp_sheet.py read both files.
- Sheet result:
  - 72 Cyberpsycho rows. The special__cyberpsycho_ma/mb/wa templates have every sighting psycho's look, plus merc_solo
    lvl3 and maelstrom_wa_fast lvl3.
  - ma_cct_dtn_03_scavenger_drivers adds 32 rows that are plain Scavenger looks.
  - Some _wa looks sit on two templates.
  - 780 rows in all.
- Same rebuild, from RedFalcon's sheet edits since the NCPD build:
  - 154 Duplicate = yes rows and 2 "Do Not Use" rows were dropped and logged (by design);
  - 24 rows they deleted by hand (drone/Minotaur/droid looks) were logged in sheet_removed.csv as "deleted from the sheet by
    RedFalcon", so they stay gone.
  - Verified: 0 user cells changed, headers identical, Pivot sheet kept with ref A1:Y781.

## Cyberpsycho looks widened, skin column is the user's, head fix (2026-12-18, later) [from data + decided]
- RedFalcon: "i wanted all the actual cyberpsycho related appearances, not just corpo related ones. Also dogtown has
  cyberjunkies". add_psycho_records.py now also takes:
  - the sighting psychos already filed under Militech/NCPD (Demons of War, Lt. Mower, Smoke on the Water);
  - mq030's psycho, Psychofan's Anna Nox (sts_wat_nid_01), Rose Horrigan (rcr_05), Peter Horvath (sq012_assassin);
  - the 11 Phantom Liberty cyberjunkies + the cbj_ep1_09 civilian (Dogtown).
  The result is 39 records on 30 templates. It still leaves out the non-psycho cop/enforcer and NPCs on shared open-world
  templates (cbj_ep1_011 junkies 1-5 on citizen_ep1_scrapper too).
- amm_looks column: the looks AMM's database (AppearanceMenuMod/db.sqlite3) lists for each NPC. The writer keeps only
  those in the Cyberpsycho block of a template, plus any look named *psycho* / *cyberjunk*. Templates where no record has
  an AMM list keep every look (On Deaf Ears' Scavenger drivers).
- Sheet: 102 -> 107 Cyberpsycho rows, 815 rows in all. The new rows are generated, so one new row
  (special__cyberpsycho_ma_ma_wat_nid_03 on ma_pac_cvi_08_ent_psycho) shows skin "default".
- skin: RedFalcon replaced every "default" by hand (N/A for full helmets: no skin shows). A filled skin cell is now theirs
  and is kept on a rebuild; the generated value only fills blank cells. auto_face_id / auto_base_face_id still come from
  the generated head + skin.
- Head fix (build_corp_looks.py real_head):
  - chrome/visor/scar add-on meshes in an h0_ folder were taken as the face, e.g. h0_133_..._cyberware_neck instead of
    h0_134_ma_a__arasaka_agent, and h0_001_ma_c__cyberware2 instead of cyberhead2;
  - the ranking is now: no add-on word, then a named skin, then not a basehead;
  - 22 looks got their real head, so their auto ids changed.
- The extraction cache moved to H:\TEMP\ctf_faces_ext: C: was full (148 MB free), and the cyberjunkie outcast .app JSONs
  (~350 MB each) failed to serialize.
- GR Spawn Studio data.lua rebuilt from the sheet (101 looks with a face_id now, the hand-deleted rows gone) and deployed
  with the Record = All option (GRS README).

## Auto ids from RedFalcon's skins, stable numbers (2026-12-18, later) [decided]
- RedFalcon: "generate from my skin colors" and "special__cyberpsycho_ma_ma_wat_nid_03 is pale".
- A face = head mesh + RedFalcon's skin where they filled one, else the generated skin. helmet / n/a count as one value
  ("n/a"). SKIN_SAID in write_corp_sheet.py holds skins given in chat (wat_nid_03 = 01_ca_pale, all its rows).
- Stable numbers: faces/auto_ids.json maps "head|skin" -> A number and "base head|skin" -> B number; new faces get the next
  number. Seeded from the sheet before this change, so only 15 rows changed id. All of them are merges: a look whose
  "default" became a real tone now shares that tone's id (Arasaka terminators -> A20/B10, MaxTac soldier_01 -> A1/B1,
  merc_solo lvl2_04 / NetWatch agent / border guard -> A180/B167).
- Check: 365 auto ids, 351 base ids, none mixing two of RedFalcon's skins; no "default" left.
- GRS data.lua rebuilt and deployed.

## Cyberpsychos in GR Spawn Studio (2026-12-18, later) [decided]
- RedFalcon: "add a cyberpsycho section to help me view them".
- GRS make_data.py now also reads psycho_records.csv as Corp record faction "Cyberpsycho" (every row). The records split
  by RedFalcon's sheet labels like corp records, so there are two Faction entries now: Cyberpsycho (38) and Bounty Hunter
  (8 records wearing the 2 looks labelled Bounty Hunter).
- Record = All works on them. Deployed; untested in game.
- Sheet rebuilt from RedFalcon's adjustments first: nothing re-added, nothing lost, every cell identical.

## Trauma Team looks from AMM (2026-12-19)
- RedFalcon spotted three Trauma Team looks in AMM that the sheet lacked: `gang__cyberpunk_ma__q101__pilot`,
  `service__media_ma_guest_n54__tt_paramedic`, `service__media_ma_guest_n54__tt_pilot`.
- Why they were missing: they sit on records the survey didn't take. `Character.trauma_team_pilot` / `_paramedic` (N54 news
  characters, templates `base\media\characters\trauma_team_*.ent`, one look each) are Unaffiliated + NoReaction;
  `Character.q101_pilot` (AMM "Trauma Team Pilot", template `q101_militech_pilot.ent`) is a non-combat Militech record.
  None of the three looks is on the real Trauma Team templates.
- New `research/extra_records.csv` (hand-added records, psycho_records columns) lists the three under TraumaTeam;
  `tweakdb_affiliation` keeps the real one. build_corp_looks.py + write_corp_sheet.py read it.
- Sheet rebuilt: +3 rows (TraumaTeam), 73 rows RedFalcon marked Duplicate / Do Not Use dropped into sheet_removed.csv
  as usual, 0 of their cells changed. The q101 pilot is a basehead with skin `default`: their skin cell to fill.
- As fighters: possible the GR roster way (a TweakXL record copying a Trauma Team soldier, `entityTemplatePath` =
  the media / q101 template). Untested: media templates may lack combat parts. GR Spawn Studio doesn't list them yet.

## Auto ids from RedFalcon's finished skin column + GR Spawn Studio (2026-12-19)
- RedFalcon filled the skin column (only drones/androids blank; Helmet = n/a). Their 7 `05_bl_dark` cells were a typo
  for `06_bl_dark` (their word; the game's skin names agree) and were corrected at their request.
- Rebuild: 745 rows, no hand deletions, 0 of their other cells changed; 50-odd looks got new auto ids (merges into a
  matching face, or splits), none mixing two skins. Stale 05_bl_dark keys stay in faces/auto_ids.json (harmless).
- GR Spawn Studio make_data.py now also reads extra_records.csv (the 3 AMM Trauma Team looks, Type media /
  quest (q), Body Unknown). data.lua regenerated + deployed (cmp ok), untested in game.
- 2026-12-19: RedFalcon set body in the sheet for q101_militech_pilot (Man), sq024_tt (Woman), trauma_team_paramedic (Man), trauma_team_pilot (Woman); added to BODY_OVERRIDE in write_corp_sheet.py + GRS make_data.py so rebuilds keep them. data.lua deployed.
- 2026-12-19: also mq030_cyberpsycho (Woman) and sq012_assassin (Man) added to BODY_OVERRIDE (RedFalcon); data.lua deployed.

## Body is RedFalcon's column; Studio checked against the sheet (2026-12-19)
- RedFalcon fixed every Unknown body in the sheet. write_corp_sheet.py now keeps a filled body cell (like skin); the generated value only fills blanks. mq030_cyberpsycho override corrected to Man (RedFalcon: their earlier Woman was a mistake) - the sheet cell itself is theirs to change.
- GRS make_data takes body from the sheet; GRSpawnStudio/build/check_corp_vs_sheet.py: 745 rows vs 1,143 Studio entries, ALL MATCH. Deployed.
- 2026-12-19: RedFalcon merged the UnaffiliatedCorpo label into Generic (86 rows) / Civilian (22), filled 22 face_ids; a look_set cell accidentally blanked (Cyberpsycho special__cyberpsycho_ma_ma_pac_cvi_15) restored to special__cyberpsycho_ma. GRS regenerated, check ALL MATCH (745 rows / 1,167 entries), deployed.

## Base face ids accepted; Massive Man body (2026-12-19)
- RedFalcon: apart from helmeted looks, auto_base_face_id is taken as correct (spot checks agree; the old/young head meshes only differ by a few wrinkles, still a young face).
- RedFalcon added body "Massive Man" for the 4 corpo__arasaka_mm_massive looks (mm = its own body). Builders now default mm -> Massive Man (write_corp_sheet BODY + GRS make_data BODY). Studio's Body dropdown is data-driven, so it lists Massive Man: 13 Arasaka records. Check ALL MATCH, deployed.
