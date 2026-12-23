"""Write corp_appearances.xlsx from build_corp_looks.py's output, laid out like Other/gang_looks/roster_appearances.xlsx.

Sheets:
  corp_appearances  one row per FACTION + look set (template) + look (RedFalcon 2026-12-16: "each faction needs its
                    own sets of records", checked one faction at a time): faction = the faction of the records that
                    use the template, so a template shared by three corps gets three blocks. Every column the script
                    doesn't generate is RedFalcon's (chrome_level, promotionlevel, face_id, notes, Duplicate, any
                    added later): kept on a re-run by faction + look_set + appearance, along with his column order,
                    widths and frozen pane.
  LookSets          one row per template: factions, body, looks, records, which other sets share look names and
                    whether those render the same (same .app entry) -> same_as.
  Records           every corp combat record -> its look set.
python -I write_corp_sheet.py
"""
import collections, csv, json, re, shutil
from pathlib import Path
import openpyxl
from openpyxl.worksheet.table import Table, TableStyleInfo

HERE = Path(__file__).resolve().parent
XLSX = HERE / "corp_appearances.xlsx"
parts = json.load(open(HERE / "faces" / "looks_parts.json", encoding="utf-8"))
faces = {k: tuple(v) for k, v in json.load(open(HERE / "faces" / "face_keys.json", encoding="utf-8")).items()}
recs = [r for r in csv.DictReader(open(HERE / "corp_records.csv", encoding="utf-8-sig"))
        if r["kind"] != "non-combat" and r["entity_template"].endswith(".ent") and not r.get("excluded")]
# Cyberpsycho sighting NPCs (add_psycho_records.py, 2026-12-18): every row, combat or not
if (HERE / "psycho_records.csv").is_file():
    recs += [r for r in csv.DictReader(open(HERE / "psycho_records.csv", encoding="utf-8-sig")) if r["entity_template"].endswith(".ent")]
# Hand-added records (extra_records.csv, 2026-12-19): e.g. the N54 news Trauma Team pilot/paramedic AMM lists
# (Unaffiliated + NoReaction in TweakDB, so the corp survey never saw them). Every row, combat or not.
if (HERE / "extra_records.csv").is_file():
    recs += [r for r in csv.DictReader(open(HERE / "extra_records.csv", encoding="utf-8-sig")) if r["entity_template"].endswith(".ent")]
# Factions the mod treats as another (RedFalcon 2026-12-17: "Biotechnica is guarded by Militech ... treat them as a
# part of Militech"). Keep in step with GRSpawnStudio/build/make_data.py FACTION_AS. The Records sheet keeps the
# TweakDB faction in tweakdb_faction.
FACTION_AS = {"Biotechnica": "Militech"}
for r in recs:
    r["tweakdb_faction"] = r["faction"]
    r["faction"] = FACTION_AS.get(r["faction"], r["faction"])
# excluded (mark_fighters.py): test/dev, base parents, civilian guards, story bosses, friendly, holograms... (2026-12-16)
USER = ["chrome_level", "promotionlevel", "face_id", "notes"]

GEN = ["faction", "appearance", "look_set", "body", "find_in_studio", "find_in_studio2", "records_that_can_wear_it", "auto_face_id",
       "head_mesh", "base_head", "auto_base_face_id", "skin", "same_face_looks", "cyberware_parts", "name_also_on", "renders_same_there", "review",
       "template_path"]                    # generated columns; everything else in the sheet is RedFalcon's
# 2026-12-17: RedFalcon split find_in_studio into find_in_studio (the record's faction = which faction block the row
# belongs to) and find_in_studio2 (the record). `faction` is HIS label from then on (Civilian, Generic, NCPD... per
# row): written once from the record faction, then kept. Rows are matched by record faction + look_set + appearance.

