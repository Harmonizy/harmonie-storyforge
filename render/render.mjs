// Render one StoryForge episode to a vertical MP4.
//
//   node render/render.mjs MANIFEST.json ART_DIR OUTPUT.mp4
//
// MANIFEST.json comes from `python storyforge.py manifest SLUG N`; ART_DIR holds scene1.svg ...
// sceneN.svg (1080x1920 viewBox). Chromium (Playwright) draws each scene's art and its Thai
// caption, ffmpeg adds a slow zoom, fades, an end card with the choices and an ambient track.
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const W = 1080, H = 1920, FPS = 30, END_SECONDS = 5;
const HERE = dirname(fileURLToPath(import.meta.url));
const FONT_DIR = join(HERE, "fonts");

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function fontCss() {
  const face = (file, weight, range) =>
    `@font-face{font-family:"StoryThai";font-weight:${weight};src:url(data:font/woff2;base64,${readFileSync(join(FONT_DIR, file)).toString("base64")}) format("woff2");unicode-range:${range};}`;
  const thai = "U+0E01-0E5B,U+200C-200D,U+25CC";
  const latin = "U+0000-00FF,U+2000-206F,U+20AC,U+2122";
  return [
    face("noto-sans-thai-thai-400-normal.woff2", 400, thai), face("noto-sans-thai-thai-700-normal.woff2", 700, thai),
    face("noto-sans-thai-latin-400-normal.woff2", 400, latin), face("noto-sans-thai-latin-700-normal.woff2", 700, latin),
  ].join("");
}

const BASE = `*{margin:0;padding:0;box-sizing:border-box}html,body{width:${W}px;height:${H}px;background:transparent;overflow:hidden;font-family:"StoryThai",sans-serif;color:#fff}`;

function artPage(svg) {
  return `<!doctype html><html><head><meta charset="utf-8"><style>${BASE}svg{width:${W}px;height:${H}px;display:block}</style></head><body>${svg}</body></html>`;
}

function captionPage(css, m, text) {
  return `<!doctype html><html><head><meta charset="utf-8"><style>${css}${BASE}
  .tag{position:absolute;top:96px;left:64px;font-size:34px;font-weight:700;letter-spacing:4px;opacity:.85;text-shadow:0 2px 12px #000}
  .shade{position:absolute;left:0;right:0;bottom:0;height:820px;background:linear-gradient(to bottom,rgba(0,0,0,0),rgba(0,0,0,.72) 38%,rgba(0,0,0,.9))}
  .cap{position:absolute;left:72px;right:72px;bottom:300px;font-size:58px;font-weight:700;line-height:1.55;text-shadow:0 3px 14px #000;line-break:strict}
  </style></head><body><div class="tag">${esc(m.series)} · EP.${String(m.episode).padStart(2, "0")}</div>
  <div class="shade"></div><div class="cap">${esc(text)}</div></body></html>`;
}

function endPage(css, m, lastSvg) {
  const rows = m.choices.map((c) => `<div class="row"><span class="l">${esc(c.label)}</span><span>${esc(c.text)}</span></div>`).join("");
  return `<!doctype html><html><head><meta charset="utf-8"><style>${css}${BASE}
  body{background:#000}.bg{position:absolute;inset:0;filter:blur(18px) brightness(.35);transform:scale(1.1)}.bg svg{width:${W}px;height:${H}px}
  .box{position:absolute;left:72px;right:72px;top:520px}
  h1{font-size:64px;font-weight:700;margin-bottom:56px;line-height:1.4}
  .row{display:flex;gap:32px;align-items:center;font-size:54px;font-weight:700;line-height:1.4;margin-bottom:40px;padding:28px 36px;border:3px solid rgba(255,255,255,.7);border-radius:28px;background:rgba(0,0,0,.45)}
  .l{flex:none;width:84px;height:84px;border-radius:50%;background:#fff;color:#000;display:flex;align-items:center;justify-content:center;font-size:52px}
  .cta{margin-top:64px;font-size:46px;font-weight:700;line-height:1.5;opacity:.95}
  </style></head><body><div class="bg">${lastSvg}</div><div class="box"><h1>คุณจะเลือกทางไหน?</h1>${rows}
  <div class="cta">คอมเมนต์ A, B หรือ C<br>ทางที่ได้โหวตมากที่สุด คือตอนต่อไป</div></div></body></html>`;
}

