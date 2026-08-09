# Stable Diffusion Dynamic Prompts extension for ForgeNeo

A ForgeNeo-focused fork of [adieyal/sd-dynamic-prompts](https://github.com/adieyal/sd-dynamic-prompts) that implements an expressive template language for random or combinatorial prompt generation, deep wildcard directory structures, and an optional **Balanced Wildcard Selection** mode for reducing short-term repetition and selection bias in wildcard files.

This fork is made for **ForgeNeo** with **Python 3.13 support**. Compatibility with AUTOMATIC1111, other Stable Diffusion WebUI forks, other Forge versions, or related software is not guaranteed.

> **Note**
> Balanced Wildcard Selection is **disabled by default**. When disabled, Dynamic Prompts uses the normal upstream random behavior.

Looking for ComfyUI nodes? See [adieyal/comfyui-dynamicprompts](https://github.com/adieyal/comfyui-dynamicprompts).

<p align="center">
    <a href="docs/SYNTAX.md"><img src="images/icon-syntax.png" valign="middle" style="height:60px;margin-right:10px"/></a>
    <a href="docs/tutorial.md"><img src="images/icon-tutorial.png" valign="middle" style="height:60px;margin-right:10px"/></a>
    <a href="docs/CHANGELOG.md"><img src="images/icon-changelog.png" valign="middle" style="height:60px"/></a>
</p>

<img src="images/extension.png"/>

## Table of Contents

- [Basic Usage](#basic-usage)
- [Installation](#installation)
- [Configuration](#configuration)
  - [Changing syntax](#changing-syntax)
  - [Wildcard settings](#wildcard-settings)
  - [Balanced Wildcard Selection](#balanced-wildcard-selection)
    - [How it works](#how-it-works)
    - [Nested wildcards](#nested-wildcards)
    - [Independent history per wildcard](#independent-history-per-wildcard)
    - [Alias-aware history](#alias-aware-history)
    - [History reset interval](#history-reset-interval)
    - [Weighted wildcard lines](#weighted-wildcard-lines)
    - [Variant syntax and weights](#variant-syntax-and-weights)
    - [Positive and negative prompts](#positive-and-negative-prompts)
    - [Manual reset](#manual-reset)
    - [Combinatorial mode](#combinatorial-mode)
- [Troubleshooting](#troubleshooting)
- [Compatible Scripts](#compatible-scripts)
- [Template syntax](#template-syntax)
  - [Fuzzy Glob/recursive wildcard file/directory matching](#fuzzy-globrecursive-wildcard-filedirectory-matching)
- [Combinatorial Generation](#combinatorial-generation)
  - [Combinatorial Batches](#combinatorial-batches)
  - [Increasing the maximum number of generations](#increasing-the-maximum-number-of-generations)
- [Fixed seed](#fixed-seed)
- [Magic Prompt](#magic-prompt)
  - [Other models](#other-models)
- [I'm feeling lucky](#im-feeling-lucky)
- [Attention grabber](#attention-grabber)
- [Write prompts to file](#write-prompts-to-file)
- [Jinja2 templates](#jinja2-templates)
- [WILDCARD_DIR](#wildcard_dir)
- [Collections](#collections)
- [Dynamic Prompts and Random Seeds](#dynamic-prompts-and-random-seeds)
  - [Without Dynamic Prompts Enabled](#without-dynamic-prompts-enabled)
  - [With Dynamic Prompts Enabled in Random/Standard Mode](#with-dynamic-prompts-enabled-in-randomstandard-mode)
  - [Variation Seeds with Dynamic Prompts](#variation-seeds-with-dynamic-prompts)
  - [Combinatorial Mode with Variation Strength > 0](#combinatorial-mode-with-variation-strength--0)

---

## Basic Usage

Dynamic Prompts supports normal variant syntax:

```text
A {house|apartment|lodge|cottage} in {summer|winter|autumn|spring} by {2$$artist1|artist2|artist3}
```

Possible results include:

- A **house** in **summer** by **artist1**, **artist2**
- A **lodge** in **autumn** by **artist3**, **artist1**
- A **cottage** in **winter** by **artist2**, **artist3**

You can also select random strings from wildcard files. If `seasons.txt` exists in `WILDCARD_DIR`:

```text
__seasons__ is coming
```

Possible results include:

- Winter is coming
- Spring is coming

The same wildcard can be used multiple times:

```text
I love __seasons__ better than __seasons__
```

More complete syntax documentation is available in [docs/SYNTAX.md](docs/SYNTAX.md), and the original tutorial is available in [docs/tutorial.md](docs/tutorial.md).

---

## Installation

This repository is intended to be installed as the `sd-dynamic-prompts` extension inside ForgeNeo.

### Install from ForgeNeo

Use ForgeNeo's extension installation UI and install **this fork's repository URL**.

### Manual installation

From the ForgeNeo/WebUI root directory:

```shell
git clone <URL-OF-THIS-FORK> extensions/sd-dynamic-prompts
```

Then restart ForgeNeo.

> If you already have another `sd-dynamic-prompts` installation, back it up or remove/rename it before installing this fork. Do not keep two active copies of the same extension.

Wildcard files can be placed under:

```text
extensions/sd-dynamic-prompts/wildcards
```

or in the wildcard directory configured by ForgeNeo/Dynamic Prompts.

---

## Configuration

Dynamic Prompts settings are available in ForgeNeo under the Dynamic Prompts section.

### Changing syntax

By default, variant syntax uses `{` and `}`:

```text
{red|green|blue}
```

The variant delimiters can be changed in the Dynamic Prompts settings if they conflict with another extension or syntax.

Wildcards use double underscores by default:

```text
__seasons__
```

The wildcard wrapper can also be changed in settings.

### Wildcard settings

Dynamic Prompts can automatically de-duplicate and sort wildcard values. These behaviors can be changed in the settings page.

The upstream **shuffle wildcards** option can also randomize wildcard order. Balanced Wildcard Selection keeps its own persistent shuffle-bag state and is designed so that normal wildcard-manager shuffling does not accidentally reset that state on every call.

---

## Balanced Wildcard Selection

Balanced Wildcard Selection is an optional random-selection mode added by this ForgeNeo fork.

Its purpose is to reduce the common situation where ordinary random sampling repeatedly selects the same wildcard entries while other entries are rarely selected.

The feature is **OFF by default**.

To enable it:

1. Enable **Dynamic Prompts**.
2. Open **Balanced wildcard selection**.
3. Check **Balance wildcard files (random order without repeats until each file is exhausted)**.
4. Set **History reset interval** as desired.
5. Use Random/Standard generation normally.

When the checkbox is OFF, the extension falls back to the normal `RandomPromptGenerator` behavior.

### How it works

Each resolved wildcard collection has its own shuffle-bag history.

For example, if a wildcard contains:

```text
Alpha
Bravo
Charlie
Delta
```

Balanced mode does **not** simply use a fixed sequential order. It still makes a random choice from the remaining values.

A possible cycle is:

```text
Charlie
Alpha
Delta
Bravo
```

After all four values have been used, that wildcard starts a new random cycle.

A possible second cycle is:

```text
Bravo
Delta
Alpha
Charlie
```

This preserves random ordering while preventing the same small subset from dominating a cycle.

At a cycle boundary, the implementation also avoids returning the exact same text twice in a row when another value is available.

### Nested wildcards

Balanced mode also applies to nested wildcard files.

Example parent wildcard:

```text
__groups/group_1__
__groups/group_2__
__groups/group_3__
__groups/group_4__
```

A possible series of generated prompts can resolve through the parent in this order:

```text
group_1
group_3
group_4
group_2
```

On each generated prompt, only the selected branch is expanded. The extension does **not** exhaust every line inside `group_1` before allowing `group_3` to be selected.

When a child wildcard is selected, that child performs its own independent balanced selection for that call.

This behavior continues recursively for deeper nesting.

### Independent history per wildcard

Every wildcard collection is tracked independently.

For example:

```text
__category_a__
__category_b__
__category_c__
```

may internally be in states such as:

```text
category_a: cycle 2, partially used
category_b: cycle 5, newly reset
category_c: cycle 1, partially used
```

A wildcard only advances when it is actually selected and expanded.

With `History reset interval = -1`, exhausting one wildcard resets only that wildcard's shuffle bag. Other wildcard histories are not reset.

### Alias-aware history

Dynamic Prompts can resolve a short wildcard name recursively when no direct collection with that name exists.

For example, these two references may resolve to the same underlying wildcard collection:

```text
__example__
__folder/example__
```

Balanced mode canonicalizes the resolved collection identity so aliases that point to the same underlying collection share **one** history instead of creating duplicate shuffle bags.

This also applies to supported structured wildcard collections where the public collection name can differ from the source file name.

### History reset interval

The UI provides:

```text
History reset interval
```

#### `-1` — per-file exhaustion mode

```text
-1
```

This is the default Balanced behavior.

Each wildcard keeps its own independent history until all of that wildcard's values have been used. That wildcard is then reset and begins another random cycle.

Examples:

- A 30-entry wildcard resets after all 30 entries have been used.
- A 120-entry wildcard continues independently until all 120 entries have been used.
- The 30-entry wildcard can complete several cycles while the 120-entry wildcard is still in an earlier cycle.

#### Positive integer — image/prompt interval reset

```text
50
```

A positive value resets all Balanced wildcard states in the relevant prompt namespace after that many generated prompts/images.

With `50`:

```text
prompts 1-50  -> use the current Balanced histories
prompt 51     -> clear that namespace's histories, then start a new window
```

This is useful when you want the anti-repeat behavior to apply only within a fixed generation window instead of requiring large wildcard files to be fully exhausted.

The interval is counted separately for positive and negative prompt namespaces.

### Weighted wildcard lines

If wildcard-file entries contain weights supported by Dynamic Prompts, Balanced mode keeps those weights when choosing from the **remaining** values in the current cycle.

This means a higher-weight entry is more likely to appear earlier in a cycle, but Balanced mode still guarantees that every available entry is consumed once before that wildcard begins a new cycle.

Therefore, in Balanced mode, wildcard-line weights primarily affect **selection order**, not long-run per-cycle frequency.

### Variant syntax and weights

Balanced Wildcard Selection applies to wildcard-file selection (`__wildcard__`). It does not replace the normal Dynamic Prompts variant sampler used by expressions such as:

```text
{0.8::option_a|0.2::option_b}
```

The `0.8 / 0.2` branch selection remains normal weighted Dynamic Prompts behavior.

If the selected branch contains a wildcard:

```text
{0.8::__group_a__|0.2::__group_b__}
```

the branch is selected normally first, and then the selected wildcard uses Balanced history.

This preserves the intended weighted ratio of the variant expression instead of forcing it toward 50/50 behavior.

### Positive and negative prompts

Positive-prompt and negative-prompt Balanced histories are kept in separate namespaces.

Using the same wildcard in both does not make the positive prompt consume the negative prompt's shuffle-bag state, or vice versa.

When a positive reset interval is configured, the generated-prompt counter is likewise maintained independently for the positive and negative namespaces.

### Manual reset

The Balanced Wildcard Selection panel includes:

```text
Reset balanced wildcard history
```

Pressing it clears all stored Balanced wildcard states and prompt counters.

Balanced histories are held in memory while ForgeNeo is running. Restarting ForgeNeo starts with fresh in-memory history.

If the contents of a wildcard collection change while ForgeNeo is running, the changed collection receives a fresh Balanced state when its value signature no longer matches the stored state.

### Combinatorial mode

Balanced Wildcard Selection is intended for **Random/Standard** generation.

When **Combinatorial generation** is enabled, the extension uses the normal combinatorial generator instead of the Balanced random generator.

In other words:

```text
Balanced enabled + Random/Standard mode -> Balanced behavior
Balanced enabled + Combinatorial mode   -> Combinatorial behavior
Balanced disabled                       -> Normal random behavior
```

---

### Save template to metadata

The default behavior is to resolve all wildcards to a usable prompt and store that resolved prompt in PNG info or the corresponding text metadata.

If the normal **save template** option is enabled, the original template containing wildcard expressions is stored alongside the resolved prompt.

---

## Troubleshooting

If Dynamic Prompts or Balanced Wildcard Selection does not behave as expected:

1. Confirm **Dynamic Prompts** itself is enabled.
2. Confirm **Balance wildcard files** is checked when Balanced behavior is desired.
3. Confirm **Combinatorial generation** is OFF when testing Balanced mode.
4. Press **Reset balanced wildcard history** once after changing wildcard structures or when testing from a known clean state.
5. Check the ForgeNeo terminal for parsing, missing wildcard, or import errors.
6. If a wildcard reports no values, verify the wildcard path and file location under `WILDCARD_DIR`.
7. Remember that `{a|b|c}` is variant syntax, not a wildcard file. Balanced history only applies after a `__wildcard__` is actually selected/resolved.
8. Short and full aliases that resolve to the same collection intentionally share the same Balanced history.
9. If `History reset interval` is positive, histories are intentionally cleared when that generated-prompt window is completed.
10. Restart ForgeNeo after updating the extension files.

For upstream Dynamic Prompts issues, also refer to the original project documentation and issue tracker:

- [adieyal/sd-dynamic-prompts](https://github.com/adieyal/sd-dynamic-prompts)
- [adieyal/dynamicprompts](https://github.com/adieyal/dynamicprompts)

---

## Compatible Scripts

Dynamic Prompts works particularly well with X/Y Plot. Combinatorial mode can be used to exhaustively test prompt/parameter combinations, subject to the behavior and generation limits of the host WebUI.

---

## Template syntax

Full syntax documentation is available in [docs/SYNTAX.md](docs/SYNTAX.md).

### Fuzzy Glob/recursive wildcard file/directory matching

In addition to standard wildcard tokens such as:

```text
__times__
```

Dynamic Prompts supports glob-style matching across wildcard collections.

For example:

```text
__colors*__
```

can match collections such as:

```text
colors
colors1
nested/folder/colors1
```

Recursive patterns are also supported, for example:

```text
__light/**/*__
```

Character ranges such as `[0-9]`, `[a-z]`, and single-character `?` matching are also supported by the upstream wildcard matching behavior.

`WILDCARD_DIR` defaults to:

```text
extensions/sd-dynamic-prompts/wildcards
```

unless configured otherwise.

---

## Combinatorial Generation

Instead of randomly selecting one result, combinatorial generation produces possible combinations from the supplied template.

For example:

```text
I {love|hate} {New York|Chicago} in {June|July|August}
```

can generate combinations such as:

- I love New York in June
- I love New York in July
- I love Chicago in August
- I hate Chicago in June

A wildcard can also be expanded combinatorially so every value is used.

Combinatorial generation can be enabled with the **Combinatorial generation** checkbox in the Dynamic Prompts UI.

To avoid accidentally generating a very large number of images, use the available maximum-generation controls.

### Combinatorial Batches

The combinatorial batches control repeats a combinatorial prompt set with different seeds. The default is one batch.

### Increasing the maximum number of generations

The host WebUI can limit the maximum value of Batch count. If required, adjust the relevant `ui-config.json` setting for the ForgeNeo version you are using.

---

## Fixed seed

Fixed seed can be useful when comparing the effect of different prompts while holding the image seed constant.

For example:

```text
A beautiful day at the beach __medium/photography/filmtypes__
```

When using Dynamic Prompts, seed behavior also depends on settings such as **unlink seed from prompt** and the host WebUI's seed handling.

---

## Magic Prompt

Magic Prompt uses supported prompt-generation models to extend or modify the source prompt.

The exact list of available models and requirements is maintained by the upstream Dynamic Prompts project and the configuration included with this extension.

The first use of a model may require a download and additional VRAM/RAM depending on the selected model.

### Other models

Refer to the upstream Dynamic Prompts documentation and this repository's configuration files for the currently configured Magic Prompt models.

---

## I'm feeling lucky

When enabled, **I'm feeling lucky** uses the upstream Dynamic Prompts behavior to obtain a generated prompt from the configured service/API.

Leaving the prompt field blank may request a fully random prompt, depending on the upstream implementation and service availability.

---

## Attention grabber

Attention grabber selects a prompt keyword and applies a random amount of emphasis.

Use a fixed image seed if you want to isolate the visual effect of attention changes while minimizing unrelated seed changes.

---

## Write prompts to file

When **write prompts to file** is enabled, generated prompts can be written alongside generated output according to the Dynamic Prompts extension's output behavior.

---

## Jinja2 templates

Jinja2 template support is an advanced/experimental Dynamic Prompts feature.

Enable it from the advanced Dynamic Prompts controls only when your template is intended to use Jinja2 syntax.

See the included Jinja documentation for details.

---

## WILDCARD_DIR

The extension searches for wildcard collections in `WILDCARD_DIR`.

The default location is generally:

```text
extensions/sd-dynamic-prompts/wildcards
```

The directory can also be configured by the host WebUI/Dynamic Prompts configuration.

---

## Collections

The upstream Dynamic Prompts project includes and references wildcard collections that can be used as examples or starting points.

See the upstream repository for current collection information:

- [adieyal/sd-dynamic-prompts](https://github.com/adieyal/sd-dynamic-prompts)

This fork's Balanced feature does not require a particular wildcard pack or naming structure. It works with normal Dynamic Prompts wildcard collections and nested wildcard references.

---

## Dynamic Prompts and Random Seeds

Random seeds affect both image generation and prompt selection in Random/Standard mode.

### Without Dynamic Prompts Enabled

The host WebUI controls image seeds normally. A seed of `-1` generally requests a random starting seed, while a fixed seed requests a specific starting point.

### With Dynamic Prompts Enabled in Random/Standard Mode

The prompt generator also uses seed-related random state.

With normal Dynamic Prompts random mode, wildcard values can repeat at any time.

With **Balanced Wildcard Selection enabled**, seed-based random choice is constrained by the remaining entries in each wildcard's current shuffle bag. This means the ordering stays random while already-consumed values in that cycle are temporarily unavailable.

When the extension creates a new prompt-generator instance, the in-memory Balanced history is shared so that Forever/continued generation does not automatically lose the previous wildcard state.

### Variation Seeds with Dynamic Prompts

Variation-seed handling depends on ForgeNeo's image-processing behavior. Dynamic Prompts generates prompts according to the number of prompts requested by the host process.

### Combinatorial Mode with Variation Strength > 0

Combinatorial mode uses the normal combinatorial generator rather than Balanced Wildcard Selection. Host-WebUI variation behavior may further limit the number of images actually generated.

---

## Balanced Wildcard behavior summary

| Setting / Situation | Behavior |
|---|---|
| Balanced checkbox OFF | Normal Dynamic Prompts random sampling |
| Balanced checkbox ON | Balanced shuffle-bag wildcard sampling |
| Reset interval `-1` | Each wildcard resets independently when exhausted |
| Reset interval `N > 0` | Namespace history resets after every `N` generated prompts/images |
| Nested wildcard | Each resolved wildcard maintains its own history |
| Short/full alias to same collection | Shared history |
| Weighted wildcard lines | Weight affects selection order among remaining lines; every line is still used once per cycle |
| `{0.8::A|0.2::B}` variant | Normal weighted variant behavior; not converted to a shuffle bag |
| Positive vs negative prompt | Separate histories and counters |
| Combinatorial generation ON | Balanced random generator is bypassed |
| Manual reset button | Clears all Balanced histories and counters |
| ForgeNeo restart | In-memory Balanced history starts fresh |

---

## Upstream

This project is derived from:

- [adieyal/sd-dynamic-prompts](https://github.com/adieyal/sd-dynamic-prompts)
- [adieyal/dynamicprompts](https://github.com/adieyal/dynamicprompts)

Please retain the upstream license and attribution files when redistributing this fork.
