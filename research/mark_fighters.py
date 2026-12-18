"""Add has_weapon + excluded columns to corp_records.csv (2026-12-16).

RedFalcon: remove from GR Spawn Studio and the look sheet everything that isn't a real fighter, except gig / story
workers and technicians (kept, "I may have a use for them"). excluded = the reason, blank = keep. Both
write_corp_sheet.py and GRSpawnStudio/build/make_data.py skip rows with a reason.

python -I mark_fighters.py <tweakdb_ep1.bin>     (has_weapon = the record's primaryEquipment is set)
"""
import csv, re, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TDB = sys.argv[1]
sys.argv = ["x", TDB]
exec(open(HERE / "tweakdb_flats.py", encoding="utf-8").read())  # B, tid, block
T = block("TweakDBID", "Character.AldecaldosMale.affiliation", 8)


def has_weapon(rec):
    v = T.get(tid("Character." + rec + ".primaryEquipment"))
    return "yes" if v and struct.unpack("<Q", v)[0] & 0xFFFFFFFFFF else "no"


def reason(r):
    n, w = r["record"].lower(), r["has_weapon"]
    if r["kind"] == "non-combat":
        return ""                                    # already out (not a combat record)
    if r["prefix_type"].startswith("test") or "test" in n:
        return "test/dev record"
    if re.match(r"ma_corpo_.*_base$", n):
        return "dev weapon dummy (spawns nothing)"
    if "_base" in n and w == "no":
        return "base parent record (no weapon)"
    if "civilianguard" in n:
        return "civilian guard (armed worker)"
    if "smasher" in n or "main_boss" in n or n == "cyberninja_oda":
        return "story boss"
    if "friendly" in n or "follower" in n:
        return "friendly to V"
    if "shopping" in n:
        return "shopping android (no weapon)"
    if "hologram" in n:
        return "hologram"
    if w == "no":
        return "no weapon"
    return ""


path = HERE / "corp_records.csv"
rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
fields = [f for f in rows[0] if f not in ("has_weapon", "excluded")] + ["has_weapon", "excluded"]
for r in rows:
    r["has_weapon"] = has_weapon(r["record"])
    r["excluded"] = reason(r)
with open(path, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
import collections
c = collections.Counter(r["excluded"] for r in rows if r["kind"] != "non-combat")
print({k or "(kept)": v for k, v in c.items()})
