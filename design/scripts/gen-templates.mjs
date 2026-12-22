// Writes the control-bar layouts (176x112), the key-face layouts (144x144) and their states files into <repo>/design.
// Usage (from the repository root, after gen-icons.mjs): node design/scripts/gen-templates.mjs .
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const repo = process.argv[2];
if (!repo) throw new Error("usage: node gen-templates.mjs <repo>");
const design = join(repo, "design");
const F = 'font-family="Segoe UI, Helvetica, Arial, DejaVu Sans, sans-serif"';

// ---------------------------------------------------------------- shared parts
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
const header = (w, h, comment) =>
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">\n  <!-- ${comment} -->\n  <rect width="${w}" height="${h}" fill="{{bg}}"/>`;

// ---------------------------------------------------------------- control bar layouts
const seg = (flag, x, y, w, h) =>
  `{{#${flag}}}<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="2" fill="{{tone}}"/>{{/${flag}}}{{^${flag}}}<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="2" fill="{{dim}}"/>{{/${flag}}}`;

const barA = [
  header(176, 112, "Control-bar layout A (gauge bar): label and Key Lock on top, the level large, a three-step depth gauge that fills as the point gets deeper. Filled by svg-tools.mjs mockup from states.json."),
  `<text x="16" y="31" ${F} font-size="15" fill="{{fg}}">{{label}}</text>`,
  lockGlyph,
  caption('x="160" y="54" text-anchor="end"'),
  `<text x="16" y="79" ${F} font-size="30" fill="{{valueColor}}">{{value}}<tspan font-size="13" fill="{{fg}}" dx="5">{{unit}}</tspan></text>`,
  `{{#pending}}<circle cx="156" cy="70" r="4" fill="{{mark}}"/>{{/pending}}`,
  seg("lvl1", 16, 90, 44, 8),
  seg("lvl2", 66, 90, 44, 8),
  seg("lvl3", 116, 90, 44, 8),
  "</svg>",
].join("\n  ");

const rung = (flag, y) =>
  `{{#${flag}}}<rect x="16" y="${y - 1}" width="32" height="10" rx="2" fill="{{tone}}"/>{{/${flag}}}{{^${flag}}}<rect x="20" y="${y + 2}" width="24" height="4" rx="2" fill="{{dim}}"/>{{/${flag}}}`;
const barB = [
  header(176, 112, "Control-bar layout B (depth ladder): a key and its three actuation depths on the left, the current one lit; label, value and status on the right."),
  `<path d="M24 14H40L44 24H20Z" fill="{{fg}}"/>`,
  `<path d="M32 28V92" stroke="{{dim}}" stroke-width="2"/>`,
  rung("at15", 38),
  rung("at22", 60),
  rung("at30", 82),
  `<text x="62" y="31" ${F} font-size="14" fill="{{fg}}">{{label}}</text>`,
  lockGlyph,
  `<text x="62" y="71" ${F} font-size="30" fill="{{valueColor}}">{{value}}<tspan font-size="13" fill="{{fg}}" dx="5">{{unit}}</tspan></text>`,
  `{{#pending}}<circle cx="160" cy="62" r="4" fill="{{mark}}"/>{{/pending}}`,
  caption('x="62" y="95"'),
  "</svg>",
].join("\n  ");

const dot = (flag, cx) =>
  `{{#${flag}}}<circle cx="${cx}" cy="97" r="5" fill="{{tone}}"/>{{/${flag}}}{{^${flag}}}<circle cx="${cx}" cy="97" r="4" fill="none" stroke="{{dim}}" stroke-width="2"/>{{/${flag}}}`;
const barC = [
  header(176, 112, "Control-bar layout C (centred): label and Key Lock on top, status above the value, the value centred, one dot per level with the current one filled."),
  `<text x="16" y="29" ${F} font-size="14" fill="{{fg}}">{{label}}</text>`,
  lockGlyph,
  caption('x="88" y="48" text-anchor="middle"'),
  `<text x="88" y="80" text-anchor="middle" ${F} font-size="30" fill="{{valueColor}}">{{value}}<tspan font-size="13" fill="{{fg}}" dx="4">{{unit}}</tspan></text>`,
  `{{#pending}}<circle cx="156" cy="70" r="4" fill="{{mark}}"/>{{/pending}}`,
  dot("at15", 70),
  dot("at22", 88),
  dot("at30", 106),
  "</svg>",
].join("\n  ");

