"""Cyberpsycho sighting NPCs for the look sheet (2026-12-18, RedFalcon: "add all the cyberpsycho mission appearances to
the spreadsheet that arent already there ... catagorize them all as Cyberpsycho and i will sort them out. Theres some
good bounty hunter looks in there").

2026-12-18 later: "i wanted all the actual cyberpsycho related appearances, not just corpo related ones. Also dogtown
has cyberjunkies" -> also the sighting psychos already filed under a corp/NCPD, every other cyberpsycho record
(Psychofan's Anna Nox, Rose Horrigan, Peter Horvath, mq030) and Phantom Liberty's cyberjunkies (cbj_ep1_*).
amm_looks = the looks AMM's database lists for that NPC; write_corp_sheet.py keeps only those in the Cyberpsycho block of
that template.

Writes psycho_records.csv (same columns as corp_records.csv, faction = "Cyberpsycho"). It is a SEPARATE file so
GR Spawn Studio's make_data.py (which reads corp_records.csv) is not affected. build_corp_looks.py and
write_corp_sheet.py read it too and take every row in it, combat or not (victims, bystanders, the psychos).

Kept out:
  - the non-psycho sighting records already in corp_records.csv (Demons of War's cop, Discount Doc's enforcer);
  - holograms, placeholders and records with no template;
  - records on shared open-world templates (gang__ep1_tyger_ma, gang__ep1_android_ma, citizen__homeless_man,
    corpo/gang_civilianguard, service__municipial): those templates hold dozens of unrelated looks.

python -I add_psycho_records.py <tweakdb_ep1.bin> <tdbnames dir> <AMM db.sqlite3>
"""
import csv, json, re, sqlite3, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TDB, NAMES, AMM = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
sys.argv = ["x", TDB]
exec(open(HERE / "tweakdb_flats.py", encoding="utf-8").read())  # B, tid, block

# the 17 sightings (journal title "Cyberpsycho Sighting: ...", 14 typed CyberPsycho + 3 typed Contract)
JOBS = {"ma_bls_ina_se1_07": "The Wasteland", "ma_bls_ina_se1_08": "House on a Hill", "ma_bls_ina_se1_22": "Second Chances",
        "ma_cct_dtn_03": "On Deaf Ears", "ma_cct_dtn_07": "Phantom of Night City", "ma_hey_spr_04": "Seaside Cafe",
        "ma_hey_spr_06": "Letter of the Law", "ma_pac_cvi_08": "Smoke on the Water", "ma_pac_cvi_15": "Lex Talionis",
        "ma_std_arr_06": "Under the Bridge", "ma_std_rcr_11": "Discount Doc", "ma_wat_kab_02": "Demons of War",
        "ma_wat_kab_08": "Lt. Mower", "ma_wat_lch_06": "Ticket to the Major Leagues",
        "ma_wat_nid_03": "Where the Bodies Hit the Floor", "ma_wat_nid_15": "Bloody Ritual", "ma_wat_nid_22": "Six Feet Under"}
SHARED = re.compile(r"\\(gang__ep1_tyger_ma|gang__ep1_android_ma|citizen__homeless_man|corpo_civilianguard_wa|"
                    r"gang_civilianguard_ma|service__municipial_ma|citizen_ep1_scrapper_ma|citizen_ep1_scrapper_wa)\.ent$")
# outside the 17 sightings (name doesn't say "psycho" for sq012_assassin = Peter Horvath, "Psycho" in AMM)
EXTRA = {"mq030_cyberpsycho": "mq030 (minor quest)", "sts_wat_nid_01_cyberpsycho": "sts_hey_gle_03 Gig: Psychofan (Anna Nox)",
         "rcr_05_cyberpsycho": "sts_std_rcr_05 street story (Rose Horrigan)", "sq012_assassin": "sq012 (Peter Horvath, psycho)"}
NOT_PSYCHO = {"ma_wat_kab_02_ncpd", "ma_std_rcr_11_enforcer"}
amm = sqlite3.connect(AMM)


def amm_looks(rec):
    return ";".join(r[0] for r in amm.execute("select a.app_name from appearances a join entities e on "
                                              "e.entity_id = a.entity_id where e.entity_path = ?", (rec,)))


