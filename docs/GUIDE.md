# How to make a video, start to finish

This guide takes you from an idea to a finished video file. It assumes you know nothing about the tool.

**What you get:** you write one text file (`script.yaml`) describing what is said and what appears on screen. One command turns it into a video. The video has animations and, if you want, captions. It has **no audio**: you add your voice afterwards (step 8).

**Reference pages** (look things up here, you don't have to read them first):
- [COMPONENTS.md](COMPONENTS.md): every visual you can show, with its exact options.
- [AUTHORING.md](AUTHORING.md): a short rulebook, written for Claude.

---

## 1. The big picture

```
Idea → Script in a Google Doc → script.yaml → check → draft render → look at it → fix → final render → add voice → upload
```

| Step | What you do | Time |
|---|---|---|
| 1. Write the script | Plain sentences in a Google Doc | You |
| 2. Plan the visuals | Next to each sentence, note what should be on screen | You |
| 3. Write `script.yaml` | Convert the doc into the YAML format (yourself, or with Claude) | You / Claude |
| 4. Check | `.\bp check` finds mistakes without rendering | seconds |
| 5. Draft render | `.\bp render ... --draft --stills` makes a fast, low-quality video and screenshots | about a minute |
| 6. Look and fix | Open the screenshots, fix problems, repeat 4–5 | You / Claude |
| 7. Final render | `.\bp render ... --final` makes the 1080p video | several minutes |
| 8. Add voice and captions | Record your voice and combine it with the video in an editor | You |

---

## 2. Before you start

You need a terminal open **in the project folder** (`script-to-frame`). In VS Code: Terminal → New Terminal.

The command is `bp`. In the VS Code terminal (PowerShell) you must type it as `.\bp`. Test it:

```
.\bp --help
```

If you see a list of commands, you're ready. In this guide every command is written `.\bp ...`; run them all from the project folder. (If you use the old Command Prompt, plain `bp` also works.)

All commands below are run from the project folder.

---

## 3. Write the script (Google Doc)

Write your narration the way you'd say it out loud. Then organise it:

1. **Split it into scenes.** A scene is one idea (for example "the problem", "the formula", "the code"). Aim for 6–10 scenes.
2. **Split each scene into steps.** A step is **one sentence** of narration plus the visuals that go with it. Aim for 2–4 steps per scene.
3. **Next to each sentence, write what should appear on screen**, in plain words.

Example of a good doc:

```
SCENE 1: hook
  Say: "An LED is either on or off."
  Screen: title "Dimming with PWM", then a bar chart of 25%, 50%, 75%
  Say: "Switch it fast enough and your eye sees the average."
  Screen: the bars change to 80%, 50%, 20%

SCENE 2: outro
  Say: "Next time: servo motors."
  Screen: the BLUEPRINT logo, and the text "next: servo motors"
```

Tips that make videos better:
- **One sentence per step.** Short sentences. Conversational.
- **Show the picture first, then name it.** "These raw scores are called logits," while the bars are already on screen.
- **At most about 4 things on screen at once.** Remove things you're done with.
- **Numbers on screen must be real.** Compute them; don't guess.
- **Phones are small.** Keep on-screen text short.

---

## 4. Turn the doc into `script.yaml`

### 4a. Create the file

```
.\bp new my_video
```

This creates `videos/my_video/script.yaml` with a tiny working example. Open it. (`my_video` can be any name with no spaces.)

### 4b. Option 1: let Claude write it

Paste your doc into Claude Code and say something like:

> Read docs/AUTHORING.md and docs/COMPONENTS.md. Here is my script: *(paste)*. Write videos/my_video/script.yaml, run `.\bp check` until it says OK, then render a draft with stills and look at them.

Claude is set up to follow the rules in this repo. You still review the result in step 6.

### 4c. Option 2: write it yourself

Read section 5 (the format), then edit the file.

---

## 5. The script format

YAML is a text format where **indentation matters** (use spaces, never tabs) and `key: value` pairs describe things. A script has this shape:

```yaml
title: Why PWM dims an LED          # required
pace: 1.0                           # optional: speed (see below)
subtitles: true                     # optional: show captions
scenes:                             # required: the list of scenes
  - id: intro                       # each scene has a unique id
    steps:
      - say: "An LED is either on or off. [[bar]]"
        do:
          - show: { component: Title, id: t, text: "Dimming with PWM", region: title }
            together: true
          - show: { component: BarChart, id: duty, values: [0.25, 0.5, 0.75],
                    labels: [25%, 50%, 75%], decimals: 2, region: main }
            at: bar
```

Lines starting with `-` are list items. Lines starting with `#` are comments (ignored).

### 5.1 The top-level settings

| Key | Meaning | Default |
|---|---|---|
| `title` | Name of the video (required) | |
| `pace` | Speed. `1.0` normal, `1.3` faster, `0.8` slower. Must be above 0. | `1.0` |
| `subtitles` | `true` shows each step's `say:` as a caption | `false` |
| `formats` | Which shapes to make: any of `reel`, `short`, `long` | all three |
| `theme` | Colour theme | `blueprint3b1b` (the only one) |
| `scenes` | The list of scenes (required) | |

The three formats:

| Format | Shape | Use |
|---|---|---|
| `reel` | vertical 1080×1920 | Instagram Reels |
| `short` | vertical 1080×1920 | YouTube Shorts (different safe margins than reel) |
| `long` | horizontal 1920×1080 | normal YouTube videos |

**One script makes all three.** The layout adapts: in vertical formats `main` is above `aux`; in `long` they sit side by side.

### 5.2 Scenes

Each scene has:

| Key | Meaning |
|---|---|
| `id` | Unique name, e.g. `hook`. Used when re-rendering one scene. |
| `steps` | The list of steps (required) |
| `pace` | Optional: overrides the speed for this scene only |
| `setup` | Optional: things already on screen when the scene starts (see below) |
| `grid` | Background grid: `off`, `faint` (default) or `full` |
| `formats` | Optional: only include this scene in some formats |

**Every scene starts empty.** Scenes are rendered separately and joined. To carry something over from the previous scene, list it under `setup:` (it appears instantly in the same place). To avoid typing it twice, use a YAML anchor: define it once under a key starting with `_` (such as `_anchors:`), mark it `&name`, and reuse it as `*name`. `videos/softmax/script.yaml` shows this.

End a scene with `- clear: true` unless the next scene's `setup:` continues it.

### 5.3 Steps

A step has:

| Key | Meaning |
|---|---|
| `say` | One sentence of narration. It sets how long the step lasts. |
| `do` | The list of actions that happen during the step |
| `subtitle` | Optional caption text if you want it different from `say`. `false` hides the caption for this step. |
| `run_time` | Seconds. Only used for a step with no `say` (a silent beat). |

**How long does a step last?** The tool estimates how long you'd take to say the sentence (about 150 words per minute, with small pauses at commas and full stops), then divides by `pace`. If the animations take longer than the sentence, the step just lasts longer.

### 5.4 Marks: making a picture appear on a word

Put `[[name]]` in the sentence, **right after the word the visual illustrates**. An action with `at: name` starts at that moment.

```yaml
- say: "These raw scores are called logits. [[bars]]"
  do:
    - show: { component: BarChart, id: chart, ..., region: aux }
      at: bars
```

- Mark names are letters, numbers, `_` or `-`. Each name can be used once per step.
- Marks are invisible. They're removed from captions.
- An action without `at:` starts immediately.

### 5.5 Actions: the things you can do

Every action in `do:` has **exactly one** of these verbs:

| Verb | What it does | Example |
|---|---|---|
| `show` | Create a component and animate it in | `show: { component: BarChart, id: chart, values: [1, 2], labels: [A, B], region: aux }` |
| `hide` | Fade out one or more things by id | `hide: t` or `hide: [t, chart]` |
| `call` | Run an animation on something already shown | `call: { target: chart, verb: animate_values, args: { values: [3, 1] } }` |
| `highlight` | Draw a box or underline around something | `highlight: { target: chart.bar_3, kind: box, color: red }` |
| `wait` | Pause for some seconds | `wait: 0.5` |
| `camera` | Zoom to something, or back | `camera: { focus: chart, zoom: 1.6 }` or `camera: reset` |
| `clear` | Fade out everything | `clear: true` |

Extra keys on any action:

| Key | Meaning |
|---|---|
| `at: mark` | Start when the narration reaches `[[mark]]` |
| `run_time: 1.2` | How long the animation takes, in seconds (default: fills the time until the next mark) |
| `together: true` | Play at the same time as the **next** action in the list |

`show` also accepts: `grow: true` (fill the region), `padding`, `defer: true` (place it but don't reveal it yet), `size: [w, h]` (fractions of the region), and `layout:` (per-format overrides, e.g. `layout: { reel: { region: aux } }`).

**Highlighting code:** `highlight: { target: code, line: 4, text: "np.exp(" }` boxes that text on line 4.

### 5.6 Ids and parts

Give things you'll refer to later an `id:`. Ids must be unique inside a scene.

Some components have **parts** you can point at with `id.part`: `chart.bar_3` (the fourth bar; counting starts at 0 for charts), `code.line_4` (the fourth line; counting starts at 1 for code), `net.output_2`. Each component's parts are listed in COMPONENTS.md.

### 5.7 Regions: where things go

Never use coordinates. Say which region:

| Region | Where |
|---|---|
| `title` | top strip |
| `main` | big area (above `aux` on vertical, left on `long`) |
| `aux` | second area |
| `footer` | bottom strip (captions also use this) |
| `body` | `main` and `aux` together |
| `full` | the whole safe area |

### 5.8 Colours

Use names: `blue` (inputs / first idea), `yellow` (emphasis / second idea), `green` (results), `red` (problems), `orange`, `purple`, `text`, `muted`, `line`. Use blue for the first idea and yellow for the second throughout a video, so viewers learn the pattern. A hex code (`#RRGGBB`) is allowed but avoid it.

### 5.9 Components: what you can show

Exact options for each are in [COMPONENTS.md](COMPONENTS.md).

| Component | Use it for |
|---|---|
| `Title` | Heading |
| `Label` | Small text or a caption |
| `Callout` | A note in a card with a line pointing at something |
| `Arrow` | An arrow between two things |
| `Counter` | A number that counts up or down |
| `BarChart` | Bars (animate to new values) |
| `FunctionPlot` | A curve such as `exp`, `sigmoid`, `relu` |
| `Equation` | Maths, written part by part |
| `CodeBlock` | Highlighted code in an editor window; types on |
| `NeuralLayer` | A small neural network diagram |
| `Slider` | A labelled slider that moves |
| `ButtonRow` | Game-controller style keys |
| `Level` | A tiny platformer scene |
| `Group` | Arrange several components as one unit |
| `Stinger` | The logo animation for the end |

### 5.10 Pacing and captions

```yaml
pace: 1.3          # whole video 30% faster
subtitles: true
scenes:
  - id: intro
    pace: 1.6      # this scene only
    steps:
      - say: "A long sentence that the voice will say."
        subtitle: "A short caption"
      - say: "No caption here."
        subtitle: false
```

- `pace` changes step lengths and default animation speed. `wait:` and explicit `run_time:` are exact seconds and don't change.
- Captions appear at the bottom (footer). Don't put other things in `footer` when captions are on.
- Each render also writes a `.srt` caption file next to the video.

### 5.11 When no component fits

You can write a scene in Python instead (`python: custom.py:ClassName`). `videos/softmax/softmax.py` shows how. Use it rarely. Ask Claude for help.

---

## 6. Check, render, look

Replace `my_video` with your folder name.

### 6.1 Check (no rendering, seconds)

```
.\bp check videos/my_video
```

It prints `OK` or a list of problems like:

```
script.yaml:12: unknown component `BarChar`. Did you mean `BarChart`?
```

The number is the line to fix. Fix everything, run again, repeat until `OK`.

### 6.2 Draft render

```
.\bp render videos/my_video --format reel --draft --stills
```

- `--format` is `reel`, `short` or `long` (you can list several: `--format reel long`).
- `--draft` is small and fast (480p, 15 frames per second). Use it while working.
- `--stills` saves a screenshot at the end of **every step**.

Other quality options: `--quality preview` (720p, 30 fps, the default) and `--final` (1080p, 60 fps).

Output (all inside `videos/my_video/renders/`):

| File | What it is |
|---|---|
| `reel_draft.mp4` | The video |
| `reel_draft.srt` | Captions (only if `subtitles: true`) |
| `stills/reel_draft/` | The screenshots, named with step number and time |
| `scenes/` | One clip per scene (internal) |

To watch quickly at 720p and open the player automatically: `.\bp preview videos/my_video --format reel`.

### 6.3 Look at the screenshots

This is the most important step. Open the PNGs in `stills/` and check:

- Nothing overlaps, is cut off, or leaves the screen.
- Text is big enough to read on a phone.
- Each screenshot matches its sentence.
- Numbers match the narration.
- There are no warnings in the terminal about "safe area" or "text size".

Warnings look like `extends outside the safe area` or text falling below the minimum size. Fix them by shortening text, moving the item to a roomier region with `layout:`, or splitting the step into two.

Add `--safe-zones` to a render to draw the safe-area outline over the video, which helps when something is clipped.

### 6.4 Fix and re-render only what changed

A scene's name for `--only` is its `id` in CamelCase: `raw_scores` becomes `RawScores`.

```
.\bp render videos/my_video --format reel --draft --stills --only RawScores
```

The other scenes reuse their old clips. **If you changed `pace`, `subtitles`, or anything that affects every scene, leave out `--only` so everything re-renders.**

---

## 7. Final render

When the draft looks right in every format you need:

```
.\bp render videos/my_video --format reel short long --final
```

Look at the stills once more (add `--stills`). The finished videos are in `videos/my_video/renders/` as `reel_final.mp4`, `short_final.mp4`, `long_final.mp4`. The `renders/` folder isn't saved in git, so copy out anything you want to keep.

---

## 8. Add your voice and upload

The tool makes **silent** video. Pacing is based on an estimate of how fast you speak, so a recording will not line up perfectly by itself. The practical workflow:

1. **Write the script first, and read it aloud** (the `say:` lines). Time yourself. If you're slower or faster than the video, change `pace:` and re-render (without `--only`). If you speak at about 150 words per minute, `pace: 1.0` is right. Adjust until the video is about as long as your reading.
2. **Record your voice** in any recorder.
3. **Combine in a video editor** (CapCut, DaVinci Resolve, Premiere, etc.): put the final video on the timeline, lay your voice on top, and nudge individual cuts if a visual lands slightly off.
4. **Captions:** either upload the `.srt` file to YouTube (it accepts subtitle files) or import it in your editor. Or turn on `subtitles: true` to have captions burned into the video.
5. **Export and upload.**

Automatic alignment of the animations to a recorded voice is planned but not built yet.

---

## 9. Common problems

| Problem | Fix |
|---|---|
| `bp` not recognised | In PowerShell type `.\bp`, and make sure the terminal is in the `script-to-frame` folder |
| YAML syntax error | Check indentation (spaces only, no tabs), quotes around text containing `:`, and matching `{ }` and `[ ]` |
| `unknown mark` | The name after `at:` must match a `[[name]]` in the **same step's** `say:` |
| `region is required` | Add `region: main` (or another region) to every `show` |
| `id ... already used` | Each id may be used once per scene; use different names |
| Text outside safe area / too small | Shorten the text, change region, or split the step |
| Video too fast or slow | Change `pace` and re-render without `--only` |
| Math (`Equation`) fails to render | LaTeX is missing from the PATH. `.\bp` fixes it automatically, so always run things through it |
| Edited something but the video didn't change | You used `--only` with the wrong scene name, or rendered a different format |

If something is still stuck, paste the full error into Claude Code.

---

## 10. Cheat sheet

```
.\bp new my_video                                          create a starting script
.\bp check videos/my_video                                 find mistakes (fast)
.\bp render videos/my_video --format reel --draft --stills draft + screenshots
.\bp render videos/my_video --format reel --draft --only RawScores   redo one scene
.\bp preview videos/my_video --format reel                 720p and open the player
.\bp render videos/my_video --format reel short long --final   final videos
```
