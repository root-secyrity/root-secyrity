#!/usr/bin/env python3
"""Render the profile SVG cards: a PDP-11 front panel banner and a UNIBUS rail.

Every glyph is converted to a path (fontTools), so the SVGs render identically
on github.com and in any viewer -- no web font, no fallback.

    python3 build.py            # writes assets/banner.svg + assets/unibus.svg

Colors come from the RoOt-Se mk2 scheme. Red = state only, gold = silkscreen only.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"

# ---------------------------------------------------------------- palette ----
BG        = "#0F0F0F"
BG_DEEP   = "#0B0A0A"
PANEL     = "#141111"
PANEL_HI  = "#171414"
SILK      = "#2A2222"   # hairlines / bezel
RED       = "#C62828"
RED_DIM   = "#5C1212"
RED_HI    = "#E53935"
GOLD      = "#C9A227"
GOLD_DIM  = "#7A6420"
BONE      = "#EDE6D6"
MUTE      = "#B3AC9E"
OUTLINE   = "#7A736A"
GREEN     = "#66BB6A"

FONTS = {
    "mono":    "/usr/share/fonts/TTF/IosevkaNerdFontMono-Regular.ttf",
    "mono-md": "/usr/share/fonts/TTF/IosevkaNerdFontMono-Medium.ttf",
    "mono-sb": "/usr/share/fonts/TTF/IosevkaNerdFontMono-SemiBold.ttf",
    "mono-bd": "/usr/share/fonts/TTF/IosevkaNerdFontMono-Bold.ttf",
    "sans":    "/usr/share/fonts/inter/InterVariable.ttf",
}


# ------------------------------------------------------------------ fonts ----
class Face:
    """A loaded font whose every glyph can be emitted as path data."""

    def __init__(self, path: str):
        self.tt = TTFont(path, fontNumber=0)
        self.upem = self.tt["head"].unitsPerEm
        self.glyphset = self.tt.getGlyphSet()
        self.cmap = self.tt.getBestCmap()
        self.hmtx = self.tt["hmtx"]
        self.missing = set()

    def gname(self, ch: str) -> str | None:
        n = self.cmap.get(ord(ch))
        if n is None:
            self.missing.add(ch)
        return n

    def advance(self, ch: str) -> float:
        n = self.gname(ch)
        return self.hmtx[n][0] if n else 0.0

    def width(self, text: str, size: float, ls: float = 0.0) -> float:
        """Rendered width in px, letter-spacing included."""
        if not text:
            return 0.0
        u = sum(self.advance(c) for c in text) + ls * self.upem / size * (len(text) - 1)
        return u * size / self.upem

    def path(self, text: str, size: float, x: float, y: float,
             ls: float = 0.0, anchor: str = "start") -> str:
        """One <path d="..."> worth of outlines, baseline at (x, y)."""
        if not text:
            return ""
        w = self.width(text, size, ls)
        if anchor == "middle":
            x -= w / 2
        elif anchor == "end":
            x -= w
        s = size / self.upem
        parts: list[str] = []
        pen_d: list[str] = []
        cursor = 0.0
        for ch in text:
            n = self.gname(ch)
            if n is None:
                cursor += self.upem * 0.5
                continue
            spen = SVGPathPen(self.glyphset, ntos=lambda v: f"{v:.2f}")
            tpen = TransformPen(spen, (s, 0, 0, -s, x + cursor * s, y))
            self.glyphset[n].draw(tpen)
            d = spen.getCommands()
            if d:
                pen_d.append(d)
            cursor += self.hmtx[n][0] + (ls / s if ls else 0.0)
        if pen_d:
            parts.append("".join(pen_d))
        return "".join(parts)


def T(face: Face, text: str, size: float, x: float, y: float, fill: str,
      ls: float = 0.0, anchor: str = "start", opacity: float | None = None,
      extra: str = "") -> str:
    d = face.path(text, size, x, y, ls=ls, anchor=anchor)
    if not d:
        return ""
    op = f' opacity="{opacity}"' if opacity is not None else ""
    return f'<path d="{d}" fill="{fill}"{op}{extra}/>'


# ------------------------------------------------------------------ utils ----
LAMP_CSS = (
    "<style>"
    ".l{animation-iteration-count:infinite;animation-timing-function:steps(1,end);"
    "animation-fill-mode:both}"
    ".b1{animation-name:blink1;animation-duration:1.9s}"
    ".b2{animation-name:blink2;animation-duration:1.1s}"
    ".b3{animation-name:blink3;animation-duration:2.7s}"
    ".b4{animation-name:blink4;animation-duration:3.6s}"
    ".sp1{animation-name:spark1;animation-duration:5.2s}"
    ".sp2{animation-name:spark2;animation-duration:6.9s}"
    ".sp3{animation-name:spark3;animation-duration:4.3s}"
    ".runl{animation-name:runblink;animation-duration:1.4s}"
    "@keyframes blink1{0%,78%{opacity:1}79%,100%{opacity:.22}}"
    "@keyframes blink2{0%,62%{opacity:1}63%,100%{opacity:.18}}"
    "@keyframes blink3{0%,86%{opacity:1}87%,100%{opacity:.3}}"
    "@keyframes blink4{0%,45%{opacity:1}46%,100%{opacity:.25}}"
    f"@keyframes spark1{{0%,90%{{fill:#241A1A}}91%,96%{{fill:{RED_HI}}}97%,100%{{fill:#241A1A}}}}"
    f"@keyframes spark2{{0%,88%{{fill:#241A1A}}89%,94%{{fill:{RED_HI}}}95%,100%{{fill:#241A1A}}}}"
    f"@keyframes spark3{{0%,93%{{fill:#241A1A}}94%,98%{{fill:{RED}}}99%,100%{{fill:#241A1A}}}}"
    "@keyframes runblink{0%,49%{opacity:1}50%,100%{opacity:.12}}"
    # ADDRESS / DATA: six values stacked, each visible for one sixth of the cycle
    ".cyc{animation-name:cycle;animation-timing-function:steps(1,end);"
    "animation-iteration-count:infinite}"
    "@keyframes cycle{0%,15.5%{opacity:1}15.6%,100%{opacity:0}}"
    # switch register: two knob positions, opposite phases, own pace per switch
    ".swk{animation-timing-function:steps(1,end);animation-iteration-count:infinite}"
    ".swa{animation-name:swup}.swb{animation-name:swdn}"
    "@keyframes swup{0%,44%{opacity:.9}45%,100%{opacity:0}}"
    "@keyframes swdn{0%,44%{opacity:0}45%,100%{opacity:.9}}"
    "</style>"
)


def rect(x, y, w, h, fill, extra="") -> str:
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}" {extra}/>'


def line(x1, y1, x2, y2, stroke, w=1, extra="") -> str:
    return (f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" '
            f'stroke="{stroke}" stroke-width="{w:g}" {extra}/>')


def led(x, y, size, color, on=True, cls="", delay=0.0) -> str:
    """A lamp. cls/delay drive the CSS animation declared inside the SVG --
    animations in a stylesheet work when GitHub renders the file through <img>."""
    anim = f'class="l {cls}" style="animation-delay:{delay:.2f}s"' if cls else ""
    stroke = 'stroke="#3A2E2E" stroke-width="0.6"'
    if on:
        return (f'<rect x="{x:g}" y="{y:g}" width="{size:g}" height="{size:g}" fill="{color}" '
                f'filter="url(#glow)" {anim}/>')
    return (f'<rect x="{x:g}" y="{y:g}" width="{size:g}" height="{size:g}" fill="#241A1A" '
            f'{stroke} filter="url(#glow)" {anim}/>')


# ----------------------------------------------------------------- banner ----
# Everything the banner says about you lives here, so the copy can change without
# touching the drawing code. (Real values only: these are read by visitors.)
IDENTITY = {
    "monogram": "RS",
    "name": "ROOT-SECURTY",
    "role": "SYSTEMS & NETWORK",
    "stack": "PFSENSE / PROXMOX / ARCH",
    "blurb": "A self-hosted network, hardened Linux, and the tools on it.",
    "chips": [("04", "MODULES"), ("02", "LANGUAGES"), ("2019", "SINCE"), ("LAB", "SELF-HOSTED")],
    "bezel": ("M7264", "KDJ11-A", "UNIBUS"),
    "panel": "PDP-11/70 FRONT PANEL",
    "footer": "SERIAL  RS-2026  \u00b7  22-BIT BACKPLANE",
}


def banner(mono: dict[str, Face], ident: dict | None = None) -> str:
    ident = ident or IDENTITY
    W, H = 1000, 300
    f_reg, f_sb, f_bd = mono["mono"], mono["mono-sb"], mono["mono-bd"]
    sans = mono["sans"]

    o: list[str] = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
             f'viewBox="0 0 {W} {H}" role="img" '
             f'aria-label="Root-Securty - systems and network: a self-hosted network, '
             f'hardened Linux, and the tools on it.">')
    o.append("<title>Root-Securty / PDP-11 front panel</title>")
    o.append(
        "<defs>"
        f'<linearGradient id="glass" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{PANEL_HI}"/><stop offset="1" stop-color="{BG}"/></linearGradient>'
        f'<linearGradient id="die" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="#2A0E0E"/><stop offset="1" stop-color="{BG}"/></linearGradient>'
        '<filter id="glow" x="-80%" y="-80%" width="260%" height="260%">'
        '<feGaussianBlur stdDeviation="2.4" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        f'<pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse">'
        f'<path d="M20 0H0V20" fill="none" stroke="#ffffff" stroke-opacity="0.022" stroke-width="1"/></pattern>'
        f'<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse">'
        '<rect width="4" height="1" fill="#ffffff" fill-opacity="0.016"/></pattern>'
        + LAMP_CSS +
        "</defs>"
    )

    # body : bezel, glass, texture
    o.append(rect(0, 0, W, H, BG))
    o.append(rect(0, 0, W, H, "url(#glass)"))
    o.append(rect(0, 0, W, H, "url(#grid)"))
    o.append(rect(0, 0, W, H, "url(#scan)"))
    o.append(rect(0.5, 0.5, W - 1, H - 1, "none", f'stroke="{SILK}" stroke-width="1"'))
    o.append(rect(0, 0, W, 1, GOLD, 'opacity="0.18"'))

    # ---- top bezel strip
    o.append(rect(0, 0, W, 30, "#121010"))
    o.append(line(0, 30, W, 30, SILK))
    bz = ident["bezel"]
    o.append(T(f_bd, bz[0], 11, 32, 20, GOLD, ls=2.4))
    o.append(T(f_reg, bz[1], 11, 94, 20, OUTLINE, ls=2.0))
    o.append(T(f_reg, bz[2], 11, 166, 20, OUTLINE, ls=2.0))
    o.append(T(f_reg, ident["panel"], 10.5, 244, 20, RED_DIM, ls=2.4))
    o.append(T(f_bd, "001 000", 12, W - 32, 20, RED, ls=2.0, anchor="end"))

    # ---- monogram
    mx, my, ms = 32, 56, 70
    o.append(rect(mx, my, ms, ms, "url(#die)", f'stroke="{RED}" stroke-width="2"'))
    o.append(rect(mx + 5.5, my + 5.5, ms - 11, ms - 11, "none",
                  f'stroke="{RED_DIM}" stroke-width="1"'))
    o.append(T(f_bd, ident["monogram"], 28, mx + ms / 2, my + ms / 2 + 10, RED,
               ls=1.0, anchor="middle"))
    o.append(rect(mx + ms + 6, my, 1, ms, RED_DIM, 'opacity="0.5"'))

    # ---- identity block
    tx = mx + ms + 24
    o.append(T(f_bd, ident["name"], 46, tx, 114, BONE, ls=4.2))
    o.append(T(f_sb, ident["role"], 12.5, tx + 2, 143, RED, ls=3.0))
    o.append(T(f_reg, ident["stack"], 11.5, tx + 2, 166, GOLD_DIM, ls=2.2))
    o.append(T(sans, ident["blurb"], 15.5, tx + 2, 195, MUTE))

    # ---- stat chips
    chips = ident["chips"]
    cx = tx
    for i, (val, label) in enumerate(chips):
        w = 104
        y = 206
        o.append(rect(cx, y, w, 44, "#121010", f'stroke="{SILK}" stroke-width="1"'))
        o.append(rect(cx, y, 2, 44, GOLD, 'opacity="0.7"'))
        o.append(T(f_bd, val, 17, cx + 12, y + 23, BONE, ls=1.2))
        o.append(T(f_reg, label, 9.5, cx + 12, y + 37, OUTLINE, ls=1.6))
        cx += w + 8

    # ---- front panel (right)
    px, py, pw, ph = 636, 48, 332, 200
    o.append(rect(px, py, pw, ph, "#100E0E", f'stroke="#332B2B" stroke-width="1"'))
    o.append(rect(px, py, pw, ph, "url(#scan)"))
    o.append(rect(px + 0.5, py + 0.5, pw - 1, 1, "#3D3434"))
    o.append(rect(px - 1, py + 8, 2, ph - 16, RED, 'opacity="0.55"'))

    # ADDRESS / DATA : live readouts. Six octal words are stacked and cycled by
    # opacity, so the register appears to be read and rewritten while you watch.
    right = px + pw - 16
    words = {
        "ADDRESS": ["001000", "002744", "004312", "010576", "017402", "177777"],
        "DATA":    ["042176", "133024", "000777", "052410", "167000", "007654"],
    }
    BOX_W, BOX_H, PITCH = 22, 21, 25
    for label, yy, dur in (("ADDRESS", 86, 2.4), ("DATA", 122, 1.2)):
        values = words[label]
        o.append(T(f_reg, label, 9.5, px + 14, yy - 12, OUTLINE, ls=1.8))
        x0 = right - (len(values[0]) * PITCH - 3)
        for i in range(len(values[0])):
            o.append(rect(x0 + i * PITCH, yy - BOX_H + 4, BOX_W, BOX_H,
                          "#0A0808", 'stroke="#2C2222" stroke-width="1"'))
        for gi, value in enumerate(values):
            # opacity="0" is the no-CSS fallback: renderers that skip @keyframes
            # (resvg, some viewers) then show one clean value instead of six stacked
            o.append(f'<g class="cyc" opacity="{1 if gi == 0 else 0}" '
                     f'style="animation-duration:{dur}s;'
                     f'animation-delay:-{gi * dur / len(values):.3f}s">')
            dx = x0
            for ch in value:
                o.append(T(f_bd, ch, 13.5, dx + BOX_W / 2, yy, RED_HI,
                           anchor="middle", opacity=0.95))
                dx += PITCH
            o.append("</g>")
    # LED register : out-of-phase cadences read like a machine executing
    o.append(T(f_reg, "LED", 9.5, px + 14, 157, OUTLINE, ls=1.8))
    lx = right - (12 * 12 - 4)
    register = [
        (RED_HI, True,  "b1",  -0.00), (RED_HI, True,  "b2",  -0.40),
        (RED_HI, True,  "b3",  -0.90), (RED_HI, False, "sp1", -1.50),
        (RED_HI, True,  "b2",  -0.75), (RED_HI, True,  "b4",  -2.60),
        (RED_HI, False, "sp2", -3.40), (GREEN,  True,  "",     0.00),
        (RED_HI, True,  "b1",  -1.15), (RED_HI, False, "sp3",  -0.90),
        (RED_HI, False, "sp1", -3.80), (RED_HI, True,  "b3",  -1.90),
    ]
    for color, on, cls, delay in register:
        o.append(led(lx, 147, 8, color, on=on, cls=cls, delay=delay))
        lx += 12
    # switch register
    o.append(T(f_reg, "SR", 9.5, px + 14, 187, OUTLINE, ls=1.8))
    PACE = [3.1, 4.7, 2.3, 5.9, 3.7, 4.1, 6.7, 2.9]
    sx = right - (8 * 17.5 - 3)
    for i, pace in enumerate(PACE):
        o.append(rect(sx, 173, 14, 20, "url(#glass)", 'stroke="#3A3232" stroke-width="1"'))
        anim = f'animation-duration:{pace}s;animation-delay:-{pace * 0.37:.2f}s'
        o.append(f'<rect x="{sx + 4:g}" y="175" width="6" height="8" fill="{GOLD}" '
                 f'opacity="0.9" class="swk swa" style="{anim}"/>')
        o.append(f'<rect x="{sx + 4:g}" y="183" width="6" height="8" fill="{GOLD}" '
                 f'opacity="0" class="swk swb" style="{anim}"/>')
        sx += 17.5
    # status line
    o.append(line(px + 14, 206, px + pw - 14, 206, SILK))
    o.append(rect(px + 14, 216, 7, 7, GREEN, 'filter="url(#glow)"'))
    o.append(T(f_sb, "RUN", 10, px + 28, 225, GREEN, ls=2.0))
    o.append(T(f_reg, "HALT", 10, px + 74, 225, "#4A4038", ls=2.0))
    o.append(T(f_reg, "DC OK", 9, px + pw - 14, 225, GOLD_DIM, ls=1.6, anchor="end"))

    # ---- bottom edge connector
    o.append(rect(0, 262, W, 38, BG_DEEP))
    o.append(line(0, 262, W, 262, "#241E1E"))
    o.append(T(f_reg, ident["footer"], 8.5, 32, 287, "#3A3330", ls=2.2))
    o.append("</svg>")
    return "".join(o)


# ------------------------------------------------------------------ rail ----
def fit(face: Face, text: str, size: float, width: float) -> str:
    """Truncate to the widest string that fits, with an ellipsis."""
    if face.width(text, size) <= width:
        return text
    ell = "."
    for cand in ("\u2026", "..."):
        try:
            face.path(cand, size, 0, 0)
            ell = cand
            break
        except Exception:  # noqa: BLE001
            continue
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if face.width(text[:mid].rstrip() + ell, size) <= width:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo].rstrip(" ,;:-\u2013") + ell


def wrap(face: Face, text: str, size: float, width: float, max_lines: int = 2) -> list[str]:
    """Greedy word wrap; the last line is truncated with an ellipsis if it must be."""
    words = text.split()
    lines: list[str] = []
    cur = ""
    for i, w in enumerate(words):
        trial = (cur + " " + w).strip()
        if face.width(trial, size) <= width:
            cur = trial
            continue
        lines.append(cur)
        cur = w
        if len(lines) == max_lines - 1:
            lines.append(fit(face, " ".join(words[i:]), size, width))
            return [l for l in lines if l]
    if cur:
        lines.append(cur)
    return [l for l in lines if l]


def rail(mono: dict[str, Face], repos: list[dict]) -> str:
    W = 1000
    HDR, ROW = 50, 74
    H = HDR + ROW * len(repos) + 38
    f_reg, f_sb, f_bd, sans = mono["mono"], mono["mono-sb"], mono["mono-bd"], mono["sans"]

    o: list[str] = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
             f'viewBox="0 0 {W} {H}" role="img" aria-label="Repository index as a UNIBUS card rail">')
    o.append("<title>UNIBUS - repository index</title>")
    o.append(
        "<defs>"
        '<filter id="glow" x="-80%" y="-80%" width="260%" height="260%">'
        '<feGaussianBlur stdDeviation="2"/><feMerge><feMergeNode/>'
        '<feMergeNode in="SourceGraphic"/></feMerge></filter>'
        f'<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse">'
        '<rect width="4" height="1" fill="#ffffff" fill-opacity="0.014"/></pattern>'
        + LAMP_CSS +
        "</defs>"
    )
    o.append(rect(0, 0, W, H, BG))
    o.append(rect(0, 0, W, H, "url(#scan)"))
    o.append(rect(0.5, 0.5, W - 1, H - 1, "none", f'stroke="{SILK}" stroke-width="1"'))

    # header
    o.append(rect(0, 0, W, HDR, "#0C0B0B"))
    o.append(line(0, HDR, W, HDR, SILK))
    o.append(rect(0, 0, 3, HDR, RED))
    o.append(T(f_bd, "UNIBUS", 12.5, 32, 32, GOLD, ls=2.8))
    o.append(T(f_reg, "REPOSITORY INDEX", 10.5, 148, 32, OUTLINE, ls=2.2))
    o.append(T(f_reg, "SLOT \u00b7 MODULE \u00b7 LANGUAGE \u00b7 STATE", 9.5,
               W - 32, 32, "#4A4038", ls=1.8, anchor="end"))

    for i, r in enumerate(repos):
        y = HDR + i * ROW
        o.append(rect(0, y, W, ROW, PANEL if i % 2 == 0 else BG))
        o.append(line(0, y + ROW, W, y + ROW, "#221C1C"))
        o.append(line(32, y, W - 32, y, "#1A1515"))

        # slot
        o.append(T(f_bd, r["slot"], 13, 32, y + 40, RED, ls=1.6))
        o.append(line(84, y + 14, 84, y + ROW - 14, "#2A2222"))

        # name + tags
        o.append(T(f_sb, r["display"], 15.5, 100, y + 34, BONE, ls=1.5))
        tag = f'{r["lang"]}  /  {r["kind"]}'
        o.append(T(f_reg, tag, 10, 100, y + 54, GOLD_DIM, ls=1.6))

        # description : two lines when it needs them, never clipped mid-word
        lines = wrap(sans, r["desc"], 13, 470, max_lines=2)
        base = y + (33 if len(lines) > 1 else 43)
        for j, ln in enumerate(lines):
            o.append(T(sans, ln, 13, 380, base + j * 19, MUTE))

        # state
        o.append(rect(898, y + 29, 7, 7, GREEN,
                      f'filter="url(#glow)" class="l runl" '
                      f'style="animation-delay:-{i * 0.19:.2f}s"'))
        o.append(T(f_sb, "RUN", 9.5, 911, y + 37, GREEN, ls=1.8))
        o.append(T(f_reg, "PUBLIC", 9.5, W - 32, y + 37, "#4A4038", ls=1.6, anchor="end"))

    # bus bar
    by = HDR + ROW * len(repos)
    o.append(rect(0, by, W, 28, BG_DEEP))
    o.append(line(0, by, W, by, "#241E1E"))
    o.append(T(f_reg, "BACKPLANE  22-BIT  \u00b7  ALL MODULES PRESENT", 9, 32, by + 19,
               "#3A3330", ls=2.0))
    o.append(T(f_reg, "%02d CARDS" % len(repos), 9, W - 32, by + 19, GOLD_DIM,
               ls=1.8, anchor="end"))
    o.append("</svg>")
    return "".join(o)


# ------------------------------------------------------------------ main ----
def main() -> int:
    mono = {k: Face(v) for k, v in FONTS.items()}
    repos = json.loads((HERE / "repos.json").read_text())

    raw_dir = HERE / "_build"
    ASSETS.mkdir(exist_ok=True)
    raw_dir.mkdir(exist_ok=True)
    jobs = {"banner": banner(mono), "unibus": rail(mono, repos)}
    for name, svg in jobs.items():
        (raw_dir / f"{name}.svg").write_text(svg)
        shutil.copyfile(raw_dir / f"{name}.svg", ASSETS / f"{name}.svg")
    # ship a slimmed copy when scour is around (paths only, nothing external)
    scour = shutil.which("scour") or str(Path(sys.executable).with_name("scour"))
    if Path(scour).exists():
        for name in jobs:
            # -q only: any extra flag (e.g. --set-precision) changes coordinates and
            # the raster stops being pixel-identical to the source. Verified, don't.
            r = subprocess.run([scour, "-i", str(raw_dir / f"{name}.svg"),
                                "-o", str(ASSETS / f"{name}.svg"), "-q"],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print(f"WARN scour failed on {name}: {r.stderr.strip()[:200]}", file=sys.stderr)
                shutil.copyfile(raw_dir / f"{name}.svg", ASSETS / f"{name}.svg")

    missing = {k: sorted(f.missing) for k, f in mono.items() if f.missing}
    for name, chars in missing.items():
        print(f"WARN missing glyphs in {name}: {chars}", file=sys.stderr)
    for p in sorted(ASSETS.glob("*.svg")):
        print(f"{p.relative_to(HERE)}  {p.stat().st_size/1024:.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())