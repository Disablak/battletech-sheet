"""Convert MegaMek .mtf files into mechs.json.

Usage: python3 convert.py <path-to-mm-data>/data/mekfiles/meks [bv.tsv]
bv.tsv: "relative/path.mtf<TAB>BV" lines from BvDump.java (optional).
Data: MegaMek Data, CC BY-NC-SA 4.0 (non-commercial use only).
"""
import json, math, re, sys
from pathlib import Path

LOCS = {"Head": "HD", "Center Torso": "CT", "Left Torso": "LT", "Right Torso": "RT",
        "Left Arm": "LA", "Right Arm": "RA", "Left Leg": "LL", "Right Leg": "RL",
        "Front Left Leg": "FLL", "Front Right Leg": "FRL", "Rear Left Leg": "RLL", "Rear Right Leg": "RRL"}

RULES = {"1": "Introductory", "2": "Standard", "3": "Advanced", "4": "Experimental", "5": "Unofficial"}

# tonnage: (CT, side torso, arm, leg) internal structure; head is always 3
IS = {10: (4, 3, 1, 2), 15: (5, 4, 2, 3), 20: (6, 5, 3, 4), 25: (8, 6, 4, 6), 30: (10, 7, 5, 7),
      35: (11, 8, 6, 8), 40: (12, 10, 6, 10), 45: (14, 11, 7, 11), 50: (16, 12, 8, 12),
      55: (18, 13, 9, 13), 60: (20, 14, 10, 14), 65: (21, 15, 10, 15), 70: (22, 15, 11, 15),
      75: (23, 16, 12, 16), 80: (25, 17, 13, 17), 85: (27, 18, 14, 18), 90: (29, 19, 15, 19),
      95: (30, 20, 16, 20), 100: (31, 21, 17, 21)}


def internal(tons, quad):
    ct, st, arm, leg = IS[tons]
    s = {"HD": 3, "CT": ct, "LT": st, "RT": st}
    for k in (("FLL", "FRL", "RLL", "RRL") if quad else ("LL", "RL")):
        s[k] = leg  # quad front legs use leg values
    if not quad:
        s["LA"] = s["RA"] = arm
    return s


def shots(name):
    """Shots per ton. ponytail: regex heuristic, returns None for exotic ammo (user sets it in the app)."""
    n = name.upper()
    half = "HALF" in n
    tables = [
        (r"MML-(\d+) LRM", lambda x: 120 // x), (r"MML-(\d+) SRM", lambda x: 100 // x),
        (r"ATM-(\d+)", lambda x: {3: 20, 6: 10, 9: 7, 12: 5}.get(x)),
        (r"MRM-?\s?(\d+)", lambda x: 240 // x), (r"LRM-?\s?(\d+)", lambda x: 120 // x),
        (r"SRM-?\s?(\d+)", lambda x: {2: 50, 4: 25, 6: 15}.get(x)),
        (r"ASSAULT GAUSS RIFLE/(\d+)", lambda x: {20: 6, 30: 4, 40: 3}.get(x)),
        (r"(?:AC/?|LB )(\d+)", lambda x: {2: 45, 5: 20, 10: 10, 20: 5}.get(x)),
    ]
    v = None
    for rx, f in tables:
        m = re.search(rx, n)
        if m:
            v = f(int(m.group(1)))
            break
    else:
        for key, val in (("APGAUSS", 40), ("LIGHT GAUSS", 16), ("HEAVYGAUSS", 4), ("GAUSS", 8),
                         ("MG", 200), ("MACHINE GUN", 200), ("AMS", 12), ("PLASMA", 10)):
            if key in n.replace(" ", "") or key in n:
                v = val
                break
    return v // 2 if v and half else v


def parse(path):
    kv, slots, weapons, loc, in_weapons = {}, {}, [], None, False
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            loc, in_weapons = None, False
            continue
        if line.endswith(":") and line[:-1] in LOCS:
            loc = LOCS[line[:-1]]
            slots[loc] = []
            continue
        if loc:
            s = line.replace(" (OMNIPOD)", "")
            if s == "-Empty-":
                slots[loc].append("")
            elif "ammo" in s.lower():
                slots[loc].append({"n": s, "ammo": shots(s)})
            else:
                slots[loc].append(s)
            continue
        if in_weapons:
            weapons.append(line)
            continue
        k, _, v = line.partition(":")
        if k.lower() == "weapons":
            in_weapons = True
        kv[k.lower()] = v
    return kv, slots, weapons


def convert(kv, slots, weapons):
    cfg = kv.get("config", "")
    tons = int(kv.get("mass", 0))
    if not cfg.startswith(("Biped", "Quad")) or cfg.startswith("QuadVee") or tons not in IS:
        return None
    quad = cfg.startswith("Quad")
    armor = {k.split()[0]: int(re.sub(r"\D", "", v) or 0)
             for k, v in kv.items() if k.endswith(" armor") and k != "armor"}
    armor = {k.upper(): v for k, v in armor.items()}
    walk = int(kv.get("walk mp", 0))
    # trim trailing empty slots (6-slot locations are padded to 12 in the file)
    for k, v in slots.items():
        while v and v[-1] == "" and len(v) > 6:
            v.pop()
    return {
        "name": f'{kv.get("chassis", "")} {kv.get("model", "")}'.strip(),
        "tons": tons, "tech": kv.get("techbase", ""), "cfg": cfg, "year": kv.get("era", ""),
        "walk": walk, "run": math.ceil(walk * 1.5), "jump": int(kv.get("jump mp", 0)),
        "hs": kv.get("heat sinks", ""), "engine": kv.get("engine", ""),
        "rules": RULES.get(kv.get("rules level", ""), ""), "role": kv.get("role", "").replace("None", ""),
        "armor": armor, "is": internal(tons, quad), "slots": slots, "weapons": weapons,
    }


def main(src, bv_path=None):
    bv = dict(l.split("\t") for l in Path(bv_path).read_text().splitlines()) if bv_path else {}
    mechs = []
    for p in sorted(Path(src).rglob("*.mtf")):
        m = convert(*parse(p))
        if m:
            if str(p.relative_to(src)) in bv:
                m["bv"] = int(bv[str(p.relative_to(src))])
            mechs.append(m)
    mechs.sort(key=lambda m: m["name"])
    out = Path(__file__).with_name("mechs.json")
    out.write_text(json.dumps(mechs, separators=(",", ":"), ensure_ascii=False))
    print(f"{len(mechs)} mechs -> {out} ({out.stat().st_size // 1024} KB)")


def selftest():
    assert shots("IS Ammo SRM-6") == 15 and shots("Clan Streak SRM 4 Ammo") == 25
    assert shots("IS Ammo LRM-20") == 6
    assert shots("IS Ammo AC/20") == 5
    assert shots("IS LB 10-X AC Ammo") == 10
    assert shots("IS Ammo MG - Full") == 200 and shots("IS Machine Gun Ammo - Half") == 100
    assert shots("IS Gauss Ammo") == 8 and shots("IS Light Gauss Ammo") == 16
    assert shots("IS Ammo MML-5 LRM") == 24 and shots("IS Ammo MML-5 SRM") == 20
    assert internal(100, False)["CT"] == 31 and internal(50, True)["FLL"] == 12


if __name__ == "__main__":
    selftest()
    main(*sys.argv[1:3])
