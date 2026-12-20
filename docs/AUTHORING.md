# Authoring a Blueprint video

You write **one file**: `videos/<name>/script.yaml`. You never edit library code. Read this page, then
`docs/COMPONENTS.md` (every component, argument and verb), then copy the closest example below.

## Workflow (do these in order)

1. `bp new <name>`: creates `videos/<name>/script.yaml` from a template. (Or copy `videos/softmax/script.yaml`.)
2. Write the script (rules below). Aim for 6-10 scenes of 2-4 steps each.
3. `bp check videos/<name>`: validates without rendering. Every problem prints with its
   line number and a "Did you mean". Fix them all and re-run until it prints `OK`.
4. `bp render videos/<name> --format reel --draft --stills`: fast draft render. It also saves
   a PNG at the end of every step in `videos/<name>/renders/stills/`.
5. **Open the PNGs and look at them.** Check the checklist at the bottom. Fix and re-render only what changed
   with `--only <scene_class_name>` (the scene `id` in CamelCase, e.g. `step_one` -> `StepOne`).
6. Repeat for `--format long` if the script has long-form. `--final` renders 1080p/60fps.

Run `bp ...` from any terminal (`bp.cmd` fixes the LaTeX PATH and switches to the repo folder, so `videos/...` paths work).

## Mental model

- A **video** is a list of **scenes**. Each scene renders independently, so it starts empty.
- A scene is a list of **steps**. A step is one narration sentence (`say:`) plus the **actions** (`do:`) that happen while it is spoken.
- `[[mark]]` inside `say:` marks the spoken moment where an action should start: `at: mark`.
  Put the mark right *after* the word the visual illustrates. Without `at:`, an action starts immediately.
- Voice is recorded later; until then timing is estimated from the text (150 wpm). Keep `say` to one sentence per step.
- To keep something on screen from one scene to the next, list it under `setup:` in the next scene (it appears instantly,
  in the same place). Use YAML anchors to avoid retyping (see `_anchors` in the softmax example).

## Script shape

```yaml
title: What is softmax?
formats: [reel, short, long]        # default: all three
scenes:
  - id: hook                         # unique; becomes the class name for --only
    setup: []                        # optional: components already on screen
    steps:
      - say: "Sentence with a mark here. [[m]]"
        do:
          - show: { component: Title, id: t, text: "Hello", region: title }
            together: true           # play at the same time as the NEXT action
          - show: { component: BarChart, id: chart, values: [1, 2], labels: [A, B], region: aux }
            at: m                    # start when the narrator says "mark m"
            run_time: 1.2            # optional; default fills the time to the next mark
      - run_time: 0.5                # a step with no `say` is a visual beat
        do:
          - clear: true
```

## Pacing and subtitles (both optional)

```yaml
title: What is softmax?
pace: 1.3          # 1.0 normal; bigger = faster, smaller = slower (must be > 0)
subtitles: true    # show each step's `say:` as a caption at the bottom
scenes:
  - id: hook
    pace: 1.6      # optional: this scene only
    steps:
      - say: "Long sentence for the voice. [[m]]"
        subtitle: "Short caption"   # optional: different caption text
      - say: "No caption on this one."
        subtitle: false             # optional: hide the caption for this step
```

- `pace` scales every step's length and the default animation speed. Explicit `run_time:` and `wait:` are exact seconds and are not scaled.
- Captions are the `say:` text with the `[[marks]]` removed. A `.srt` file is written next to the video (e.g. `reel_draft.srt`) for YouTube or editors.
- Captions sit in the `footer` region, so avoid putting other things there when `subtitles: true`.

## Actions (exactly one verb per action)

