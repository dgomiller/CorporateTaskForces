"""Export every corp / security-force vehicle record from TweakDB, offline -> corp_vehicles.csv.

python -I export_corp_vehicles.py <tweakdb_ep1.bin> <tweakdbstr kark.bin> <depot paths kark.bin>
  kark files: decompressed from WolvenKit.Common.dll (memory: reference-tweakdb-names-offline);
  tweakdbstr = the record-name list (4th KARK), depot paths = the archive path list (KARK at 0x646a3c).

Owner comes from the record name or its .ent body template (the TweakDB affiliation flat is Unaffiliated on almost
every vehicle, so it's useless). "Militech" in a model name (hellhound, behemoth, basilisk, manticore) is only
the maker: such rows count as Militech-owned only when nothing else claims them, flagged maker_only.
"""
import collections, csv, re, struct, sys, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
TDB, NAMES, PATHS = sys.argv[1:4]
sys.argv = ["x", TDB]
exec(open(HERE / "tweakdb_flats.py", encoding="utf-8").read())  # B, fnv, tid, block, block_any

K = open(NAMES, "rb").read()
vnames = set(m.decode() for m in re.findall(rb"Vehicle\.[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*", K))
fnames = set(m.decode() for m in re.findall(rb"Factions\.[A-Za-z0-9_]+", K))
del K
P = open(PATHS, "rb").read()
paths = {fnv(p): p for p in set(m.decode() for m in re.findall(rb"(?:base|ep1)\\[!-~]*?\.ent", P))}
del P

T = block("TweakDBID", "Character.AldecaldosMale.affiliation", 8)
R = block_any("Vehicle.v_standard25_villefort_columbus_arasaka.entityTemplatePath", 8)
idname = {tid(n): n for n in vnames | fnames}


def ref(r, f):
    v = T.get(tid(r + "." + f))
    if v is None:
        return ""
    x = struct.unpack("<Q", v)[0] & 0xFFFFFFFFFF
    return idname.get(x, hex(x) if x else "")


def tmpl(r):
    v = R.get(tid(r + ".entityTemplatePath"))
    return paths.get(struct.unpack("<Q", v)[0], "?") if v else ""


OWNERS = [  # first match wins; checked on record name, then template path
    ("TraumaTeam", r"trauma"),
    ("NetWatch", r"netwatch"),
    ("KangTao", r"kang_?tao"),
    ("Arasaka", r"arasaka"),
    ("Zetatech", r"zetatech"),
    ("Biotechnica", r"biotech"),
    ("Petrochem", r"petrochem"),
    ("Barghest", r"kurtz|barghest"),
    ("MaxTac", r"max_?tac"),
    ("NCPD", r"police|ncpd|sheriff|border_patrol|border_ncpd|_prevention"),
    ("Militech", r"militech_(?!hellhound|behemoth|basilisk|manticore)|(?:hellhound|behemoth|basilisk|manticore)_militech"
                 r"|q114_militech|emperor_militech|_militech_heat"),
    ("Corpo (no corp)", r"corpo"),
]
MAKER_ONLY = r"militech"

recs = sorted({n.rsplit(".", 1)[0] for n in vnames if n.endswith(".entityTemplatePath") and n.count(".") == 2})
rows = []
for r in recs:
    short = r.split(".", 1)[1]
    if re.search(r"_inline\d+$|DriveModelData|^VehicleDriveModel", short):
        continue
    if tid(r + ".entityTemplatePath") not in R:
        continue
    t = tmpl(r)
    owner, by, maker_only = "", "", ""
    for o, pat in OWNERS:
        if re.search(pat, short, re.I):
            owner, by = o, "name"
            break
    if not owner:
        for o, pat in OWNERS:
            if re.search(pat, t.split("\\")[-1], re.I):
                owner, by = o, "template"
                break
    if not owner and re.search(MAKER_ONLY, short + " " + t, re.I):
        owner, by, maker_only = "Militech", "maker", "yes"
    if not owner:
        continue
    typ = ref(r, "type").replace("Vehicle.", "")
    low = short.lower()
    if re.search(r"(^|_)av(_|$|\d)|heli|manticore|valgus|atlus|surveyor|octant", low) or "\\av\\" in t.lower():
        kind = "AV"
    elif "drone" in low:
        kind = "Drone"
    elif typ == "Panzer":
        kind = "Tank"
    else:
        kind = typ or "?"
    m = re.match(r"(q\d+|sq\d+|mq\d+|sts|mws|ma|cs_savable|hackable|ep1_hackable|ncpd|wasteland|border_patrol|kurtz|max_tac)_",
                 low)
    if m and m.group(1) in ("cs_savable",):
        use = "cutscene/savable copy"
    elif m and "hackable" in m.group(1):
        use = "quickhack target copy"
    elif m and re.match(r"(q|sq|mq)\d", m.group(1)):
        use = "quest " + m.group(1)
    elif m and m.group(1) in ("sts", "mws", "ma"):
        use = {"sts": "street story", "mws": "mini-world story", "ma": "minor activity"}[m.group(1)]
    elif re.search(r"heat_\d|_prevention|^ncpd_|^wasteland_|^border_patrol_", low):
        use = "police/heat response"
    elif low.endswith("_player") or "_player_" in low:
        use = "player-owned"
    elif "courier" in low:
        use = "courier job"
    elif "test" in low or "toy" in low:
        use = "test/prop"
    else:
        use = "generic"
    rows.append({"owner": owner, "owner_from": by, "maker_only": maker_only, "record": r, "kind": kind, "use": use,
                 "manufacturer": ref(r, "manufacturer").replace("Vehicle.", ""),
                 "model": ref(r, "model").replace("Vehicle.", "").replace("Turbo", ""),  # Turbo = unset placeholder
                 "affiliation_flat": ref(r, "affiliation").replace("Factions.", ""),
                 "entity_template": t})

order = [o for o, _ in OWNERS]
rows.sort(key=lambda x: (order.index(x["owner"]), x["maker_only"], x["use"] != "generic", x["kind"], x["record"]))
out = HERE / "corp_vehicles.csv"
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows ->", out.name)
c = collections.Counter((x["owner"] + (" (maker only)" if x["maker_only"] else ""), x["kind"]) for x in rows)
for k, n in sorted(c.items(), key=lambda kv: (order.index(kv[0][0].split(" (maker")[0]), kv[0][1])):
    print(f"  {k[0]:24} {k[1]:6} {n}")