const AMBIENT = {
  HORROR: ["sine=f=49", "sine=f=51.3", 0.5],
  MYSTERY: ["sine=f=55", "sine=f=82.4", 0.8],
  SCIFI: ["sine=f=65.4", "sine=f=98", 0.3],
  FANTASY: ["sine=f=73.4", "sine=f=110", 0.6],
  COMEDY: ["sine=f=196", "sine=f=246.9", 4],
};

function ff(args) {
  execFileSync("ffmpeg", ["-hide_banner", "-loglevel", "error", "-y", ...args], { stdio: "inherit" });
}

async function main() {
  const [manifestPath, artDir, output] = process.argv.slice(2);
  if (!manifestPath || !artDir || !output) {
    console.error("usage: node render/render.mjs MANIFEST.json ART_DIR OUTPUT.mp4");
    process.exit(2);
  }
  const m = JSON.parse(readFileSync(manifestPath, "utf8"));
  const svgs = m.scenes.map((s) => {
    const p = join(artDir, `scene${s.order}.svg`);
    if (!existsSync(p)) throw new Error(`missing art: ${p}`);
    return readFileSync(p, "utf8");
  });
  const work = mkdtempSync(join(tmpdir(), "storyforge-render-"));
  const css = fontCss();
  try {
    const browser = await chromium.launch();
    const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
    const artPageHi = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 2 });
    for (const [i, s] of m.scenes.entries()) {
      await artPageHi.setContent(artPage(svgs[i]));
      await artPageHi.screenshot({ path: join(work, `art${i}.png`) });
      await page.setContent(captionPage(css, m, s.narration));
      await page.evaluate(() => document.fonts.ready);
      await page.screenshot({ path: join(work, `cap${i}.png`), omitBackground: true });
    }
    await page.setContent(endPage(css, m, svgs[svgs.length - 1]));
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(work, "end.png") });
    await browser.close();

    const clips = [];
    let total = 0;
    for (const [i, s] of m.scenes.entries()) {
      const secs = s.duration_frames / m.fps;
      const frames = Math.round(secs * FPS);
      total += secs;
      const clip = join(work, `clip${i}.mp4`);
      ff(["-i", join(work, `art${i}.png`), "-loop", "1", "-i", join(work, `cap${i}.png`), "-filter_complex",
        `[0]zoompan=z='1+0.08*on/${frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=${frames}:s=${W}x${H}:fps=${FPS},` +
        `fade=in:st=0:d=0.35,fade=out:st=${(secs - 0.35).toFixed(2)}:d=0.35[a];[a][1]overlay=0:0:shortest=1,format=yuv420p[v]`,
        "-map", "[v]", "-t", secs.toFixed(2), "-r", String(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", clip]);
      clips.push(clip);
    }
    const endClip = join(work, "end.mp4");
    ff(["-loop", "1", "-i", join(work, "end.png"), "-vf", `fade=in:st=0:d=0.4,format=yuv420p`, "-t", String(END_SECONDS),
      "-r", String(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", endClip]);
    clips.push(endClip);
    total += END_SECONDS;

    const list = join(work, "list.txt");
    writeFileSync(list, clips.map((c) => `file '${c}'`).join("\n"));
    const silent = join(work, "silent.mp4");
    ff(["-f", "concat", "-safe", "0", "-i", list, "-c", "copy", silent]);

    if (m.audio && existsSync(m.audio)) {
      // voice-over + music mixed by storyforge.py (audio.py)
      ff(["-i", silent, "-i", m.audio, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
        "-t", total.toFixed(2), "-movflags", "+faststart", resolve(output)]);
    } else {
      const [a, b, trem] = AMBIENT[m.genre] || AMBIENT.MYSTERY;
      const d = total.toFixed(2);
      ff(["-i", silent, "-f", "lavfi", "-i", `${a}:d=${d}`, "-f", "lavfi", "-i", `${b}:d=${d}`,
        "-f", "lavfi", "-i", `anoisesrc=c=brown:a=0.05:d=${d}`, "-filter_complex",
        `[1][2][3]amix=inputs=3:normalize=0,lowpass=f=900,tremolo=f=${trem}:d=0.4,volume=0.35,` +
        `afade=in:st=0:d=1.5,afade=out:st=${(total - 2).toFixed(2)}:d=2[aud]`,
        "-map", "0:v", "-map", "[aud]", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest",
        "-movflags", "+faststart", resolve(output)]);
    }
    console.log(`rendered ${output} (${total.toFixed(1)}s)`);
  } finally {
    rmSync(work, { recursive: true, force: true });
  }
}

main().catch((e) => { console.error(e.message || e); process.exit(1); });
