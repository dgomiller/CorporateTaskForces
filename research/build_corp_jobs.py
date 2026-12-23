"""Corp <-> job map: which quests, gigs, minor activities (incl. cyberpsycho sightings) involve which corp.

Inputs (extracted from the game with WolvenKit.CLI into C:\\TEMP\\ctf_jobs, then `convert serialize`):
  game/{base,ep1}/journal/cooked_journal.journal.json      quests, descriptions, objectives, phone, shards
  text/{base,ep1}/localization/en-us/onscreens/*.json.json  LocKey -> English
  subs/{base,ep1}/localization/en-us/subtitles/**.json.json dialogue lines (file name carries the job id)
  research/corp_records.csv                                 corp fighters, named after the job that spawns them

Output: research/corp_jobs.xlsx (one row per job + corp) and corp_jobs.csv.
Links: "fighters" = that corp's combat records are spawned by the job; "journal" = the corp is named in the job's
title/description/objectives/fixer texts/shards; "dialogue" = named in its spoken lines.
hurts_or_helps is RedFalcon's column (left blank).
"""
import csv, glob, json, os, re, sys, collections
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

SRC = r"C:\TEMP\ctf_jobs"
HERE = os.path.dirname(os.path.abspath(__file__))

CORPS = {  # display name -> regex (word-ish boundaries)
    "Arasaka": r"arasaka",
    "Militech": r"militech",
    "Kang Tao": r"kang\s*tao",
    "Biotechnica": r"biotechnica",
    "Zetatech": r"zetatech",
    "Petrochem": r"petrochem",
    "NetWatch": r"net\s*watch",
    "Trauma Team": r"trauma\s*team",
    # Kiroshi left out: nearly every hit is V's own optics ("tag him with Kiroshi"), not the company
    "Kendachi": r"kendachi",
    "NightCorp": r"night\s*corp",
    "Orbital Air": r"orbital\s*air",
    "SovOil": r"sovoil",
    "Dynalar": r"dynalar",
    "Midnight Arms": r"midnight\s*arms",
    "Tsunami": r"tsunami\s*(?:defense|arms)?",
    "Rocklin Augmentics": r"rocklin",
    "Delamain": r"delamain",
    "Zhirafa": r"zhirafa",
    "Kiroshi Opticals": None,  # folded into Kiroshi
    "Raven Microcybernetics": r"raven\s*micro",
    "Segotari": r"segotari",
    "Budget Arms": r"budget\s*arms",
    "Constitutional Arms": r"constitutional\s*arms",
    "Darra Polytechnic": r"darra",
    "Mahir Motors": r"mahir",
    "Brennan": r"brennan(?:\s+&|\s+and)?",
    "Ziggurat": r"ziggurat",
    "All Foods": r"all\s*foods",
    "SSI": r"\bssi\b",
    "Corpbud": r"corpbud",
}
CORPS = {k: re.compile(r"(?<![a-z])" + v, re.I) for k, v in CORPS.items() if v}

# corp_records.csv faction name -> display name
REC_CORP = {"KangTao": "Kang Tao", "TraumaTeam": "Trauma Team", "UnaffiliatedCorpo": "Unaffiliated corpo"}

JOB_RE = re.compile(r"^(sq_q\d{3}|q\d{3}|mq\d{3}|sq\d{3}|sts_ep1_\d+|sts_[a-z]{3}_[a-z]{3}(?:_se1)?_\d+|ma_[a-z]{3}_[a-z]{3}(?:_se1)?_\d+|"
                    r"ma_ep1_\d+|sa_ep1_\d+|mws_[a-z0-9]{2,4}_\d+|ina_\d+|jpn_\d+|ccl_[a-z_]+?(?=_enemy|_team|_hostile|$))", re.I)


def job_of(name):
    m = JOB_RE.match(name.lower())
    return m.group(1) if m else None


def short_forms(jid):
    """ma_wat_kab_08 -> also ma_kab_08 (subtitle/record files often drop the region segment)."""
    out = {jid}
    m = re.match(r"^(ma|sts)_([a-z]{3})_([a-z]{3})(_se1)?_(\d+)$", jid)
    if m:
        out.add(f"{m.group(1)}_{m.group(3)}_{m.group(5)}")
        out.add(f"{m.group(1)}_{m.group(3)}{m.group(4) or ''}_{m.group(5)}")
    return out


def load_loc():
    loc = {}
    for f in sorted(glob.glob(SRC + r"\text\*\localization\en-us\onscreens\onscreens*.json.json")):
        for e in json.load(open(f, encoding="utf-8"))["Data"]["RootChunk"]["root"]["Data"]["entries"]:
            loc[e["primaryKey"]] = e["femaleVariant"] or e["maleVariant"]
    return loc


def tr(loc, ls):
    if not isinstance(ls, dict):
        return ""
    v = ls.get("value") or ""
    if v.startswith("LocKey#"):
        return clean(loc.get(v[7:], ""))
    return "" if re.fullmatch(r"[a-z0-9_]+", v or "") else v


