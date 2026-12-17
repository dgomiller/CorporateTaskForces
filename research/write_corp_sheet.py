"""Write corp_appearances.xlsx from build_corp_looks.py's output, laid out like Other/gang_looks/roster_appearances.xlsx.

Sheets:
  corp_appearances  one row per look set (template) + look. chrome_level / promotionlevel / face_id / notes are
                    RedFalcon's and are kept on a re-run (matched by look_set + appearance); everything else is redone.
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
        if r["kind"] != "non-combat" and r["entity_template"].endswith(".ent")]
USER = ["chrome_level", "promotionlevel", "face_id", "notes"]

# keep RedFalcon's columns from an earlier run
kept = {}
if XLSX.is_file():
    shutil.copyfile(XLSX, HERE / "backups" / "corp_appearances.prev.xlsx")
    ws = openpyxl.load_workbook(XLSX)["corp_appearances"]
    hdr = [c.value for c in ws[1]]
    for row in ws.iter_rows(min_row=2, values_only=True):
        d = dict(zip(hdr, row))
        kept[(d.get("look_set"), d.get("appearance"))] = {h: d.get(h) for h in USER}

FACTION_WORDS = [("Arasaka", r"arasaka"), ("Militech", r"militech"), ("KangTao", r"kang_?tao"),
                 ("TraumaTeam", r"trauma"), ("NetWatch", r"netwatch"), ("Biotechnica", r"biotech"),
                 ("Zetatech", r"zetatech")]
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
BODY = {"ma": "Man", "mah": "Man", "mm": "Man", "mb": "Big man", "mba": "Big man", "wa": "Woman", "wb": "Big woman",
        "wba": "Big woman"}
BODY_RE = r"(?:^|_)(mba|wba|mah|mm|mb|wb|ma|wa)(?:_|$)"
BODY_OVERRIDE = {"oda": "Man", "cyberninja_oda": "Man"}   # template stem -> body (RedFalcon: "oda is ma")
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


def look_faction(look, t):
    for f, pat in FACTION_WORDS:
        if re.search(pat, look, re.I):
            return f
    fs = t_factions(t)
    return fs[0] if len(fs) == 1 else "Shared"


def pick_record(t):
    rs = sorted(by_t[t], key=lambda r: (TYPE_ORDER.index(r["prefix_type"]) if r["prefix_type"] in TYPE_ORDER else 99,
                                        r["record"]))
    return rs[0] if rs else None


# looks per template, and render identity (.app + entry) per look name
looks_by_t = collections.defaultdict(list)
for k, p in parts.items():
    looks_by_t[p["template"]].append(p)
render = collections.defaultdict(dict)        # look name -> {template: (app, app_name)}
for p in parts.values():
    render[p["look"]][p["template"]] = (p["app"], p["app_name"])

names = {t: {p["look"] for p in looks_by_t[t]} for t in looks_by_t}


def canon_key(t):
    """Which of two identical sets is the main one: open-world entity templates first, then more looks, then more generic records, then more records,
    then the plain (non-ep1-prefixed) open-world name."""
    rs = by_t[t]
    return ("\\characters\\entities\\" not in t, -len(names.get(t, ())), -sum(1 for r in rs if r["prefix_type"] == "generic"), -len(rs), setname(t))


same_as = {}
for t in looks_by_t:
    best = None
    for o in looks_by_t:
        if o == t or not names[t] or not names[t] <= names[o]:
            continue
        if all(render[n][t] == render[n][o] for n in names[t]) and canon_key(o) < canon_key(t):
            if best is None or canon_key(o) < canon_key(best):
                best = o
    if best:
        same_as[t] = best
for t in list(same_as):             # follow chains to the final main set
    seen = {t}
    while same_as[t] in same_as and same_as[t] not in seen:
        seen.add(same_as[t])
        same_as[t] = same_as[same_as[t]]

# faces (head + skin): grouped per faction for the summary; ids are numbered across all corps below
rows = []
for t in sorted(looks_by_t):
    for p in sorted(looks_by_t[t], key=lambda p: p["look"]):
        rows.append((t, p, look_faction(p["look"], t)))
per_f = collections.defaultdict(set)
for t, p, f in rows:
    k = faces.get(t + "|" + p["look"])
    if k:
        per_f[f].add(k)
# One numbering across all corps (2026-12-16): per-faction ids clashed on templates mixing factions (A48 was two people
# on gang__ep1_civilianguard_ma), and GR Spawn Studio's face filter works per template. An id = one head + skin.
all_faces = sorted({k for ks in per_f.values() for k in ks})
fid = {(f, k): f"A{n}" for n, k in enumerate(all_faces, start=1) for f in per_f}
fcount = collections.Counter(faces[t + "|" + p["look"]] for t, p, f in rows if (t + "|" + p["look"]) in faces)


def chrome(p, head):
    seen = set()
    for _, path, _ in p["parts"]:
        f = str(path).split("\\")[-1].lower()
        if "cyberware" in str(path).lower() and not f.startswith(head.lower()) and f not in seen:
            seen.add(f)
    return len(seen)


def review_of(t, p):
    """Whole set identical to a main set -> 'duplicate of'; else this look renders the same on a better set -> 'same
    look as on'. Either way RedFalcon fills levels on the main row only."""
    if t in same_as:
        return "duplicate of " + setname(same_as[t])
    better = [o for o in render[p["look"]] if o != t and render[p["look"]][o] == (p["app"], p["app_name"])
              and canon_key(o) < canon_key(t)]
    if better:
        o = min(better, key=canon_key)
        return "same look as on " + setname(same_as.get(o, o))
    return ""