const base = { bg: "#000000", fg: "#ffffff", dim: "#3c3c3c", faded: "#5a5a5a", value: "#ffffff", neutral: "#ffffff", offline: "#5a5a5a" };
const barStates = {
  description:
    "Control-bar states for the APC knob (svg-tools.mjs mockup). Themes: mono (the default, white on black), level (the colours Topre's software uses for the three points: blue 1.5 mm, green 2.2 mm, red 3.0 mm; amber for marks and warnings) and accent (one teal accent). Flags: lvl1-3 fill the gauge of layout A cumulatively, at15/at22/at30 mark the one current level in layouts B and C, locked shows the Key Lock, pending the unsaved marker, capMark/capBusy colour the caption.",
  themes: {
    mono: { ...base, accent: "#ffffff", l15: "#ffffff", l22: "#ffffff", l30: "#ffffff", perkey: "#ffffff", busy: "#ffffff", mark: "#ffffff", lock: "#ffffff", error: "#ffffff" },
    level: { ...base, accent: "#60a5fa", l15: "#4c8dff", l22: "#34c759", l30: "#ff4d4d", perkey: "#e5e7eb", busy: "#60a5fa", mark: "#f5a623", lock: "#f5a623", error: "#f5a623" },
    accent: { ...base, accent: "#2dd4bf", l15: "#2dd4bf", l22: "#2dd4bf", l30: "#2dd4bf", perkey: "#2dd4bf", busy: "#2dd4bf", mark: "#f5a623", lock: "#2dd4bf", error: "#f5a623" },
  },
  states: [
    { name: "normal", tone: "l22", valueTone: "l22", flags: { lvl1: true, lvl2: true, at22: true }, values: { label: "APC", value: "2.2", unit: "mm", caption: "" } },
    { name: "light-locked", tone: "l15", valueTone: "l15", flags: { lvl1: true, at15: true, locked: true }, values: { label: "APC", value: "1.5", unit: "mm", caption: "" } },
    { name: "deep", tone: "l30", valueTone: "l30", flags: { lvl1: true, lvl2: true, lvl3: true, at30: true }, values: { label: "APC", value: "3.0", unit: "mm", caption: "" } },
    { name: "unsaved", tone: "l15", valueTone: "l15", flags: { lvl1: true, at15: true, pending: true, capMark: true }, values: { label: "APC", value: "1.5", unit: "mm", caption: "UNSAVED" } },
    { name: "saving", tone: "l15", valueTone: "l15", flags: { lvl1: true, at15: true, capBusy: true }, values: { label: "APC", value: "1.5", unit: "mm", caption: "SAVING..." } },
    { name: "perkey", tone: "perkey", valueTone: "perkey", flags: {}, values: { label: "APC", value: "Per key", unit: "", caption: "" } },
    { name: "vendor-app", tone: "offline", valueTone: "faded", flags: { lvl1: true, lvl2: true, at22: true }, values: { label: "APC", value: "2.2", unit: "mm", caption: "VENDOR APP OPEN" } },
    { name: "not-connected", tone: "offline", valueTone: "faded", flags: { lvl1: true, lvl2: true, at22: true }, values: { label: "APC", value: "2.2", unit: "mm", caption: "NOT CONNECTED" } },
    { name: "not-applied", tone: "l22", valueTone: "l22", flags: { lvl1: true, lvl2: true, at22: true, capMark: true }, values: { label: "APC", value: "2.2", unit: "mm", caption: "NOT APPLIED" } },
    { name: "unread", tone: "offline", valueTone: "faded", flags: {}, values: { label: "APC", value: "--", unit: "", caption: "READING" } },
  ],
};

