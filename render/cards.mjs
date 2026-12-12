// Title cards for long-form (16:9) StoryForge compilations.
//
//   node render/cards.mjs CARDS.json OUT_DIR
//
// CARDS.json: [{"kicker": "...", "title": "...", "subtitle": "...", "art": "path/to/scene.svg"|null}, ...]
// Writes card0.png, card1.png, ... (1920x1080) into OUT_DIR.
import { mkdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const W = 1920, H = 1080;
const FONT_DIR = join(dirname(fileURLToPath(import.meta.url)), "fonts");
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function fontCss() {
  const face = (file, weight, range) =>
    `@font-face{font-family:"StoryThai";font-weight:${weight};src:url(data:font/woff2;base64,${readFileSync(join(FONT_DIR, file)).toString("base64")}) format("woff2");unicode-range:${range};}`;
  const thai = "U+0E01-0E5B,U+200C-200D,U+25CC", latin = "U+0000-00FF,U+2000-206F,U+20AC,U+2122";
  return [face("noto-sans-thai-thai-400-normal.woff2", 400, thai), face("noto-sans-thai-thai-700-normal.woff2", 700, thai),
    face("noto-sans-thai-latin-400-normal.woff2", 400, latin), face("noto-sans-thai-latin-700-normal.woff2", 700, latin)].join("");
}

function page(css, c) {
  const art = c.art ? readFileSync(c.art, "utf8") : "";
  return `<!doctype html><html><head><meta charset="utf-8"><style>${css}
  *{margin:0;padding:0;box-sizing:border-box}html,body{width:${W}px;height:${H}px;overflow:hidden;background:#0b0716;color:#fff;font-family:"StoryThai",sans-serif}
  .bg{position:absolute;inset:-40px;filter:blur(26px) brightness(.38)}.bg svg{width:100%;height:100%}
  .box{position:absolute;left:160px;right:160px;top:50%;transform:translateY(-50%)}
  .k{font-size:44px;font-weight:700;letter-spacing:6px;opacity:.8;margin-bottom:28px}
  .t{font-size:104px;font-weight:700;line-height:1.25;margin-bottom:32px;text-shadow:0 4px 24px #000}
  .s{font-size:52px;line-height:1.5;opacity:.92;max-width:1500px}
  </style></head><body><div class="bg">${art}</div><div class="box">
  <div class="k">${esc(c.kicker)}</div><div class="t">${esc(c.title)}</div><div class="s">${esc(c.subtitle)}</div></div></body></html>`;
}

const [cardsPath, outDir] = process.argv.slice(2);
if (!cardsPath || !outDir) { console.error("usage: node render/cards.mjs CARDS.json OUT_DIR"); process.exit(2); }
const cards = JSON.parse(readFileSync(cardsPath, "utf8"));
mkdirSync(outDir, { recursive: true });
const css = fontCss();
const browser = await chromium.launch();
const p = await browser.newPage({ viewport: { width: W, height: H } });
for (const [i, c] of cards.entries()) {
  await p.setContent(page(css, c));
  await p.evaluate(() => document.fonts.ready);
  await p.screenshot({ path: join(outDir, `card${i}.png`) });
}
await browser.close();
console.log(`wrote ${cards.length} cards`);
