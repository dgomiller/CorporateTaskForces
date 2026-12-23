"""Append another faction's character records to corp_records.csv (2026-12-18: NCPD, RedFalcon "can we put NCPD looks
and cars into our lists?"; cars were already in corp_vehicles.csv). Same columns and rules as the original 2026-12-16
corp survey: TweakDB affiliation -> reactionPreset/rarity -> kind; name prefix -> prefix_type/location; plain twin;
entity template. Run mark_fighters.py afterwards (has_weapon + excluded).

python -I add_faction_records.py <tweakdb_ep1.bin> <tdbnames dir> NCPD [more factions...]
<tdbnames dir> holds the survey's char_affiliation.json, char_templates.json, character_names.txt and the decompressed
TweakDB name list kark_8e79dc.bin (see memory reference-tweakdb-names-offline for how to rebuild them).
Existing rows are never changed; records already in the file are skipped.
"""
import csv, json, os, re, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TDB, NAMES, FACTIONS = sys.argv[1], Path(sys.argv[2]), set(sys.argv[3:])
sys.argv = ["x", TDB]
exec(open(HERE / "tweakdb_flats.py", encoding="utf-8").read())  # B, tid, block

allnames = set(m.group().decode() for m in re.finditer(rb"(ReactionPresets|NPCRarity)\.[A-Za-z0-9_]+",
                                                         open(NAMES / "kark_8e79dc.bin", "rb").read()))
lut = {tid(n): n for n in allnames}
T = block("TweakDBID", "Character.AldecaldosMale.affiliation", 8)
aff = json.load(open(NAMES / "char_affiliation.json"))
names = set(n[10:] for n in open(NAMES / "character_names.txt").read().split("\n"))
tmpl = {k[10:]: v[1] for k, v in json.load(open(NAMES / "char_templates.json")).items()}


def flat(rec, fl):
    v = T.get(tid(rec + "." + fl))
    return lut.get(struct.unpack("<Q", v)[0] & 0xFFFFFFFFFF, "?") if v else "-"


DIST = {'cpz': 'Corpo Plaza', 'dtn': 'Downtown', 'kab': 'Kabuki', 'lch': 'Little China', 'nid': 'Northside', 'jpn': 'Japantown',
        'nok': 'North Oak', 'hil': 'Charter Hill', 'gle': 'The Glen', 'arr': 'Arroyo', 'rcr': 'Rancho Coronado', 'cvi': 'Coastview',
        'wwd': 'West Wind Estate', 'wel': 'Wellsprings', 'vis': 'Vista del Rey', 'rey': 'Vista del Rey', 'spr': 'Heywood (spr)',
        'ich': 'Watson (ich)', 'awf': 'Arasaka Waterfront', 'se1': 'Badlands east (Sierra Sonora, Rocky Ridge)',
        'se5': 'Badlands south (Jackson Plains, Satwave)', 'se': 'Badlands south-east', 'ne': 'Badlands north-east',
        'ina': 'Badlands', 'dog': 'Dogtown', 'ep1': 'Dogtown (Phantom Liberty)'}
REG = {'cct': 'City Center', 'wat': 'Watson', 'wbr': 'Westbrook', 'hey': 'Heywood', 'std': 'Santo Domingo', 'pac': 'Pacifica',
       'bls': 'Badlands', 'ep1': 'Dogtown'}
# open-world (generic) record prefixes; corp ones from the 2026-12-16 survey + police ones
GENERIC = ('arasaka', 'militech', 'kangtao', 'trauma', 'security', 'generic', 'civilianguard', 'corpo', 'netwatch',
           'biotechnica', 'zetatech', 'ncpd', 'prevention', 'maxtac', 'police', 'policeman', 'policewoman')


def loc(tokens):
    for t in tokens:
        if t in DIST:
            return DIST[t]
    for t in tokens:
        if t in REG:
            return REG[t]
    return ''


def twin(s):
    t = s.split('_')
    for k in range(1, min(6, len(t))):
        r = '_'.join(t[k:])
        if r in names and r.split('_')[0].lower() in GENERIC:
            return r
    return ''


def classify(s):
    t = s.split('_'); p = t[0].lower()
    if p in GENERIC and 'test' not in s.lower():
        return 'generic', '', ''
    if p == 'sts': return 'street story (sts)', 'sts', loc(t[1:4])
    if p == 'mws': return 'mini-world story (mws)', 'mws', loc(t[1:3])
    if p == 'ma': return 'minor activity (ma)', 'ma', loc(t[1:4])
    if p == 'sa': return 'side activity (sa)', 'sa', loc(t[1:4])
    if p == 'ccl': return 'arena fight (ccl)', 'ccl', ''
    if re.fullmatch(r'(q|sq|mq)\d+', p): return 'quest (' + re.match(r'[a-z]+', p).group() + ')', p, ''
    if p == 'bls':
        sub = t[1]
        if sub == 'ina':
            return ('badlands gig' if len(t) > 2 and re.fullmatch(r'se\d|sw\d', t[2]) else 'badlands'), 'bls_' + '_'.join(t[1:3]), loc(t[1:3])
        if len(t) > 2 and t[2].isdigit(): return 'district gig', 'bls_' + sub, loc([sub])
        return 'district copy', 'bls_' + sub, loc([sub])
    if p in DIST or p == 'ina':
        if len(t) > 1 and t[1].isdigit(): return 'district gig', p, DIST.get(p, 'Badlands')
        return 'district copy', p, DIST.get(p, 'Badlands')
    if p in ('crouch', 'equip', 'precise', 'reload', 'gym', 'precision', 'npc', 'shoot', 'throw', 'ttk', 'street'):
        return 'test/dev record', p, ''
    return 'other', p, ''


path = HERE / "corp_records.csv"
rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
fields = list(rows[0].keys())
have = {r["record"] for r in rows}
added = []
for full, f in sorted(aff.items()):
    f = f.split(".", 1)[1]
    s = full[10:]
    if f not in FACTIONS or s in have:
        continue
    p = flat(full, "reactionPreset").split(".")[-1]
    kind = {"Ganger_Aggressive": "human fighter", "Mechanical_Aggressive": "mech/drone/android"}.get(p, "non-combat")
    if p == "Police_Aggressive":  # cops' own combat preset (corps use Ganger_Aggressive)
        robot = re.search(r"drone|mech|android|robot|wyvern|griffin|octant|bombus|chimera", (s + tmpl.get(s, "")).lower())
        kind = "mech/drone/android" if robot else "human fighter"
    pt, pre, l = classify(s)
    tw = twin(s) if pt != "generic" else ""
    if pt == "district copy" and not tw and s.endswith(("_easy", "_medium", "_hard")):
        tw = "(none: difficulty-named archetype)"
    added.append({"faction": f, "record": s, "kind": kind, "rarity": flat(full, "rarity").split(".")[-1], "reaction_preset": p,
                  "prefix_type": pt, "prefix": pre, "location": l, "plain_twin": tw,
                  "twin_same_template": ("yes" if tw and tmpl.get(s) == tmpl.get(tw) else ("no" if tw and not tw.startswith("(") else "")),
                  "generic": "yes" if pt == "generic" else "", "entity_template": tmpl.get(s, ""), "has_weapon": "", "excluded": ""})
with open(path, "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
    w.writeheader(); w.writerows(rows + added)
import collections
print(len(added), "rows added:", dict(collections.Counter((r["faction"], r["kind"]) for r in added)))
print(" prefix types:", collections.Counter(r["prefix_type"] for r in added).most_common())
print(" presets:", collections.Counter(r["reaction_preset"] for r in added).most_common(8))
