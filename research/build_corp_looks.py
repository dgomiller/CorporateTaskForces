"""Corp look data, the same way as the gang roster sheet (Working/GRSpawnStudio/build/faces/step1..8):
templates -> looks -> .app parts -> real head mesh + skin (compared by materials) = face.
Keyed by template|look from the start (gang pitfall: one look name on two templates can render differently).

Reads corp_records.csv (combat rows only). Read-only on the game (WolvenKit CLI extract/serialize into C:\\TEMP).
Writes faces/*.json (intermediate). corp_appearances.xlsx is written by write_corp_sheet.py.

python -I build_corp_looks.py            (all stages; extracted files are cached and skipped)
"""
import csv, hashlib, json, os, re, subprocess
from pathlib import Path

CLI = r"H:\OneDrive\Coding\CYBERPUNK MODS\Tools\WolvenKit.Console-10.0.0-beta.1\WolvenKit.CLI.exe"
GAME = r"H:\SteamLibrary\steamapps\common\Cyberpunk 2077\archive\pc"
HERE = Path(__file__).resolve().parent
OUT = HERE / "faces"
OUT.mkdir(exist_ok=True)
EXT = Path(r"H:\TEMP\ctf_faces_ext")   # moved off C: 2026-12-18 (C: was full); outside OneDrive


def v(x):
    if isinstance(x, dict):
        if "$value" in x:
            return x["$value"]
        if "DepotPath" in x:
            return v(x["DepotPath"])
    return x


def extract(paths, label):
    need = sorted({p for p in paths if p and not (EXT / p).is_file()})
    if need:
        names = sorted({p.split("\\")[-1] for p in need})
        for i in range(0, len(names), 150):
            regex = "(" + "|".join(re.escape(n) for n in names[i:i + 150]) + ")$"
            for sub in ("content", "ep1"):
                p = subprocess.run([CLI, "extract", GAME + "\\" + sub, "-o", str(EXT), "-r", regex],
                                   capture_output=True, text=True, errors="replace")
                if p.returncode:
                    print("  extract exit", p.returncode, sub, (p.stderr or p.stdout or "")[-300:])
    have = [p for p in paths if p and (EXT / p).is_file()]
    for p in have:
        if not (EXT / (p + ".json")).is_file():
            r = subprocess.run([CLI, "convert", "serialize", str(EXT / p)], capture_output=True, text=True,
                               errors="replace")
            if r.returncode:
                print("  serialize failed", p)
    ok = [p for p in have if (EXT / (p + ".json")).is_file()]
    miss = sorted(set(p for p in paths if p) - set(ok))
    print(f"{label}: {len(ok)} of {len(set(p for p in paths if p))} ready", ("missing: " + ", ".join(miss[:6])) if miss else "")
    return set(ok)


def load(p):
    return json.load(open(EXT / (p + ".json"), encoding="utf-8"))["Data"]["RootChunk"]


# 1. templates
rows = [r for r in csv.DictReader(open(HERE / "corp_records.csv", encoding="utf-8-sig"))
        if r["kind"] != "non-combat" and r["entity_template"].endswith(".ent")]
# Cyberpsycho sighting NPCs (add_psycho_records.py, 2026-12-18): every row, combat or not
if (HERE / "psycho_records.csv").is_file():
    rows += [r for r in csv.DictReader(open(HERE / "psycho_records.csv", encoding="utf-8-sig")) if r["entity_template"].endswith(".ent")]
# Hand-added records (extra_records.csv, 2026-12-19): e.g. the N54 news Trauma Team pilot/paramedic AMM lists
# (Unaffiliated + NoReaction in TweakDB, so the corp survey never saw them). Every row, combat or not.
if (HERE / "extra_records.csv").is_file():
    rows += [r for r in csv.DictReader(open(HERE / "extra_records.csv", encoding="utf-8-sig")) if r["entity_template"].endswith(".ent")]
templates = sorted({r["entity_template"] for r in rows})
ok_t = extract(templates, "templates")

# 2. looks -> .app
looks = []
for t in templates:
    if t not in ok_t:
        continue
    for a in load(t).get("appearances") or []:
        looks.append([t, v(a["name"]), v(a["appearanceResource"]), v(a["appearanceName"])])
apps_ok = extract(sorted({l[2] for l in looks if l[2]}), "apps")

# 3. head per template|look
apps = {}


def app_index(path):
    if path not in apps:
        apps[path] = {v(a["Data"]["name"]): a["Data"] for a in load(path).get("appearances") or []}
    return apps[path]


