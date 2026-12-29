// Make a theme from a few design numbers.   node theme/make-theme.mjs spruce     prints that theme's block for tokens.css
//                                           node theme/make-theme.mjs --check    checks every recipe still gives the colors in tokens.css
// The numbers live in recipes.json (one line per theme). How to pick them: MAKING-A-THEME.md.
// This is how our own 15 themes were made, so a new one built here sits with them: same steps of background,
// same named colors, and every text color pushed lighter or darker until it passes the contrast check.
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const dir = dirname(fileURLToPath(import.meta.url));
const read = (f) => readFileSync(join(dir, f), 'utf8');

// ---- Color math: OKLCH (lightness, chroma, hue) <-> hex. OKLCH steps look even to the eye; hex steps don't. ----
const lin = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const gam = (c) => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055);
const hex2rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
const round = (v) => { const r = Math.round(v); return Math.abs(v % 1) === 0.5 && r % 2 ? r - 1 : r; }; // a tie goes to the even number
const rgb2hex = (r) => '#' + r.map((c) => Math.max(0, Math.min(255, round(c * 255))).toString(16).padStart(2, '0')).join('').toUpperCase();
function rgb2oklab(rgb) {
  const [r, g, b] = rgb.map(lin);
  const l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3);
  const m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3);
  const s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3);
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
}
function oklab2lin(L, a, b) {
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
  const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
  const s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
  return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s];
}
const rad = (d) => (d * Math.PI) / 180;
const lch2lab = (L, C, H) => [L, C * Math.cos(rad(H)), C * Math.sin(rad(H))];
/** Lab to hex. A color a screen can't show loses chroma, a little at a time, until it can. */
function lab2hex(L, a, b) {
  const C = Math.hypot(a, b), h = Math.atan2(b, a);
  let rgb = [0, 0, 0];
  for (let i = 0; i < 60; i++) {
    const c = C * (1 - i / 60);
    rgb = oklab2lin(L, c * Math.cos(h), c * Math.sin(h));
    if (rgb.every((x) => x >= -0.0005 && x <= 1.0005)) break;
  }
  return rgb2hex(rgb.map((x) => gam(Math.max(0, Math.min(1, x)))));
}
const lch = (L, C, H) => lab2hex(...lch2lab(L, C, H));
const hex2lch = (hex) => { const [L, a, b] = rgb2oklab(hex2rgb(hex)); return [L, Math.hypot(a, b), ((Math.atan2(b, a) * 180) / Math.PI + 360) % 360]; };
const lum = (hex) => { const [r, g, b] = hex2rgb(hex).map(lin); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
const contrast = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
const mix = (a, b, t) => { const A = hex2rgb(a), B = hex2rgb(b); return rgb2hex(A.map((v, i) => v * t + B[i] * (1 - t))); };
/** Push a color lighter (dark themes) or darker (light themes) until it reaches the contrast we want on `bg`. */
function toTarget(hex, bg, target, darker) {
  let [L, C, H] = hex2lch(hex);
  for (let i = 0; contrast(hex, bg) < target && i < 80; i++) { L += darker ? -0.005 : 0.005; hex = lch(L, C, H); }
  return hex;
}

// The 14 named colors: name, hue, lightness shift in a dark theme, in a light theme, chroma multiplier.
const NAMED = [
  ['rosewater', 35, 0.115, 0.1, 0.25], ['flamingo', 18, 0.075, 0.06, 0.42], ['pink', 345, 0.03, 0.02, 0.85], ['mauve', 305, -0.005, -0.01, 1.05],
  ['red', 18, -0.045, -0.005, 1.2], ['maroon', 8, -0.01, 0.02, 0.8], ['peach', 52, 0.0, 0.02, 1.0], ['yellow', 90, 0.07, 0.05, 0.95],
  ['green', 146, 0.03, 0.0, 1.05], ['teal', 183, 0.03, 0.0, 0.8], ['sky', 213, 0.025, 0.02, 0.82], ['sapphire', 233, -0.01, 0.0, 0.95],
  ['blue', 258, -0.03, -0.01, 1.12], ['lavender', 280, 0.0, 0.02, 0.85],
];
const STATUS = ['red', 'green', 'blue', 'peach', 'teal', 'mauve', 'sapphire']; // in a light theme these must read as text (4.6); the rest 3.6

/** Recipe -> every color of the theme. */
export function build(t) {
  const dark = t.mode === 'dark';
  const [nh, nc] = t.neutral, p = t.panel, [iL, iC, iH] = t.ink, o = {};
  if (dark) {
    // Backgrounds: fixed steps of lightness away from the panel. Text: pushed lighter until it passes.
    o.crust = lch(p - 0.06, nc * 0.75, nh); o.ground = lch(p - 0.027, nc * 0.85, nh); o.panel = lch(p, nc, nh);
    o.surface = lch(p + 0.08, nc * 1.08, nh); o.line = lch(p + 0.16, nc * 1.1, nh); o.surface2 = lch(p + 0.235, nc * 1.15, nh);
    o.overlay = toTarget(lch(Math.max(p + 0.305, 0.545), nc * 1.2 + 0.004, nh), o.panel, 3.3, false);
    o.subtle = lch(hex2lch(o.overlay)[0] + 0.07, nc * 1.25 + 0.004, nh);
    const near = Math.abs(((iH - nh + 180) % 360 + 360) % 360 - 180) < 40;
    o.muted = toTarget(lch(iL - 0.125, iC * 0.95, nc < 0.01 ? iH : near ? nh : iH), o.panel, 6.2, false);
    o.ink = lch(iL, iC, iH);
  } else {
    o.panel = lch(p, nc, nh); o.ground = lch(p - 0.024, nc * 1.25, nh); o.crust = lch(p - 0.05, nc * 1.5, nh);
    o.surface = lch(p - 0.058, nc * 1.55, nh); o.line = lch(p - 0.105, nc * 1.8, nh); o.surface2 = lch(p - 0.155, nc * 2.0, nh);
    o.overlay = toTarget(lch(0.66, nc * 2 + 0.008, nh), o.panel, 3.0, true);
    o.subtle = toTarget(lch(0.6, nc * 2 + 0.01, nh), o.panel, 3.8, true);
    o.muted = toTarget(lch(iL + 0.19, iC * 0.8, iH), o.panel, 5.4, true);
    o.ink = lch(iL, iC, iH);
  }
  const [cL, cC] = t.colors, [th, ta] = t.tint, tv = [ta * Math.cos(rad(th)), ta * Math.sin(rad(th))];
  for (const [slot, h, dLd, dLl, cx] of NAMED) {
    const L = cL + (dark ? dLd : dLl), [, a, b] = lch2lab(L, cC * cx, h);
    const hex = lab2hex(L, a + tv[0], b + tv[1]);
    o[slot] = dark ? toTarget(hex, o.panel, 6.0, false) : toTarget(hex, o.panel, STATUS.includes(slot) ? 4.6 : 3.6, true);
  }
  if (t.red) o.red = lch(...t.red);
  const [slot, aL, aC, aH] = t.accent;
  // The accent must read on the panel, and the text on an accent button must read on the accent.
  const acc = dark ? toTarget(lch(aL, aC, aH), o.panel, 5.5, false) : toTarget(toTarget(lch(aL, aC, aH), '#FFFFFF', 4.6, true), o.panel, 4.7, true);
  o[slot] = acc; o.accent = acc;
  o.accentInk = dark ? o.crust : '#FFFFFF';
  o.accentSoft = mix(acc, o.panel, dark ? 0.2 : 0.15);
  return o;
}

/** The block to paste into tokens.css (above "Everything below is the same in every look"). */
export function block(id, t, name, about) {
  const o = build(t), slot = t.accent[0], warn = t.warn ?? 'peach';
  const rgb = (h) => hex2rgb(h).map((c) => round(c * 255)).join(', ');
  const say = about ? `${name}: ${about[0].toLowerCase()}${about.slice(1)}.` : `${name}.`;
  const L = [
    `:root[data-theme='${id}'] {`, `  /* ${say} */`, `  color-scheme: ${t.mode};`,
    `  --ground: ${o.ground}; --panel: ${o.panel}; --surface: ${o.surface}; --surface-2: ${o.surface2}; --crust: ${o.crust}; --line: ${o.line};`,
    `  --overlay: ${o.overlay}; --subtle: ${o.subtle}; --ink: ${o.ink}; --muted: ${o.muted};`,
    `  --accent: var(--${slot}); --accent-ink: ${o.accentInk}; --accent-soft: ${o.accentSoft};`,
    `  --ok: var(--green); --err: var(--red); --warn: var(--${warn}); --info: var(--blue);`,
    `  --red: ${o.red}; --maroon: ${o.maroon}; --peach: ${o.peach}; --yellow: ${o.yellow}; --green: ${o.green}; --teal: ${o.teal};`,
    `  --sky: ${o.sky}; --sapphire: ${o.sapphire}; --blue: ${o.blue}; --lavender: ${o.lavender}; --mauve: ${o.mauve}; --pink: ${o.pink};`,
    `  --flamingo: ${o.flamingo}; --rosewater: ${o.rosewater};`,
    `  --brand-1: var(--lavender); --brand-2: var(--blue); --brand-3: var(--sapphire);`,
  ];
  if (t.mode === 'dark') L.push(`  --scrim: rgba(${rgb(o.crust)}, 0.5);`);
  else L.push(`  --shadow-rgb: ${rgb(o.ink)};`, '  --shadow-1: 0 1px 2px rgba(var(--shadow-rgb), 0.12);', '  --shadow-2: 0 2px 10px rgba(var(--shadow-rgb), 0.16);',
    '  --shadow-3: 0 12px 32px rgba(var(--shadow-rgb), 0.2);', '  --shadow: 0 18px 50px rgba(var(--shadow-rgb), 0.22);',
    '  --sheen: inset 0 1px 0 rgba(255, 255, 255, 0.6);', `  --scrim: rgba(${rgb(o.ink)}, 0.28);`);
  L.push('}');
  return L.join('\n');
}

// ---- Run ---------------------------------------------------------------------------------------------------------
const recipes = JSON.parse(read('recipes.json'));
const names = Object.fromEntries(JSON.parse(read('themes.json')).map((t) => [t.id, t]));
const arg = process.argv[2];
const direct = process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1];
/** Recipes whose block in tokens.css is no longer what the recipe makes. Used by check.mjs too. */
export function recipeProblems() {
  const css = read('tokens.css');
  const out = [];
  for (const [id, t] of Object.entries(recipes)) {
    if (id.startsWith('_')) continue;
    const at = css.indexOf(`:root[data-theme='${id}'] {`);
    const have = at < 0 ? '' : css.slice(at, css.indexOf('\n}', at) + 2);
    const want = block(id, t, names[id]?.name ?? id, names[id]?.about);
    const colors = (s) => s.split('\n').filter((l) => !l.trim().startsWith('/*')).join('\n'); // the comment line may be reworded
    if (colors(have) !== colors(want)) out.push(at < 0 ? `${id}: has a recipe in recipes.json but no block in tokens.css` : `${id}: tokens.css is not what its recipe in recipes.json makes. Changed a color by hand? Update the recipe to match (node theme/make-theme.mjs ${id} shows what it makes), or take ${id} out of recipes.json`);
  }
  return out;
}
if (!direct) {
  // imported by check.mjs: nothing to print
} else if (arg === '--check') {
  const bad = recipeProblems();
  for (const p of bad) console.error(`FAIL: ${p}`);
  if (bad.length) process.exit(1);
  console.log(`Recipes match tokens.css: ${Object.keys(recipes).filter((k) => !k.startsWith('_')).length} themes.`);
} else if (arg && recipes[arg] && !arg.startsWith('_')) {
  console.log(block(arg, recipes[arg], names[arg]?.name ?? arg[0].toUpperCase() + arg.slice(1), names[arg]?.about));
} else {
  console.log('Use:  node theme/make-theme.mjs <id>     (an id from recipes.json: ' + Object.keys(recipes).filter((k) => !k.startsWith('_')).join(', ') + ')\n      node theme/make-theme.mjs --check');
}