# Rows RedFalcon ruled out (Duplicate = yes, or "Do Not Use..." in notes) are dropped from the sheet for good
# (2026-12-16): recorded in sheet_removed.csv so a re-run doesn't bring them back.
REMOVED_CSV = HERE / "sheet_removed.csv"
removed = {}                            # (record faction, look_set, appearance) -> reason
if REMOVED_CSV.is_file():
    for r in csv.DictReader(open(REMOVED_CSV, encoding="utf-8-sig")):
        f_ = r.get("record_faction") or r.get("faction")
        removed[(FACTION_AS.get(f_, f_), r["look_set"], r["appearance"])] = r["reason"]


def record_faction(d):
    """The faction block a sheet row belongs to: find_in_studio (split layout) or 'Corp record > F > rec' (older)."""
    v = str(d.get("find_in_studio") or "").strip()
    if ">" in v:
        bits = [b.strip() for b in v.split(">")]
        v = bits[1] if len(bits) > 2 else bits[0]
    v = v or str(d.get("faction") or "").strip()
    return FACTION_AS.get(v, v)


def ruled_out(d):
    if str(d.get("Duplicate") or "").strip().lower() == "yes":
        return "Duplicate = yes"
    if re.search(r"do\s*n.?t\s*use", str(d.get("notes") or ""), re.I):
        return str(d.get("notes")).strip()
    return ""


# keep RedFalcon's columns (values, order, widths, frozen pane) from an earlier run
kept, label, old_hdr, old_width, old_freeze, merged_out = {}, {}, [], {}, None, {}
oldskin, oldbody = {}, {}
if XLSX.is_file():
    shutil.copyfile(XLSX, HERE / "backups" / "corp_appearances.prev.xlsx")
    ws = openpyxl.load_workbook(XLSX)["corp_appearances"]
    old_hdr = [c.value for c in ws[1] if c.value]
    old_width = {c.value: ws.column_dimensions[c.column_letter].width for c in ws[1] if c.value}
    old_freeze = ws.freeze_panes
    USER = [h for h in old_hdr if h not in GEN] or USER
    for row in ws.iter_rows(min_row=2, values_only=True):
        d = dict(zip(old_hdr, row))
        key = (record_faction(d), d.get("look_set"), d.get("appearance"))
        why = ruled_out(d)
        if why:
            raw = str(d.get("find_in_studio") or "").strip()
            if raw in FACTION_AS:       # a merged faction's row: its host faction's own row decides (see below)
                merged_out[key] = why
            else:
                removed.setdefault(key, why)
            continue
        f_ = str(d.get("faction") or "").strip()
        label[key] = FACTION_AS.get(f_, f_) or key[0]
        # skin (2026-12-18): RedFalcon replaced every "default" by hand (N/A for full helmets), so a filled skin
        # cell is theirs from now on; the generated value only fills blank cells
        if d.get("skin") not in (None, ""):
            oldskin[key] = d.get("skin")
        # body (2026-12-19): RedFalcon fixed every Unknown body by hand, so a filled body cell is theirs too
        if d.get("body") not in (None, "", "Unknown"):
            oldbody[key] = d.get("body")
        vals = {h: d.get(h) for h in USER}
        if any(v not in (None, "") for v in vals.values()):
            kept[key] = vals

TYPE_ORDER = ["generic", "district copy", "district gig", "district encounter", "sts", "ma", "mws", "sa", "ccl", "q",
              "sq", "mq", "other", "test/dev"]


def setname(t):
    return t.split("\\")[-1].rsplit(".", 1)[0]


by_t = collections.defaultdict(list)
for r in recs:
    by_t[r["entity_template"]].append(r)


# Body, same rules as GR Spawn Studio's Body dropdown (GRSpawnStudio/build/make_data.py corp_body; keep the two in
# step): manual override, robot template / record, then the body code in the look or record name, then the template
# name, then the most common code among the template's looks.
BODY = {"ma": "Man", "mah": "Man", "mm": "Massive Man", "mb": "Big man", "mba": "Big man", "wa": "Woman", "wb": "Big woman",
        "wba": "Big woman"}
