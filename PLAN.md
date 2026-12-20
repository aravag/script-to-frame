# PLAN.md: "Blueprint", a code-driven video engine for engineering explainers

> **For Claude Code:** this is the build plan. Read all of it before writing code. Work phase by phase (section 10). Don't start a phase until the previous phase's acceptance checks pass. Working name is **Blueprint** (Python package `blueprint`). Rename it if you like, but keep it consistent everywhere.

---

## 1. What we're building (one paragraph)

A Python library on top of **Manim Community Edition** that makes 3Blue1Brown-style animated explainer videos about **programming, robotics, electronics and engineering**. Each video is **one script file**. Claude Code writes the script, the library renders it. The library only does **visuals and timing**. Voice is recorded by the owner (Rocket), and the library lines animations up to that recording. A finished script renders the same video as **vertical 9:16** (Reels / TikTok / Shorts) or **horizontal 16:9** (YouTube long-form).

### What "done" looks like
1. `blueprint render videos/softmax/script.yaml --format reel` outputs a finished 1080×1920 MP4.
2. The same script with `--format long` outputs a 1920×1080 MP4 with a sensible layout.
3. Rocket records his voice reading the script. `blueprint align` + `blueprint render --final` give a video where each animation lands on the right word.
4. A fresh Claude Code session can read `docs/AUTHORING.md` and write a new, working video script without reading the library source.

---

## 2. Decisions already made (don't revisit unless blocked)

| Topic | Decision |
|---|---|
| Engine | **Manim Community Edition** (Python), latest stable. Pin the exact version in `pyproject.toml` after Phase 0 works. Don't use 3b1b's ManimGL. |
| Script format | **Both:** a simple **YAML script** for most videos, plus a **Python escape hatch** for custom scenes. The YAML compiles into Manim scenes. |
| Output formats | `reel` 1080×1920 (Reels/TikTok), `short` 1080×1920 (YouTube Shorts, different safe zones), `long` 1920×1080 (optional 3840×2160 with `--4k`). 60 fps default, 30 fps option. |
| Visual domains | All four: **code**, **circuits & hardware**, **robotics & mechanics**, **algorithms & systems**. Plus a shared **math/ML** core (equations, plots, bars). |
| Audio | **Synced to Rocket's own recorded voice.** No TTS in the final output. No burned-in captions in v1. |
| Look | **Themeable.** Default theme = **blueprint × 3B1B**. Code uses **One Dark Pro Darker** colors (VS Code theme). |
| First target video | **"What is the softmax function?"**, framed around an RL agent picking a button in a platformer game (Rocket is training an agent to play Super Mario Bros). |

---

## 3. Architecture

```
┌──────────────────────────────────────────────────────────┐
│  videos/<name>/script.yaml   (+ optional custom.py)       │  ← Claude Code writes these
└───────────────┬──────────────────────────────────────────┘
                │  blueprint CLI
┌───────────────▼──────────────────────────────────────────┐
│  compiler/   YAML → validated model (pydantic) → Scene    │
│  sync/       narration marks → timings (estimate | voice) │
│  layout/     format profiles, safe zones, regions         │
├──────────────────────────────────────────────────────────┤
│  components/  code · math · circuits · robotics · algo    │  ← reusable visual building blocks
│  theme/       palette, fonts, grid background, pygments   │
├──────────────────────────────────────────────────────────┤
│  Manim CE  (+ ffmpeg for muxing, faster-whisper for sync) │
└──────────────────────────────────────────────────────────┘
```

Rules for how the layers fit together:
- **Components never hard-code screen coordinates.** They take a size/region from `layout/`, so one script works in 9:16 and 16:9.
- **Components never hard-code colors.** Everything reads from the active theme.
- **Every component exposes named animation verbs** (e.g. `CodeBlock.highlight(lines)`, `Circuit.flow_current(path)`). The YAML `do:` actions map 1:1 onto these verbs, so there's one source of truth.
- The Python escape hatch is a normal Manim `Scene` subclass (`BlueprintScene`) that has access to the same theme, layout and components.

---

## 4. Repo structure

