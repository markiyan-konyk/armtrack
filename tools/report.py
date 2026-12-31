"""What is really in a folder of pictures, counted from its answers.jsonl. Every number about the pictures that gets published comes from here.

  python tools/report.py pictures > pictures/report.md"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

folder = Path(sys.argv[1])
rows = [json.loads(line) for file in sorted(folder.glob("answers*.jsonl")) for line in open(file)]
names = [r["picture"] for r in rows]
thrown = [json.loads(line) for line in open(folder / "thrown.jsonl")] if (folder / "thrown.jsonl").exists() else []


def shares(title, values):
    count = Counter(values)
    print(f"\n**{title}** ({sum(count.values())})\n")
    for k, n in count.most_common():
        print(f"- {k}: {n} ({100 * n / len(values):.0f}%)")


def spread(title, values, unit=""):
    v = np.percentile(np.array(values, float), [0, 5, 50, 95, 100])
    print(f"| {title} | " + " | ".join(f"{x:.3g}{unit}" for x in v) + " |")


print(f"# What is in {folder.name}\n\n{len(rows)} pictures, {len(names) - len(set(names))} doubles. {len(thrown)} more were drawn and thrown away: {dict(Counter(t['why'] for t in thrown))}.")
if (folder / "about.jsonl").exists():
    for line in open(folder / "about.jsonl"):
        print("\n`" + line.strip() + "`")
s = [r["scene"] for r in rows]
shares("Places", [x["place"] for x in s])
shares("Tables", [x["table"].split(":")[0] for x in s if x.get("table")] or ["none"])
shares("Floors", [x["floor"].split(":")[0] for x in s if x.get("floor")] or ["none"])
shares("Backgrounds of simple pictures", [x["background"] for x in s if x.get("background")] or ["none"])
shares("Rugs and mats under the arm", [x.get("rug") or x.get("mat") or "none" for x in s])
patterned = [any(v and v != "plain" for v in (x.get("rug"), x.get("mat"), x.get("paper"))) or "patterned" in str(x.get("table")) + str(x.get("floor")) for x in s]
shares("A pattern somewhere", ["yes" if p else "no" for p in patterned])
shares("Light", [x["lights"]["mood"] for x in s if x.get("lights")] or ["none"])
shares("Main light", [x["lights"]["main"]["name"] for x in s if x.get("lights") and x["lights"].get("main", {}).get("name")] or ["none"])
shares("Things around it", [t for x in s for t in x.get("things", []) + x.get("furniture", []) + x.get("screens", [])] or ["none"])
print("\n| | lowest | 5% | middle | 95% | highest |\n|---|---|---|---|---|---|")
for k, unit in (("around", "°"), ("up", "°"), ("distance", " m")):
    spread(f"camera, {k}", [r["camera"][k] for r in rows], unit)
spread("square around the arm", [r["crop"][2] for r in rows], " px")
spread("points seen, of 36", [sum(r["visible"]) for r in rows])
for j, name in enumerate(("base", "shoulder", "elbow", "forearm", "wrist", "tool", "gripper")):
    spread(name, [np.degrees(r["joints"][j]) for r in rows], "°")
if "arm" in s[0]:
    spread("grey of the arm", [x["arm"]["grey"] for x in s])
spread("mess of the cables", [x["cables"]["mess"] for x in s])
main = [(r, r["scene"]["lights"]["main"]) for r in rows if r["scene"].get("lights", {}).get("main")]
if main:
    spread("main light, up", [m["up"] for _, m in main], "°")
    spread("main light, to the side of the camera", [abs((m["around"] - r["camera"]["around"] + 180) % 360 - 180) for r, m in main], "°")
for k in rows[0].get("webcam", {}):
    spread(f"webcam, {k}", [r["webcam"].get(k, np.nan) for r in rows])