BODY_RE = r"(?:^|_)(mba|wba|mah|mm|mb|wb|ma|wa)(?:_|$)"
BODY_OVERRIDE = {"oda": "Man", "cyberninja_oda": "Man",   # template stem -> body (RedFalcon: "oda is ma")
                 # RedFalcon 2026-12-19: bodies they set in the sheet for these Trauma Team sets
                 "q101_militech_pilot": "Man", "sq024_tt": "Woman", "trauma_team_paramedic": "Man", "trauma_team_pilot": "Woman",
                 "mq030_cyberpsycho": "Man", "sq012_assassin": "Man"}
look_body = collections.defaultdict(collections.Counter)
for r in csv.DictReader(open(HERE / "corp_template_looks.csv", encoding="utf-8-sig")):
    m = re.search(BODY_RE, r["appearance"])
    if m:
        look_body[r["entity_template"]][BODY[m.group(1)]] += 1


def body_of(name, tmpl, kind=""):
    stem = setname(tmpl)
    if stem in BODY_OVERRIDE:
        return BODY_OVERRIDE[stem]
    if kind.startswith("mech") or re.search(r"mch_|mech|drone|android|droid", stem) or \
            (not kind and by_t[tmpl] and all(r["kind"].startswith("mech") for r in by_t[tmpl])):
        return "Robot"
    for s_ in (name, stem):
        m = re.search(BODY_RE, s_)
        if m:
            return BODY[m.group(1)]
    return look_body[tmpl].most_common(1)[0][0] if look_body[tmpl] else "Unknown"


def t_factions(t):
    return sorted({r["faction"] for r in by_t[t]})


def f_recs(t, f):
    return [r for r in by_t.get(t, []) if r["faction"] == f]


def pick_record(t, f):
    """Example record for find_in_studio: always one of the row's faction; generic before copies / gigs / quests."""
    rs = sorted(f_recs(t, f), key=lambda r: (TYPE_ORDER.index(r["prefix_type"]) if r["prefix_type"] in TYPE_ORDER
                                             else 99, r["record"]))
    return rs[0] if rs else None


# looks per template, and render identity (.app + entry) per look name
looks_by_t = collections.defaultdict(list)
for k, p in parts.items():
    if p["template"] in by_t:          # templates whose records were all excluded drop out
        looks_by_t[p["template"]].append(p)
render = collections.defaultdict(dict)        # look name -> {template: (app, app_name)}
for p in parts.values():
    if p["template"] in looks_by_t:    # kept templates only (excluded ones must not show up as "also on")
        render[p["look"]][p["template"]] = (p["app"], p["app_name"])

names = {t: {p["look"] for p in looks_by_t[t]} for t in looks_by_t}


def canon_key(t, f):
    """Which of two identical sets is the faction's main one: open-world entity templates first, then more looks,
    then more generic records, then more records, then the name."""
    rs = f_recs(t, f)
    return ("\\characters\\entities\\" not in t, -len(names.get(t, ())),
            -sum(1 for r in rs if r["prefix_type"] == "generic"), -len(rs), setname(t))


# duplicates are judged inside one faction: only templates that faction's records use count
same_as = collections.defaultdict(dict)        # faction -> {template: main template}
for f in {r["faction"] for r in recs}:
    ts = [t for t in looks_by_t if f_recs(t, f)]
    for t in ts:
        best = None
        for o in ts:
            if o == t or not names[t] or not names[t] <= names[o]:
                continue
            if all(render[n][t] == render[n][o] for n in names[t]) and canon_key(o, f) < canon_key(t, f):
                if best is None or canon_key(o, f) < canon_key(best, f):
                    best = o
        if best:
            same_as[f][t] = best
    for t in list(same_as[f]):         # follow chains to the final main set
        seen = {t}
        while same_as[f][t] in same_as[f] and same_as[f][t] not in seen:
            seen.add(same_as[f][t])
            same_as[f][t] = same_as[f][same_as[f][t]]

# rows: one per faction using the template x look. Faces (head + skin) grouped per faction for the summary; ids are
# numbered across all corps below
rows = []
for t in sorted(looks_by_t):
    for f in t_factions(t):
        for p in sorted(looks_by_t[t], key=lambda p: p["look"]):
            rows.append((t, p, f))
