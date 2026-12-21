# script-to-frame
The idea here is its a library that will convert code into a video that on top of audio can be then uploaded on youtube and instagram

## Making a video

Start with [docs/GUIDE.md](docs/GUIDE.md): the full walkthrough from a script in a Google Doc to a finished video.
Reference: [docs/COMPONENTS.md](docs/COMPONENTS.md) (every visual) and [docs/AUTHORING.md](docs/AUTHORING.md) (rules for Claude).

## Explainer Studio (local web app)

A browser app on this laptop for the whole flow: ramble -> script.yaml -> rendered MP4 -> preview -> download.
It only listens on `127.0.0.1` (one user, no login).

**Start it:** double-click `run.bat` (or `./run.sh` from Git Bash). It opens http://127.0.0.1:8765.
Stop it with Ctrl+C in that window.

**First-time setup** (once, into the existing `.venv`):

```
.venv\Scripts\python.exe -m pip install -e ".[studio]"
```

**Where files go:** each video is a folder in `~/ExplainerStudio/videos/<title>/`:

```
ramble.txt                 what you typed, uploaded or fetched
script.yaml                the current script
versions/script_vN.yaml    every saved script, never overwritten
renders/<format>_<draft|final>_vN.mp4   N = the script version it was rendered from
render.log                 output of the most recent render
meta.json                  title, status, dates, format, last error
```

**Settings:** `studio/config.toml` (port, videos folder, Blueprint repo path).

**Build status:** Stage 1 of 5. Renders are still *fake*: they copy `videos/softmax/renders/reel_draft.mp4`.
Real Blueprint renders come in Stage 2 and script generation from the ramble in Stage 3.

Tests: `.venv\Scripts\python.exe -m pytest tests/studio`.