def walk_journal(loc):
    quests = {}   # jid -> dict(title,type,district,path)
    texts = collections.defaultdict(list)  # jid -> [(where, text)]
    contacts = collections.defaultdict(set)
    fields = ("title", "description", "text", "textContent", "subTitle", "content", "objective")
    pending = []  # (path, where, text) resolved to job after quest ids are known
    poi, shard = {}, {}  # jid -> (category, path); jid -> first shard title
    for f in [SRC + r"\game\base\journal\cooked_journal.journal.json", SRC + r"\game\ep1\journal\cooked_journal.journal.json"]:
        root = json.load(open(f, encoding="utf-8"))["Data"]["RootChunk"]["entry"]["Data"]

        def walk(n, path):
            d = n.get("Data", n)
            ty = d.get("$type", "")
            segs = path.strip("/").split("/")
            if ty == "gameJournalQuest" and segs and segs[0] == "quests" and segs[1] not in ("game_version_tracking", "templates", "meta"):
                jid = job_of(d["id"]) or d["id"].lower()
                quests.setdefault(jid, {"id": d["id"], "title": tr(loc, d.get("title")), "type": d.get("type", ""),
                                        "district": (d.get("districtID") or "").replace("Districts.", ""), "path": path})
            if ty == "gameJournalPointOfInterestMappin" and len(segs) > 1:
                jid = job_of(d["id"])
                if jid:
                    poi.setdefault(jid, (segs[1], path))
            if ty == "gameJournalOnscreen":
                jid = next((job_of(x) for x in segs if job_of(x)), None)
                t = tr(loc, d.get("title"))
                if jid and t:
                    shard.setdefault(jid, t)
            for k in fields:
                if k in d:
                    t = tr(loc, d[k])
                    if t:
                        pending.append((segs, ty.replace("gameJournal", ""), t))
            for c in d.get("entries", []) or []:
                walk(c, path + "/" + str(c.get("Data", c).get("id")))
        walk(root, "")
    # attach each text to the job named anywhere in its path
    for segs, where, t in pending:
        for i, s in enumerate(segs):
            jid = job_of(s)
            if jid:
                texts[jid].append((where, t))
                if segs[0] == "contacts":
                    contacts[jid].add(segs[1])
                break
    return quests, texts, contacts, poi, shard


KIROSHI_TAG = re.compile(r'<kiroshi\b[^>]*?\bt="([^"]*)"[^>]*/?>', re.I)


def clean(t):
    """Foreign-language lines carry a <kiroshi ... t="translation"/> tag (V's Kiroshi translator); keep only the text."""
    if not t:
        return ""
    t = KIROSHI_TAG.sub(lambda m: m.group(1), t)
    return re.sub(r"<[^>]+>", "", t)


def load_subs():
    subs = collections.defaultdict(list)
    for f in glob.glob(SRC + r"\subs\**\*.json.json", recursive=True):
        base = os.path.basename(f)[:-len(".json.json")]
        jid = job_of(base)
        if not jid:
            continue
        try:
            for e in json.load(open(f, encoding="utf-8"))["Data"]["RootChunk"]["root"]["Data"]["entries"]:
                t = clean(e.get("femaleVariant") or e.get("maleVariant"))
                if t:
                    subs[jid].append(t)
        except Exception as ex:
            print("skip", f, ex, file=sys.stderr)
    return subs


def load_records():
    recs = collections.defaultdict(lambda: collections.defaultdict(list))
    keep = {"quest (q)", "quest (mq)", "quest (sq)", "street story (sts)", "minor activity (ma)", "mini-world story (mws)",
            "district gig", "side activity (sa)", "arena fight (ccl)", "district encounter"}
    for r in csv.DictReader(open(os.path.join(HERE, "corp_records.csv"), encoding="utf-8-sig")):
        if r["prefix_type"] not in keep or r["kind"] == "non-combat":
            continue
        jid = job_of(r["record"])
        if jid:
            recs[jid][REC_CORP.get(r["faction"], r["faction"])].append(r["record"])
    return recs


def best_line(lines, rx):
    hits = [l for l in lines if rx.search(l)]
    if not hits:
        return ""
    hits.sort(key=lambda l: (len(l) > 260, -len(l) if len(l) <= 260 else len(l)))
    s = re.sub(r"\s+", " ", hits[0]).strip()
    if len(s) > 300:
        m = rx.search(s)
        a = max(0, m.start() - 140)
        s = ("..." if a else "") + s[a:a + 300] + "..."
    return s


