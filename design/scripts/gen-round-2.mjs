// Colour round 2: the chosen control-bar layout B and key-face layout A with two-tone, fluorescent themes, and
// their states, in <repo>/design/round-2/. The icons are the chosen rounded family.
// Usage (from the repository root): node design/scripts/gen-round-2.mjs .
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const repo = process.argv[2];
if (!repo) throw new Error("usage: node gen-round-2.mjs <repo>");
const design = join(repo, "design");
const out = join(design, "round-2");
mkdirSync(out, { recursive: true });
const F = 'font-family="Segoe UI, Helvetica, Arial, DejaVu Sans, sans-serif"';

// A glow whose strength is a theme value: stdDeviation 0 leaves the picture as it is (mono, level).
const glow = `<defs><filter id="glow" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="{{glow}}" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>`;
const header = (w, h, comment) =>
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">\n  <!-- ${comment} -->\n  ${glow}\n  <rect width="${w}" height="${h}" fill="{{bg}}"/>`;

// ---------------------------------------------------------------- control bar, layout B (depth ladder)
const lockGlyph = [
  "{{#locked}}",
  `<text x="141" y="31" text-anchor="end" ${F} font-size="12" fill="{{lock}}">LOCK</text>`,
  `<path d="M149.5 22V19A3.5 3.5 0 0 1 156.5 19V22" fill="none" stroke="{{lock}}" stroke-width="2"/>`,
  `<rect x="146" y="22" width="14" height="10" rx="2" fill="{{lock}}"/>`,
  "{{/locked}}{{^locked}}",
  `<path d="M156.5 22V17.5A3.5 3.5 0 0 0 149.5 17.5V18.5" fill="none" stroke="{{faded}}" stroke-width="2"/>`,
  `<rect x="147" y="23" width="12" height="8" rx="2" fill="none" stroke="{{faded}}" stroke-width="2"/>`,
  "{{/locked}}",
].join("\n  ");
const caption = (attrs) =>
  [
    `{{#capMark}}<text ${attrs} ${F} font-size="12" fill="{{mark}}">{{caption}}</text>{{/capMark}}`,
    `{{#capBusy}}<text ${attrs} ${F} font-size="12" fill="{{busy}}">{{caption}}</text>{{/capBusy}}`,
    `{{^capMark}}{{^capBusy}}<text ${attrs} ${F} font-size="12" fill="{{tone}}">{{caption}}</text>{{/capBusy}}{{/capMark}}`,
  ].join("\n  ");
const rung = (flag, y) =>
  `{{#${flag}}}<rect x="16" y="${y - 1}" width="32" height="10" rx="2" fill="{{tone}}"{{^dimmed}} filter="url(#glow)"{{/dimmed}}/>{{/${flag}}}{{^${flag}}}<rect x="20" y="${y + 2}" width="24" height="4" rx="2" fill="{{dim}}"/>{{/${flag}}}`;
const barB = [
  header(176, 112, "Control-bar layout B (depth ladder), colour round 2: tone colours the lit rung and the status, valueColor the value; glow is the theme's glow strength, off in dimmed states."),
  `<path d="M24 14H40L44 24H20Z" fill="{{fg}}"/>`,
  `<path d="M32 28V92" stroke="{{dim}}" stroke-width="2"/>`,
  rung("at15", 38),
  rung("at22", 60),
  rung("at30", 82),
  `<text x="62" y="31" ${F} font-size="14" fill="{{fg}}">{{label}}</text>`,
  lockGlyph,
  `<text x="62" y="71" ${F} font-size="30" fill="{{valueColor}}"{{^dimmed}} filter="url(#glow)"{{/dimmed}}>{{value}}<tspan font-size="13" fill="{{fg}}" dx="5">{{unit}}</tspan></text>`,
  `{{#pending}}<circle cx="160" cy="62" r="4" fill="{{mark}}"/>{{/pending}}`,
  caption('x="62" y="95"'),
  "</svg>",
].join("\n  ");

