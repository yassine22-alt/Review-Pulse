# The demonstration video

[reviewpulse_demo.mp4](reviewpulse_demo.mp4): 6 minutes 15 seconds, 1440 x 900, English interface, **no sound yet**. If the
file page on GitHub does not play it, use "Download raw file". The captions and their start times are in
[captions.txt](captions.txt). The start times come from the recording script's clock, so allow a second or so either way.

It shows one review from start to end: a five sheet submission with planted errors, the findings and the reviewer's
decisions, the correction letter, the applicant's revision and the next round. Then a requirement turned into a check with a
local language model, and picture search suggestions on a public sample set. The office, the people and the projects with
planted errors are made up. It was recorded on 1 December 2026, before the fix that clears the "every room, door and window
was found" tick when a new drawing is uploaded; the video does not show that tick being used.

## How it was filmed

A script, not a screen capture by hand: [scripts/record_demo.py](../../scripts/record_demo.py).

* It starts the app on port 8766, on a **copy** of the demonstration data, so the original is not changed.
* [Playwright](https://playwright.dev/python/) clicks through the app in Microsoft Edge (or Chrome) and records the page only:
  no desktop and no browser tabs.
* The captions and the title cards are drawn into the page by the script. They are not part of the app.
* **Prepared before filming**, by `prepare_demo.py`: the first drawings of each submission are already read, the local model
  has already drafted the French rule that the video shows, places on the drawings have been searched, and the picture search
  places on the sample set were computed earlier by a GPU job. The script also loads the large set once before the video
  starts, so its first slow load (about 15 s) is not in it.
* **Done while filming:** the decisions, the letter, reading revision B and answering the comments, the model's second reading
  of the rule, the worked cases, the approval and the check that follows.
* After a few comments are accepted on screen, the script accepts the rest off screen, and the caption says so.
* The recording is a `.webm` file. The `.mp4` here was converted from it, to be smaller and to play on more devices:

```
ffmpeg -i reviewpulse_demo.webm -c:v libx264 -preset slow -crf 27 -pix_fmt yuv420p -r 25 -movflags +faststart -an reviewpulse_demo.mp4
```

The five sheets and their revision come from [scripts/demo_set.py](../../scripts/demo_set.py). The demonstration office is
built by [scripts/prepare_demo.py](../../scripts/prepare_demo.py).

## Add a voice, cut or add titles

No need to record again. Open the `.mp4` in any video editor (Clipchamp comes with Windows), use `captions.txt` as the script
for the voice, and export. The captions are part of the picture, so changing their words means recording again.

## Record it again

Set up first, from the repository root: [GETTING_STARTED.md](../GETTING_STARTED.md). I recorded with the trained drawing model
from the models zip described there; without it the walls are read differently and the findings may differ. You also need:

```
pip install -e ".[app,draw,figures]"       # figures brings Playwright
cd frontend && npm ci && npm run build && cd ..
ollama pull qwen2.5:7b                     # for the part where a model drafts a rule
python scripts/prepare_demo.py --only residence
python scripts/prepare_demo.py --only french
```

**What I tried (1 December):** on my laptop, in a fresh copy holding only what is in git, without the trained models and
without Ollama, I built the web pages, ran `prepare_demo.py --only residence` and ran the quick rehearsal below. It reached
the end of the revision round, opening each finding the script asks for. It reused my Python environment, so the `pip` line
was not tested, and I did not compare its measured values with the video's. The rule part and the whole video were not tried
this way, and nothing was tried on a second computer. Keep a few gigabytes of disk free.

**Before you record:** the script deletes its output folder first (`reports/video` unless you pass `--out`). Move a video you
want to keep, or give another folder. `reports/` is not in git.

| To film | Command | Needs |
| --- | --- | --- |
| A quick rehearsal, with a picture of each caption | `python scripts/record_demo.py --pace 0.1 --stop-after round2 --out reports/rehearsal` | the `residence` data |
| Everything except the public sample set and the closing card | `python scripts/record_demo.py --stop-after rule --out reports/video_new` | both data sets and Ollama |
| The whole video | `python scripts/record_demo.py --out reports/video_new` | also the sample set, below |

On macOS or Linux add `--browser chrome`.

**The public sample set** (a Chief Architect sample from Austin and a St. Petersburg checklist) is not in the repository.
`prepare_demo.py --only austin` says where to put the two files. The picture search places shown on it also need the output of
a GPU job ([M41](../progress/M41_find_then_verify_plan.md)), which is not in the repository either; pass its folder with
`--look-results`. Without those two things the last part will not record as it does here.

## Change or add a scene

In `record_demo.py` the parts follow the order of the video and are marked with comments (`# -- round 2`). The pieces:

| Function | What it does |
| --- | --- |
| `say(step, text, seconds)` | shows a caption, waits, and writes its time to `captions.txt` |
| `card(kicker, title, lines, seconds)` | a full page title card |
| `desk(name)` | opens the review desk of the submission whose name contains `name` |
| `show(rule)` | opens one finding by its rule number |
| `sheet(number)` | goes to a sheet and waits for its picture |
| `pause(seconds)` | waits; `--pace` scales every pause |

If a step fails, `failed.png` in the output folder shows the screen at that moment, and `server.log` has the app's messages.
Rehearse a new scene with a small `--pace` before a full recording.

A caption should say only what the screen or a measured result supports. The figures on the cards come from
[docs/progress/](../progress/); if you change a figure, change it from there.
