# Making a theme

How our own 15 themes were built, and how to make the next one so it sits with them. Written Nov 2026 by
the chat that made them. The colors themselves are in `tokens.css`; this page is the thinking and the numbers
behind them.

**Short version:** a theme is about ten design numbers in `recipes.json`. `make-theme.mjs` turns them into every
color the theme needs. `check.mjs` makes sure the result is readable. Nobody picks 31 hex codes by hand.

## What makes a theme feel like one of ours

1. **One family of backgrounds.** Every background (window frame, panel, raised parts, lines) is the same hue with a
   little color in it, in fixed steps of lightness. That's what gives a theme its mood: Spruce is green-black,
   Redrock is brown, Copper is plain shop gray.
2. **One accent.** Buttons, links, the picked row, the switch. It is always one of the theme's own 14 named colors,
   so the accent never looks pasted on.
3. **14 named colors that sit together.** Red, peach, yellow, green, teal, blue and the rest all share one
   lightness and one strength, then get pulled a little toward the theme's own hue (the "tint"). That's why Ember's
   blue is a warm blue and Glacier's red is a cool red.
4. **Text always passes.** Every text color is pushed lighter (dark themes) or darker (light themes) until it clears
   its contrast number. The maker does this; you don't.
5. **Quiet over loud.** Backgrounds carry very little color. If a theme looks like a toy, the background chroma is
   too high.

Colors are worked out in OKLCH (lightness, chroma, hue) because equal steps there look equal to the eye. In plain
hex they don't: a "20% lighter" blue and a "20% lighter" yellow look nothing alike.

## The numbers

| Number | What it sets | Sensible range |
| --- | --- | --- |
| `mode` | `dark` or `light` | |
| `neutral` `[hue, chroma]` | The color of the backgrounds. Hue is a color-wheel angle (see below). Chroma is how much color: 0 is pure gray | Chroma 0.004 to 0.012 = nearly gray (Copper, Basalt, Storm). 0.02 to 0.035 = clearly tinted (Spruce, Redrock, Glacier). 0.045 is the highest so far (Midnight). Light themes: 0.004 to 0.022 |
| `panel` | Lightness of the main background. Everything else steps from it | Dark: 0.185 (Basalt, near black) to 0.288 (Wasatch, Sagebrush, soft). Light: 0.968 to 0.985 |
| `ink` `[lightness, chroma, hue]` | Normal text | Dark: lightness 0.865 to 0.925. Lower is softer on the eyes (Sagebrush), higher is crisper (Basalt). Light: 0.27 to 0.31. Chroma 0.01 to 0.035, hue near the background's or a touch warmer |
| `colors` `[lightness, chroma]` | Shared by the 14 named colors | Dark: lightness 0.78 to 0.82, chroma 0.08 (muted, Sagebrush) to 0.12 (vivid, Midnight, Basalt). Light: about 0.55 and 0.14 to 0.16 |
| `tint` `[hue, amount]` | Pulls every named color toward this hue | Amount 0.004 (barely) to 0.02 (Redrock, clearly warm). Usually the accent's hue |
| `accent` `[slot, lightness, chroma, hue]` | The accent, and which named color it takes over | Dark: lightness 0.72 to 0.86, chroma 0.085 to 0.155. Light: lightness 0.50 to 0.56 so white text reads on it |
| `warn` (optional) | Which named color means "warning". Peach unless said | Use `yellow` when the accent is peach (Redrock, Ember, Copper), `peach` when the accent is yellow (Basalt, Aspen), so a warning never looks like an accent button |
| `red` (optional) | The theme's own red `[lightness, chroma, hue]` | Only when the accent sits close to red. Redrock's accent is terracotta, so its red moved toward crimson (hue 8) |

**Hue angles:** red 18 · terracotta 36 · copper 44 · orange 62 · gold 90 · green 146 · mint 152 · teal 192 · cyan
215 · ice blue 232 · blue 258 · violet 280 · mauve 305 · rose 355.

## The 15 recipes

These are in `recipes.json`. `node theme/make-theme.mjs --check` proves each one still makes exactly the colors in
`tokens.css`.

