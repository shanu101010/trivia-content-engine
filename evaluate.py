import csv
from engine import generate, judge

TOPICS = ["Cricket World Cup", "Bollywood", "Indian Space Research Organisation",
          "Chess", "Indian cuisine", "Olympic Games"]
rows = []
for version in ("v1", "v2"):
    passed = total = 0
    for t in TOPICS:
        qs = generate(t, version=version)
        for q, ok in zip(qs, judge(t, qs)):
            rows.append([version, t, q["question"], " | ".join(q["options"]),
                         q["answer"], ok, ""])
            passed += ok
            total += 1
    print(f"{version}: {passed}/{total} passed the judge")

with open("results.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["version", "topic", "question", "options", "answer", "judge_pass", "human_pass"])
    w.writerows(rows)
