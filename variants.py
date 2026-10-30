#!/usr/bin/env python3
"""Render identity variants of the banner so the copy can be compared side by side.

    .venv/bin/python variants.py     # -> _check/v{1,2,3}.png (nothing is published)
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import build as B

HERE = Path(__file__).resolve().parent
OUT = HERE / "_check"

VARIANTS = {
    "v1": {   # same identity as now, minus the product name
        "monogram": "RS",
        "name": "ROOT-SECURTY",
        "role": "LOCK-SCREEN ENGINEER",
        "stack": "QML / RUST / ARCH",
        "blurb": "Lock screens, desktop surfaces and terminal tools.",
        "chips": [("04", "MODULES"), ("02", "LANGUAGES"), ("2019", "SINCE"), ("ARCH", "LINUX")],
        "bezel": ("M7264", "KDJ11-A", "UNIBUS"),
        "panel": "PDP-11/70 FRONT PANEL",
        "footer": "SERIAL  RS-2026  \u00b7  ALL CARDS IN BACKPLANE",
    },
    "v2": {   # the craft stays, the scope widens
        "monogram": "RS",
        "name": "ROOT-SECURTY",
        "role": "SYSTEMS & INTERFACES",
        "stack": "RUST / QML / ARCH LINUX",
        "blurb": "Lock screens, desktop surfaces and the tools underneath them.",
        "chips": [("04", "MODULES"), ("02", "LANGUAGES"), ("2019", "SINCE"), ("ARCH", "LINUX")],
        "bezel": ("M7264", "KDJ11-A", "UNIBUS"),
        "panel": "PDP-11/70 FRONT PANEL",
        "footer": "SERIAL  RS-2026  \u00b7  04 MODULES ONLINE",
    },
    "v3": {   # leads with the self-hosted network
        "monogram": "RS",
        "name": "ROOT-SECURTY",
        "role": "SYSTEMS & NETWORK",
        "stack": "PFSENSE / PROXMOX / ARCH",
        "blurb": "A self-hosted network, hardened Linux, and the tools that run on it.",
        "chips": [("04", "MODULES"), ("02", "LANGUAGES"), ("2019", "SINCE"), ("LAB", "SELF-HOSTED")],
        "bezel": ("M7264", "KDJ11-A", "UNIBUS"),
        "panel": "PDP-11/70 FRONT PANEL",
        "footer": "SERIAL  RS-2026  \u00b7  22-BIT BACKPLANE",
    },
}


def main() -> int:
    mono = {k: B.Face(v) for k, v in B.FONTS.items()}
    budget_role, budget_blurb = 396 - 128, 620 - 130
    OUT.mkdir(exist_ok=True)
    for tag, ident in VARIANTS.items():
        svg = B.banner(mono, ident)
        p = HERE / "_build" / f"{tag}.svg"
        p.parent.mkdir(exist_ok=True)
        p.write_text(svg)
        png = OUT / f"{tag}.png"
        subprocess.run(["resvg", "--zoom", "2", str(p), str(png)], check=True)
        r = mono["mono-sb"].width(ident["role"], 11, ls=3.4)
        b = mono["sans"].width(ident["blurb"], 13.5)
        s = mono["mono"].width(ident["stack"], 10, ls=2.6)
        print(f'{tag}: role {r:5.1f}/{budget_role}  stack {s:5.1f}  blurb {b:5.1f}/{budget_blurb}'
              f'   {"OK" if max(r / budget_role, b / budget_blurb) < 1 else "OVERFLOW"}')
    for k, f in mono.items():
        if f.missing:
            print(f"WARN missing glyphs in {k}: {sorted(f.missing)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