| Theme | Mode | Backgrounds (hue, chroma) | Panel | Text (L, C, hue) | Colors (L, C) | Tint (hue, amt) | Accent (slot, L, C, hue) | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Wasatch | dark | 252, 0.030 | 0.288 | 0.905, 0.020, 240 | 0.80, 0.085 | 240, 0.012 | sapphire, 0.80, 0.090, 232 | Soft slate, lighter than most |
| Midnight | dark | 264, 0.045 | 0.205 | 0.885, 0.035, 262 | 0.78, 0.120 | 262, 0.012 | blue, 0.74, 0.140, 258 | The most colored background |
| Glacier | dark | 220, 0.034 | 0.245 | 0.905, 0.025, 205 | 0.82, 0.095 | 200, 0.014 | teal, 0.83, 0.105, 192 | |
| Storm | dark | 270, 0.010 | 0.215 | 0.905, 0.014, 268 | 0.79, 0.115 | 280, 0.008 | lavender, 0.76, 0.130, 280 | Nearly gray, so the violet pops |
| Alpenglow | dark | 335, 0.032 | 0.235 | 0.895, 0.025, 345 | 0.80, 0.100 | 350, 0.014 | pink, 0.80, 0.115, 355 | |
| Redrock | dark | 28, 0.030 | 0.235 | 0.885, 0.030, 62 | 0.78, 0.100 | 45, 0.020 | peach, 0.72, 0.135, 36 | warn = yellow, own red 0.70, 0.165, 8 |
| Ember | dark | 58, 0.012 | 0.225 | 0.895, 0.025, 78 | 0.80, 0.115 | 65, 0.014 | peach, 0.79, 0.155, 62 | warn = yellow. Most vivid accent |
| Copper | dark | 255, 0.006 | 0.245 | 0.895, 0.012, 70 | 0.79, 0.090 | 50, 0.010 | peach, 0.74, 0.100, 44 | warn = yellow. Cool gray, warm metal |
| Basalt | dark | 85, 0.006 | 0.185 | 0.925, 0.015, 90 | 0.82, 0.120 | 90, 0.010 | yellow, 0.86, 0.135, 90 | warn = peach. Darkest, highest contrast |
| Spruce | dark | 168, 0.024 | 0.235 | 0.895, 0.025, 150 | 0.81, 0.100 | 150, 0.012 | green, 0.81, 0.125, 152 | |
| Sagebrush | dark | 138, 0.016 | 0.288 | 0.865, 0.030, 105 | 0.79, 0.080 | 115, 0.015 | green, 0.79, 0.085, 135 | Softest: light panel, low-contrast text |
| Powder | light | 250, 0.008 | 0.975 | 0.31, 0.035, 262 | 0.55, 0.160 | 255, 0.006 | blue, 0.53, 0.185, 258 | |
| Bonneville | light | 215, 0.004 | 0.985 | 0.27, 0.010, 230 | 0.54, 0.140 | 200, 0.004 | teal, 0.52, 0.090, 196 | The plainest: almost white |
| Aspen | light | 88, 0.022 | 0.968 | 0.31, 0.030, 60 | 0.56, 0.140 | 70, 0.018 | yellow, 0.56, 0.125, 72 | warn = peach. Warm cream |
| Meadow | light | 135, 0.014 | 0.970 | 0.30, 0.030, 150 | 0.55, 0.140 | 140, 0.014 | green, 0.50, 0.125, 150 | |

Mocha and Latte are Catppuccin's own colors, and Dark and Black were set by hand, so those four have no recipe.

## What the maker does with them

**Backgrounds (dark):** steps of lightness from the panel: crust −0.06, window frame −0.027, raised +0.08,
lines +0.16, stronger fill +0.235. Each step up carries slightly more chroma.
**Backgrounds (light):** the other way: window frame −0.024, crust −0.05, raised −0.058, lines −0.105, stronger
fill −0.155, with more chroma as they get darker so they don't go muddy.

**Contrast each color is pushed to, on the panel:**

| Color | Dark theme | Light theme |
| --- | --- | --- |
| Faint labels (`--overlay`) | 3.3 | 3.0 |
| Quiet text (`--subtle`) | a step above overlay | 3.8 |
| Helper text (`--muted`) | 6.2 | 5.4 |
| Named colors | 6.0 | 4.6 for the ones used as status text (red, green, blue, peach, teal, mauve, sapphire), 3.6 for the rest |
| Accent | 5.5 | 4.7, and white text on it at least 4.6 |

Text on an accent button is the theme's crust (dark themes) or white (light themes). The soft accent fill is the
accent mixed into the panel: 20% in a dark theme, 15% in a light one. Light themes also get their own soft shadows
made from the text color, because a black shadow looks dirty on a pale page.

## Make a new one

1. Pick the mood in one line ("deep red wine, cream text"). Pick a name that isn't one of our apps.
2. Add a line to `recipes.json`. Start from the closest existing theme and change the hues first.
3. `node theme/make-theme.mjs <id>` prints the block. Paste it into `tokens.css` just above the line
   "Everything below is the same in every look".
4. Add its id, name and one line about it to `themes.json` (dark themes sit before Latte, light ones after).
5. `node theme/check.mjs --fix` checks contrast and fills in the data files.
6. Open `preview.html#<id>` and look at: normal text and helper text, the primary button, a picked row, the four
   status pills side by side, the code sample, and the Settings window with the theme picker. Then the same with the
   glass slider up (dark themes).
7. Not right? Change the numbers and run steps 3 to 6 again. Don't nudge hex codes in `tokens.css` by hand: the
   check will fail because the theme no longer matches its recipe. (If a color really must be hand-set, update the
   recipe to match or take that theme out of `recipes.json`.)
8. Follow **Changing the theme** in `README.md`: its own pull request, bump the version, add a line to Changes.

## Things learned the hard way

- **Two themes with the same accent family need different backgrounds.** Redrock, Copper, Ember and Basalt are all
  warm accents. They read as four themes because the backgrounds are brown, cool gray, warm charcoal and near
  black.
- **Keep an accent away from red** or danger buttons stop standing out. If it must sit near red, give the theme its
  own `red`.
- **A light theme's accent has to be dark enough for white text.** Gold on cream ends up a dark amber. That's
  correct, not a bug.
- **Yellow on a light background is always an ochre.** Bright yellow can't pass contrast on white.
- **Glass is for dark themes.** Light themes turn it off, so don't judge a light theme with the slider up.
- **Judge on the real app, not a swatch sheet.** A palette that looks flat as swatches often looks right in Drift,
  and the other way round.
