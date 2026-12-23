// The chosen icons (rounded family, "level" colours) in design/final/, named after the plugin's static images.
// The plugin draws these pictures with Pillow (src/realforce_keyboard/adapters/render/icons.py, same geometry);
// these SVGs are the reference they are compared with (scripts/screenshots.py draws both side by side).
// Usage (from the repository root, after gen-icons.mjs): node design/scripts/gen-final.mjs .
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const repo = process.argv[2];
if (!repo) throw new Error("usage: node gen-final.mjs <repo>");
const out = join(repo, "design", "final");
mkdirSync(out, { recursive: true });

// Level colours (design.md, colour round 2, column "level").
const BLUE = "#60a5fa";
const GREEN = "#34c759";
const AMBER = "#f5a623";
const CYAN = "#22d3ee";

function body(file, accent) {
  const text = readFileSync(join(repo, "design", "icons", file), "utf8");
  const inner = /<svg[^>]*>([\s\S]*)<\/svg>/.exec(text)[1].trim();
  return inner.replace(/<([a-z]+)(\s[^<>]*?class="accent"[^<>]*?)(\/?)>/g, (_, tag, attrs, close) => `<${tag}${attrs.replace(/currentColor/g, accent)}${close}>`);
}
const svg = (content, extra = "") =>
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 144 144" width="144" height="144" color="#ffffff"${extra}>\n  ${content}\n</svg>\n`;

const FINAL = {
  // plugin icon (144x144): the keyboard on a dark tile, its accent key blue
  "plugin.svg": svg(`<rect width="144" height="144" rx="28" fill="#111418"/>\n  <g transform="translate(14.4 14.4) scale(0.8)">${body("plugin/rounded-main.svg", BLUE)}</g>`),
  // category icon (56x56 in the action list): the keyboard in white only
  "category.svg": svg(body("plugin/rounded-main.svg", "currentColor")),
  // action icons (72x72 in the action list): white lines, the accent in the level theme's colour
  "icon-apc.svg": svg(body("apc/rounded-adjust.svg", BLUE)),
  "icon-apckey.svg": svg(body("apc-level/rounded-2-2mm.svg", GREEN)),
  "icon-keylock.svg": svg(body("keylock/rounded-locked.svg", AMBER)),
  "icon-swap.svg": svg(body("swap/rounded-swapped.svg", CYAN)),
  "icon-info.svg": svg(body("info/rounded-main.svg", BLUE)),
  "icon-save.svg": svg(body("save/rounded-main.svg", BLUE)),
};
for (const [name, content] of Object.entries(FINAL)) writeFileSync(join(out, name), content);
console.log(`${Object.keys(FINAL).length} icons in ${out}`);
