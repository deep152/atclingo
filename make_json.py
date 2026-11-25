'''
this packs all the separate hand transcript .txt files into one clean json file
so next part can easily read it, without wiping out explanations already written
'''
import os, json

REF_FOLDER = "recordings-atc"
OUT_FILE = "data/clips.json"

# if the json already exists, remember the explanations already written
old = {}
if os.path.exists(OUT_FILE):
    for clip in json.load(open(OUT_FILE))["clips"]:
        for t in clip["transmissions"]:
            old[(clip["id"], t["text"])] = t["explanation"]


clips = []
for name in sorted(os.listdir(REF_FOLDER)):
    # only the hand transcripts
    if not name.endswith(".txt"):
        continue
    clip_id = name[:-4]
    transmissions = []
    for line in open(os.path.join(REF_FOLDER, name)).read().splitlines():
        line = line.strip()
        # skip empty lines
        if line == "":
            continue
        # keep the old explanation if this exact line was already there
        explanation = old.get((clip_id, line), "")
        transmissions.append({"text": line, "source": "hand", "explanation": explanation})
    clips.append({"id": clip_id, "transmissions": transmissions})

# write everything out as one neat json 
os.makedirs("data", exist_ok=True)
with open(OUT_FILE, "w") as f:
    json.dump({"clips": clips}, f, indent=2)

print("wrote", len(clips), "clips")