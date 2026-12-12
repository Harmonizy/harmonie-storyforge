// Render one StoryForge episode to a vertical MP4.
//
//   node render/render.mjs MANIFEST.json ART_DIR OUTPUT.mp4
//
// MANIFEST.json comes from `python storyforge.py manifest SLUG N`; ART_DIR holds scene1.svg ...
// sceneN.svg (1080x1920 viewBox). Chromium (Playwright) draws each scene's art and its Thai
// caption (frame by frame for fx-* animated elements), ffmpeg adds a camera move, grain, fades, an end card with the choices and an ambient track.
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

// Elements in a scene SVG can move: give them one of these classes. A scene with any fx-* class is
// captured frame by frame (ANIM_FPS); others are a single still. All motion is subtle and loops.
const FX_CSS = `
.fx-flicker{animation:fxflk 2.7s steps(1) infinite}
@keyframes fxflk{0%{opacity:1}7%{opacity:.35}9%{opacity:1}52%{opacity:.8}55%{opacity:1}80%{opacity:.5}81%{opacity:1}}
.fx-drift{animation:fxdrift 10s ease-in-out infinite alternate}
@keyframes fxdrift{from{transform:translateX(-70px)}to{transform:translateX(70px)}}
.fx-float{animation:fxfloat 5s ease-in-out infinite alternate}
@keyframes fxfloat{from{transform:translateY(-26px)}to{transform:translateY(26px)}}
.fx-sway{transform-box:fill-box;transform-origin:50% 0;animation:fxsway 4s ease-in-out infinite alternate}
@keyframes fxsway{from{transform:rotate(-5deg)}to{transform:rotate(5deg)}}
.fx-blink{transform-box:fill-box;transform-origin:50% 50%;animation:fxblink 4.5s infinite}
@keyframes fxblink{0%,92%,100%{transform:scaleY(1)}95%{transform:scaleY(.08)}}
.fx-pulse{animation:fxpulse 2.4s ease-in-out infinite alternate}
@keyframes fxpulse{from{opacity:.45}to{opacity:1}}
.fx-breathe{transform-box:fill-box;transform-origin:50% 100%;animation:fxbreathe 3.6s ease-in-out infinite alternate}
@keyframes fxbreathe{from{transform:scale(1)}to{transform:scale(1.04)}}
.fx-bob{transform-box:fill-box;transform-origin:50% 100%;animation:fxbob 1.3s ease-in-out infinite alternate}
@keyframes fxbob{from{transform:scale(1.025,.965)}to{transform:scale(.985,1.035)}}
.fx-shake{animation:fxshake .3s steps(2) infinite}
@keyframes fxshake{0%{transform:translate(0,0)}50%{transform:translate(3px,-2px)}}
.fx-talk{animation:fxtalk .36s steps(1) infinite}
.fx-talk-off{animation:fxtalk .36s steps(1) infinite;animation-delay:-.18s}
@keyframes fxtalk{0%{opacity:1}50%{opacity:0}}
.alta{animation:altk 1.4s steps(1) infinite}.altb{animation:altk 1.4s steps(1) infinite;animation-delay:-.7s}
@keyframes altk{0%{opacity:1}50%{opacity:0}}
.wf0,.wf1,.wf2,.wf3{animation:wfk .6s steps(1) infinite}.wf1{animation-delay:-.45s}.wf2{animation-delay:-.3s}.wf3{animation-delay:-.15s}
@keyframes wfk{0%{opacity:1}25%{opacity:0}}
.fx-stroll{animation:fxstroll 7s linear both}.fx-stroll-l{animation:fxstroll 7s linear both reverse}
@keyframes fxstroll{from{transform:translateX(-240px)}to{transform:translateX(240px)}}
.fx-rewind{transform-box:fill-box;transform-origin:50% 100%;animation:fxspin 1.2s linear infinite reverse}
.fx-fall{animation:fxfall 2.2s cubic-bezier(.5,0,1,.6) infinite}
@keyframes fxfall{0%{transform:translateY(-520px);opacity:0}10%{opacity:1}55%,100%{transform:translateY(0);opacity:1}}
.fx-hop{animation:fxhop .9s ease-out infinite}
@keyframes fxhop{0%,100%{transform:translateY(0)}40%{transform:translateY(-70px)}}
.fx-walk{animation:fxwalk 3.2s ease-in-out infinite alternate}
@keyframes fxwalk{from{transform:translateX(-130px)}to{transform:translateX(130px)}}
.fx-climb{animation:fxclimb 3s ease-in-out infinite}
@keyframes fxclimb{0%{transform:translate(0,0)}80%,100%{transform:translate(40px,-320px)}}
.fx-spin{transform-box:fill-box;transform-origin:50% 50%;animation:fxspin 2.4s linear infinite}
@keyframes fxspin{to{transform:rotate(360deg)}}
.fx-popin{transform-box:fill-box;transform-origin:50% 100%;animation:fxpopin .5s cubic-bezier(.3,1.6,.6,1) both}
@keyframes fxpopin{from{transform:scale(0)}to{transform:scale(1)}}
.fx-approach{transform-box:fill-box;transform-origin:50% 50%;animation:fxapproach 4s ease-in both}
@keyframes fxapproach{from{transform:scale(.35)}to{transform:scale(1)}}
.fx-scare{transform-box:fill-box;transform-origin:50% 50%;animation:fxscare .45s cubic-bezier(.2,1.8,.4,1) both,fxshake .12s steps(2) .45s 6}
@keyframes fxscare{0%{transform:scale(.4);opacity:0}15%{opacity:1}100%{transform:scale(1.08)}}`;
const ANIM_FPS = 15;

