// Writes the monochrome icon candidates (4 families) into <repo>/design/icons/<icon>/<family>-<state>.svg.
// Usage (from the repository root): node design/scripts/gen-icons.mjs .
import { mkdirSync, writeFileSync } from "node:fs";
import { join, relative } from "node:path";

const repo = process.argv[2];
if (!repo) throw new Error("usage: node gen-icons.mjs <repo>");

const n = (v) => Math.round(v * 100) / 100;
const pts = (a) => a.map(([x, y]) => `${n(x)} ${n(y)}`).join(" ");
function chevron(x1, y1, x2, y2, len, half) {
  const L = Math.hypot(x2 - x1, y2 - y1);
  const ux = (x2 - x1) / L, uy = (y2 - y1) / L;
  const bx = x2 - ux * len, by = y2 - uy * len, px = -uy, py = ux;
  return [[bx + px * half, by + py * half], [x2, y2], [bx - px * half, by - py * half]];
}
function rrect(x, y, w, h, r) {
  return `M${x + r} ${y}H${x + w - r}A${r} ${r} 0 0 1 ${x + w} ${y + r}V${y + h - r}A${r} ${r} 0 0 1 ${x + w - r} ${y + h}H${x + r}A${r} ${r} 0 0 1 ${x} ${y + h - r}V${y + r}A${r} ${r} 0 0 1 ${x + r} ${y}Z`;
}
function circ(cx, cy, r) {
  return `M${cx - r} ${cy}A${r} ${r} 0 1 0 ${cx + r} ${cy}A${r} ${r} 0 1 0 ${cx - r} ${cy}Z`;
}
const A = 'class="accent"';

// ---------- stroke families (outline, rounded; keycap reuses outline inside a key frame) ----------
const OUTLINE = { w: 7, r: 6, keyR: 6, cap: "square", join: "miter", keys: [40, 56, 72, 88, 104], dotR: 4.5, rows: [56, 72], space: [52, 92, 90], idot: 6.5, ibar: 10, sym: 7 };
const KEYCAP = { w: 14, r: 10, keyR: 10, cap: "round", join: "round", keys: [40, 56, 72, 88, 104], dotR: 5, rows: [56, 72], space: [52, 92, 90], idot: 9, ibar: 18, sym: 14 };
const ROUNDED = { w: 12, r: 16, keyR: 12, cap: "round", join: "round", keys: [42, 62, 82, 102], dotR: 6, rows: [56, 74], space: [54, 90, 92], idot: 8, ibar: 13, sym: 8 };

const stroke = {
  plugin(st) {
    const keys = st.rows.flatMap((y, row) =>
      st.keys.map((x, i) => {
        const accent = row === 0 && i === st.keys.length - 1;
        return `<circle ${accent ? A + " " : ""}cx="${x}" cy="${y}" r="${accent ? st.dotR + 1.5 : st.dotR}" fill="currentColor" stroke="none"/>`;
      }),
    );
    const [x1, x2, y] = st.space;
    return [`<rect x="18" y="34" width="108" height="76" rx="${st.r}"/>`, ...keys, `<path d="M${x1} ${y}H${x2}"/>`];
  },
  apc(st, level) {
    const Y = [78, 100, 122];
    const out = [`<path d="M46 20H98L108 46H36Z"/>`];
    Y.forEach((y, i) => {
      if (i === level) out.push(`<path ${A} stroke="currentColor" d="M24 ${y}H120"/>`);
      else out.push(`<path d="M24 ${y}H38M106 ${y}H120"/>`);
    });
    if (level === "adjust") {
      out.push(`<path d="M72 62V112"/>`);
      out.push(`<polyline ${A} stroke="currentColor" points="${pts(chevron(72, 80, 72, 58, 10, 10))}"/>`);
      out.push(`<polyline ${A} stroke="currentColor" points="${pts(chevron(72, 94, 72, 116, 10, 10))}"/>`);
    } else {
      const tip = Y[level] - st.w / 2 - 6;
      out.push(`<path d="M72 54V${n(tip)}"/>`);
      out.push(`<polyline points="${pts(chevron(72, 54, 72, tip, 10, 10))}"/>`);
    }
    return out;
  },
  keylock(st, locked) {
    const shackle = locked ? "M50 64V46A22 22 0 0 1 94 46V64" : "M94 64V42A22 22 0 0 0 50 42V48";
    return [
      `<path d="${shackle}"/>`,
      `<rect x="36" y="64" width="72" height="56" rx="${Math.min(st.r, 12)}"/>`,
      `<path ${A} fill="currentColor" stroke="none" d="${circ(72, 86, 7)}M68.5 90H75.5V104H68.5Z"/>`,
    ];
  },
  swap(st, swapped) {
    const out = [
      `<rect x="20" y="22" width="44" height="44" rx="${st.keyR}"/>`,
      `<rect x="80" y="22" width="44" height="44" rx="${st.keyR}"/>`,
      `<path fill="currentColor" stroke="none" d="M42 32L54 45H30ZM33 50H51V56H33Z"/>`,
      `<polyline stroke-width="${st.sym}" points="90 50 102 37 114 50"/>`,
    ];
    const lines = swapped ? [[42, 80, 102, 118], [102, 80, 42, 118]] : [[42, 80, 42, 118], [102, 80, 102, 118]];
    for (const [x1, y1, x2, y2] of lines) {
      out.push(`<path ${A} stroke="currentColor" d="M${x1} ${y1}L${x2} ${y2}"/>`);
      out.push(`<polyline ${A} stroke="currentColor" points="${pts(chevron(x1, y1, x2, y2, 10, 9))}"/>`);
    }
    return out;
  },
  info(st) {
    return [
      `<circle cx="72" cy="72" r="54"/>`,
      `<circle ${A} cx="72" cy="46" r="${st.idot}" fill="currentColor" stroke="none"/>`,
      `<path ${A} stroke="currentColor" stroke-width="${st.ibar}" d="M72 66V100"/>`,
    ];
  },
  applink(st) {
    return [
      `<rect x="20" y="20" width="72" height="54" rx="${Math.min(st.r, 10)}"/>`,
      `<path d="M20 36H92"/>`,
      `<path d="M86 92H114L122 116H78Z"/>`,
      `<path ${A} stroke="currentColor" d="M52 86V98Q52 104 58 104H64"/>`,
      `<polyline ${A} stroke="currentColor" points="${pts(chevron(56, 104, 66, 104, 8, 8))}"/>`,
    ];
  },
  save(st) {
    // Drawn after round 1, in the chosen style: an arrow down into the keyboard.
    const dots = [40, 56, 72, 88, 104].map((x) => `<circle cx="${x}" cy="91" r="${st.dotR - 1}" fill="currentColor" stroke="none"/>`);
    return [
      `<rect x="18" y="74" width="108" height="48" rx="${Math.min(st.r, 14)}"/>`,
      ...dots,
      `<path d="M54 106H90"/>`,
      `<path ${A} stroke="currentColor" d="M72 20V58"/>`,
      `<polyline ${A} stroke="currentColor" points="${pts(chevron(72, 20, 72, 58, 12, 12))}"/>`,
    ];
  },
};

