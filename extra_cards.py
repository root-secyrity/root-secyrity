#!/usr/bin/env python3
"""Two independent card concepts, nothing published.

    .venv/bin/python extra_cards.py boot    # -> _build/boot.svg  + _check/boot.png
    .venv/bin/python extra_cards.py rack    # -> _build/rack.svg  + _check/rack.png
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import build as B

HERE = Path(__file__).resolve().parent

# Everything the strip types out. No dates -> never stale.
BOOT_LINE = "ROOT-SECURTY  \u00b7  SYSTEMS & NETWORK  \u00b7  SELF-HOSTED  \u00b7  ARCH  \u00b7  03 MODULES"
BOOT_PROMPT = ">"

UNITS = [
    ("U5", "MEMORY", "HINDSIGHT", "local memory server for the agent"),
    ("U4", "METRICS", "GRAFANA", "dashboards"),
    ("U3", "CONTAINERS", "DOCKER", "self-hosted services"),
    ("U2", "HYPERVISOR", "PROXMOX VE", "guests and containers"),
    ("U1", "FIREWALL", "PFSENSE", "edge firewall \u00b7 dual NAT \u00b7 DNS blocking"),
]


def esc(s: str) -> str:
    """XML-escape text that goes into an attribute (paths never need it)."""
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def head(o: list[str], w: int, h: int, label: str, title: str) -> None:
    o.append(f'<defs>'
             '<filter id="glow" x="-80%" y="-80%" width="260%" height="260%">'
             '<feGaussianBlur stdDeviation="2"/><feMerge><feMergeNode/>'
             '<feMergeNode in="SourceGraphic"/></feMerge></filter>'
             '<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse">'
             '<rect width="4" height="1" fill="#ffffff" fill-opacity="0.014"/></pattern>'
             + B.LAMP_CSS + '</defs>')


# ------------------------------------------------------------------ boot ----
def boot(mono) -> str:
    W, H = 1000, 92
    f_reg, f_sb, f_bd = mono["mono"], mono["mono-sb"], mono["mono-bd"]
    SIZE = 15.5
    x0, base = 124, 57
    cw = f_reg.advance("M") * SIZE / f_reg.upem          # monospace: one width for all
    full = cw * len(BOOT_LINE) + 1.0 * (len(BOOT_LINE) - 1)
    CYCLES = 14.0

    o: list[str] = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
             f'viewBox="0 0 {W} {H}" role="img" aria-label="Console strip: {esc(BOOT_LINE)}">')
    o.append("<title>Console</title>")
    head(o, W, H, "boot", "Console strip")
    o.append('<style>'
             # typewriter: the clip reveals one character per step, the cursor rides the edge
             f'.typing{{animation:type {CYCLES}s steps({len(BOOT_LINE)},end) infinite}}'
             f'@keyframes type{{0%{{width:0}}45%{{width:{full:.1f}px}}93%{{width:{full:.1f}px}}'
             f'96%{{width:0}}100%{{width:0}}}}'
             f'.cur{{animation:cursormove {CYCLES}s steps({len(BOOT_LINE)},end) infinite,'
             f'cursorblink 1s steps(1,end) infinite}}'
             f'@keyframes cursormove{{0%{{transform:translateX(0)}}45%{{transform:translateX({full:.1f}px)}}'
             f'93%{{transform:translateX({full:.1f}px)}}96%{{transform:translateX(0)}}'
             f'100%{{transform:translateX(0)}}}}'
             '@keyframes cursorblink{0%,55%{opacity:1}56%,100%{opacity:0}}'
             '</style>')

    o.append(B.rect(0, 0, W, H, B.BG_DEEP))
    o.append(B.rect(0, 0, W, H, "url(#scan)"))
    o.append(B.rect(0.5, 0.5, W - 1, H - 1, "none", f'stroke="{B.SILK}" stroke-width="1"'))
    o.append(B.rect(0, 0, 3, H, B.GOLD, 'opacity="0.5"'))

    # left status block
    o.append(B.rect(28, 38, 8, 8, B.GREEN, 'filter="url(#glow)"'))
    o.append(B.T(f_sb, "CONSOLE", 11.5, 44, 47, B.GREEN, ls=2.4))
    o.append(B.T(f_reg, "READY", 9, 44, 62, "#4A4038", ls=1.8))
    o.append(B.line(100, 26, 100, 66, "#241E1E"))

    # the typed line (clip-path keeps the static view whole when CSS is ignored)
    o.append(f'<clipPath id="reveal"><rect class="typing" x="{x0}" y="24" '
             f'width="{full:.1f}" height="48"/></clipPath>')
    o.append(B.T(f_bd, BOOT_PROMPT, SIZE, 108, base, B.RED, ls=1.0))
    o.append(f'<g clip-path="url(#reveal)">')
    o.append(B.T(f_sb, BOOT_LINE, SIZE, x0, base, B.BONE, ls=1.0))
    o.append("</g>")
    o.append(f'<rect class="cur" x="{x0 - 2}" y="{base - 14}" width="{cw - 1:.1f}" height="18" '
             f'fill="{B.RED_HI}" opacity="0.8"/>')

    # right side
    o.append(B.T(f_reg, "SERIAL  RS-2026", 9, W - 28, 47, "#3A3330", ls=2.0, anchor="end"))
    o.append(B.T(f_reg, "22-BIT  \u00b7  CONSOLE READY", 9, W - 28, 62, B.GOLD_DIM,
                 ls=1.6, anchor="end"))
    o.append("</svg>")
    return "".join(o)


# ------------------------------------------------------------------ rack ----
def rack(mono) -> str:
    W, HDR, ROW = 1000, 50, 54
    H = HDR + ROW * len(UNITS) + 30
    f_reg, f_sb, f_bd = mono["mono"], mono["mono-sb"], mono["mono-bd"]

    o: list[str] = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
             f'viewBox="0 0 {W} {H}" role="img" '
             f'aria-label="Rack: five self-hosted units, all on a private network">')
    o.append("<title>Rack</title>")
    head(o, W, H, "rack", "Rack")

    o.append(B.rect(0, 0, W, H, B.BG))
    o.append(B.rect(0, 0, W, H, "url(#scan)"))
    o.append(B.rect(0.5, 0.5, W - 1, H - 1, "none", f'stroke="{B.SILK}" stroke-width="1"'))

    # header
    o.append(B.rect(0, 0, W, HDR, "#0C0B0B"))
    o.append(B.line(0, HDR, W, HDR, B.SILK))
    o.append(B.rect(0, 0, 3, HDR, B.GOLD, 'opacity="0.55"'))
    o.append(B.T(f_bd, "RACK", 12.5, 32, 32, B.GOLD, ls=3.0))
    o.append(B.T(f_reg, "SELF-HOSTED", 10.5, 118, 32, B.OUTLINE, ls=2.2))
    o.append(B.T(f_reg, "05 UNITS", 9.5, W - 32, 32, B.GOLD_DIM, ls=1.8, anchor="end"))

    # side rails : the rack frame itself
    o.append(B.rect(20, HDR, 6, ROW * len(UNITS), "#100E0E", f'stroke="{B.SILK}" stroke-width="1"'))
    o.append(B.rect(W - 26, HDR, 6, ROW * len(UNITS), "#100E0E", f'stroke="{B.SILK}" stroke-width="1"'))

    for i, (tag, name, product, note) in enumerate(UNITS):
        y = HDR + i * ROW
        o.append(B.rect(0, y, W, ROW, B.PANEL if i % 2 == 0 else B.BG))
        o.append(B.line(32, y + ROW, W - 32, y + ROW, "#221C1C"))

        o.append(B.T(f_bd, tag, 11.5, 38, y + 33, B.RED, ls=1.4))
        o.append(B.line(70, y + 10, 70, y + ROW - 10, "#2A2222"))
        o.append(B.T(f_sb, name, 15, 84, y + 27, B.BONE, ls=1.8))
        o.append(B.T(f_reg, product, 10.5, 84, y + 44, B.GOLD_DIM, ls=1.6))
        o.append(B.T(f_reg, note, 13, 300, y + 32, B.MUTE))

        o.append(B.rect(884, y + 23, 7, 7, B.GREEN,
                        f'filter="url(#glow)" class="l runl" '
                        f'style="animation-delay:-{i * 0.23:.2f}s"'))
        o.append(B.T(f_reg, "ONLINE", 9.5, 898, y + 31, "#4A4038", ls=1.6))

    by = HDR + ROW * len(UNITS)
    o.append(B.rect(0, by, W, 30, B.BG_DEEP))
    o.append(B.line(0, by, W, by, "#241E1E"))
    o.append(B.T(f_reg, "NO ADDRESSES PUBLISHED  \u00b7  ALL UNITS ON A PRIVATE LAN", 9,
                 32, by + 20, "#3A3330", ls=2.0))
    o.append(B.T(f_reg, "LOCAL ONLY", 9, W - 32, by + 20, B.GOLD_DIM, ls=1.6, anchor="end"))
    o.append("</svg>")
    return "".join(o)


def main() -> int:
    which = [a for a in sys.argv[1:] if not a.startswith("-")] or ["boot", "rack"]
    mono = {k: B.Face(v) for k, v in B.FONTS.items()}
    (HERE / "_build").mkdir(exist_ok=True)
    (HERE / "_check").mkdir(exist_ok=True)
    for name in which:
        svg = {"boot": boot, "rack": rack}[name](mono)
        (HERE / "_build" / f"{name}.svg").write_text(svg)
        (HERE / "assets").mkdir(exist_ok=True)
        (HERE / "assets" / f"{name}.svg").write_text(svg)
        png = HERE / "_check" / f"{name}.png"
        subprocess.run(["resvg", "--zoom", "2", str(HERE / "_build" / f"{name}.svg"), str(png)],
                       check=True)
        print(f"{name}.svg {len(svg) / 1024:.0f} KB -> {png.name}")
    for k, f in mono.items():
        if f.missing:
            print(f"WARN missing glyphs in {k}: {sorted(f.missing)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
