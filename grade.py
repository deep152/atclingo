'''
Grades the context and rag explanations against the answer key (shown as A and B in random, to not know which is which)
each gets (c)orrect/(p)artly/(w)rong, then it counts how many each got right
'''
import os, json, random

BEFORE_FILE = "data/clips-context.json"
AFTER_FILE = "data/clips-rag.json"
KEY_FILE = "data/answer_key.json"
GRADES_FILE = "data/grades.json"

before = json.load(open(BEFORE_FILE))
after = json.load(open(AFTER_FILE))
# answer key by id, like "p-01 line 1"
key = {}
for k in json.load(open(KEY_FILE)):
    key[k["id"]] = k["answer"]

# keep old grades to stop and come back
grades = {}
if os.path.exists(GRADES_FILE):
    grades = json.load(open(GRADES_FILE))

# keeps asking until c, p or w is typed
def ask(label):
    while True:
        g = input("   grade " + label + " (c/p/w): ").strip().lower()
        if g in ["c", "p", "w"]:
            return g

for clip_b, clip_a in zip(before["clips"], after["clips"]):
    for i, (tb, ta) in enumerate(zip(clip_b["transmissions"], clip_a["transmissions"])):
        line_id = clip_b["id"] + " line " + str(i + 1)
        # skip already graded and lines with no key (the all unclear ones)
        if line_id in grades or line_id not in key:
            continue

        # shuffle
        pair = [("context", tb["explanation"]), ("rag", ta["explanation"])]
        random.shuffle(pair)

        print()
        print(line_id, "-", tb["text"])
        print("   KEY:", key[line_id])
        print("   A:", pair[0][1])
        print("   B:", pair[1][1])
        ga = ask("A")
        gb = ask("B")
        grades[line_id] = {pair[0][0]: ga, pair[1][0]: gb}

        # save after every line
        with open(GRADES_FILE, "w") as f:
            json.dump(grades, f, indent=2)

# count up c/p/w for each version
for version in ["context", "rag"]:
    counts = {"c": 0, "p": 0, "w": 0}
    for line_id in grades:
        counts[grades[line_id][version]] += 1
    print(version, "- correct:", counts["c"], " partly:", counts["p"], " wrong:", counts["w"], " out of", len(grades))