"""Realistic stills for a StoryForge episode from a free local model (owner 2026-12-12: the hand-coded "realistic"
pixel art looked bad; use a free image model run on this machine's CPU).

    python tools/art/sdgen.py SLUG N [--scenes 1,4] [--seed 7]

Model: stabilityai/sdxl-turbo (Stability AI Community License: free, commercial use allowed under USD 1M revenue),
4 steps, ~60 s a scene on 4 CPU cores. Each scene's English `visual_prompt` + a house style -> 576x1024 still ->
reduced to 360x640 and 96 colours -> embedded in series/SLUG/art/epNN/sceneK.svg with animated overlays (fog drift,
light flicker, optional red glow), so `render`/`frames` work unchanged. The series renders with "pixel": 6 and
"accent": "photo" (pixelate, no fixed palette). Raw stills are cached in media/sd/ (not in git).

Setup in a fresh container (big download, once per container):
    pip install -q diffusers transformers accelerate     # pulls torch from PyPI
    HF_HUB_DISABLE_XET=1 is set below: the Xet CDN host is not on the network allowlist, the LFS CDN is.
Scene options in the episode JSON: "sd_prompt" replaces the visual_prompt for the model; "fx_glow": [x, y]
(1080x1920 coordinates) adds a pulsing red glow; "fx": ["fog", "flicker"] picks overlays (default both).
"""
import base64
import io
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
ROOT = Path(__file__).resolve().parents[2]
MODEL = os.environ.get("SD_MODEL", "stabilityai/sdxl-turbo")
STYLE = ", cinematic horror film still, realistic, dramatic lighting, film grain, sharp focus, no text, no watermark"


def load_pipe():
    import torch
    from diffusers import AutoPipelineForText2Image
    torch.set_num_threads(os.cpu_count() or 4)
    return AutoPipelineForText2Image.from_pretrained(MODEL, torch_dtype=torch.float32)


def still_to_svg(img, fx=("fog", "flicker"), glow=None) -> str:
    from PIL import Image
    from PIL import ImageOps
    img = ImageOps.autocontrast(img.convert("RGB"), cutoff=1)
    img = img.point(lambda v: round(255 * (v / 255) ** 0.8))  # lift the darks: noir, but readable at phone size
    small = img.resize((360, 640), Image.LANCZOS).quantize(96, dither=Image.Dither.NONE).convert("RGB")
    buf = io.BytesIO(); small.save(buf, "PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode()
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920">',
             '<defs><filter id="fb" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="40"/></filter>'
             '<radialGradient id="rg"><stop offset="0" stop-color="#ff2a2a" stop-opacity=".55"/>'
             '<stop offset="1" stop-color="#ff2a2a" stop-opacity="0"/></radialGradient></defs>',
             '<rect width="1080" height="1920" fill="#05060d"/>',
             f'<image x="0" y="0" width="1080" height="1920" preserveAspectRatio="xMidYMid slice" href="data:image/png;base64,{b64}"/>']
    if glow:
        parts.append(f'<circle class="fx-pulse" cx="{glow[0]}" cy="{glow[1]}" r="260" fill="url(#rg)"/>')
    if "fog" in fx:
        parts.append('<g class="fx-drift" filter="url(#fb)" fill="#c8d0ff" opacity=".22">'
                     '<ellipse cx="300" cy="1020" rx="420" ry="70"/><ellipse cx="820" cy="900" rx="380" ry="60"/>'
                     '<ellipse cx="540" cy="1120" rx="520" ry="80"/></g>')
    if "flicker" in fx:
        # fx-flicker animates opacity up to 1, so the dimming strength sits on the parent group (bug 2026-12-12: a
        # bare rect went fully black most of the time)
        parts.append('<g opacity=".32"><rect class="fx-flicker" width="1080" height="1920" fill="#000"/></g>')
    parts.append("</svg>")
    return "".join(parts)


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    slug, n = argv[0], int(argv[1])
    only = set(int(x) for x in argv[argv.index("--scenes") + 1].split(",")) if "--scenes" in argv else None
    seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else n * 100
    ep = json.loads((ROOT / f"series/{slug}/ep{n:02d}.json").read_text())
    out = ROOT / f"series/{slug}/art/ep{n:02d}"; out.mkdir(parents=True, exist_ok=True)
    cache = ROOT / f"media/sd/{slug}-ep{n:02d}"; cache.mkdir(parents=True, exist_ok=True)
    pipe = None
    from PIL import Image
    for k, sc in enumerate(ep["scenes"], 1):
        if only and k not in only:
            continue
        raw = cache / f"scene{k}.png"
        if not raw.exists() or only:
            if pipe is None:
                pipe = load_pipe()
            import torch
            prompt = sc.get("sd_prompt") or sc["visual_prompt"]
            img = pipe(prompt=prompt + STYLE, num_inference_steps=4, guidance_scale=0.0, width=576, height=1024,
                       generator=torch.Generator().manual_seed(seed + k)).images[0]
            img.save(raw)
        svg = still_to_svg(Image.open(raw), tuple(sc.get("fx", ("fog", "flicker"))), sc.get("fx_glow"))
        (out / f"scene{k}.svg").write_text(svg)
        print(f"scene{k} ok", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
