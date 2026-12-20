# Components (generated: do not edit; run `python -m blueprint.compiler.docs`)

Use a component with the action `show: { component: Name, id: x, region: main, ... }`.
Colors: `blue`, `yellow`, `green`, `red`, `orange`, `purple`, `text`, `muted`, `line` or `#RRGGBB`. `FunctionPlot.function` is one of: `exp`, `sigmoid`, `tanh`, `relu`, `square`, `sin`, `cos`, `log`, `linear`.
Width/height are filled from the region automatically; `size: [w, h]` scales them as fractions of it.

## Title

Scene title in the primary text color.

| argument | default |
|---|---|
| `text` | **required** |
| `size_px` | `None` |
| `color` | `None` |

```yaml
show: { component: Title, id: t, text: "What is softmax?", region: title }
```

## Label

Caption or annotation. `mono=True` uses IBM Plex Mono for hardware labels and pin names.

| argument | default |
|---|---|
| `text` | **required** |
| `size_px` | `None` |
| `muted` | `True` |
| `mono` | `False` |
| `color` | `None` |
| `max_width` | `None` |
| `weight` | `'NORMAL'` |

```yaml
show: { component: Label, id: note, text: "bigger stays bigger", muted: false, region: footer }
```

## Arrow

Thin technical arrow in line-work color (or an accent).

| argument | default |
|---|---|
| `from` | **required** |
| `to` | **required** |
| `color` | `None` |
| `emphasis` | `False` |
| `buff` | `0.1` |

```yaml
show: { component: Arrow, id: a, from: btns, to: chart, region: main }
```

## Callout

A short note in a card, with a leader line ending in a dot at what it's about.

| argument | default |
|---|---|
| `text` | **required** |
| `color` | `None` |
| `max_width` | `None` |
| `size_px` | `None` |

Verbs (used with `call: { target: id, verb: name, args: {...} }`):

- `appear(run_time=0.8)` Card fades in, then the leader draws out to the target.

Showing it plays `appear` (otherwise it fades in).

```yaml
show: { component: Callout, id: note, text: "one is negative", color: red, region: footer,
        target: chart.bar_3, edge: right, elbow: true }
```

## Counter

A label and an animated number, e.g. "sum = 1.000".

| argument | default |
|---|---|
| `label` | **required** |
| `value` | `0.0` |
| `decimals` | `3` |
| `size_px` | `None` |
| `color` | `None` |

Verbs (used with `call: { target: id, verb: name, args: {...} }`):

- `count_to(value, run_time=1.0)`

```yaml
show: { component: Counter, id: total, label: "sum =", value: 0, decimals: 3, region: footer }
```

## ButtonRow

A row of keycaps (e.g. LEFT · RIGHT · JUMP · RUN) that can light up and show probabilities.

| argument | default |
|---|---|
| `labels` | **required** |
| `width` | `6.0` |

Verbs (used with `call: { target: id, verb: name, args: {...} }`):

- `light(i, color=None, run_time=0.3)`
- `unlight(i, run_time=0.3)`
- `show_probs(probs=None, run_time=1.0)` Little bars under each key with a percentage readout (built by `build_probs` if needed).
- `roulette(order, final, step_time=0.12)` Flick a highlight across keys in `order`, landing on `final` (a random sample, visually).

Parts you can reference as `id.part` (targets, highlights, camera): key_N, label_N (N from 0).

```yaml
show: { component: ButtonRow, id: btns, labels: [LEFT, RIGHT, JUMP, RUN], region: main }
```

## Slider

A labeled slider (e.g. temperature T) driven by `self.tracker`.

| argument | default |
|---|---|
| `label` | **required** |
| `min_value` | **required** |
| `max_value` | **required** |
| `value` | **required** |
| `width` | `4.0` |
| `decimals` | `1` |

Verbs (used with `call: { target: id, verb: name, args: {...} }`):

- `slide_to(value, run_time=1.5)`

```yaml
show: { component: Slider, id: temp, label: 'T =', min_value: 0.2, max_value: 5, value: 1, region: aux }
```

## CodeBlock

Syntax-highlighted code in an editor window (rounded card, three dots, filename tab, gutter).

| argument | default |
|---|---|
| `code` | **required** |
| `language` | `'python'` |
| `filename` | `None` |
| `font_px` | `36` |
| `show_gutter` | `True` |
| `window_dots` | `True` |

Verbs (used with `call: { target: id, verb: name, args: {...} }`):

- `type_on(run_time=2.5, chrome_time=0.5)` Window fades in, then each line's number and characters appear in reading order.
- `highlight_lines(lines, color=None, run_time=0.4)` Editor line-highlight band behind the given lines.
- `clear_highlights(run_time=0.3)`
- `dim_except(lines, opacity=0.3, run_time=0.5)` Fade every line (code and gutter number) except `lines`, empty lines included.
- `undim(run_time=0.5)`
- `show_value(line, text, run_time=0.6)` Ghost text (comment color, italic) after the end of `line`, like an inline debugger value.

Parts you can reference as `id.part` (targets, highlights, camera): line_N (N from 1).

