#!/usr/bin/env python3
"""Prototype of the gallery card: three of your own screenshots on one monitor wall.

Runs on its own, writes nothing into assets/ or the README:

    .venv/bin/python gallery.py        # -> _build/gallery.svg + _check/gallery.png

Screenshots are embedded as base64 JPEG/PNG because an SVG served through <img>
cannot fetch external files. Every source is downscaled to 720px first so the
card stays a sane size.
"""
from __future__ import annotations

import base64
import io
import json
import subprocess
from pathlib import Path

from PIL import Image

import build as B

HERE = Path(__file__).resolve().parent
W = 1000
BEZEL = 30
WIN_TOP = 46
WIN_W = 301
WIN_H = 188
GAP = 20
MARGIN = (W - (WIN_W * 3 + GAP * 2)) // 2
H = WIN_TOP + WIN_H + 70   # window, caption, footer band

SHOTS = [
    {"id": "01", "file": "shots/lock-pdp11.png", "fit": "slice",
     "name": "QYLOCK / PDP-11 PANEL", "meta": "lock screen  \u00b7  QML"},
    {"id": "02", "file": "shots/routwatch.png", "fit": "slice",
     "name": "ROUTWATCH / DASHBOARD", "meta": "CPE monitor  \u00b7  RUST"},
    {"id": "03", "file": "shots/stash-bar.png", "fit": "slice",   # 8.8:1 source -> centre crop
     "name": "WINDOW-STASH / BAR", "meta": "bar plugin  \u00b7  QML"},
]


def embed(path: Path, fit: str, width: int = 720) -> tuple[str, int]:
    """Downscale + encode a screenshot as a data URI. Returns (uri, raw bytes)."""
    im = Image.open(path)
    if im.mode in ("RGBA", "LA", "P"):
        base = Image.new("RGB", im.size, (15, 15, 15))
        im = im.convert("RGBA")
        base.paste(im, mask=im.split()[-1])
        im = base
    else:
        im = im.convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    if fit == "meet":                      # keep the alpha-free PNG for the thin bar
        im.save(buf, "PNG", optimize=True)
        mime = "image/png"
    else:
        im.save(buf, "JPEG", quality=80, optimize=True, progressive=True)
        mime = "image/jpeg"
    raw = buf.getvalue()
    return f"data:{mime};base64," + base64.b64encode(raw).decode(), len(raw)