```
blueprint/
├── pyproject.toml
├── CLAUDE.md                  # short: conventions + "read docs/AUTHORING.md before writing videos"
├── PLAN.md                    # this file
├── blueprint/
│   ├── __init__.py
│   ├── cli.py                 # render / align / preview / gallery / new
│   ├── scene.py               # BlueprintScene base class (theme + layout + timeline)
│   ├── theme/
│   │   ├── base.py            # Theme dataclass
│   │   ├── blueprint3b1b.py   # default theme
│   │   ├── onedark_pro_darker.py  # Pygments style + token→color map
│   │   └── fonts/             # bundled font files (OFL-licensed only)
│   ├── layout/
│   │   ├── formats.py         # reel / short / long profiles
│   │   └── regions.py         # named regions: title, main, side, bottom, full
│   ├── components/
│   │   ├── core/              # Title, Label, Callout, Arrow, Card, GridBackground, Camera helpers
│   │   ├── math/              # Equation, Axes/FunctionPlot, BarChart, Vector, Matrix, NeuralLayer
│   │   ├── code/              # CodeBlock, Terminal, VariableWatch, CallStack
│   │   ├── circuits/          # symbols, Wire router, CurrentFlow, Scope, PWMWave, ChipBlock
│   │   ├── robotics/          # Frame2D/3D, LinkArm, Drone, ControlLoop, SensorReadout
│   │   └── algo/              # ArrayView, Pointer, LinkedList, Tree, Graph, Stack/Queue, StateMachine, Flowchart
│   ├── compiler/
│   │   ├── schema.py          # pydantic models for the YAML
│   │   ├── registry.py        # component + action registry (name → class/verb)
│   │   └── build.py           # model → BlueprintScene
│   └── sync/
│       ├── marks.py           # parse [[mark]] tags out of narration
│       ├── estimate.py        # draft timings from word count
│       ├── align.py           # faster-whisper word timestamps → marks
│       └── mux.py             # ffmpeg: attach audio, export stems
├── videos/
│   └── softmax/
│       ├── script.yaml
│       ├── voice/             # Rocket's recordings go here (git-ignored if large)
│       └── timings.json       # generated by `blueprint align`
├── gallery/                   # one tiny scene per component (auto-rendered contact sheet)
├── docs/
│   ├── AUTHORING.md           # THE guide future Claude Code sessions read to write videos
│   └── COMPONENTS.md          # auto-generated from docstrings + registry
└── tests/
```

---

## 5. Theme spec: "blueprint × 3B1B" + One Dark Pro Darker

The feel: **3B1B's calm dark canvas and soft accent colors**, sitting on a **faint engineering-blueprint grid**, with **technical line work** (thin strokes, dimension-line style arrows, monospace labels on hardware).

### 5.1 Canvas & palette (starting values, tune by eye in Phase 0)

| Role | Hex | Notes |
|---|---|---|
| Background | `#0D1421` | very dark navy, between 3B1B black and blueprint blue |
| Grid minor | `#1A2A40` @ 40% opacity | 0.25-unit spacing |
| Grid major | `#24405F` @ 60% opacity | every 4th line |
| Primary text | `#E6EDF3` | off-white |
| Muted text | `#8A9BB0` | captions, axis labels |
| Line work | `#C9D6E3` | wires, outlines (blueprint "white ink") |
| Accent blue | `#58C4DD` | 3B1B blue (Manim `BLUE_C`) |
| Accent yellow | `#FFD866` | highlights / "look here" |
| Accent green | `#83C167` | positive / correct (Manim `GREEN_C`) |
| Accent red | `#FC6255` | negative / error (Manim `RED_C`) |
| Accent orange | `#F0AC5F` | secondary highlight (Manim `GOLD_C`) |
| Accent purple | `#B48EF0` | rare, for a 5th category |

- Grid can be toggled per scene (`grid: off | faint | full`) and should **slowly drift or fade**, never compete with content.
- Stroke widths: line work 2–3 px at 1080p, emphasis 4–5 px. Corners slightly rounded on cards.
- Motion: default easing `smooth`. Default durations short (0.6–1.0 s) for reels, a bit longer for long-form (profile-controlled multiplier).