// Camera moves per scene (manifest "camera", else cycled), as zoompan expressions of p = 0..1.
const MOVES = {
  in: ["1+0.16*P", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"],
  out: ["1.16-0.16*P", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"],
  up: ["1.10", "iw/2-(iw/zoom/2)", "(ih-ih/zoom)*(1-P)"],
  down: ["1.10", "iw/2-(iw/zoom/2)", "(ih-ih/zoom)*P"],
  left: ["1.14", "(iw-iw/zoom)*(1-P)", "ih/2-(ih/zoom/2)"],
  right: ["1.14", "(iw-iw/zoom)*P", "ih/2-(ih/zoom/2)"],
  still: ["1.02", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"],
};
const CYCLE = ["in", "left", "out", "up", "right", "in", "down", "out"];
// Film grain, a light vignette and a small lift on every scene (under the caption). Scenes cut
// straight to each other: fading every scene through black looked muddy.
const GRADE = "noise=alls=4:allf=t,vignette=angle=PI/7,eq=brightness=0.03:saturation=1.12";  // owner: no muddy darks
// Pixel art (series "pixel": block size, owner 2026-12-08: 16-bit console look). Each frame shrinks to e.g. 180x320
// (block 6), snaps to a fixed 32-colour palette (dark blues + one accent: render/palette-<accent>.png) with no
// dithering, then grows back with nearest-neighbour so every block stays sharp. Captions stay crisp on top.
const PALETTE_DIR = new URL(".", import.meta.url).pathname;
const pixelChain = (p, accent) => accent === "photo"
  // "photo" (owner 2026-12-12: realistic pixel art from AI stills, tools/art/sdgen.py): pixelate only; the still was
  // already reduced to its own colours, a fixed 32-colour palette would wreck skin and light.
  ? `scale=${Math.round(W / p)}:${Math.round(H / p)}:flags=area,format=rgb24,scale=${W}:${H}:flags=neighbor+full_chroma_int`
  : `scale=${Math.round(W / p)}:${Math.round(H / p)}:flags=area[px];[px][2]paletteuse=dither=none,format=rgb24,scale=${W}:${H}:flags=neighbor+full_chroma_int`;

function artPage(svg) {
  return `<!doctype html><html><head><meta charset="utf-8"><style>${BASE}svg{width:${W}px;height:${H}px;display:block}${FX_CSS}</style></head><body>${svg}</body></html>`;
}

// Caption: the series and episode title pinned on top for the whole clip, a name box when someone
// other than the lead speaks, and the line itself in the lower part.
function captionPage(css, m, s) {
  const ep = m.standalone ? "" : ` · EP.${String(m.episode).padStart(2, "0")}`;
  const who = s.speaker ? `<div class="who">${esc(s.speaker)}</div>` : "";
  return `<!doctype html><html><head><meta charset="utf-8"><style>${css}${BASE}
  .top{position:absolute;top:84px;left:56px;right:56px;padding:22px 34px;border-radius:30px;background:rgba(0,0,0,.55);border:3px solid #F4CF73;text-align:center}
  .top .s{font-size:32px;font-weight:700;color:#F4CF73;letter-spacing:2px}
  .top .t{font-size:46px;font-weight:700;line-height:1.35;margin-top:4px}
  .shade{position:absolute;left:0;right:0;bottom:0;height:820px;background:linear-gradient(to bottom,rgba(0,0,0,0),rgba(0,0,0,.4) 50%,rgba(0,0,0,.66))}
  .who{display:table;margin-bottom:14px;padding:4px 26px;line-height:1.4;border-radius:18px;background:#C74635;font-size:40px;font-weight:700}
  .cap{position:absolute;left:72px;right:72px;bottom:300px;font-size:58px;font-weight:700;line-height:1.55;text-shadow:0 3px 14px #000;line-break:strict}
  </style></head><body><div class="top"><div class="s">${esc(m.series)}${ep}</div><div class="t">${esc(m.title)}</div></div>
  <div class="shade"></div><div class="cap">${who}${esc(s.narration)}</div></body></html>`;
}

function endPage(css, m, lastSvg) {
  const rows = (m.choices || []).map((c) => `<div class="row"><span class="l">${esc(c.label)}</span><span>${esc(c.text)}</span></div>`).join("");
  return `<!doctype html><html><head><meta charset="utf-8"><style>${css}${BASE}
  body{background:#000}.bg{position:absolute;inset:0;filter:blur(18px) brightness(.35);transform:scale(1.1)}.bg svg{width:${W}px;height:${H}px}
  .box{position:absolute;left:72px;right:72px;top:520px}
  h1{font-size:64px;font-weight:700;margin-bottom:56px;line-height:1.4}
  .row{display:flex;gap:32px;align-items:center;font-size:54px;font-weight:700;line-height:1.4;margin-bottom:40px;padding:28px 36px;border:3px solid rgba(255,255,255,.7);border-radius:28px;background:rgba(0,0,0,.45)}
  .l{flex:none;width:84px;height:84px;border-radius:50%;background:#fff;color:#000;display:flex;align-items:center;justify-content:center;font-size:52px}
  .cta{margin-top:64px;font-size:46px;font-weight:700;line-height:1.5;opacity:.95}
  </style></head><body><div class="bg">${lastSvg}</div><div class="box">${m.standalone && !m.question
    ? `<h1>กดติดตามขจีไว้นะ</h1><div class="cta">พรุ่งนี้มีคลิปใหม่</div>`
    : m.question
    ? `<h1>${esc(m.question)}</h1><div class="cta">คอมเมนต์บอกขจีหน่อยนะ<br>กดติดตามไว้ ตอนหน้ามีเรื่องใหม่</div>`
    : `<h1>คุณจะเลือกทางไหน?</h1>${rows}<div class="cta">คอมเมนต์ A, B หรือ C<br>ทางที่ได้โหวตมากที่สุด คือตอนต่อไป</div>`}</div></body></html>`;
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

// <use data-char="khajee" transform="translate(540 1150) scale(1)"/> in scene art is replaced by the
// character's group from characters/<name>.svg (origin between the feet), so scenes stay short.
const CHAR_DIR = join(HERE, "..", "characters");
// Variants: data-face / data-pose pick the matching flat groups of the character file; data-talk="1"
// (default: the scene's speaker is the lead) alternates the face's mouth with an open one.
function pickVariants(inner, face, pose, talk) {
  return inner.replace(/<g data-(face|pose|talk)="([^"]*)"([^>]*)>([\s\S]*?)<\/g>/g, (_, kind, list, rest, body) => {
    if (kind === "talk") return talk ? `<g class="fx-talk"${rest}>${body}</g>` : "";
    if (!list.split(/\s+/).includes(kind === "face" ? face : pose)) return "";
    const mouth = /data-mouth/.test(rest);
    return `<g${mouth && talk ? ' class="fx-talk-off"' : ""}${rest.replace(/\s*data-mouth="1"/, "")}>${body}</g>`;
  });
}

function expandCharacters(svg, talkDefault = false) {
  return svg.replace(/<use\s+data-char="([\w-]+)"([^>]*?)\/>/g, (_, name, attrs) => {
    const file = join(CHAR_DIR, `${name}.svg`);
    if (!existsSync(file)) throw new Error(`unknown character: ${name}`);
    const src = readFileSync(file, "utf8").replace(/<!--[\s\S]*?-->/g, "");
    const open = src.match(new RegExp(`<g id="${name}"[^>]*>`));
    if (!open) throw new Error(`characters/${name}.svg has no <g id="${name}">`);
    const get = (k, d) => (attrs.match(new RegExp(`data-${k}="([^"]*)"`)) || [, d])[1];
    const talk = get("talk", talkDefault ? "1" : "0") === "1";
    const rest = attrs.replace(/\s*data-(face|pose|talk|chick)="[^"]*"/g, "");
    let inner = src.slice(open.index + open[0].length, src.lastIndexOf("</g>"));
    if (get("chick", "1") === "0") inner = inner.replace(/<g id="[\w-]+-chick"[\s\S]*?<\/g>\s*<\/g>/, "");
    return `<g${rest}><g class="fx-bob">${pickVariants(inner, get("face", "default"), get("pose", "down"), talk)}</g></g>`;
  });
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
    return expandCharacters(readFileSync(p, "utf8"), s.talk);
  });
  const work = mkdtempSync(join(tmpdir(), "storyforge-render-"));
  const css = fontCss();
  try {
    const browser = await chromium.launch();
    const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
    const animated = new Set();
    const artPageHi = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 2 });
    for (const [i, s] of m.scenes.entries()) {
      await artPageHi.setContent(artPage(svgs[i]));
      if (/class="[^"]*\bfx-/.test(svgs[i])) {
        // animated scene: step every CSS animation to each frame's time and capture it
        const n = Math.ceil((s.duration_frames / m.fps) * ANIM_FPS);
        for (let f = 0; f < n; f++) {
          const ms = (f * 1000) / ANIM_FPS;
          await artPageHi.evaluate((t) => document.getAnimations().forEach((a) => { a.pause(); a.currentTime = t; }), ms);
          await artPageHi.screenshot({ path: join(work, `art${i}_${String(f).padStart(4, "0")}.jpg`), type: "jpeg", quality: 92 });
        }
        animated.add(i);
      } else {
        await artPageHi.screenshot({ path: join(work, `art${i}.png`) });
      }
      await page.setContent(captionPage(css, m, s));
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
      const [z, x, y] = (MOVES[s.camera] || MOVES[CYCLE[i % CYCLE.length]]).map((e) => e.replaceAll("P", `(on/${frames})`));
      const input = animated.has(i)
        ? ["-framerate", String(ANIM_FPS), "-i", join(work, `art${i}_%04d.jpg`)]
        : ["-i", join(work, `art${i}.png`)];
      const pre = animated.has(i) ? `fps=${FPS},` : "";
      const d = animated.has(i) ? 1 : frames;
      const pal = m.pixel > 0 && m.accent !== "photo" ? ["-i", join(PALETTE_DIR, `palette-${m.accent || "red"}.png`)] : [];
      ff([...input, "-loop", "1", "-i", join(work, `cap${i}.png`), ...pal, "-filter_complex",
        `[0]${pre}zoompan=z='${z}':x='${x}':y='${y}':d=${d}:s=${W}x${H}:fps=${FPS},${m.pixel > 0 ? pixelChain(m.pixel, m.accent) : GRADE},` +
        `${i === 0 ? "fade=in:st=0:d=0.3," : ""}null[a];[a][1]overlay=0:0:shortest=1,format=yuv420p[v]`,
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

export { expandCharacters, captionPage, endPage, artPage, fontCss };  // for previews and tests

if (resolve(process.argv[1] || "") === fileURLToPath(import.meta.url)) {
  main().catch((e) => { console.error(e.message || e); process.exit(1); });
}
