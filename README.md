# ATCLingo

A tool that records real air traffic control radio from JFK, turns it into text, and explains each call in plain English for student pilots.

## Why I'm building this

I'm working toward my private pilot license, and ATC is really hard to follow by ear. I space out my lessons to save up for flight hours, so like chair flying, I wanted a way to keep practicing ATC on the ground between lessons.

During an actual lesson, I'm trying to fly the plane and force that 70% outside, 30% inside scan instead of chasing needles. With so much going on, trying to understand ATC on top of it is a whole new challenge and a lot of others would agree. If there's a week between lessons, getting back up to speed takes a good chunk of the hour. These skills don't get automatic for a while.

There are some great apps for this, like [ATC - Live Air Traffic Radio](https://apps.apple.com/us/app/atc-live-air-traffic-radio/id6755132266) on the App Store. They show transcripts of live ATC and have clean UIs, almost like Duolingo. But most of them are behind a paywall. The free stuff I found is either a radio-call practice sim or a self-hosted project that's hard to set up.

I think real audio matters. Real controllers talk fast, slur words, talk over static, and use casual phrasing that a sim can't copy. Listening to the real thing trains your ears for real voices, static, and accents.

So I'm building a free, simple version for people who are still learning. It's like my [Punjabi learning dictionary](https://punjabiapp.com), but for learning the language of ATC.

## How it works

1. **Record.** An RTL-SDR dongle and antenna in my window, about 10 miles from JFK, with SDR++ tuned to tower, ground, approach and departure. I cut short clips by hand, one exchange each.
2. **Hand transcribe.** I write each clip out myself, one transmission per line, with `[unclear]` where I can't make it out. These are the answer sheet for everything else.
3. **Transcribe** (`transcribe.py`). Runs each clip through a Whisper model fine-tuned for ATC from Hugging Face, with a short prompt of JFK names and airlines so it picks the right words.
4. **Score** (`score.py`). Compares Whisper's text to my hand transcripts with word error rate, so I can compare models and prompts.
5. **Build the data** (`make_json.py`). Puts every transmission into `data/clips.json`.
6. **Explain** (`explain.py`). Sends each transmission to Claude (Haiku) with the whole exchange as context, so it can tell who's talking and what's a readback. Writes a 1 to 2 sentence plain-English explanation.
7. **Explain with RAG** (`rag.py`). Same thing, but first it looks up the 3 closest notes from `knowledge/notes.txt` (FAA phraseology and JFK facts I wrote and checked) using sentence embeddings, and gives them to Claude as reference.
8. **Display.** A simple web page that will show each clip with its transcript and explanation.

## Setting up the receiver

Getting clean JFK audio took longer than anything else. Airband is AM, so SDR++ has to be on AM, not FM.

Gain took a lot of going up and down. Too low and the quieter planes dropped out, too high and it was mostly noise.

Squelch was the tricky one. With it set high I thought I had it perfect, no static at all, but it was also cutting out the weaker transmissions, so I was missing a lot of the conversation. Turning it down let in more static, but I caught way more of the back and forth.

"Ignore silence" worked pretty well at first, but once I turned the squelch down it started treating the static as sound and recording it, so it didn't really help.

Frequencies I listen to: Tower 119.1 and 123.9, Ground 121.9, New York Approach 125.7 and 132.4, Departure 135.9.

## Results so far

**Transcription:** I compared [whisper-large-v3-finetuned-for-ATC](https://huggingface.co/jacktol/whisper-large-v3-finetuned-for-ATC) and [whisper-medium.en-fine-tuned-for-ATC](https://huggingface.co/jacktol/whisper-medium.en-fine-tuned-for-ATC), with and without a prompt. The medium model with a prompt of just names (JFK facilities and airlines) did best, so that's the one I use. Phrases in the prompt sometimes leaked into the output. Both models were trained mostly on European ATC, so they still invent European airlines on JFK audio.

**Explanations:** I graded both versions against an answer key I checked by listening to each call, without knowing which version wrote which answer.

| | Correct | Partly | Wrong |
|---|---|---|---|
| Without RAG | 16/25 | 4 | 5 |
| With RAG | 21/25 | 3 | 1 |

RAG mostly fixed who was talking (controller vs pilot) and terms like "monitor ground" and "company traffic". Retrieval is still the weak spot on short, number-heavy lines.

This is a small test set (25 transmissions), and I tuned the notes while looking at these same transmissions. Right now I'm recording new clips and hand-transcribing them, so I can grade it on audio it hasn't seen.

## Example

One short exchange from my recordings (p-05), landing on 22L.

**My hand transcript**
```
hello good afternoon delta 263 heavy we are about to turn [unclear] with runway 22 left
delta 263 heavy tower wind 250 at 21 runway 22 left clear to land
[unclear] runway 22 left delta 2
```

**Whisper's transcript**
```
praha good afternoon lufthansa two six three heavy about to turn final for the ils runway two two left lufthansa two six three heavy kennedy tower wind two five zero at two one runway two two left clear to land clear to land runway two two left lufthansa two six three heavy
```
It got the runway, the wind and "clear to land", and even caught "final for the ILS" where I couldn't. But funnily it turned Delta into Lufthansa and added "praha" (Prague), because the model was trained mostly on European ATC.

**RAG explanation of line 2**
> This is the tower clearing Delta 263 Heavy to land on runway 22 Left, and giving the wind as from 250 degrees at 21 knots.

**Before and after RAG** (p-04: "delta 451 heavy ... company traffic ahead in sight one mile final ...")
- Without RAG: *"The pilot is reporting that the traffic ahead is in sight, one mile out on final approach..."* Wrong speaker.
- With RAG: *"The controller is calling Delta 451 heavy to point out company traffic, another Delta aircraft about one mile ahead on final approach, and is checking whether the crew has it in sight."* Right.

## Running it

```
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY="your key"

python transcribe.py
python score.py
python make_json.py
python explain.py
python rag.py
```

Audio and hand transcripts go in `recordings-atc/` (not in the repo).

## Later

- A daily automatic run: record a busy hour, then transcribe and explain overnight.
- The web page.

## Hardware

- NooElec NESDR Smart v5 (RTL-SDR) bundle with antennas
- Laptop running SDR++

## Tools

- Python
- Whisper (a fine-tuned ATC model from Hugging Face)
- Claude API (Haiku) for explanations
- sentence-transformers for RAG
- React for the web page (coming)

## Notes

- I'm using my own receiver instead of LiveATC streams, since their terms don't allow using their audio in other products.
- The dongle is receive-only. I'm not transmitting anything.
- Other ATC transcription projects and apps exist (Readback, airband_listener, Co-ATC, ATC Copilot). I'm reading them for ideas. Mine is focused on explaining calls to learners.