# 2026-12-18 (RedFalcon: "generate from my skin colors"): a face = head mesh + RedFalcon's skin where they filled one
# (helmet / n/a = one value: no skin shows), else the generated skin. SKIN_SAID = skins they gave in chat, for every
# row of that look.
SKIN_SAID = {"special__cyberpsycho_ma_ma_wat_nid_03": "01_ca_pale"}


def norm_skin(v):
    v = str(v).strip()
    return "n/a" if v.lower() in ("n/a", "na", "helmet", "none") else v


def user_skin(t, p, f):
    return SKIN_SAID.get(p["look"]) or oldskin.get((f, setname(t), p["look"]))


def fkey(t, p, f):
    k = faces.get(t + "|" + p["look"])
    if not k:
        return None
    u = user_skin(t, p, f)
    return (k[0], norm_skin(u)) if u else tuple(k)


per_f = collections.defaultdict(set)
for t, p, f in rows:
    k = fkey(t, p, f)
    if k:
        per_f[f].add(k)
# One numbering across all corps (2026-12-16): per-faction ids clashed on templates mixing factions (A48 was two people
# on gang__ep1_civilianguard_ma), and GR Spawn Studio's face filter works per template. An id = one head + skin.
all_faces = sorted({k for ks in per_f.values() for k in ks})
# Stable numbers (2026-12-18): faces/auto_ids.json remembers "head|skin" -> A number and "base head|skin" -> B number, so
# a rebuild (new looks, a skin RedFalcon changed) doesn't renumber the faces already seen; new faces get the next number.
# Seeded from the sheet as it was before the user-skin change (seed_auto_ids in NOTES).
ID_FILE = HERE / "faces" / "auto_ids.json"
ids = json.load(open(ID_FILE, encoding="utf-8")) if ID_FILE.is_file() else {"A": {}, "B": {}}


def stable(kind, key):
    m = ids[kind]
    if key not in m:
        m[key] = max(m.values(), default=0) + 1
    return f"{kind}{m[key]}"


fid = {(f, k): stable("A", k[0] + "|" + k[1]) for k in all_faces for f in per_f}
# Base head (2026-12-16, RedFalcon via ACM): a head .mesh sits in a folder named for the base head shape
# (...\h0_001_ma_c__basehead\h0_001_ma_c__cyberware2.mesh); the meshes in one folder look like sub-forms (cyberware
# variants) of that one head. auto_base_face_id = base head folder + skin, numbered B1.. across all corps, to compare
# with auto_face_id (head mesh + skin).
def base_head(p):
    h = p.get("head") or ""
    return h.split("\\")[-2] if h.count("\\") >= 1 else ""


all_base = sorted({(base_head(p), fkey(t, p, f)[1]) for t, p, f in rows
                   if fkey(t, p, f) and base_head(p)})
bid = {k: stable("B", k[0] + "|" + k[1]) for k in all_base}
json.dump(ids, open(ID_FILE, "w", encoding="utf-8"), indent=0, sort_keys=True)
for key, why in merged_out.items():     # e.g. Biotechnica's copy of a Militech look marked "Do Not Use - Militech"
    if key not in label:
        removed.setdefault(key, why)
shown = label                           # (record faction, look_set, look) -> RedFalcon's faction label
n_all = len(rows)
rows = [x for x in rows if (x[2], setname(x[0]), x[1]["look"]) not in removed]     # ids above stay stable
# Cyberpsycho records list the looks AMM gives each NPC (psycho_records.csv amm_looks, 2026-12-18): on those templates
# the Cyberpsycho block keeps only those looks (a shared template otherwise brings dozens of unrelated ones)
amm_ok = collections.defaultdict(set)
for r in recs:
    if r.get("amm_looks"):
        amm_ok[(r["entity_template"], r["faction"])].update(r["amm_looks"].split(";"))
rows = [x for x in rows if (x[0], x[2]) not in amm_ok or x[1]["look"] in amm_ok[(x[0], x[2])]
        or re.search(r"psycho|cyberjunk", x[1]["look"], re.I)]      # a psycho look stays even if AMM skips it
fcount = collections.Counter(fkey(t, p, f) for t, p, f in rows if fkey(t, p, f))