Showing it plays `type_on` (otherwise it fades in).

```yaml
show: { component: CodeBlock, id: code, language: python, filename: softmax.py, region: main,
        code: "def softmax(z):\n    e = np.exp(z)\n    return e / e.sum()" }
```

## Equation

TeX built from named parts. Write sums out term by term, not with Sigma (Rocket's style).

| argument | default |
|---|---|
| `parts` | **required** |
| `size_px` | `None` |
| `color` | `None` |

Verbs (used with `call: { target: id, verb: name, args: {...} }`):

- `write_parts(names, run_time=1.0, lag_ratio=0.6)` Write the named parts one after another.
- `set_part_color(name, color)` Color one named part (not called `color`: that would shadow Manim's color property).

```yaml
show: { component: Equation, id: eq, region: main,
        parts: [[lhs, "\\mathrm{softmax}(z_1)"], [eq, "="], [num, "e^{z_1}"]] }
```

## FunctionPlot

Axes + y = f(x) curve, sized to `width` x `height` units.

| argument | default |
|---|---|
| `function` | **required** |
| `x_range` | `(-2, 2, 1)` |
| `y_range` | `(0, 8, 2)` |
| `width` | `6.0` |
| `height` | `4.0` |
| `label` | `None` |
| `color` | `None` |

Verbs (used with `call: { target: id, verb: name, args: {...} }`):

- `draw(run_time=1.5)`
- `rise(x, color=None, decimals=3, run_time=1.2)` A dot appears at (x, 0), climbs to (x, f(x)); a dashed guide reads the value off the y-axis.

Showing it plays `draw` (otherwise it fades in).

```yaml
show: { component: FunctionPlot, id: plot, function: exp, x_range: [-1.5, 2.5, 1],
        y_range: [0, 8, 2], label: "y = e^x", region: main }
```

## BarChart

Bars on a zero line, category labels underneath, value readouts at each bar tip.

| argument | default |
|---|---|
| `values` | **required** |
| `labels` | **required** |
| `width` | `6.0` |
| `height` | `4.0` |
| `decimals` | `1` |
| `color` | `None` |
| `y_max` | `None` |

Verbs (used with `call: { target: id, verb: name, args: {...} }`):

- `grow(run_time=1.2)` Zero line and labels fade in, bars grow out of the zero line, readouts follow.
- `animate_values(values, decimals=None, color=None, run_time=1.5)` Morph bars (and their readouts) to new values; the y-scale follows along.

Parts you can reference as `id.part` (targets, highlights, camera): bar_N, readout_N, label_N (N from 0).

Showing it plays `grow` (otherwise it fades in).

```yaml
show: { component: BarChart, id: logits, values: [2.0, 1.0, 0.1, -1.0],
        labels: [LEFT, RIGHT, JUMP, RUN], decimals: 1, region: aux }
```

## NeuralLayer

Layers of nodes (e.g. [3, 5, 4]) with all-to-all edges; optional labels on the output nodes.

| argument | default |
|---|---|
| `layers` | **required** |
| `width` | `5.0` |
| `height` | `3.5` |
| `output_labels` | `None` |

Verbs (used with `call: { target: id, verb: name, args: {...} }`):

- `build(run_time=1.5)` Nodes pop in column by column, then edges draw.
- `forward(run_time=1.5, color=None)` A pulse of light flows through each edge layer and the nodes light up behind it.

Parts you can reference as `id.part` (targets, highlights, camera): output_N, column_N (N from 0).

Showing it plays `build` (otherwise it fades in).

```yaml
show: { component: NeuralLayer, id: net, layers: [3, 5, 4], output_labels: [LEFT, RIGHT, JUMP, RUN], region: main }
```

## Level

A strip of ground tiles with the agent on the left and an enemy ahead.

| argument | default |
|---|---|
| `width` | `7.0` |
| `height` | `3.0` |

Verbs (used with `call: { target: id, verb: name, args: {...} }`):

- `step_agent(dx, run_time=0.6)`
- `hop_over_enemy(run_time=1.0)` Arc the agent over the enemy, landing the same distance past it.

Parts you can reference as `id.part` (targets, highlights, camera): agent, enemy.

```yaml
show: { component: Level, id: level, region: main }
```

## Stinger

Logo mark + name. Verb: `play_in()`.

| argument | default |
|---|---|
| `name` | `'BLUEPRINT'` |
| `size` | `1.4` |

Verbs (used with `call: { target: id, verb: name, args: {...} }`):

- `play_in(run_time=2.0)`

Showing it plays `play_in` (otherwise it fades in).

```yaml
show: { component: Stinger, id: logo, name: BLUEPRINT, region: main }
```

## Group

Arrange child components in a column (`down`) or row (`right`) and place them as one unit.

| argument | default |
|---|---|
| `children` | **required** |
| `arrange` | `'down'` |
| `buff` | `0.5` |

```yaml
show: { component: Group, id: game, arrange: down, region: body,
        children: [ {component: Level, id: level}, {component: ButtonRow, id: btns, labels: [A, B]} ] }
```