function strokeSvg(st, parts) {
  return `<g fill="none" stroke="currentColor" stroke-width="${st.w}" stroke-linecap="${st.cap}" stroke-linejoin="${st.join}">\n    ${parts.join("\n    ")}\n  </g>`;
}

function keycapSvg(parts) {
  // A keycap seen from above (outer outline + the dished top face), the symbol at 0.56 scale inside.
  return [
    `<g fill="none" stroke="currentColor" stroke-width="6" stroke-linejoin="round">`,
    `    <rect x="15" y="15" width="114" height="114" rx="22"/>`,
    `    <rect x="27" y="21" width="90" height="88" rx="12"/>`,
    `  </g>`,
    `  <g fill="none" stroke="currentColor" stroke-width="14" stroke-linecap="round" stroke-linejoin="round" transform="translate(72 65) scale(0.56) translate(-72 -72)">`,
    `    ${parts.join("\n    ")}`,
    `  </g>`,
  ].join("\n");
}

// ---------- filled family ----------
const filled = {
  plugin() {
    const holes = [48, 64].flatMap((y) => [35, 51, 67, 83, 99].map((x) => rrect(x, y, 10, 10, 2)));
    return [`<path fill="currentColor" fill-rule="evenodd" d="${rrect(18, 34, 108, 76, 12)}${holes.join("")}${rrect(49, 84, 46, 10, 3)}"/>`];
  },
  apc(level) {
    const Y = [80, 102, 124];
    const out = [`<path fill="currentColor" stroke="currentColor" stroke-width="6" stroke-linejoin="round" d="M46 18H98L110 48H34Z"/>`];
    Y.forEach((y, i) => {
      if (i === level) out.push(`<path ${A} fill="currentColor" d="${rrect(22, y - 6, 100, 12, 3)}"/>`);
      else out.push(`<path fill="currentColor" d="${rrect(22, y - 5, 18, 10, 2)}${rrect(104, y - 5, 18, 10, 2)}"/>`);
    });
    if (level === "adjust") {
      out.push(`<path fill="currentColor" d="M66 70H78V100H66Z"/>`);
      out.push(`<path ${A} fill="currentColor" d="M58 70L72 54L86 70ZM58 100L86 100L72 116Z"/>`);
    } else {
      const tip = Y[level] - 10;
      const top = tip - 16;
      if (top > 58) out.push(`<path fill="currentColor" d="M66 56H78V${top}H66Z"/>`);
      out.push(`<path fill="currentColor" d="M58 ${top}H86L72 ${tip}Z"/>`);
    }
    return out;
  },
  keylock(locked) {
    const shackle = locked ? "M50 62V46A22 22 0 0 1 94 46V62" : "M94 62V40A22 22 0 0 0 50 40V46";
    return [
      `<path ${A} fill="none" stroke="currentColor" stroke-width="12" stroke-linecap="round" d="${shackle}"/>`,
      `<path fill="currentColor" fill-rule="evenodd" d="${rrect(34, 62, 76, 60, 10)}M67 92.2A8 8 0 1 1 77 92.2L77 106H67Z"/>`,
    ];
  },
  swap(swapped) {
    const out = [
      `<path fill="currentColor" fill-rule="evenodd" d="${rrect(18, 22, 48, 48, 10)}M42 32L55 46H29ZM33 51H51V58H33Z"/>`,
      `<path fill="currentColor" fill-rule="evenodd" d="${rrect(78, 22, 48, 48, 10)}M88 54L102 38L116 54L110 59L102 50L94 59Z"/>`,
    ];
    const lines = swapped ? [[42, 80, 102, 122], [102, 80, 42, 122]] : [[42, 80, 42, 122], [102, 80, 102, 122]];
    for (const [x1, y1, x2, y2] of lines) {
      const L = Math.hypot(x2 - x1, y2 - y1), ux = (x2 - x1) / L, uy = (y2 - y1) / L;
      const bx = x2 - ux * 16, by = y2 - uy * 16, px = -uy, py = ux;
      out.push(`<path ${A} fill="none" stroke="currentColor" stroke-width="10" d="M${x1} ${y1}L${n(bx)} ${n(by)}"/>`);
      out.push(`<path ${A} fill="currentColor" d="M${n(bx + px * 11)} ${n(by + py * 11)}L${x2} ${y2}L${n(bx - px * 11)} ${n(by - py * 11)}Z"/>`);
    }
    return out;
  },
  info() {
    return [`<path fill="currentColor" fill-rule="evenodd" d="${circ(72, 72, 58)}${circ(72, 44, 8)}${rrect(65, 60, 14, 46, 4)}"/>`];
  },
  applink() {
    return [
      `<path fill="currentColor" fill-rule="evenodd" d="${rrect(18, 18, 76, 58, 8)}${rrect(26, 36, 60, 32, 3)}"/>`,
      `<path fill="currentColor" stroke="currentColor" stroke-width="6" stroke-linejoin="round" d="M84 90H116L126 118H74Z"/>`,
      `<path ${A} fill="none" stroke="currentColor" stroke-width="10" d="M50 84V100Q50 106 56 106H60"/>`,
      `<path ${A} fill="currentColor" d="M60 96L72 106L60 116Z"/>`,
    ];
  },
  save() {
    const holes = [33, 49, 65, 81, 97].map((x) => rrect(x, 84, 10, 10, 2));
    return [
      `<path fill="currentColor" fill-rule="evenodd" d="${rrect(18, 72, 108, 52, 12)}${holes.join("")}${rrect(49, 102, 46, 10, 3)}"/>`,
      `<path ${A} fill="currentColor" d="M66 16H78V46H66ZM54 46H90L72 64Z"/>`,
    ];
  },
};