wb = openpyxl.Workbook()
ws = wb.active
ws.title = "corp_appearances"
H = ["faction", "appearance", "look_set", "body", "find_in_studio", "records_that_can_wear_it", *USER, "auto_face_id",
     "head_mesh", "skin", "same_face_looks", "cyberware_parts", "name_also_on", "renders_same_there", "review", "template_path"]
ws.append(H)
order = ["Arasaka", "Militech", "KangTao", "UnaffiliatedCorpo", "TraumaTeam", "NetWatch", "Zetatech", "Biotechnica",
         "Shared"]
rows.sort(key=lambda x: (order.index(x[2]) if x[2] in order else 99, setname(x[0]), x[1]["look"]))
for t, p, f in rows:
    ls = setname(t)
    k = faces.get(t + "|" + p["look"])
    others = [o for o in render[p["look"]] if o != t]
    same = ["yes" if render[p["look"]][o] == (p["app"], p["app_name"]) else "no" for o in others]
    rec = pick_record(t)
    u = kept.get((ls, p["look"]), {})
    ws.append([f, p["look"], ls, body_of(p["look"], t),
               f"Corp record > {rec['faction']} > {rec['record']}" if rec else "", len(by_t[t]),
               *[u.get(h) for h in USER],
               fid.get((f, k), "") if k else "", k[0] if k else "", k[1] if k else "",
               fcount.get(k, "") if k else "", chrome(p, k[0]) if k else "",
               ", ".join(setname(o) for o in others), ", ".join(same),
               review_of(t, p), t])
tab = Table(displayName="CorpLooks", ref=f"A1:{openpyxl.utils.get_column_letter(len(H))}{ws.max_row}")
tab.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
ws.add_table(tab)
ws.freeze_panes = "C2"

# LookSets
ws2 = wb.create_sheet("LookSets")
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
                sum(1 for r in rs if r["prefix_type"] == "generic"), "; ".join(shares), setname(same_as[t]) if t in same_as else "",
                ", ".join(sorted(r["record"] for r in rs)[:6]) + (" ..." if len(rs) > 6 else "")])

ws3 = wb.create_sheet("Records")
ws3.append(["faction", "record", "body", "kind", "rarity", "prefix_type", "location", "plain_twin", "look_set", "template_path"])
for r in sorted(recs, key=lambda r: (r["faction"], r["record"])):
    ws3.append([r["faction"], r["record"], body_of(r["record"], r["entity_template"], r["kind"]), r["kind"], r["rarity"], r["prefix_type"], r["location"], r["plain_twin"],
                setname(r["entity_template"]), r["entity_template"]])
for w in (ws2, ws3):
    w.auto_filter.ref = w.dimensions
    w.freeze_panes = "B2"
for w in wb.worksheets:
    for col in w.columns:
        n = max(len(str(c.value or "")) for c in col[:200])
        w.column_dimensions[col[0].column_letter].width = min(max(10, n + 2), 60)
wb.save(XLSX)
print(f"{len(rows)} looks on {len(looks_by_t)} sets, {sum(1 for t, p, f in rows if (t + '|' + p['look']) in faces)} "
      f"with a face; kept user columns on {sum(1 for t, p, f in rows if (setname(t), p['look']) in kept)} -> {XLSX.name}")
for f in order:
    if per_f.get(f):
        print(f"   {f:18} {sum(1 for x in rows if x[2] == f):4} looks  {len(per_f[f]):4} faces")