def chrome(p, head):
    seen = set()
    for _, path, _ in p["parts"]:
        f = str(path).split("\\")[-1].lower()
        if "cyberware" in str(path).lower() and not f.startswith(head.lower()) and f not in seen:
            seen.add(f)
    return len(seen)


def review_of(t, p, f):
    """Within the row's faction: whole set identical to a main set -> 'duplicate of'; else this look renders the same
    on a better set of the same faction -> 'same look as on'. Either way levels go on the main row only."""
    if t in same_as[f]:
        return "duplicate of " + setname(same_as[f][t])
    better = [o for o in render[p["look"]] if o != t and f_recs(o, f)
              and render[p["look"]][o] == (p["app"], p["app_name"]) and canon_key(o, f) < canon_key(t, f)]
    if better:
        o = min(better, key=lambda o: canon_key(o, f))
        return "same look as on " + setname(same_as[f].get(o, o))
    return ""


# 2026-12-18: update RedFalcon's workbook in place so his own extra sheets (e.g. the Look Style pivot "Sheet1") survive;
# only the three generated sheets are replaced, at the same positions.
GEN_SHEETS = ("corp_appearances", "LookSets", "Records")
if XLSX.is_file():
    wb = openpyxl.load_workbook(XLSX)
    pos = {n: wb.sheetnames.index(n) for n in GEN_SHEETS if n in wb.sheetnames}
    for n in pos:
        del wb[n]
    ws = wb.create_sheet("corp_appearances", pos.get("corp_appearances", 0))
else:
    pos = {}
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "corp_appearances"
# column order: RedFalcon's existing order, generated columns he doesn't have yet appended (user columns default
# after records_that_can_wear_it on a first run)
if old_hdr:
    H = [h for h in old_hdr if h in GEN or h in USER]
    for i, h in enumerate(GEN):        # a new generated column goes right after the one before it in GEN
        if h not in H:
            prev = [g for g in GEN[:i] if g in H]
            H.insert(H.index(prev[-1]) + 1 if prev else len(H), h)
else:
    H = GEN[:6] + USER + GEN[6:]
ws.append(H)
order = ["Arasaka", "Militech", "KangTao", "UnaffiliatedCorpo", "TraumaTeam", "NetWatch", "Zetatech"]


def lab(x):
    return shown.get((x[2], setname(x[0]), x[1]["look"]), x[2])


rows.sort(key=lambda x: (order.index(lab(x)) if lab(x) in order else 99, lab(x), x[2], setname(x[0]), x[1]["look"]))
for t, p, f in rows:
    ls = setname(t)
    k = fkey(t, p, f)
    others = [o for o in render[p["look"]] if o != t and f_recs(o, f)]      # same faction only
    same = ["yes" if render[p["look"]][o] == (p["app"], p["app_name"]) else "no" for o in others]
    rec = pick_record(t, f)
    u = kept.get((f, ls, p["look"])) or {}
    gen = {"faction": shown.get((f, ls, p["look"]), f), "appearance": p["look"], "look_set": ls, "body": oldbody.get((f, ls, p["look"])) or body_of(p["look"], t),
           "find_in_studio": f, "find_in_studio2": rec["record"] if rec else "",
           "records_that_can_wear_it": len(f_recs(t, f)),
           "auto_face_id": fid.get((f, k), "") if k else "", "head_mesh": k[0] if k else "",
           "base_head": base_head(p) if k else "",
           "auto_base_face_id": bid.get((base_head(p), k[1]), "") if k else "",
           "skin": user_skin(t, p, f) or (k[1] if k else ""), "same_face_looks": fcount.get(k, "") if k else "",
           "cyberware_parts": chrome(p, k[0]) if k else "", "name_also_on": ", ".join(setname(o) for o in others),
           "renders_same_there": ", ".join(same), "review": review_of(t, p, f), "template_path": t}
    ws.append([gen[h] if h in gen else u.get(h) for h in H])