def main(keywords=None, recs=None, out_dir=HERE, name="corp", group="corp", last=("Unaffiliated corpo",), extra_cols=None):
    """Shared by Other/gang_jobs/build_gang_jobs.py (gang version): keywords = {group: regex}, recs = {job: {group: [records]}}."""
    keywords = CORPS if keywords is None else keywords
    loc = load_loc()
    quests, texts, contacts, poi, shard = walk_journal(loc)
    subs = load_subs()
    recs = load_records() if recs is None else recs

    # fold short forms (ma_kab_08) onto the journal id (ma_wat_kab_08)
    alias = {}
    for jid in quests:
        for s in short_forms(jid):
            alias.setdefault(s, jid)
    def canon(j):
        return alias.get(j, j)
    for src in (texts, subs, contacts, recs, poi, shard):
        for j in list(src):
            c = canon(j)
            if c != j:
                v = src.pop(j)
                if isinstance(v, list):
                    src[c].extend(v)
                elif isinstance(v, set):
                    src[c] |= v
                elif not isinstance(v, dict):
                    src.setdefault(c, v)
                else:
                    for k, lst in v.items():
                        src[c][k].extend(lst)

    jobs = set(quests) | set(texts) | set(subs) | set(recs)
    rows = []
    for j in jobs:
        q = quests.get(j, {})
        jt = [t for _, t in texts.get(j, [])]
        title = q.get("title", "") or (("shard: " + shard[j]) if j in shard else "")
        corps = set(recs.get(j, {}))
        for c, rx in keywords.items():
            if any(rx.search(t) for t in jt) or any(rx.search(t) for t in subs.get(j, [])):
                corps.add(c)
        for c in sorted(corps):
            rx = keywords.get(c)
            fighters = recs.get(j, {}).get(c, [])
            nj = sum(1 for t in jt if rx and rx.search(t))
            ns = sum(1 for t in subs.get(j, []) if rx and rx.search(t))
            link = [x for x, ok in (("fighters", fighters), ("journal", nj), ("dialogue", ns)) if ok]
            ev = (best_line(jt, rx) or best_line(subs.get(j, []), rx)) if rx else ""
            rows.append({
                "job_id": q.get("id", j),
                "name": title,
                "journal_type": q.get("type", "") or ({"minor_activities": "map activity (NCPD scanner etc.)",
                                                       "minor_quests": "map point (minor quest)"}.get(poi[j][0], "map point: " + poi[j][0]) if j in poi else "") or {"mws": "mini-world story (no journal entry)", "ina": "district gig (no journal entry)",
                                                      "jpn": "district gig (no journal entry)", "ccl": "arena fight"}.get(j.split("_")[0], ""),
                "cyberpsycho": "yes" if re.search(r"cyberpsycho", title, re.I) or "psycho" in j else "",
                "district": q.get("district", ""),
                "contact": ", ".join(sorted(contacts.get(j, set()))),
                group: c,
                "link": " + ".join(link),
                "fighter_records": len(fighters),
                "journal_mentions": nj,
                "dialogue_mentions": ns,
                "hurts_or_helps": "",
                "evidence": ev,
                "fighter_examples": ", ".join(sorted(fighters)[:4]),
                "journal_path": q.get("path", "") or (poi[j][1] if j in poi else ""),
            })
            if extra_cols:
                rows[-1].update(extra_cols(c, jt, subs.get(j, [])))
    order = {"MainQuest": 0, "SideQuest": 1, "MinorQuest": 2, "StreetStory": 3, "Contract": 4}
    rows.sort(key=lambda r: (r[group] in last, r[group], order.get(r["journal_type"], 9), r["job_id"]))

    hdr = list(rows[0].keys())
    with open(os.path.join(out_dir, name + "_jobs.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, hdr); w.writeheader(); w.writerows(rows)

    wb = openpyxl.Workbook(); ws = wb.active; ws.title = name + "_jobs"
    ws.append(hdr)
    for r in rows:
        ws.append([r[h] for h in hdr])
    widths = {"job_id": 22, "name": 34, "journal_type": 14, "cyberpsycho": 7, "district": 14, "contact": 14, group: 16,
              "link": 24, "fighter_records": 8, "journal_mentions": 8, "dialogue_mentions": 8, "hurts_or_helps": 14,
              "evidence": 90, "fighter_examples": 50, "journal_path": 60}
    for i, h in enumerate(hdr, 1):
        ws.column_dimensions[get_column_letter(i)].width = widths.get(h, 14)
        c = ws.cell(1, i); c.font = Font(bold=True); c.alignment = Alignment(wrap_text=True, vertical="top")
    yellow = PatternFill("solid", fgColor="FFF2CC")
    hi = hdr.index("hurts_or_helps") + 1
    for rr in range(2, ws.max_row + 1):
        ws.cell(rr, hi).fill = yellow
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = ws.dimensions
    wb.save(os.path.join(out_dir, name + "_jobs.xlsx"))

    jobs_with = {r["job_id"] for r in rows}
    print(f"{len(quests)} journal quests, {len(jobs_with)} jobs linked to a {group}, {len(rows)} job+{group} rows")
    print(collections.Counter(r[group] for r in rows).most_common())
    print("cyberpsycho rows:", sum(1 for r in rows if r["cyberpsycho"]),
          "jobs:", len({r["job_id"] for r in rows if r["cyberpsycho"]}))


if __name__ == "__main__":
    main()