def job(rec):
    r = rec.lower()
    for j in JOBS:
        m = re.match(r"(ma)_([a-z]{3})_([a-z]{3})(_se1)?_(\d+)$", j)
        forms = {j, f"ma_{m.group(3)}_{m.group(5)}", f"ma_{m.group(3)}{m.group(4) or ''}_{m.group(5)}"}
        if any(r.startswith(f + "_") for f in forms):
            return j
    return None


allnames = set(m.group().decode() for m in re.finditer(rb"(ReactionPresets|NPCRarity)\.[A-Za-z0-9_]+",
                                                         open(NAMES / "kark_8e79dc.bin", "rb").read()))
lut = {tid(n): n for n in allnames}
T = block("TweakDBID", "Character.AldecaldosMale.affiliation", 8)


def flat(rec, fl):
    v = T.get(tid(rec + "." + fl))
    return lut.get(struct.unpack("<Q", v)[0] & 0xFFFFFFFFFF, "?") if v else "-"


def has_weapon(rec):
    v = T.get(tid(rec + ".primaryEquipment"))
    return "yes" if v and struct.unpack("<Q", v)[0] & 0xFFFFFFFFFF else "no"


aff = json.load(open(NAMES / "char_affiliation.json"))
tmpl = {k: (v[1] if isinstance(v, list) else v) for k, v in json.load(open(NAMES / "char_templates.json")).items()}
corp = list(csv.DictReader(open(HERE / "corp_records.csv", encoding="utf-8-sig")))
fields, have = list(corp[0].keys()), {r["record"] for r in corp}
DIST = {"cpz": "Corpo Plaza", "dtn": "Downtown", "kab": "Kabuki", "lch": "Little China", "nid": "Northside",
        "spr": "Wellsprings", "cvi": "Coastview", "arr": "Arroyo", "rcr": "Rancho Coronado", "ina": "Badlands"}
out, skipped = [], []
for full, t in sorted(tmpl.items()):
    s = full[10:]
    j = job(s)
    if s.startswith("cbj_ep1_") and s != "cbj_ep1_cyberjunkie_base":
        where = "cbj_ep1 Cyberjunkie (Dogtown, Phantom Liberty)"
    elif s in EXTRA:
        where = EXTRA[s]
    elif j:
        where = f"{j} Cyberpsycho Sighting: {JOBS[j]}"
    else:
        continue
    if not t.endswith(".ent") or "\\vehicles\\" in t or "inline" in s:
        continue
    if s in NOT_PSYCHO:
        skipped.append((s, "not a psycho, already in corp_records.csv")); continue
    if SHARED.search(t):
        skipped.append((s, "shared open-world template " + t.split("\\")[-1])); continue
    p = flat(full, "reactionPreset").split(".")[-1]
    kind = {"Ganger_Aggressive": "human fighter", "Mechanical_Aggressive": "mech/drone/android",
            "Police_Aggressive": "human fighter"}.get(p, "non-combat")
    out.append({"faction": "Cyberpsycho", "record": s, "kind": kind, "rarity": flat(full, "rarity").split(".")[-1],
                "reaction_preset": p, "prefix_type": "minor activity (ma)" if j else "other", "prefix": "ma" if j else s.split("_")[0],
                "location": DIST.get(j.split("_")[2], "") if j else ("Dogtown" if s.startswith("cbj") else ""), "plain_twin": "", "twin_same_template": "", "generic": "",
                "entity_template": t, "has_weapon": has_weapon(full),
                "excluded": "", "tweakdb_affiliation": aff.get(full, "-").split(".")[-1],
                "sighting": where, "amm_looks": amm_looks(full)})
with open(HERE / "psycho_records.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=fields + ["tweakdb_affiliation", "sighting", "amm_looks"])
    w.writeheader(); w.writerows(out)
print(len(out), "records,", len({r["entity_template"] for r in out}), "templates ->", "psycho_records.csv")
for r in out:
    print(f"  {r['record']:36} {r['kind']:14} {r['tweakdb_affiliation']:13} {r['entity_template'].split(chr(92))[-1]:40} amm {len(r['amm_looks'].split(';')) if r['amm_looks'] else 0}")
print("skipped:")
for s, why in skipped:
    print("  ", s, "-", why)