tab = Table(displayName="CorpLooks", ref=f"A1:{openpyxl.utils.get_column_letter(len(H))}{ws.max_row}")
tab.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
ws.add_table(tab)
ws.freeze_panes = old_freeze or "C2"

# LookSets
ws2 = wb.create_sheet("LookSets", pos.get("LookSets"))
ws2.append(["look_set", "factions", "body", "template_path", "looks", "looks_with_face", "records", "generic_records",
            "shares_names_with", "same_as", "example_records"])
for t in sorted(set(by_t) | set(looks_by_t), key=lambda t: (t_factions(t), setname(t))):
    shares = []
    for o in looks_by_t:
        if o == t:
            continue
        common = names.get(t, set()) & names[o]
        if common:
            ident = sum(1 for n in common if render[n][t] == render[n][o])
            shares.append(f"{setname(o)} ({len(common)}, {ident} same)")
    rs = by_t[t]
    ws2.append([setname(t), ", ".join(t_factions(t)), body_of("", t), t, len(names.get(t, ())),
                sum(1 for p in looks_by_t[t] if (t + "|" + p["look"]) in faces), len(rs),
                sum(1 for r in rs if r["prefix_type"] == "generic"), "; ".join(shares),
                "; ".join(f"{f}: {setname(same_as[f][t])}" for f in t_factions(t) if t in same_as[f]),
                ", ".join(sorted(r["record"] for r in rs)[:6]) + (" ..." if len(rs) > 6 else "")])

ws3 = wb.create_sheet("Records", pos.get("Records"))
ws3.append(["faction", "tweakdb_faction", "record", "body", "kind", "rarity", "prefix_type", "location", "plain_twin", "look_set", "template_path"])
for r in sorted(recs, key=lambda r: (r["faction"], r["record"])):
    ws3.append([r["faction"], r["tweakdb_faction"], r["record"], body_of(r["record"], r["entity_template"], r["kind"]), r["kind"], r["rarity"], r["prefix_type"], r["location"], r["plain_twin"],
                setname(r["entity_template"]), r["entity_template"]])
for w in (ws2, ws3):
    w.auto_filter.ref = w.dimensions
    w.freeze_panes = "B2"
for w in (ws, ws2, ws3):
    for col in w.columns:
        if w is ws and old_width.get(col[0].value):
            w.column_dimensions[col[0].column_letter].width = old_width[col[0].value]
            continue
        n = max(len(str(c.value or "")) for c in col[:200])
        w.column_dimensions[col[0].column_letter].width = min(max(10, n + 2), 60)
# his pivots read the look sheet: point them at its new size and refresh when Excel opens the file
last = f"A1:{openpyxl.utils.get_column_letter(len(H))}{ws.max_row}"
for w in wb.worksheets:
    for pt in getattr(w, "_pivots", []):
        src = pt.cache.cacheSource.worksheetSource if pt.cache.cacheSource else None
        if src is not None and src.sheet == "corp_appearances" and src.ref:
            src.ref = last
        pt.cache.refreshOnLoad = True
wb.save(XLSX)
with open(REMOVED_CSV, "w", newline="", encoding="utf-8-sig") as fh:
    w_ = csv.writer(fh)
    w_.writerow(["record_faction", "look_set", "appearance", "reason"])
    for (f, ls, a), why in sorted(removed.items(), key=lambda x: tuple(str(v) for v in x[0])):
        w_.writerow([f, ls, a, why])
print(f"{n_all - len(rows)} ruled-out rows left out ({len(removed)} in {REMOVED_CSV.name}); "
      f"{len(all_faces)} faces (head mesh + skin) -> {len(all_base)} base faces (base head + skin)")
print(f"{len(rows)} looks on {len(looks_by_t)} sets, {sum(1 for t, p, f in rows if (t + '|' + p['look']) in faces)} "
      f"with a face; user columns {USER}: {len(kept)} filled rows kept, "
      f"{sum(1 for k, v in label.items() if v != k[0])} relabelled -> "
      f"{XLSX.name}")
for f in order:
    if per_f.get(f):
        print(f"   {f:18} {sum(1 for x in rows if x[2] == f):4} looks  {len(per_f[f]):4} faces")
