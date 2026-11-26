'''
this reads the atc transcript lines from the data file and sends unexplained ones to claudes haiku model
it then writes it in simple words and puts that explanation back into the data file
'''
import os, json
import anthropic

DATA_FILE = "data/clips.json"
MODEL = "claude-haiku-5-5"

# instruction the model gets for explaining every call
RULES = """
You are a friendly flight instructor helping a student pilot understand real air traffic control radio calls at JFK airport.
Explain in 1 to 2 English sentences saying what the call means.
Only use what is in the text, do not invent callsigns, numbers or instructions.
If the text has [unclear] in it, say that part could not be made out. Do not guess it.
"""
client = anthropic.Anthropic() # anthropic key is in terminal
data = json.load(open(DATA_FILE))

# loop through each clip in json
for clip in data["clips"]:
    # each radio clip in clip
    for t in clip["transmissions"]:
        # skip ones already explained
        if t["explanation"] != "":
            continue
        # nothing to explain if the whole line is unclear
        if t["text"].replace("[unclear]", "").strip() == "":
            t["explanation"] = "This call was too unclear to explain."
            continue

        print(clip["id"], "-", t["text"])

        # send the radio call to claude and store the full reply
        reply = client.messages.create(
            model=MODEL,
            # about 150 words
            max_tokens=200, 
            system=RULES,
            messages=[{"role": "user", "content": t["text"]}],
        )

        # grab the text block from the reply (skips thinking blocks, some models have thinking)
        text = ""
        for block in reply.content:
            if block.type == "text":
                text = block.text.strip()
        t["explanation"] = text

        print("   ", t["explanation"])

        # save after every call so nothing is lost if it stops
        with open(DATA_FILE, "w") as f:
            json.dump(data, f, indent=2)

print("done")