### 5.2 Fonts
- Math: Manim's TeX (Computer Modern), like 3B1B. Needs a LaTeX install (TinyTeX / MiKTeX / MacTeX).
- UI labels / titles: **IBM Plex Sans** (OFL). Hardware labels / pin names: **IBM Plex Mono**.
- Code: **JetBrains Mono** (OFL).
- Bundle font files in `theme/fonts/` and register them with Manim/Pango at startup so renders match on every machine.

### 5.3 Code theme: One Dark Pro Darker

| Token | Hex |
|---|---|
| Editor background | `#23272E` |
| Gutter / line numbers | `#495162` (active line number `#ABB2BF`) |
| Default text | `#ABB2BF` |
| Keywords (`def`, `return`, `if`, `import`) | `#C678DD` |
| Functions / method calls | `#61AFEF` |
| Strings | `#98C379` |
| Numbers / constants | `#D19A66` |
| Classes / types / builtins like `self` | `#E5C07B` |
| Variables / properties / tags | `#E06C75` |
| Operators / punctuation-ish | `#56B6C2` |
| Comments | `#7F848E`, italic |
| Line highlight | `#2C313A` |
| Selection | `#67769660` |

Implementation note: **build `CodeBlock` from Pygments tokens yourself** (one Manim `Text` per token, colored from this map) rather than relying on Manim's built-in `Code` mobject styling. That gives token-level control for highlight, diff and typing animations, and avoids depending on the built-in `Code` API, which changed in v0.19. Also ship the colors as a real Pygments `Style` subclass so it's reusable. The code card should look like a VS Code editor tab: rounded window, three dots optional, filename tab, gutter.

---

## 6. Formats & layout

| Profile | Size | Safe area (keep text/key visuals inside) | Notes |
|---|---|---|---|
| `reel` | 1080×1920 | top 14%, bottom 22%, right 12% reserved for IG UI | big type: min body text ≈ 48 px |
| `short` | 1080×1920 | top 10%, bottom 18%, right 14% reserved | same as reel, slightly different margins |
| `long` | 1920×1080 | 5% margins all round | smaller type allowed, side-by-side layouts |

- Treat the safe-zone percentages as config values, and show them as a **debug overlay** (`--safe-zones`) so they can be checked against a real phone screenshot later.
- **Regions:** `title`, `main`, `aux`, `footer`, `full`. In `long`, `main` and `aux` sit **side by side** (e.g. code left, plot right). In `reel`/`short` they **stack vertically** (code top, plot bottom). Scripts place things by region, not coordinates.
- Components get a `fit_to(region)` method that scales to fit while respecting a minimum font size. If something can't fit legibly in 9:16, log a warning with the scene/step name (don't silently shrink to unreadable).
- Per-format overrides are allowed in YAML (`layout: {reel: ..., long: ...}`) for when auto-layout isn't good enough.

---

## 7. Script format (YAML)

### 7.1 Shape

```yaml
title: What is softmax?
theme: blueprint3b1b
formats: [reel, short, long]
voice: voice/take1.wav          # optional; omit while drafting

scenes:
  - id: hook
    grid: faint
    steps:
      - say: "My agent sees a goomba and has to pick a button. [[buttons]]"
        do:
          - at: buttons
            show: { component: ButtonRow, id: btns, labels: [LEFT, RIGHT, JUMP, RUN], region: main }
      - say: "The network spits out a score for each one. [[scores]]"
        do:
          - at: scores
            show: { component: BarChart, id: logits, values: [2.0, 1.0, 0.1, -1.0], labels: [LEFT, RIGHT, JUMP, RUN], region: main }

  - id: custom_bit
    python: custom.py:MyFancyScene   # escape hatch: render a hand-written BlueprintScene here
```

### 7.2 Rules
- `say:` is the narration line Rocket will read. It's **also the timing source**. `[[name]]` marks a moment inside that line.
- `do:` is a list of actions. Each action has an optional `at: <mark>` (default = start of the step), a verb (`show`, `hide`, `transform`, `highlight`, `call`, `wait`, `camera`...), and arguments.
- `call:` invokes any registered verb on a component: `call: { target: logits, verb: animate_values, args: { values: [7.389, 2.718, 1.105, 0.368] } }`.
- `run_time:` on an action is optional. If omitted, the action fills the time until the next mark (clamped to sensible min/max).
- Components are referenced by `id` across steps and scenes.
- Validate with pydantic and give **friendly errors**: line number, the bad key, and the closest valid option ("unknown verb `hilight`, did you mean `highlight`?"). Claude Code will read these errors, so make them actionable.
- Steps without `say:` are allowed (pure visual beats). They use `run_time` or a default.