// ---------- the icon list ----------
const ICONS = [
  ["plugin", "main", (f) => f.plugin()],
  ["apc", "adjust", (f) => f.apc("adjust")],
  ["apc-level", "1-5mm", (f) => f.apc(0)],
  ["apc-level", "2-2mm", (f) => f.apc(1)],
  ["apc-level", "3-0mm", (f) => f.apc(2)],
  ["keylock", "locked", (f) => f.keylock(true)],
  ["keylock", "unlocked", (f) => f.keylock(false)],
  ["swap", "swapped", (f) => f.swap(true)],
  ["swap", "normal", (f) => f.swap(false)],
  ["info", "main", (f) => f.info()],
  ["applink", "main", (f) => f.applink()],
  ["save", "main", (f) => f.save()],
];

const bind = (obj, st) => Object.fromEntries(Object.entries(obj).map(([k, fn]) => [k, (...a) => fn(st, ...a)]));
const FAMILIES = {
  outline: (make) => strokeSvg(OUTLINE, make(bind(stroke, OUTLINE))),
  filled: (make) => make(filled).join("\n  "),
  rounded: (make) => strokeSvg(ROUNDED, make(bind(stroke, ROUNDED))),
  keycap: (make) => keycapSvg(make(bind(stroke, KEYCAP))),
};

const order = [];
for (const [icon, state, make] of ICONS) {
  const dir = join(repo, "design", "icons", icon);
  mkdirSync(dir, { recursive: true });
  for (const [family, draw] of Object.entries(FAMILIES)) {
    const file = join(dir, `${family}-${state}.svg`);
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 144 144" width="144" height="144">\n  ${draw(make)}\n</svg>\n`;
    writeFileSync(file, svg);
    order.push(file);
  }
}
// The order for the round-1 sheet: one row per icon and state, one column per family.
// The save icon came after round 1 and is not on that sheet.
const round1 = order.filter((f) => !f.includes(`${join("icons", "save")}`));
writeFileSync(join(repo, "design", "icons-sheet-order.txt"), round1.map((f) => relative(repo, f)).join("\n") + "\n");
console.log(`${order.length} icons`);