def main() -> int:
    mono = {k: B.Face(v) for k, v in B.FONTS.items()}
    f_reg, f_sb, f_bd, sans = mono["mono"], mono["mono-sb"], mono["mono-bd"], mono["sans"]

    o: list[str] = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
             f'viewBox="0 0 {W} {H}" role="img" aria-label="Monitor wall: lock screen, '
             f'CPE dashboard and bar plugin">')
    o.append("<title>Monitor wall</title>")
    o.append('<defs>'
             '<filter id="glow" x="-80%" y="-80%" width="260%" height="260%">'
             '<feGaussianBlur stdDeviation="2"/><feMerge><feMergeNode/>'
             '<feMergeNode in="SourceGraphic"/></feMerge></filter>'
             f'<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse">'
             '<rect width="4" height="1" fill="#ffffff" fill-opacity="0.02"/></pattern>'
             '<linearGradient id="vign" x1="0" y1="0" x2="0" y2="1">'
             '<stop offset="0" stop-color="#000" stop-opacity="0.45"/>'
             '<stop offset="0.15" stop-color="#000" stop-opacity="0"/>'
             '<stop offset="0.85" stop-color="#000" stop-opacity="0"/>'
             '<stop offset="1" stop-color="#000" stop-opacity="0.45"/></linearGradient>'
             + B.LAMP_CSS +
             '</defs>')

    o.append(B.rect(0, 0, W, H, B.BG))
    o.append(B.rect(0.5, 0.5, W - 1, H - 1, "none", f'stroke="{B.SILK}" stroke-width="1"'))

    # ---- bezel
    o.append(B.rect(0, 0, W, BEZEL, "#0C0B0B"))
    o.append(B.line(0, BEZEL, W, BEZEL, B.SILK))
    o.append(B.rect(0, 0, 3, BEZEL, B.GOLD, 'opacity="0.55"'))
    o.append(B.T(f_bd, "MONITOR WALL", 11, 32, 20, B.GOLD, ls=2.8))
    o.append(B.T(f_reg, "PDP-11 CONSOLE", 9, 168, 20, B.OUTLINE, ls=2.2))
    o.append(B.rect(W - 74, 12, 6, 6, B.RED_HI, 'filter="url(#glow)" class="l b2" style="animation-delay:-0.3s"'))
    o.append(B.T(f_reg, "LIVE", 8.5, W - 62, 19, B.RED, ls=2.0))
    o.append(B.T(f_reg, "03", 8.5, W - 32, 19, B.GOLD_DIM, ls=1.6, anchor="end"))

    total_raw = 0
    for i, s in enumerate(SHOTS):
        x = MARGIN + i * (WIN_W + GAP)
        y = WIN_TOP
        uri, raw = embed(HERE / s["file"], s["fit"])
        total_raw += raw
        cid = f"clip{i}"
        o.append(f'<clipPath id="{cid}"><rect x="{x + 4}" y="{y + 4}" '
                 f'width="{WIN_W - 8}" height="{WIN_H - 8}"/></clipPath>')

        # slot label sits in the gutter above the window
        o.append(B.T(f_bd, s["id"], 9, x, y - 8, B.RED, ls=2.0))
        o.append(B.line(x + 18, y - 11, x + WIN_W, y - 11, B.SILK, 1, 'opacity="0.6"'))

        # screen: dark bezel, image, scanlines, vignette
        o.append(B.rect(x, y, WIN_W, WIN_H, "#080707", f'stroke="#332B2B" stroke-width="1"'))
        par = "xMidYMid slice" if s["fit"] == "slice" else "xMidYMid meet"
        o.append(f'<image x="{x + 4}" y="{y + 4}" width="{WIN_W - 8}" height="{WIN_H - 8}" '
                 f'preserveAspectRatio="{par}" clip-path="url(#{cid})" href="{uri}"/>')
        o.append(B.rect(x + 4, y + 4, WIN_W - 8, WIN_H - 8, "url(#scan)"))
        o.append(B.rect(x + 4, y + 4, WIN_W - 8, WIN_H - 8, "url(#vign)"))
        o.append(B.rect(x + 0.5, y + 0.5, WIN_W - 1, 1, "#3D3434"))

        # caption
        cy = y + WIN_H + 22
        o.append(B.rect(x, cy - 9, 6, 6, B.RED_HI,
                        f'filter="url(#glow)" class="l b1" style="animation-delay:-{i * 0.4:.2f}s"'))
        o.append(B.T(f_sb, s["name"], 11.5, x + 14, cy - 3, B.BONE, ls=1.4))
        o.append(B.T(f_reg, s["meta"], 8.5, x + 14, cy + 12, B.GOLD_DIM, ls=1.6))

    # ---- footer
    o.append(B.rect(0, H - 26, W, 26, B.BG_DEEP))
    o.append(B.line(0, H - 26, W, H - 26, "#241E1E"))
    o.append(B.T(f_reg, "SIGNAL  OK  \u00b7  ALL SOURCES NATIVE", 8, 32, H - 10, "#3A3330", ls=2.2))
    o.append(B.T(f_reg, "3 SHOTS", 8, W - 32, H - 10, B.GOLD_DIM, ls=1.8, anchor="end"))
    o.append("</svg>")

    svg = "".join(o)
    (HERE / "_build").mkdir(exist_ok=True)
    (HERE / "_check").mkdir(exist_ok=True)
    (HERE / "_build" / "gallery.svg").write_text(svg)
    png = HERE / "_check" / "gallery.png"
    subprocess.run(["resvg", "--zoom", "2", "_build/gallery.svg", str(png)], check=True)
    print(f"gallery.svg {len(svg) / 1024:.0f} KB  (embedded raster {total_raw / 1024:.0f} KB)")
    print(f"{png.name} {Image.open(png).size}")
    for k, f in mono.items():
        if f.missing:
            print(f"WARN missing glyphs in {k}: {sorted(f.missing)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