### 7.3 Python escape hatch
```python
from blueprint import BlueprintScene, components as bp

class MyFancyScene(BlueprintScene):
    def construct(self):
        code = bp.CodeBlock.from_string("x = softmax(z)", language="python")
        self.place(code, "main")
        self.play(code.type_on())
        self.mark("typed")          # marks work here too and come from the same timings.json
```

---

## 8. Voice sync workflow (Rocket's recorded voice)

The goal is that Rocket records naturally, and the animations move to match him, not the other way round.

1. **Draft:** `blueprint render script.yaml --draft`. No voice yet. Timings are **estimated** from word count (≈150 wpm, configurable, with pauses at punctuation). Renders a low-quality animatic, plus `script.txt`, a clean read-aloud script with marks stripped and one paragraph per step.
2. **Record:** Rocket reads `script.txt` into one file (or one file per scene: `voice/<scene_id>.wav`). Retakes and long pauses are fine.
3. **Align:** `blueprint align videos/softmax`. Run **faster-whisper** with word timestamps, then fuzzy-match the transcript words to the script words (handle small misreads, "um"s, repeated phrases). Output `timings.json`: start/end of every step and every `[[mark]]`. Print a report of any words/marks it couldn't place confidently.
4. **Final:** `blueprint render script.yaml --format reel --final`. Uses `timings.json`, renders high quality, and muxes the audio with ffmpeg. Also exports **stems**: the silent video plus the audio, so Rocket can drop them into CapCut/Premiere if he wants music or extra edits.
5. **Re-record one scene** → re-align just that scene → re-render just that scene (use Manim's caching / per-scene partial renders so this is fast).

Before building `sync/` yourself, look at **manim-voiceover** (ManimCommunity plugin). It has word-level bookmarks and a mic `RecorderService` with Whisper-based timing. Reuse ideas or code from it if it fits. But our main path is **pre-recorded files aligned after the fact**, which isn't that plugin's main path, so expect to own this module.

---

## 9. Component catalogue

Tags: **[v1]** is needed for the softmax video (Phases 1–3). **[P4]**, **[P5]**, **[P6]** are the later domain packs.

### Core [v1]
`Title`, `Label`, `Callout` (box + leader line, blueprint dimension-line style), `Arrow`, `Card`, `GridBackground`, `Highlight` (glow/underline/box around any mobject), `Counter` (animated number), `ButtonRow` (row of labeled keys/buttons, can light one up), camera helpers (`focus_on`, `zoom`, `pan`).

### Math / ML [v1]
- `Equation`: MathTex with named parts so steps can highlight or transform individual terms. Write sums out term by term (e.g. `e^{z_1} + e^{z_2} + \dots + e^{z_n}`) by default instead of Σ notation. Rocket prefers that style.
- `FunctionPlot` (axes + curve + moving dot + tangent optional), `BarChart` (animated values, labels, value readouts, can morph scores→probabilities), `NumberLine`, `VectorView`, `MatrixView`, `NeuralLayer` (nodes + edges, activations glow).

### Code [v1 for CodeBlock, rest P4]
- `CodeBlock` [v1]: One Dark Pro Darker, VS Code window chrome, verbs `type_on`, `highlight(lines)`, `dim_except(lines)`, `transform_to(new_code)` (token-matched diff, new lines slide in, removed lines fade), `show_value(line, text)` (inline ghost text like a debugger).
- `Terminal`: types commands, prints output. `VariableWatch`: a side panel of variables updating as code "runs". `CallStack`, `ArrowToLine` (connect a visual to a code line).

### Circuits & hardware [P4]
- Symbols: resistor, capacitor, inductor, diode/LED, MOSFET (N/P), BJT, op-amp, voltage/current source, battery, ground, switch, MCU/IC block with named pins.
- `Wire` with **orthogonal auto-routing** between pins, junction dots. `CurrentFlow` (dots moving along a wire path, speed ∝ current).
- `Scope` (oscilloscope screen with traces), `PWMWave` (duty cycle slider animates), `LogicAnalyzer`, `ChipBlock` (block diagram of STM32 peripherals: timer, ADC, GPIO).
- Check PyPI for existing Manim circuit plugins first and reuse them if they're decent. Fallback for complex boards: import SVGs exported from **KiCad** (schematic plot → SVG) via `SVGMobject` and restyle strokes to the theme.

### Robotics & mechanics [P5]
- `Frame2D` / `Frame3D` (coordinate axes, transforms), `LinkArm` (n-link planar arm, forward kinematics live, joint angle readouts), `Drone` (top/side view, rotor thrust arrows), `ControlLoop` (PID block diagram with signals flowing), `StepResponse` plot driven by an actual simulated PID in numpy, `SensorReadout` (IMU/encoder gauges).
- 3D via Manim `ThreeDScene` for frames and arms. Keep 3D optional because it renders slowly.

### Algorithms & systems [P6]
`ArrayView` (cells, indices, swaps, pointer arrows), `LinkedList`, `Tree`, `Graph` (BFS/DFS step-through with frontier coloring), `Stack`, `Queue`, `StateMachine`, `Flowchart`, `SequenceDiagram`, `MemoryView` (bytes/registers, good for embedded topics).

### Media
`ImageClip` / `VideoClip`: drop in Rocket's own screenshots or screen recordings (e.g. footage of his agent playing). **The library itself must not draw copyrighted game characters or logos.** For the platformer, draw a simple original blocky "agent" character and generic tiles/enemies.

Every component must have: a docstring, a YAML example, a `gallery/` scene, and an entry in the registry. `docs/COMPONENTS.md` is generated from these.

---

## 10. Build phases & acceptance checks

### Phase 0: Setup & look (small)
- Install Manim CE + LaTeX + ffmpeg. Render a "hello" scene in all three formats.
- Implement `Theme`, `GridBackground`, fonts, format profiles, `--safe-zones` overlay.
- **Accept when:** a still frame in each format shows the grid background, a TeX equation, a label and a tiny code card in the right colors. Save the PNGs to `gallery/_phase0/`, then **open them and look** before moving on.

### Phase 1: Softmax video, in Python
- Build the [v1] components: core, math/ML, `CodeBlock`.
- Write the softmax video (section 11) as a hand-written `BlueprintScene` with estimated timings.
- **Accept when:** it renders in `reel` and `long`, nothing breaks the safe zones, all numbers on screen match section 11, and code colors match the One Dark Pro Darker table.

### Phase 2: YAML compiler + CLI
- `schema.py`, `registry.py`, `build.py`, CLI commands: `render`, `preview` (low quality, opens player), `gallery`, `new <name>` (scaffolds a video folder).
- Port the softmax video to `videos/softmax/script.yaml`.
- **Accept when:** the YAML version renders frame-for-frame close to the Phase 1 version. A deliberately broken YAML gives a clear error message.

### Phase 3: Voice sync
- `sync/marks.py`, `estimate.py`, `align.py`, `mux.py`, and the `align` CLI command. Export of `script.txt` and stems.
- **Accept when:** with a test recording (make one with any TTS **only for testing**, then delete it), marks land within ~100 ms of the spoken word, and re-rendering one scene doesn't re-render the others.

### Phase 4: Code extras + circuits & hardware pack
- Demo: a reel explaining PWM on an STM32 timer driving an LED/motor (`videos/pwm_demo/`).

### Phase 5: Robotics pack
- Demo: a reel explaining a PID loop holding a drone's altitude, with a live step-response plot.

### Phase 6: Algorithms pack
- Demo: BFS vs DFS on a small graph, side by side in `long`, stacked in `reel`.

### Phase 7: Authoring docs + polish
- Write `docs/AUTHORING.md` (see section 12). Generate `docs/COMPONENTS.md`. Render the full gallery contact sheet.
- Intro/outro stingers (short original logo animation, themeable), thumbnail export (`blueprint thumb --at <mark>`), render presets.
- **Accept when:** a brand-new Claude Code session, given only `CLAUDE.md` + `docs/`, writes a working script for a new topic on the first or second try.

---

## 11. First video spec: "What is softmax?"

Target: ~60–75 s reel, ~2–3 min long-form version (same script, long-form can include the optional scenes). Use these exact numbers.

| # | Scene | Visual beats |
|---|---|---|
| 1 | **Hook** | Original blocky agent character on a simple level, an enemy ahead. `ButtonRow`: LEFT · RIGHT · JUMP · RUN. "How does it pick a button?" |
| 2 | **Raw scores** | A small `NeuralLayer` → 4 output nodes → `BarChart` of **logits** `[2.0, 1.0, 0.1, -1.0]`. One bar goes **below zero**. Callout: "these aren't probabilities: one's negative, and they don't add to 1". |
| 3 | **Step 1: make everything positive** | `FunctionPlot` of y = eˣ. Each logit drops onto the x-axis, a dot rides up the curve to its eˣ value. Bars morph to `[7.389, 2.718, 1.105, 0.368]`. Key idea: bigger stays bigger, negatives become small positives. |
| 4 | **Step 2: divide by the total** | Bars stack end-to-end into one bar labeled total **11.580**. Each piece is shown as a fraction of the total. Bars morph to probabilities `[0.638, 0.235, 0.095, 0.032]`, and a `Counter` shows they sum to **1.000**. |
| 5 | **The formula** | `Equation` built term by term: softmax(z₁) = e^{z₁} / (e^{z₁} + e^{z₂} + … + e^{z_n}). Highlight the top and bottom, linking each back to Step 1 and Step 2 with matching colors. |
| 6 | **The code** | `CodeBlock` types on: `import numpy as np` / `def softmax(z):` / `e = np.exp(z - np.max(z))` / `return e / e.sum()`. Highlight `- np.max(z)` → short callout: "subtract the max so eˣ doesn't overflow (same answer)". |
| 7 | **Back to the game** | Probabilities over the buttons. The agent **samples** RIGHT (63.8%), but sometimes JUMP. That randomness is how it explores. Agent hops the enemy. |
| 8* | *Long-form only:* **Temperature** | Slider T: divide logits by T before softmax. Low T → bars sharpen toward RIGHT, high T → bars flatten. |
| 9 | **Outro** | Theme stinger, "next: how the agent learns from rewards". |

Narration is written by Rocket. Leave `say:` lines as clearly marked drafts (`# DRAFT`) that he'll rewrite. Keep each `say:` short (one sentence) so marks are easy to place.

---

## 12. `docs/AUTHORING.md` must contain

This is what future Claude Code sessions use, so it's a core deliverable:
1. A 30-second mental model: script → scenes → steps → `say` + `do`, marks, regions.
2. The full YAML schema, with every field explained once.
3. The component catalogue: name, one-line purpose, YAML example, verbs (generated).
4. Layout rules for 9:16 vs 16:9, and how to override per format.
5. Style rules: one idea per step, max ~3 things moving at once, use accent colors consistently (blue = input, yellow = focus, green = result, red = problem), keep text in safe zones, prefer showing over writing text.
6. Three complete example scripts (softmax, PWM, BFS).
7. A checklist Claude must follow before saying a video is done: render `--draft`, extract stills at every mark (`blueprint stills`), **look at them**, fix overlaps/clipping, then render final.

---

## 13. Engineering conventions

- Python 3.11+, type hints everywhere, `ruff` + `pytest`.
- Readable code: split each function into small steps, with a short plain-language comment above each step saying what it does and why. Favour simple over clever.
- **Visual tests:** for each gallery scene, render the last frame at low quality and compare to a stored PNG (perceptual diff with a tolerance). Re-approve snapshots on purpose, never automatically.
- **Look at your output.** After any visual change, render stills and open the PNGs before calling it done. Most bugs here are visual (overlaps, off-screen text, wrong colors) and tests won't catch all of them.
- Keep render times sane: `--draft` = 480p/15fps, preview = 720p/30fps, final = 1080p/60fps.
- Large media (`voice/`, renders) are git-ignored. Scripts and `timings.json` are committed.

---

## 14. Open questions (ask Rocket when you reach them, don't block earlier phases)

- Channel name / logo for the intro-outro stinger.
- Background music: none in-engine for now (added in his editor). Revisit later?
- Captions: not in v1. If added later, word-level timing from `timings.json` makes it easy.
- Does he want a `blueprint watch` live-reload preview while editing a script?