const black = { bg: "#000000", fg: "#ffffff", dim: "#3c3c3c", faded: "#5a5a5a", offline: "#5a5a5a" };
// Two-tone themes: v* = the value (first colour), l* = the lit rung and status (second colour).
const barThemes = {
  mono: { ...black, glow: "0", value: "#ffffff", v15: "#ffffff", v22: "#ffffff", v30: "#ffffff", l15: "#ffffff", l22: "#ffffff", l30: "#ffffff", perkey: "#ffffff", busy: "#ffffff", mark: "#ffffff", lock: "#ffffff" },
  level: { ...black, glow: "0", value: "#ffffff", v15: "#4c8dff", v22: "#34c759", v30: "#ff4d4d", l15: "#4c8dff", l22: "#34c759", l30: "#ff4d4d", perkey: "#e5e7eb", busy: "#60a5fa", mark: "#f5a623", lock: "#f5a623" },
  "cyan-magenta": { ...black, glow: "2", value: "#00e5ff", v15: "#00e5ff", v22: "#00e5ff", v30: "#00e5ff", l15: "#ff2bd6", l22: "#ff2bd6", l30: "#ff2bd6", perkey: "#00e5ff", busy: "#00e5ff", mark: "#ffe14d", lock: "#ff2bd6" },
  "lime-violet": { ...black, glow: "2", value: "#b8ff1f", v15: "#b8ff1f", v22: "#b8ff1f", v30: "#b8ff1f", l15: "#a66bff", l22: "#a66bff", l30: "#a66bff", perkey: "#b8ff1f", busy: "#b8ff1f", mark: "#ff9f1c", lock: "#a66bff" },
  "neon-level": { ...black, glow: "2", value: "#eef6ff", v15: "#3d8bff", v22: "#2bff88", v30: "#ff3355", l15: "#3d8bff", l22: "#2bff88", l30: "#ff3355", perkey: "#eef6ff", busy: "#00e5ff", mark: "#ffb21f", lock: "#ffb21f" },
};
const at = (lvl) => ({ "1-5": { at15: true }, "2-2": { at22: true }, "3-0": { at30: true } })[lvl];
const barStates = {
  description:
    "Colour round 2 for control-bar layout B. Themes: mono (default), level (Topre's software colours, as round 1), cyan-magenta and lime-violet (two fluorescent colours with a glow: the value in the first, the lit rung and status in the second), neon-level (fluorescent blue / green / red per level with a glow). valueTone v15/v22/v30 colours the value, tone l15/l22/l30 the rung.",
  themes: barThemes,
  states: [
    { name: "normal", tone: "l22", valueTone: "v22", flags: at("2-2"), values: { label: "APC", value: "2.2", unit: "mm", caption: "" } },
    { name: "light-locked", tone: "l15", valueTone: "v15", flags: { ...at("1-5"), locked: true }, values: { label: "APC", value: "1.5", unit: "mm", caption: "" } },
    { name: "deep", tone: "l30", valueTone: "v30", flags: at("3-0"), values: { label: "APC", value: "3.0", unit: "mm", caption: "" } },
    { name: "unsaved", tone: "l15", valueTone: "v15", flags: { ...at("1-5"), pending: true, capMark: true }, values: { label: "APC", value: "1.5", unit: "mm", caption: "UNSAVED" } },
    { name: "saving", tone: "l15", valueTone: "v15", flags: { ...at("1-5"), capBusy: true }, values: { label: "APC", value: "1.5", unit: "mm", caption: "SAVING..." } },
    { name: "perkey", tone: "perkey", valueTone: "perkey", flags: {}, values: { label: "APC", value: "Per key", unit: "", caption: "" } },
    { name: "vendor-app", tone: "offline", valueTone: "faded", flags: { ...at("2-2"), dimmed: true }, values: { label: "APC", value: "2.2", unit: "mm", caption: "VENDOR APP OPEN" } },
    { name: "not-connected", tone: "offline", valueTone: "faded", flags: { ...at("2-2"), dimmed: true }, values: { label: "APC", value: "2.2", unit: "mm", caption: "NOT CONNECTED" } },
    { name: "not-applied", tone: "l22", valueTone: "v22", flags: { ...at("2-2"), capMark: true }, values: { label: "APC", value: "2.2", unit: "mm", caption: "NOT APPLIED" } },
    { name: "unread", tone: "offline", valueTone: "faded", flags: { dimmed: true }, values: { label: "APC", value: "--", unit: "", caption: "READING" } },
  ],
};