// ---------------------------------------------------------------- key faces
// The icons of the provisional family (rounded), with currentColor = the value colour and accent parts in the tone.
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
  ic_swap: "swap/rounded-swapped.svg",
  ic_noswap: "swap/rounded-normal.svg",
  ic_info: "info/rounded-main.svg",
};
const icons = (transform) =>
  `<g color="{{valueColor}}" transform="${transform}">\n  ${Object.entries(ICONS)
    .map(([flag, file]) => `{{#${flag}}}${iconBody(file).replace(/\n\s*/g, "")}{{/${flag}}}`)
    .join("\n  ")}\n  </g>`;

const keyA = [
  header(144, 144, "Key-face layout A (icon and caption): the icon on top, the state in words below, drawn by the plugin."),
  icons("translate(30 6) scale(0.583)"),
  `<text x="72" y="128" text-anchor="middle" ${F} font-size="15" fill="{{valueColor}}">{{caption}}</text>`,
  "</svg>",
].join("\n  ");
const keyB = [
  header(144, 144, "Key-face layout B (icon only): a large icon, a dot in the corner while active; Stream Dock's title carries the text."),
  icons("translate(18 10) scale(0.75)"),
  `{{#active}}<circle cx="128" cy="16" r="7" fill="{{tone}}"/>{{/active}}`,
  `{{#stale}}<path d="M121 9L135 23M135 9L121 23" stroke="{{faded}}" stroke-width="3" stroke-linecap="round"/>{{/stale}}`,
  "</svg>",
].join("\n  ");
const keyC = [
  header(144, 144, "Key-face layout C (words first): the control's name, the state in large type, a detail line and a small icon."),
  `<text x="72" y="26" text-anchor="middle" ${F} font-size="13" fill="{{fg}}">{{label}}</text>`,
  `<text x="72" y="70" text-anchor="middle" ${F} font-size="32" fill="{{valueColor}}">{{value}}</text>`,
  `<text x="72" y="92" text-anchor="middle" ${F} font-size="13" fill="{{tone}}">{{sub}}</text>`,
  icons("translate(52 100) scale(0.278)"),
  "</svg>",
].join("\n  ");

const keyStates = {
  description:
    "Key-face states (svg-tools.mjs mockup, 144x144). Themes as in states.json; tone colours the icon's accent parts and the detail line, valueTone the icon and the large text. Flags ic_* pick the icon, active shows the corner dot of layout B, stale its cross. Sample values only: the model code and firmware are not read yet.",
  themes: {
    mono: { ...base, l15: "#ffffff", lock: "#ffffff", swap: "#ffffff", info: "#ffffff" },
    level: { ...base, l15: "#4c8dff", lock: "#f5a623", swap: "#22d3ee", info: "#60a5fa" },
    accent: { ...base, l15: "#2dd4bf", lock: "#2dd4bf", swap: "#2dd4bf", info: "#2dd4bf" },
  },
  states: [
    { name: "keylock-on", tone: "lock", flags: { ic_lock: true, active: true }, values: { label: "KEY LOCK", value: "ON", sub: "LOCKED", caption: "LOCKED" } },
    { name: "keylock-off", tone: "neutral", flags: { ic_unlock: true }, values: { label: "KEY LOCK", value: "OFF", sub: "UNLOCKED", caption: "UNLOCKED" } },
    { name: "apc-fav-active", tone: "l15", flags: { ic_apc15: true, active: true }, values: { label: "APC", value: "1.5", sub: "mm  ACTIVE", caption: "1.5 mm" } },
    { name: "apc-fav-inactive", tone: "faded", valueTone: "faded", flags: { ic_apc22: true }, values: { label: "APC", value: "2.2", sub: "mm", caption: "2.2 mm" } },
    { name: "swap-on", tone: "swap", flags: { ic_swap: true, active: true }, values: { label: "CAPS / CTRL", value: "ON", sub: "SWAPPED", caption: "SWAPPED" } },
    { name: "swap-off", tone: "neutral", flags: { ic_noswap: true }, values: { label: "CAPS / CTRL", value: "OFF", sub: "NORMAL", caption: "NORMAL" } },
    { name: "info", tone: "info", flags: { ic_info: true }, values: { label: "KEYBOARD", value: "R2A", sub: "AGAZ05  FW --", caption: "AGAZ05" } },
    { name: "vendor-app", tone: "offline", valueTone: "faded", flags: { ic_lock: true, stale: true }, values: { label: "KEY LOCK", value: "--", sub: "VENDOR APP", caption: "VENDOR APP" } },
    { name: "not-connected", tone: "offline", valueTone: "faded", flags: { ic_lock: true, stale: true }, values: { label: "KEY LOCK", value: "--", sub: "NOT CONNECTED", caption: "NO KEYBOARD" } },
  ],
};

writeFileSync(join(design, "control-bar-a.svg"), `${barA}\n`);
writeFileSync(join(design, "control-bar-b.svg"), `${barB}\n`);
writeFileSync(join(design, "control-bar-c.svg"), `${barC}\n`);
writeFileSync(join(design, "states.json"), `${JSON.stringify(barStates, null, 2)}\n`);
writeFileSync(join(design, "key-face-a.svg"), `${keyA}\n`);
writeFileSync(join(design, "key-face-b.svg"), `${keyB}\n`);
writeFileSync(join(design, "key-face-c.svg"), `${keyC}\n`);
writeFileSync(join(design, "key-states.json"), `${JSON.stringify(keyStates, null, 2)}\n`);
console.log("templates written");
