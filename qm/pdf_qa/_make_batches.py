"""Teilt vision_worklist.json in Batches V1..V6 (eigene Datei je Vision-Agent)."""
import json
import os

w = json.load(open("out/vision_worklist.json"))
ki = {"qm_handbuch", "gewaltschutzkonzept", "verfahrensanweisung_sop",
      "datenschutzkonzept", "risikomanagement_konzept"}
base = lambda n: n.split("__", 1)[1]
reports = ("1a__readiness_report", "1b__readiness_report", "1a__mappe_deckblatt",
           "1b__mappe_deckblatt", "1a__mappe_checkliste", "1b__mappe_checkliste")

b1 = [a for a in w if a["artifact"] in reports]
b2 = [a for a in w if base(a["artifact"]) in ki]
b3 = [a for a in w if a["watermark"]]
covered = {a["artifact"] for a in b1 + b2 + b3}
rest = [a for a in w if a["artifact"] not in covered]
r1a = [a for a in rest if a["pruefteil"] == "1a"]
r1b = [a for a in rest if a["pruefteil"] == "1b"]

batches = {"V1": b1, "V2": b2, "V3": b3, "V4": r1a[:22], "V5": r1a[22:], "V6": r1b}
os.makedirs("out/batches", exist_ok=True)
for k, b in batches.items():
    json.dump(b, open(f"out/batches/{k}.json", "w"), ensure_ascii=False, indent=2)
    print(k, len(b), "artefakte", sum(len(x["pages"]) for x in b), "seiten")