// ---------------------------------------------------------------- key face, layout A (icon and caption)
function iconBody(file) {
  const text = readFileSync(join(design, "icons", file), "utf8");
  const inner = /<svg[^>]*>([\s\S]*)<\/svg>/.exec(text)[1].trim();
  return inner.replace(/<([a-z]+)(\s[^<>]*?class="accent"[^<>]*?)(\/?)>/g, (_, tag, attrs, close) => `<${tag}${attrs.replace(/currentColor/g, "{{tone}}")}${close}>`);
}
const ICONS = {
  ic_lock: "keylock/rounded-locked.svg",
  ic_unlock: "keylock/rounded-unlocked.svg",
  ic_apc15: "apc-level/rounded-1-5mm.svg",
  ic_apc22: "apc-level/rounded-2-2mm.svg",
  ic_apc30: "apc-level/rounded-3-0mm.svg",
  ic_swap: "swap/rounded-swapped.svg",
  ic_noswap: "swap/rounded-normal.svg",
  ic_info: "info/rounded-main.svg",
};
const keyA = [
  header(144, 144, "Key-face layout A (icon and caption), colour round 2: valueColor draws the icon and caption, tone the icon's accent parts; glow is the theme's glow strength."),
  `<g color="{{valueColor}}"{{^dimmed}} filter="url(#glow)"{{/dimmed}} transform="translate(30 6) scale(0.583)">\n  ${Object.entries(ICONS)
    .map(([flag, file]) => `{{#${flag}}}${iconBody(file).replace(/\n\s*/g, "")}{{/${flag}}}`)
    .join("\n  ")}\n  </g>`,
  `<text x="72" y="128" text-anchor="middle" ${F} font-size="15" fill="{{valueColor}}">{{caption}}</text>`,
  "</svg>",
].join("\n  ");

const keyThemes = {
  mono: { ...black, glow: "0", value: "#ffffff", neutral: "#ffffff", l15: "#ffffff", l22: "#ffffff", l30: "#ffffff", lock: "#ffffff", swap: "#ffffff", info: "#ffffff" },
  level: { ...black, glow: "0", value: "#ffffff", neutral: "#ffffff", l15: "#4c8dff", l22: "#34c759", l30: "#ff4d4d", lock: "#f5a623", swap: "#22d3ee", info: "#60a5fa" },
  "cyan-magenta": { ...black, glow: "2", value: "#00e5ff", neutral: "#00e5ff", l15: "#ff2bd6", l22: "#ff2bd6", l30: "#ff2bd6", lock: "#ff2bd6", swap: "#ff2bd6", info: "#ff2bd6" },
  "lime-violet": { ...black, glow: "2", value: "#b8ff1f", neutral: "#b8ff1f", l15: "#a66bff", l22: "#a66bff", l30: "#a66bff", lock: "#a66bff", swap: "#a66bff", info: "#a66bff" },
  "neon-level": { ...black, glow: "2", value: "#eef6ff", neutral: "#eef6ff", l15: "#3d8bff", l22: "#2bff88", l30: "#ff3355", lock: "#ffb21f", swap: "#00e5ff", info: "#3d8bff" },
};
const keyStates = {
  description:
    "Colour round 2 for key-face layout A, same themes as states.json in this folder. tone colours the icon's accent parts (the lit depth line, the keyhole, the swap arrows, the info glyph); valueTone (default value) the icon and the caption. Sample values only.",
  themes: keyThemes,
  states: [
    { name: "keylock-on", tone: "lock", flags: { ic_lock: true }, values: { caption: "LOCKED" } },
    { name: "keylock-off", tone: "neutral", flags: { ic_unlock: true }, values: { caption: "UNLOCKED" } },
    { name: "apc-1-5-active", tone: "l15", flags: { ic_apc15: true }, values: { caption: "1.5 mm" } },
    { name: "apc-2-2-active", tone: "l22", flags: { ic_apc22: true }, values: { caption: "2.2 mm" } },
    { name: "apc-3-0-active", tone: "l30", flags: { ic_apc30: true }, values: { caption: "3.0 mm" } },
    { name: "apc-inactive", tone: "faded", valueTone: "faded", flags: { ic_apc22: true, dimmed: true }, values: { caption: "2.2 mm" } },
    { name: "swap-on", tone: "swap", flags: { ic_swap: true }, values: { caption: "SWAPPED" } },
    { name: "swap-off", tone: "neutral", flags: { ic_noswap: true }, values: { caption: "NORMAL" } },
    { name: "info", tone: "info", flags: { ic_info: true }, values: { caption: "AGAZ05" } },
    { name: "vendor-app", tone: "offline", valueTone: "faded", flags: { ic_lock: true, dimmed: true }, values: { caption: "VENDOR APP" } },
    { name: "not-connected", tone: "offline", valueTone: "faded", flags: { ic_lock: true, dimmed: true }, values: { caption: "NO KEYBOARD" } },
  ],
};

writeFileSync(join(out, "control-bar-b.svg"), `${barB}\n`);
writeFileSync(join(out, "states.json"), `${JSON.stringify(barStates, null, 2)}\n`);
writeFileSync(join(out, "key-face-a.svg"), `${keyA}\n`);
writeFileSync(join(out, "key-states.json"), `${JSON.stringify(keyStates, null, 2)}\n`);
console.log(`round 2 templates in ${out}`);
