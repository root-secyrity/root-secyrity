#!/usr/bin/env python3
"""Static + raster checks for the published cards (design SCHEMA).

Not a screenshot diff: it asserts the things that actually break on GitHub. SVG text
has no layout engine, so a label wider than its panel is silently clipped or overlaps
its neighbour and nothing warns. Every width below is measured with the real font
advances, and every raster probe looks for a feature that must be visible.

    python3 verify.py
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "_check"
sys.path.insert(0, str(HERE))

import build  # noqa: E402
import schema  # noqa: E402

# The RoOt-Se set plus the two near-black plate shades. No pink, no magenta, ever.
ALLOWED_FAMILIES = ("#0F0F0F", "#0B0A0A", "#141111", "#171414", "#121010", "#100E0E",
                    "#0C0B0B", "#0A0808", "#C62828", "#5C1212", "#E53935", "#C9A227",
                    "#7A6420", "#EDE6D6", "#B3AC9E", "#7A736A", "#66BB6A", "#2A2222",
                    "#1A1515", "#221C1C", "#241E1E", "#332B2B", "#3A3232", "#3D3434",
                    "#2A0E0E", "#4A4038", "#3A3330", "#241A1A", "#3A2E2E", "#2C2222",
                    "#4FA6C9", "#ffffff")

fails: list[str] = []
notes: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        fails.append(msg)


def main() -> int:
    mono = {k: build.Face(v) for k, v in build.FONTS.items()}
    reg, sb, bd, sans = mono["mono"], mono["mono-sb"], mono["mono-bd"], mono["sans"]

    # ---- 1. every declared string fits the space the drawing gives it ----------
    # sheet 01: the name and the two lines under it must clear the title block at x=684
    name_w = bd.width(schema.IDENT["name"], 50, ls=3.0)
    check(48 + name_w < 684 - 20, f"sheet 01 name reaches the title block: {48 + name_w:.0f}")
    notes.append(f"01 name {name_w:.0f}px (budget {684 - 20 - 48})")
    role_w = sb.width(schema.IDENT["role"], 15, ls=7.0)
    check(50 + role_w < 684 - 20, f"sheet 01 role overruns: {50 + role_w:.0f}")
    blurb_w = sans.width(schema.IDENT["blurb"], 15)
    check(50 + blurb_w < 684 - 20, f"sheet 01 blurb overruns: {50 + blurb_w:.0f}")
    notes.append(f"01 blurb {blurb_w:.0f}px")
    for x, _, label, value, _ in [(684, 48, "SHEET", "01 OF 04", 0), (834, 48, "SCALE", "1 : 1", 0),
                                  (684, 94, "REV", schema.IDENT["rev"], 0),
                                  (834, 94, "HOST OS", schema.IDENT["os"], 0)]:
        check(10 + sb.width(value, 14, ls=0.6) < 150, f"title block value overruns its cell: {value}")
        check(10 + reg.width(label, 8, ls=2.0) < 150, f"title block label overruns: {label}")
    # the three tap labels are centred on 250/500/750 and must not touch each other
    taps = ["SHEET 02 · MODULE", "SHEET 03 · NETWORK", "SHEET 04 · CONSOLE"]
    halves = [reg.width(t, 9.5, ls=2.6) / 2 for t in taps]
    check(250 + halves[0] < 500 - halves[1] and 500 + halves[1] < 750 - halves[2],
          "sheet 01 tap labels collide")
    notes.append(f"01 tap labels {[f'{h * 2:.0f}' for h in halves]}px wide")

    # sheet 02: the part name inside its 250px box, the output rows inside 204px
    M = schema.MODULE
    pn = bd.width(M["name"], 19, ls=2.4)
    check(pn < 250 - 24, f"sheet 02 part name overruns the box: {pn:.0f}px")
    psub = reg.width(M["sub"], 10.5, ls=1.3)
    check(psub < 250 - 12, f"sheet 02 part subtitle overruns the box: {psub:.0f}px")
    notes.append(f"02 part name {pn:.0f}px, subtitle {psub:.0f}px (box 250)")
    for nm, sub in M["outputs"]:
        check(14 + sb.width(nm, 12.5, ls=1.2) < 204, f"sheet 02 output name overruns: {nm}")
        check(14 + reg.width(sub, 9.5, ls=1.2) < 204, f"sheet 02 output sub overruns: {sub}")
    # the measured figures sit at 32 / 212 / 420 and the repo label is right-anchored
    xs = [32, 212, 420]
    for i, (label, value, _) in enumerate(M["facts"]):
        w = max(sb.width(value, 12, ls=0.4), reg.width(label, 8.5, ls=2.0))
        nxt = xs[i + 1] if i + 1 < len(xs) else 1000 - 32
        check(xs[i] + w < nxt - 8, f"sheet 02 fact column collides: {value}")
    repos = json.loads((HERE / "repos.json").read_text())
    check(len(repos) == 1 and repos[0]["name"] == "routwatch",
          f"repos.json should carry routwatch alone, got {[r['name'] for r in repos]}")
    label = repos[0].get("repo_label", M["repo"])
    rw = sb.width(label, 12, ls=0.4)
    check(1000 - 32 - rw > xs[-1] + 240, f"sheet 02 repo label reaches the source column: {rw:.0f}px")
    notes.append(f"02 repo label {rw:.0f}px")

    # sheet 03: the unit rows inside 252px, the firewall lines inside 184px
    for prod, role in schema.UNITS:
        check(14 + sb.width(prod, 12.5, ls=1.2) < 252, f"sheet 03 product overruns: {prod}")
        check(14 + reg.width(role, 8.5, ls=1.6) < 252, f"sheet 03 role overruns: {role}")
    fw_name, fw_sub, fw_note = schema.PFSENSE
    check(reg.width(fw_sub, 9.5, ls=1.1) < 184 - 10, f"sheet 03 firewall subtitle overruns: {fw_sub}")
    notes.append(f"03 firewall subtitle {reg.width(fw_sub, 9.5, ls=1.1):.0f}px (box 184)")
    for x, w, lbl, sub, _, _ in schema.EDGE:
        check(sb.width(lbl, 12.5, ls=1.5) < w - 8, f"sheet 03 edge label overruns: {lbl}")
        check(reg.width(sub, 9, ls=1.2) < w + 40, f"sheet 03 edge subtitle far too wide: {sub}")
    # the ONLINE word starts at 914 and must clear the right frame
    check(914 + reg.width("ONLINE", 9, ls=1.5) < 1000 - 20, "sheet 03 ONLINE reaches the frame")

    # sheet 04: the tab strip is laid out by advance, so its end is measurable
    x = 48
    for tab in schema.TABS:
        x += reg.width(tab, 10.5, ls=1.6) + 22
    check(x < 956, f"sheet 04 tab strip overruns the screen: ends at {x:.0f}")
    notes.append(f"04 tab strip ends at {x:.0f}px (budget 956)")
    cur = 70 + sb.width(schema.CMD, 13.5) + 6
    check(cur + 10 < 956, f"sheet 04 cursor falls outside the screen: {cur:.0f}")
    notes.append(f"04 command ends at {cur - 6:.0f}px, cursor at {cur:.0f}")
    # the band note starts at 408 and the uptime is right-anchored at 956
    note_w = reg.width("CA · 2x2 MIMO · SYNTHETIC FIXTURE", 11.5)
    up_w = reg.width("UP 6d 03:45", 11.5, ls=1.4)
    check(408 + note_w < 956 - up_w - 12, "sheet 04 band note collides with the uptime")
    # the signal strength strip ends at 216 + 5*17 and must clear the divider at 330
    check(216 + 5 * 17 < 330 - 8, "sheet 04 strength strip crosses the divider")

    # ---- 2. no missing glyphs, no forbidden token, no off-palette colour -------
    for k, f in mono.items():
        check(not f.missing, f"font {k} missing glyphs: {sorted(f.missing)}")

    published = {f"{n}.svg" for n in schema.SHEETS}
    on_disk = {p.name for p in (HERE / "assets").glob("*.svg")}
    check(on_disk == published,
          f"assets/ should hold exactly the four sheets; extra={sorted(on_disk - published)} "
          f"missing={sorted(published - on_disk)}")
    readme = (HERE / "README.md").read_text()
    for n in schema.SHEETS:
        check(f"assets/{n}.svg?v=@hash:{n}@" in readme, f"README does not reference {n}.svg")
    check(readme.count("<img") == len(schema.SHEETS),
          f"README shows {readme.count('<img')} images, expected {len(schema.SHEETS)}")

    for svg in sorted((HERE / "assets").glob("*.svg")):
        src = svg.read_text()
        low = src.lower()
        for bad in ("#ff00ff", "#e91e63", "magenta", "pink", "url(http", "@font-face"):
            check(bad not in low, f"{svg.name}: forbidden token {bad!r}")
        check("<text" not in src, f"{svg.name}: still contains <text> (font would not be embedded)")
        for hexv in set(re.findall(r"#[0-9a-fA-F]{6}", src)):
            check(hexv.upper() in {c.upper() for c in ALLOWED_FAMILIES},
                  f"{svg.name}: off-palette color {hexv}")
        notes.append(f"{svg.name} {svg.stat().st_size / 1024:.0f} KB")

    # ---- 3. raster: it renders, it is opaque, and each sheet shows its feature --
    OUT.mkdir(exist_ok=True)
    for svg in sorted((HERE / "assets").glob("*.svg")):
        png = OUT / (svg.stem + ".png")
        r = subprocess.run(["resvg", "--zoom", "2", str(svg), str(png)],
                           capture_output=True, text=True)
        check(r.returncode == 0, f"resvg failed on {svg.name}: {r.stderr.strip()[:300]}")
        if r.returncode != 0:
            continue
        try:
            from PIL import Image
        except ImportError:
            notes.append("PIL absent - skipped raster probes")
            continue
        im = Image.open(png).convert("RGBA")
        w, h = im.size
        check(im.getextrema()[3] == (255, 255), f"{svg.name}: has transparent pixels")  # type: ignore[index]
        px = im.load()
        check(px[1, 1][3] == 255, f"{svg.name}: corner not opaque")
        notes.append(f"{png.name} {w}x{h}")

        def count(x0, x1, y0, y1, pred):
            return sum(1 for yy in range(int(y0 * 2), int(y1 * 2))
                       for xx in range(int(x0 * 2), int(x1 * 2)) if pred(px[xx, yy][:3]))

        bone = lambda p: min(p) > 170
        gold = lambda p: p[0] > 150 and 120 < p[1] < 200 and p[2] < 90
        cyan = lambda p: p[2] > 140 and p[1] > 120 and p[0] < 120
        green = lambda p: p[1] > 120 and p[0] < 120 and p[2] < 120
        red = lambda p: p[0] > 140 and p[1] < 80

        probes = {
            "banner": [("name glyphs", (48, 660, 100, 148), bone, 4000),
                       ("role line", (50, 480, 156, 176), gold, 400),
                       ("title block values", (684, 984, 60, 140), bone, 300),
                       ("data bus", (48, 952, 240, 250), cyan, 400)],
            "module": [("part border", (372, 628, 110, 236), red, 600),
                       ("part name", (380, 620, 140, 162), bone, 1200),
                       ("input wire", (206, 372, 168, 180), cyan, 150),
                       ("output rows", (756, 960, 88, 260), bone, 900),
                       ("tests figure", (212, 400, 326, 342), green, 200)],
            "network": [("firewall border", (394, 582, 98, 164), red, 500),
                        ("lan bus", (640, 656, 100, 300), cyan, 300),
                        ("unit names", (716, 968, 96, 310), bone, 900),
                        ("online lamps", (896, 960, 100, 310), green, 300)],
            "console": [("selected tab", (44, 104, 66, 82), bone, 90),
                        ("tab strip", (44, 900, 66, 82), lambda p: max(p) > 90, 2000),
                        ("sparkline", (352, 772, 112, 196), cyan, 600),
                        ("band chips", (140, 392, 220, 246), gold, 700),
                        ("prompt and cursor", (44, 330, 270, 292), red, 200),
                        ("command", (70, 500, 272, 292), bone, 600)],
        }
        for label, bx, pred, least in probes.get(svg.stem, []):
            got = count(*bx, pred)
            check(got >= least, f"{svg.stem}: {label} looks empty ({got} px, want >= {least})")
            notes.append(f"{svg.stem} {label}: {got} px")

    for n in notes:
        print("  ·", n)
    if fails:
        print("\nFAIL")
        for f in fails:
            print("  x", f)
        return 1
    print(f"\nPASS  {len(notes)} checks, 0 failures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