def own_parts(a):
    out = []
    for c in a.get("components") or []:
        mesh = v(c.get("mesh")) if isinstance(c.get("mesh"), dict) else None
        app = v(c.get("meshAppearance")) if isinstance(c.get("meshAppearance"), dict) else None
        if mesh:
            out.append((c.get("$type"), v(c.get("name")), mesh, app))
    return out


def chain(app_path, name):
    out, seen = [], set()
    while name and name not in seen and len(out) < 4:
        seen.add(name)
        a = app_index(app_path).get(name)
        if a is None:
            break
        out.append(own_parts(a))
        name = v(a.get("parentAppearance")) if isinstance(a.get("parentAppearance"), dict) else None
    return out


def stem(p):
    return str(p[2]).split("\\")[-1].rsplit(".", 1)[0].lower()


def is_head(p):
    bits = str(p[2]).lower().split("\\")
    return len(bits) >= 2 and stem(p).startswith("h0_") and bits[-2].startswith("h0_") and "_dec_" not in stem(p)


def real_head(levels):
    heads = [p for lvl in levels for p in lvl if is_head(p)]
    stems = {stem(p) for p in heads}
    heads = [p for p in heads if not any(stem(p) != s and stem(p).startswith(s + "_") for s in stems)]
    # 2026-12-18: a chrome / visor / scar add-on piece in an h0_ folder isn't the face (h0_133_..._cyberware_neck beat
    # the real h0_134_ma_a__arasaka_agent; h0_001_ma_c__cyberware2 beat cyberhead2). Rank: no add-on word first, then
    # a named skin (add-ons only have "default"), then not a basehead, then the original order.
    addon = re.compile(r"cyberware|visor|scars|neck|_dec|tattoo|makeup")
    if not heads:
        return None
    return sorted(heads, key=lambda p: (bool(addon.search(stem(p))), (p[3] or "default") == "default",
                                        "basehead" in p[2].lower(), heads.index(p)))[0]


parts = {}
for t, look, app_path, app_name in looks:
    key = t + "|" + look
    rec = {"template": t, "look": look, "app": app_path or "", "app_name": app_name or "", "head": "", "skin": "",
           "parts": []}
    if app_path in apps_ok:
        levels = chain(app_path, app_name)
        h = real_head(levels)
        rec["head"] = h[2] if h else ""
        rec["skin"] = (h[3] or "default") if h else ""
        rec["parts"] = [[p[1], p[2], p[3]] for lvl in levels for p in lvl]
    parts[key] = rec
json.dump(parts, open(OUT / "looks_parts.json", "w", encoding="utf-8"), indent=0)
heads = sorted({r["head"] for r in parts.values() if r["head"]})
print(len(parts), "looks,", sum(1 for r in parts.values() if r["head"]), "with a head,", len(heads), "head meshes")

# 4. skins by materials
heads_ok = extract(heads, "heads")


def sig(mat):
    return hashlib.md5(json.dumps(mat, sort_keys=True).encode()).hexdigest()[:10]


skins = {}
for h in heads_ok:
    rc = load(h)
    local = ((rc.get("localMaterialBuffer") or {}).get("materials")) or []
    external = rc.get("externalMaterials") or []
    by_name = {}
    for e in rc.get("materialEntries") or []:
        idx = e.get("index", 0)
        if e.get("isLocalInstance", True):
            m = local[idx] if idx < len(local) else None
            by_name[v(e.get("name"))] = sig(m.get("Data", m) if isinstance(m, dict) else m)
        else:
            by_name[v(e.get("name"))] = "ext:" + str(v(external[idx]) if idx < len(external) else idx)
    out = {}
    for a in rc.get("appearances") or []:
        d = a.get("Data", a)
        out[v(d.get("name"))] = "|".join(by_name.get(v(m), "?" + str(v(m))) for m in d.get("chunkMaterials") or [])
    skins[h] = out
json.dump(skins, open(OUT / "skins.json", "w", encoding="utf-8"), indent=0)


def skin_name(head, skin):
    s = skins.get(head, {})
    g = s.get(skin)
    if g is None:
        return skin or "default"
    names = sorted(n for n, x in s.items() if x == g and n != "default")
    return names[0] if names else skin


faces = {k: [r["head"].split("\\")[-1].rsplit(".", 1)[0], skin_name(r["head"], r["skin"])]
         for k, r in parts.items() if r["head"]}
json.dump(faces, open(OUT / "face_keys.json", "w", encoding="utf-8"), indent=0)
print(len(faces), "looks with a face,", len({tuple(x) for x in faces.values()}), "distinct faces")
