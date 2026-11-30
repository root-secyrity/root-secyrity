#!/usr/bin/env python3
"""The published profile: four sheets of one engineering drawing (design SCHEMA).

    .venv/bin/python schema.py          # -> assets/{banner,module,network,console}.svg

Colour carries meaning and never decorates:

    cyan   #4FA6C9   a data path, always
    gold   #C9A227   hardware, or a silkscreen label
    red    #C62828   his own code
    green  #66BB6A   live state
    bone   #EDE6D6   primary text          mute #B3AC9E  secondary text

Red at 3.41 on the near-black background is below the 4.5 small-text floor, so it
stays on graphics, large type and lamps; #E53935 (4.53) carries the small red text.

Every glyph is a path (build.Face), so no web font and no fallback. The palette and
the drawing helpers come from build.py, which also still holds the previous design.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import build as B

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
CYAN = B.CYAN

SHEETS = ("banner", "module", "network", "console")

# --------------------------------------------------------------------- copy ----
# Everything the sheets say lives here so the words can change without touching a
# coordinate. Only measured values: the module figures come from the repository,
# the console figures are the bundled SYNTHETIC fixture (fixtures/sample-snapshot.json),
# never a real device.
IDENT = {
    "name": "ROOT-SECURTY",
    "role": "SYSTEMS & NETWORK",
    "blurb": "A self-hosted network, hardened Linux, and the tools on it.",
    "rev": "0.10.4",
    "os": "ARCH",
}

MODULE = {
    "slot": "010",
    "name": "ROUTWATCH",
    "sub": "CPE MANAGER IN THE TERMINAL",
    "ver": "v0.10.4",
    "source": "HUAWEI CPE",
    "source_sub": "LTE / 5G ROUTER",
    "link": "HTTP + XML",
    "link_sub": "TOKEN · SESSION",
    "outputs": [
        ("TUI DASHBOARD", "10 TABS · RATATUI"),
        ("SNAPSHOT JSON", "--redact FOR SHARING"),
        ("EVENT LOG", "INCIDENTS · USAGE"),
    ],
    "facts": [
        ("BUILT WITH", "RUST 1.88", B.BONE),
        ("TESTS", "952 PASSING", B.GREEN),
        ("SOURCE", "53 FILES · 50,380 LINES", B.BONE),
    ],
    "repo": "github.com/root-secyrity/routwatch",
}

EDGE = [
    # x, w, label, sub, stroke, dashed
    (32, 124, "ISP / WAN", "UNTRUSTED", B.GOLD, True),
    (200, 150, "HUAWEI CPE", "NAT 1 · MANAGED BY 010", B.GOLD, False),
]
PFSENSE = ("PFSENSE", "EDGE · NAT 2 · DNS BLOCKING", "RUNS AS A GUEST ON U2")
UNITS = [
    ("PROXMOX VE", "U2 · HYPERVISOR"),
    ("DOCKER", "U3 · CONTAINERS"),
    ("GRAFANA", "U4 · METRICS"),
    ("HINDSIGHT", "U5 · AGENT MEMORY"),
]

TABS = ["DASH", "SIGNAL", "BANDS", "TRAFFIC", "CLIENTS",
        "SMS", "LOGS", "CELLS", "COMPARE", "ANTENNA"]
# Synthetic fixture values, so nothing here is a reading from a real router.
SIGNAL = [("RSRP", "-95.0 dBm", 2, B.GOLD), ("SINR", "8.0 dB", 2, B.GOLD),
          ("RSRQ", "-6.0 dB", 4, B.GREEN)]
TRAFFIC = ("↓ 4.0 Mb/s", "↑ 0.2 Mb/s")
BANDS = [("B1", True), ("B3", False), ("B7", False), ("B20", False)]
CMD = "routwatch snapshot --json --redact"


# ------------------------------------------------------------------- shell ----
def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def defs(extra_css: str = "") -> str:
    """Glow filter, the faint drawing grid, the lamp stylesheet."""
    return (
        '<defs>'
        '<filter id="glow" x="-80%" y="-80%" width="260%" height="260%">'
        '<feGaussianBlur stdDeviation="2"/><feMerge><feMergeNode/>'
        '<feMergeNode in="SourceGraphic"/></feMerge></filter>'
        '<pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse">'
        '<path d="M20 0 L0 0 0 20" fill="none" stroke="#ffffff" stroke-opacity="0.028" '
        'stroke-width="1"/></pattern>'
        + B.LAMP_CSS + (f"<style>{extra_css}</style>" if extra_css else "") + '</defs>'
    )


def open_svg(w: int, h: int, label: str, title: str, extra_css: str = "") -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">',
        f"<title>{esc(title)}</title>",
        defs(extra_css),
    ]


def frame(o: list[str], w: int, h: int, bg: str = B.BG) -> None:
    o.append(B.rect(0, 0, w, h, bg))
    o.append(B.rect(0, 0, w, h, "url(#grid)"))
    o.append(B.rect(0.5, 0.5, w - 1, h - 1, "none", f'stroke="{B.SILK}" stroke-width="1"'))


def header(o: list[str], mono, w: int, left: str, mid: str, right: str) -> None:
    """The 44px sheet strip every sheet but the first carries."""
    f_reg, f_bd = mono["mono"], mono["mono-bd"]
    o.append(B.rect(0, 0, w, 44, "#0C0B0B"))
    o.append(B.line(0, 44, w, 44, B.SILK))
    o.append(B.rect(0, 0, 3, 44, B.GOLD, 'opacity="0.55"'))
    o.append(B.T(f_bd, left, 12, 32, 28, B.GOLD, ls=3.0))
    o.append(B.T(f_reg, mid, 10.5, 168, 28, B.OUTLINE, ls=2.2))
    o.append(B.T(f_reg, right, 9.5, w - 32, 28, B.GOLD_DIM, ls=2.0, anchor="end"))


def box(x, y, w, h, stroke, fill=B.PANEL, dashed=False, sw=1.0) -> str:
    extra = f'stroke="{stroke}" stroke-width="{sw:g}"'
    if dashed:
        extra += ' stroke-dasharray="5 4"'
    return B.rect(x, y, w, h, fill, extra)


def wire(x1, y1, x2, y2, sw=1.4) -> str:
    return (f'<path d="M{x1:g} {y1:g} L{x2:g} {y2:g}" stroke="{CYAN}" '
            f'stroke-width="{sw:g}" fill="none"/>')


def arrow(x, y) -> str:
    """Arrowhead pointing right, tip at (x, y)."""
    return f'<path d="M{x:g} {y:g} l-9 -4 v8 z" fill="{CYAN}"/>'


def junction(x, y, r=3.6) -> str:
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{CYAN}"/>'


def lamp_row(x, y, label, mono) -> str:
    """Green lamp plus its word, both on the same baseline."""
    return (B.led(x, y - 7, 7, B.GREEN, cls="runl", delay=-0.0)
            + B.T(mono["mono"], label, 9.5, x + 14, y, B.GREEN, ls=1.6))


# ---------------------------------------------------------------- sheet 01 ----
def banner(mono) -> str:
    W, H = 1000, 300
    f_reg, f_sb, f_bd = mono["mono"], mono["mono-sb"], mono["mono-bd"]
    sans = mono["sans"]
    alt = (f"{IDENT['name']}: {IDENT['role'].lower()}. {IDENT['blurb']} "
           "Sheet one of an engineering drawing: a title block with sheet, scale, "
           "revision and host OS, and a data bus branching to the three sheets below.")
    o = open_svg(W, H, alt, "Sheet 01 · drawing header",
                 ".flow{animation:dash 2.6s linear infinite}"
                 "@keyframes dash{0%{stroke-dashoffset:0}100%{stroke-dashoffset:-26}}")
    frame(o, W, H, B.BG_DEEP)
    o.append(B.rect(16, 16, 968, 268, "none", f'stroke="{B.SILK}" stroke-width="1"'))
    o.append(B.rect(0, 0, 3, H, B.GOLD, 'opacity="0.55"'))

    o.append(B.T(f_reg, "DRAWING", 10, 48, 92, B.OUTLINE, ls=4.0))
    o.append(B.T(f_bd, IDENT["name"], 50, 48, 140, B.BONE, ls=3.0))
    o.append(B.T(f_sb, IDENT["role"], 15, 50, 170, B.GOLD, ls=7.0))
    o.append(B.T(sans, IDENT["blurb"], 15, 50, 196, B.MUTE))

    # title block: four cells, label over value
    cells = [(684, 48, "SHEET", "01 OF 04", B.BONE), (834, 48, "SCALE", "1 : 1", B.BONE),
             (684, 94, "REV", IDENT["rev"], B.GOLD), (834, 94, "HOST OS", IDENT["os"], B.BONE)]
    for x, y, label, value, fill in cells:
        o.append(box(x, y, 150, 46, B.SILK, "none"))
        o.append(B.T(f_reg, label, 8, x + 10, y + 16, B.OUTLINE, ls=2.0))
        o.append(B.T(f_sb, value, 14, x + 10, y + 38, fill, ls=0.6))

    # the bus and its three taps
    o.append(f'<path d="M48 244 H952" stroke="{CYAN}" stroke-width="1.4" fill="none" '
             f'stroke-dasharray="13 13" class="flow" opacity="0.9"/>')
    taps = [(250, "SHEET 02 · MODULE"), (500, "SHEET 03 · NETWORK"), (750, "SHEET 04 · CONSOLE")]
    for x, label in taps:
        o.append(junction(x, 244, 4))
        o.append(wire(x, 244, x, 266, 1.2))
        o.append(B.T(f_reg, label, 9.5, x, 284, CYAN, ls=2.6, anchor="middle"))
    o.append("</svg>")
    return "".join(o)


# ---------------------------------------------------------------- sheet 02 ----
def module(mono, repo: dict) -> str:
    W, H = 1000, 350
    f_reg, f_sb, f_bd = mono["mono"], mono["mono-sb"], mono["mono-bd"]
    M = MODULE
    alt = (f"Sheet two: {M['name']} drawn as a part with pins. A Huawei LTE/5G CPE on the "
           "left feeds it over HTTP and XML; three outputs on the right are the terminal "
           "dashboard, a redactable JSON snapshot and the event log. Rust, MIT, 952 tests.")
    o = open_svg(W, H, alt, "Sheet 02 · module",
                 f".pkt{{animation:run 3.2s linear infinite}}"
                 "@keyframes run{0%{transform:translateX(0);opacity:0}"
                 "12%{opacity:1}88%{opacity:1}100%{transform:translateX(160px);opacity:0}}")
    frame(o, W, H)
    header(o, mono, W, f"MODULE {M['slot']}", M["name"], "RUST · MIT · SHEET 02")

    # the device the module talks to
    o.append(box(40, 136, 166, 74, B.GOLD))
    o.append(B.T(f_sb, M["source"], 13.5, 123, 166, B.BONE, ls=1.4, anchor="middle"))
    o.append(B.T(f_reg, M["source_sub"], 10, 123, 186, B.GOLD_DIM, ls=1.2, anchor="middle"))
    o.append(B.T(f_reg, "HARDWARE", 8.5, 123, 226, B.OUTLINE, ls=1.6, anchor="middle"))

    # the link, with one packet riding it
    o.append(wire(206, 173, 372, 173))
    o.append(arrow(372, 173))
    o.append(f'<circle class="pkt" cx="210" cy="173" r="3" fill="{CYAN}"/>')
    o.append(B.T(f_reg, M["link"], 9.5, 289, 164, CYAN, ls=2.0, anchor="middle"))
    o.append(B.T(f_reg, M["link_sub"], 8.5, 289, 190, B.OUTLINE, ls=1.4, anchor="middle"))

    # the part
    o.append(box(374, 112, 250, 122, B.RED, sw=1.6))
    o.append(B.rect(374, 112, 250, 4, B.RED, 'opacity="0.5"'))
    o.append(B.T(f_bd, M["name"], 19, 499, 156, B.BONE, ls=2.4, anchor="middle"))
    o.append(B.T(f_reg, M["sub"], 10.5, 499, 180, B.MUTE, ls=1.3, anchor="middle"))
    o.append(B.line(414, 194, 584, 194, B.SILK))
    o.append(B.T(f_sb, M["ver"], 13, 499, 216, B.GOLD, ls=2.0, anchor="middle"))

    # trunk and the three outputs
    o.append(wire(624, 173, 690, 173))
    o.append(wire(690, 112, 690, 234, 1.4))
    o.append(junction(690, 173, 3.4))
    for i, (name, sub) in enumerate(M["outputs"]):
        y = 88 + i * 61
        o.append(wire(690, y + 24, 754, y + 24, 1.4))
        o.append(box(756, y, 204, 48, B.SILK))
        o.append(B.T(f_sb, name, 12.5, 770, y + 22, B.BONE, ls=1.2))
        o.append(B.T(f_reg, sub, 9.5, 770, y + 39, B.GOLD_DIM, ls=1.2))

    # measured figures
    o.append(B.rect(0, 296, W, 54, B.BG_DEEP))
    o.append(B.line(0, 296, W, 296, "#241E1E"))
    for i, (label, value, fill) in enumerate(M["facts"]):
        x = (32, 212, 420)[i]
        o.append(B.T(f_reg, label, 8.5, x, 320, B.OUTLINE, ls=2.0))
        o.append(B.T(f_sb, value, 12, x, 338, fill, ls=0.4))
    o.append(B.T(f_reg, "REPOSITORY", 8.5, W - 32, 320, B.OUTLINE, ls=2.0, anchor="end"))
    o.append(B.T(f_sb, repo.get("repo_label", M["repo"]), 12, W - 32, 338, B.GOLD,
                 ls=0.4, anchor="end"))
    o.append("</svg>")
    return "".join(o)


# ---------------------------------------------------------------- sheet 03 ----
def network(mono) -> str:
    W, H = 1000, 372
    f_reg, f_sb, f_bd = mono["mono"], mono["mono-sb"], mono["mono-bd"]
    alt = ("Sheet three: the self-hosted network as a one-line diagram. The ISP feeds a "
           "Huawei CPE, the CPE feeds a pfSense edge firewall, and a private LAN bus feeds "
           "Proxmox VE, Docker, Grafana and a local memory server, each marked online. "
           "No addresses and no hostnames are published.")
    o = open_svg(W, H, alt, "Sheet 03 · network",
                 ".pkt{animation:run2 2.4s linear infinite}"
                 "@keyframes run2{0%{transform:translateX(0);opacity:0}"
                 "15%{opacity:1}85%{opacity:1}100%{transform:translateX(62px);opacity:0}}")
    frame(o, W, H)
    header(o, mono, W, "NETWORK", "SELF-HOSTED", "05 UNITS · SHEET 03")

    # ISP -> CPE
    for x, w, label, sub, stroke, dashed in EDGE:
        o.append(box(x, 104, w, 54, stroke, "none" if dashed else B.PANEL, dashed=dashed))
        o.append(B.T(f_sb, label, 12.5, x + w / 2, 127, B.GOLD if dashed else B.BONE,
                     ls=1.5, anchor="middle"))
        o.append(B.T(f_reg, sub, 9, x + w / 2, 145, B.OUTLINE if dashed else B.GOLD_DIM,
                     ls=1.2, anchor="middle"))
    o.append(wire(156, 131, 198, 131))
    o.append(wire(350, 131, 394, 131))
    o.append(arrow(394, 131))

    # the firewall: his own code, so red
    name, sub, note = PFSENSE
    o.append(box(396, 100, 184, 62, B.RED, sw=1.6))
    o.append(B.T(f_bd, name, 14, 488, 126, B.BONE, ls=1.8, anchor="middle"))
    o.append(B.T(f_reg, sub, 9.5, 488, 146, B.MUTE, ls=1.1, anchor="middle"))
    o.append(B.T(f_reg, note, 8.5, 488, 180, B.OUTLINE, ls=1.4, anchor="middle"))

    # the LAN bus
    o.append(wire(580, 131, 648, 131))
    o.append(f'<circle class="pkt" cx="584" cy="131" r="3" fill="{CYAN}"/>')
    o.append(wire(648, 100, 648, 300, 1.6))
    o.append(junction(648, 131))
    o.append(B.T(f_reg, "PRIVATE LAN", 9.5, 656, 92, CYAN, ls=2.4))

    for i, (prod, role) in enumerate(UNITS):
        y = 96 + i * 56
        o.append(wire(648, y + 22, 714, y + 22, 1.3))
        o.append(box(716, y, 252, 44, B.SILK))
        o.append(B.T(f_sb, prod, 12.5, 730, y + 21, B.BONE, ls=1.2))
        o.append(B.T(f_reg, role, 8.5, 730, y + 36, B.GOLD_DIM, ls=1.6))
        o.append(B.led(900, y + 14, 7, B.GREEN, cls="runl", delay=-i * 0.23))
        o.append(B.T(f_reg, "ONLINE", 9, 914, y + 21, B.GREEN, ls=1.5))

    o.append(B.rect(0, 330, W, 42, B.BG_DEEP))
    o.append(B.line(0, 330, W, 330, "#241E1E"))
    o.append(B.T(f_reg, "NO ADDRESSES PUBLISHED · NO HOSTNAMES · ALL UNITS ON A PRIVATE LAN",
                 9, 32, 356, "#3A3330", ls=2.0))
    o.append(B.T(f_reg, "LOCAL ONLY", 9, W - 32, 356, B.GOLD_DIM, ls=1.6, anchor="end"))
    o.append("</svg>")
    return "".join(o)


# ---------------------------------------------------------------- sheet 04 ----
def console(mono) -> str:
    W, H = 1000, 382
    f_reg, f_sb, f_bd = mono["mono"], mono["mono-sb"], mono["mono-bd"]
    alt = ("Sheet four: the terminal drawn as an instrument with its screen on. A ten tab "
           "strip, signal readouts, a traffic sparkline, the active band chips and a command "
           "line. Every number is the bundled synthetic fixture, not a real device.")
    cw = f_sb.width("M", 13.5)
    cur_x = 70 + f_sb.width(CMD, 13.5) + 6
    o = open_svg(W, H, alt, "Sheet 04 · console",
                 "@keyframes cblink{0%,55%{opacity:.85}56%,100%{opacity:0}}"
                 ".cur{animation:cblink 1.1s steps(1,end) infinite}")
    frame(o, W, H, B.BG_DEEP)

    # bezel and title bar
    o.append(box(28, 24, 944, 296, B.SILK, B.BG))
    o.append(B.rect(28, 24, 944, 30, B.PANEL))
    o.append(B.line(28, 54, 972, 54, B.SILK))
    o.append(B.led(40, 35, 7, B.GREEN, cls="runl"))
    o.append(B.T(f_reg, "CONSOLE", 10, 58, 43.5, B.GREEN, ls=2.0))
    o.append(B.T(f_reg, "routwatch --watch", 10, 152, 43.5, B.MUTE, ls=1.2))
    o.append(B.T(f_reg, "100 x 30 · TRUECOLOR", 9.5, 960, 43.5, B.OUTLINE,
                 ls=1.8, anchor="end"))

    # tab strip: the first tab is the selected one
    x = 48
    for i, tab in enumerate(TABS):
        w = f_reg.width(tab, 10.5, ls=1.6)
        o.append(B.T(f_reg, tab, 10.5, x, 78, B.BONE if i == 0 else B.OUTLINE, ls=1.6))
        if i == 0:
            o.append(B.rect(x - 4, 84, w + 8, 2.5, B.RED))
        x += w + 22
    o.append(B.line(44, 86, 956, 86, "#241E1E"))

    # signal block: value, then a five cell strength bar
    o.append(B.T(f_reg, "SIGNAL", 9, 48, 112, B.GOLD_DIM, ls=2.2))
    for i, (label, value, filled, colour) in enumerate(SIGNAL):
        y = 138 + i * 24
        o.append(B.T(f_reg, label, 12.5, 48, y, B.MUTE))
        o.append(B.T(f_sb, value, 12.5, 118, y, B.BONE))
        for c in range(5):
            cx = 216 + c * 17
            o.append(B.rect(cx, y - 10, 13, 12, colour if c < filled else B.SILK))
    o.append(B.line(330, 100, 330, 196, "#241E1E"))

    # traffic: a sparkline with its own filled area
    o.append(B.T(f_reg, "TRAFFIC · 30 MIN", 9, 352, 112, B.GOLD_DIM, ls=2.2))
    pts = [186, 170, 176, 148, 158, 132, 140, 118, 136, 126, 150, 134, 142, 120, 130]
    poly = " ".join(f"{352 + i * 30} {v}" for i, v in enumerate(pts))
    o.append(f'<polyline points="{poly}" fill="none" stroke="{CYAN}" stroke-width="1.8"/>')
    o.append(f'<polygon points="{poly} {352 + (len(pts) - 1) * 30} 196 352 196" '
             f'fill="{CYAN}" opacity="0.18"/>')
    o.append(B.T(f_sb, TRAFFIC[0], 12.5, 956, 112, B.BONE, anchor="end"))
    o.append(B.T(f_sb, TRAFFIC[1], 12.5, 956, 132, B.MUTE, anchor="end"))

    # bands: the active one is filled, the rest are supported
    o.append(B.line(44, 214, 956, 214, "#241E1E"))
    o.append(B.T(f_reg, "BANDS", 9, 48, 236, B.GOLD_DIM, ls=2.2))
    for i, (band, active) in enumerate(BANDS):
        x = 140 + i * 64
        o.append(box(x, 222, 56, 22, B.GOLD, B.GOLD if active else "none"))
        o.append(B.T(f_sb, band, 11.5, x + 28, 237, B.BG if active else B.GOLD,
                     anchor="middle"))
    o.append(B.T(f_reg, "CA · 2x2 MIMO · SYNTHETIC FIXTURE", 11.5, 408, 237, B.MUTE))
    o.append(B.T(f_reg, "UP 6d 03:45", 11.5, 956, 237, B.GREEN, ls=1.4, anchor="end"))

    # the command line, cursor parked one cell past the text
    o.append(B.line(44, 258, 956, 258, "#241E1E"))
    o.append(B.T(f_bd, ">", 13.5, 48, 286, B.RED))
    o.append(B.T(f_sb, CMD, 13.5, 70, 286, B.BONE))
    o.append(B.rect(cur_x, 274, cw * 0.62, 16, B.RED_HI, 'class="cur" opacity="0.85"'))
    o.append(B.T(f_reg, "write guarded: a then y, every write read back", 10.5, 48, 308,
                 B.OUTLINE))

    o.append(B.rect(0, 336, W, 46, B.BG_DEEP))
    o.append(B.line(0, 336, W, 336, "#241E1E"))
    o.append(B.T(f_reg, "ONE BINARY · NO DAEMON · NO TELEMETRY · 4.4 MiB STATIC", 9,
                 32, 364, "#3A3330", ls=2.0))
    o.append(B.T(f_reg, "SHEET 04", 9, W - 32, 364, B.GOLD_DIM, ls=1.6, anchor="end"))
    o.append("</svg>")
    return "".join(o)


# -------------------------------------------------------------------- main ----
def build_all(mono) -> dict[str, str]:
    repos = json.loads((HERE / "repos.json").read_text())
    repo = repos[0] if repos else {}
    return {"banner": banner(mono), "module": module(mono, repo),
            "network": network(mono), "console": console(mono)}


def main() -> int:
    mono = {k: B.Face(v) for k, v in B.FONTS.items()}
    raw = HERE / "_build"
    raw.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)

    jobs = build_all(mono)
    for name, svg in jobs.items():
        (raw / f"{name}.svg").write_text(svg)
        shutil.copyfile(raw / f"{name}.svg", ASSETS / f"{name}.svg")

    # scour with -q only: any extra flag moves coordinates and the raster stops
    # matching the source. Verified, do not add flags.
    scour = shutil.which("scour") or str(Path(sys.executable).with_name("scour"))
    if Path(scour).exists():
        for name in jobs:
            r = subprocess.run([scour, "-i", str(raw / f"{name}.svg"),
                                "-o", str(ASSETS / f"{name}.svg"), "-q"],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print(f"WARN scour failed on {name}: {r.stderr.strip()[:200]}", file=sys.stderr)
                shutil.copyfile(raw / f"{name}.svg", ASSETS / f"{name}.svg")

    for k, f in mono.items():
        if f.missing:
            print(f"WARN missing glyphs in {k}: {sorted(f.missing)}", file=sys.stderr)
    for name in SHEETS:
        p = ASSETS / f"{name}.svg"
        print(f"{p.relative_to(HERE)}  {p.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
