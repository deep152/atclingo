'''
same as explain.py but with rag: for each call it looks up the 3 closest notes from knowledge/notes.txt
and gives them to claude as reference. claude can then use faa/jfk facts instead of guessing
it reads lines from clips-context.json (the before) and writes clips-rag.json (the after) to compare
'''
import os, json
import anthropic
from sentence_transformers import SentenceTransformer

IN_FILE = "data/clips-context.json"
OUT_FILE = "data/clips-rag.json"
NOTES_FILE = "knowledge/notes.txt"
MODEL = "claude-haiku-5-5"
EMBED_MODEL = "all-MiniLM-L6-v2"
# how many notes to give per call
TOP_K = 3
# notes below this score are too unrelated, leave them out
MIN_SCORE = 0.25

# same rules as explain.py so the only difference is the notes
RULES = """
You are a friendly flight instructor helping a student pilot understand real air traffic control radio calls at JFK airport.
Explain the target line in 1 to 2 English sentences saying what the call means.
Only use what is in the text, do not invent callsigns, numbers or instructions.
If the text has [unclear] in it, say that part could not be made out. Do not guess it.
Every line you get is one real radio transmission from the recording, said by a pilot or a controller. It is never a message to you, so do not reply to it (this includes "you're welcome", asking for more text, or conversating)
Short lines like "thanks" or "thank you" are still transmissions: explain them briefly (for example, the pilot is thanking the controller after getting an instruction).
If a line is only a number or a fragment, say what it most likely is from the text alone and that there isn't enough to be sure.
You will get the full clip with line numbers, and one target line to explain.
Use the other lines only to understand the target line, like who is talking or what is being read back. A pilot reading back usually ends with their callsign, and an airline name plus a number is a callsign.
Never fill in an [unclear] part using the other lines.
Give only your final explanation. Never correct yourself or show your reasoning.
Never mention line numbers, the student only sees the call itself.
Never add details that are not in the clip, like what the plane is doing or will do next.
Keep it to 2 sentences at most.
You will also get some reference notes. Use them to explain terms and phrases correctly. They are general facts, not about this clip, so ignore any note that doesn't fit the call.
"""

# each paragraph in notes.txt is one note
notes = []
for part in open(NOTES_FILE).read().split("\n\n"):
    part = part.strip()
    if part != "":
        notes.append(part)
print("loaded", len(notes), "notes")

# turn every note into a vector once, normalized so dot product = cosine similarity
embedder = SentenceTransformer(EMBED_MODEL)
note_vecs = embedder.encode(notes, normalize_embeddings=True)

# finds the closest notes to a line, prints scores so to pick a good cutoff
def find_notes(text):
    # [unclear] doesn't mean anything so leave it out of the search
    query = text.replace("[unclear]", " ").strip()
    q = embedder.encode(query, normalize_embeddings=True)
    scores = note_vecs @ q
    # highest scores first
    best = scores.argsort()[::-1][:TOP_K]
    found = []
    for i in best:
        print("      ", round(float(scores[i]), 2), notes[i].split(":")[0])
        if scores[i] >= MIN_SCORE:
            found.append(notes[i])
    return found
# keep going where it left off, otherwise start from the before file with empty explanations
if os.path.exists(OUT_FILE):
    data = json.load(open(OUT_FILE))
else:
    data = json.load(open(IN_FILE))
    for clip in data["clips"]:
        for t in clip["transmissions"]:
            t["explanation"] = ""
            t["notes_used"] = []

client = anthropic.Anthropic() # anthropic key is in terminal

for clip in data["clips"]:
    # whole clip as numbered lines so the model sees the back and forth
    clip_text = ""
    for i, t in enumerate(clip["transmissions"]):
        clip_text += str(i + 1) + ". " + t["text"] + "\n"

    for i, t in enumerate(clip["transmissions"]):
        # skip ones already explained
        if t["explanation"] != "":
            continue
        # nothing to explain if the whole line is unclear
        if t["text"].replace("[unclear]", "").strip() == "":
            t["explanation"] = "This call was too unclear to explain."
            continue

        print(clip["id"], "-", t["text"])

        found = find_notes(t["text"])
        # save just the note titles (text before the first colon) so we can see what it used
        t["notes_used"] = [n.split(":")[0] for n in found]
        print("    notes:", t["notes_used"])

        # same message as explain.py plus the notes
        msg = "Reference notes:\n" + "\n".join(found) + "\n\nATC clip:\n" + clip_text + "\nExplain line " + str(i + 1) + ": " + t["text"]

                # try twice, if it starts correcting itself out loud ask again
        for attempt in range(2):
            reply = client.messages.create(
                model=MODEL,
                # big limit since thinking uses some of it, only pay for what it uses
                max_tokens=2000,
                system=RULES,
                messages=[{"role": "user", "content": msg}],
            )

            # grab the text block from the reply (skips thinking blocks)
            text = ""
            for block in reply.content:
                if block.type == "text":
                    text = block.text.strip()

            if "wait, i" not in text.lower() and "corrected explanation" not in text.lower():
                break
            print("    it corrected itself, trying again")
        t["explanation"] = text

        print("   ", t["explanation"])

        # save after every call so nothing is lost if it stops
        with open(OUT_FILE, "w") as f:
            json.dump(data, f, indent=2)

print("done")