| verb | meaning |
|---|---|
| `show: {component, id, region, ...}` | create, place and animate in (see COMPONENTS.md) |
| `hide: id` or `hide: [a, b]` | fade out |
| `call: {target: id, verb: name, args: {...}}` | run a component verb (`grow`, `type_on`, `light`, ...) |
| `highlight: {target: id or id.part, kind: box\|underline, color}` | draw attention. For code: `target: code, line: 4, text: "np.exp("` |
| `wait: seconds` | pause |
| `camera: {focus: id, zoom: 1.6}` or `camera: reset` | zoom to something |
| `clear: true` | fade everything out (end a scene with this unless the next scene's `setup:` continues it) |

Action keys: `at`, `run_time`, `together`. `show` extras: `grow: true` (fill the region), `padding`, `defer: true`
(place without revealing), `size: [w, h]` (fractions of the region), `layout: { reel: { region: aux } }` (per-format override).

References are `id` or `id.part`, e.g. `chart.bar_3`, `code.line_4`, `eq.num`. Parts per component are listed in COMPONENTS.md.

## Layout rules

- Always give `region:`. Never use coordinates. Regions: `title`, `main`, `aux`, `footer`, `body` (main+aux), `full`.
  In vertical formats (reel/short) main is above aux; in long they sit side by side. The same script serves both.
- Colors by theme name: `blue` (step 1 / inputs), `yellow` (step 2 / emphasis), `green` (results), `red` (problems), `orange`, `purple`, `muted`. Never invent hex colors.
- One idea per step, at most ~4 things on screen. Prefer `hide`/`clear` over piling up.
- Text must stay readable on a phone: components warn when text would fall below the minimum (48 px reel/short,
  32 px long). If a warning appears, shorten the text, move it to a roomier region with `layout:`, or split the step.

## Style rules

- Narration is conversational and short. Numbers on screen must match the narration and be *computed*, not guessed.
- Explain with the visual first, the name second ("these raw scores are called logits").
- Use blue for the first idea and yellow for the second consistently across scenes (`Title` accepts `t2c: { "Step 1:": blue }`).
- End with a `Stinger` and a "next:" teaser.

## Escape hatch

If no component fits, write a scene by hand: `- id: custom` / `python: custom.py:ClassName` (a `BlueprintScene`
subclass in a file next to the script). `videos/softmax/softmax.py` shows how: use `self.step(...)`, `self.place(...)`,
`self.region(...)`. Use it sparingly; prefer adding a component (see PLAN.md) to hand-coding.

## Examples

- `videos/softmax/script.yaml`: a full explainer (game, network, bars, plot, code, formula). The one hand-built scene (`step_two`) uses the escape hatch.
- Minimal two-scene script:

```yaml
title: Why PWM dims an LED
scenes:
  - id: intro
    steps:
      - say: "An LED is either on or off. [[bar]]"
        do:
          - show: { component: Title, id: t, text: "Dimming with PWM", region: title }
            together: true
          - show: { component: BarChart, id: duty, values: [0.25, 0.5, 0.75], labels: [25%, 50%, 75%],
                    decimals: 2, region: main }
            at: bar
      - say: "Turn it on and off fast enough and your eye sees the average. [[avg]]"
        do:
          - call: { target: duty, verb: animate_values, args: { values: [0.8, 0.5, 0.2], decimals: 2 } }
            at: avg
  - id: outro
    steps:
      - say: "Next time: servo motors. [[next]]"
        do:
          - show: { component: Stinger, id: logo, name: BLUEPRINT, region: main }
          - show: { component: Label, id: nxt, text: "next: servo motors", muted: false, region: aux }
            at: next
```

## Checklist before saying "done"

1. `blueprint check` prints `OK`.
2. Rendered in every format the script targets (reel at least) with **no warnings** about safe area or text size.
3. Opened the step-end PNGs: nothing overlaps, clipped, or off-screen; text readable; each step's visual matches its sentence.
4. Numbers verified against a computation, not typed from memory.
5. Told the user what was rendered, where (`videos/<name>/renders/`), and what to review (`say` lines are drafts to rewrite).
