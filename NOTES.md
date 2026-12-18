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
