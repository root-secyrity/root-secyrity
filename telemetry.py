#!/usr/bin/env python3
"""Prototype of the TELEMETRY card: what the account is doing *now*.

Data comes from the GitHub GraphQL contribution calendar (public, no extra scope):

    .venv/bin/python telemetry.py            # reads telemetry.json
    .venv/bin/python telemetry.py --fetch    # re-fetches through gh first

Nothing is published: writes _build/telemetry.svg + _check/telemetry.png.
"""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import build as B

HERE = Path(__file__).resolve().parent
W, H = 1000, 206
BEZEL, FOOT = 30, 28

QUERY = ('{user(login:"root-secyrity"){contributionsCollection{contributionCalendar'
         '{weeks{contributionDays{date contributionCount}}}}}}')


def fetch() -> dict:
    raw = subprocess.run(["gh", "api", "graphql", "-f", f"query={QUERY}"],
                         capture_output=True, text=True, check=True).stdout
    cal = json.loads(raw)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [{"d": x["date"], "n": x["contributionCount"]}
            for w in cal["weeks"] for x in w["contributionDays"]]
    last30 = days[-30:]
    streak = 0
    for x in reversed(days):
        if x["n"] > 0:
            streak += 1
        else:
            break
    first = next(x["d"] for x in days if x["n"] > 0)
    pushed = json.loads(subprocess.run(
        ["gh", "api", "repos/root-secyrity/routwatch", "--jq",
         '{p:.pushed_at,r:.updated_at}'], capture_output=True, text=True).stdout)["p"]
    data = {"last30": last30, "streak": streak, "first": first, "last_push": pushed,
            "total_year": sum(x["n"] for x in days)}
    (HERE / "telemetry.json").write_text(json.dumps(data, indent=1))
    return data


def ago(iso: str) -> str:
    t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    mins = (dt.datetime.now(dt.timezone.utc) - t).total_seconds() / 60
    if mins < 90:
        return f"{int(mins)} MIN AGO"
    if mins < 60 * 36:
        return f"{int(mins / 60)} HOURS AGO"
    return f"{int(mins / 1440)} DAYS AGO"


def counter(o: list[str], face, x: int, y: int, label: str, value: str,
            unit: str = "", digits: int = 3) -> None:
    """One labelled octal-style readout, same boxes as the banner."""
    f_reg, f_bd = face["mono"], face["mono-bd"]
    o.append(B.T(f_reg, label, 9.5, x, y - 12, B.OUTLINE, ls=2.0))
    dx = x
    for ch in value.rjust(digits):
        o.append(B.rect(dx, y - 15, 20, 21, "#0A0808", 'stroke="#2C2222" stroke-width="1"'))
        if ch != " ":
            o.append(B.T(f_bd, ch, 13.5, dx + 10, y + 1, B.RED_HI, anchor="middle", opacity=0.95))
        dx += 22
    if unit:
        o.append(B.T(f_reg, unit, 9, dx + 6, y, B.GOLD_DIM, ls=1.8))


def main() -> int:
    if "--fetch" in sys.argv:
        fetch()
    d = json.loads((HERE / "telemetry.json").read_text())
    days = d["last30"]
    peak = max(x["n"] for x in days) or 1
    mono = {k: B.Face(v) for k, v in B.FONTS.items()}
    f_reg, f_sb, f_bd = mono["mono"], mono["mono-sb"], mono["mono-bd"]

    o: list[str] = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
             f'viewBox="0 0 {W} {H}" role="img" '
             f'aria-label="Telemetry: commits, streak and the last thirty days of activity">')
    o.append("<title>Telemetry</title>")
    o.append('<defs>'
             '<filter id="glow" x="-80%" y="-80%" width="260%" height="260%">'
             '<feGaussianBlur stdDeviation="2"/><feMerge><feMergeNode/>'
             '<feMergeNode in="SourceGraphic"/></feMerge></filter>'
             '<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse">'
             '<rect width="4" height="1" fill="#ffffff" fill-opacity="0.016"/></pattern>'
             + B.LAMP_CSS + '</defs>')
    o.append(B.rect(0, 0, W, H, B.BG))
    o.append(B.rect(0, 0, W, H, "url(#scan)"))
    o.append(B.rect(0.5, 0.5, W - 1, H - 1, "none", f'stroke="{B.SILK}" stroke-width="1"'))

    # ---- bezel
    o.append(B.rect(0, 0, W, BEZEL, "#0C0B0B"))
    o.append(B.line(0, BEZEL, W, BEZEL, B.SILK))
    o.append(B.rect(0, 0, 3, BEZEL, B.GOLD, 'opacity="0.55"'))
    o.append(B.T(f_bd, "TELEMETRY", 11.5, 32, 20, B.GOLD, ls=2.8))
    o.append(B.T(f_reg, "LIVE PANEL", 10, 150, 20, B.OUTLINE, ls=2.2))
    o.append(B.rect(W - 168, 12, 6, 6, B.GREEN, 'filter="url(#glow)"'))
    o.append(B.T(f_reg, "SYNC", 9.5, W - 156, 19, B.GREEN, ls=2.0))
    o.append(B.T(f_reg, "30D", 9.5, W - 32, 19, B.GOLD_DIM, ls=1.8, anchor="end"))

    # ---- counters (only time-based values: the banner already carries the static ones)
    x = 32
    counter(o, mono, x, 66, "COMMITS", str(sum(x["n"] for x in days)))
    counter(o, mono, x, 108, "STREAK", str(d["streak"]), unit="DAYS", digits=2)
    o.append(B.T(f_reg, "LAST COMMIT", 9.5, x, 138, B.OUTLINE, ls=2.0))
    o.append(B.T(f_sb, ago(d["last_push"]), 12, x, 156, B.RED, ls=1.6))

    # ---- thirty-day meter : one column per day, ten LED segments
    cx, cy, cw, pitch = 430, 44, 11, 17
    SEG_H, SEG_GAP, SEGS = 7, 3, 10
    base = cy + SEGS * (SEG_H + SEG_GAP)
    o.append(B.T(f_reg, "ACTIVITY  \u00b7  LAST 30 DAYS", 9.5, cx, cy - 12, B.OUTLINE, ls=2.0))
    o.append(B.T(f_reg, "PEAK %d" % peak, 8.5, W - 32, cy - 12, B.GOLD_DIM, ls=1.6, anchor="end"))
    for i, day in enumerate(days):
        lit = max(1, round(day["n"] / peak * SEGS)) if day["n"] else 0
        for s in range(SEGS):
            y = base - (s + 1) * (SEG_H + SEG_GAP) + SEG_GAP
            on = s < lit
            o.append(B.rect(cx + i * pitch, y, cw, SEG_H,
                            B.RED_HI if on else "#241A1A",
                            'opacity="%.2f"' % (0.95 if on else 0.55) +
                            (' filter="url(#glow)"' if on and s + 1 == lit else "")))
        if i % 5 == 0:   # date tick every five days
            o.append(B.T(f_reg, day["d"][5:].replace("-", "."), 7.5,
                         cx + i * pitch, base + 16, "#3A3330", ls=0.8))
    o.append(B.line(cx - 6, base + 4, cx + 29 * pitch + cw + 4, base + 4, "#241E1E"))

    # ---- footer
    o.append(B.rect(0, H - FOOT, W, FOOT, B.BG_DEEP))
    o.append(B.line(0, H - FOOT, W, H - FOOT, "#241E1E"))
    o.append(B.T(f_reg, "SOURCE  GITHUB API  \u00b7  REFRESHED DAILY 03:17 UTC", 8.5, 32,
                 H - 10, "#3A3330", ls=2.0))
    o.append(B.T(f_reg, "FIRST COMMIT  %s" % d["first"], 8.5, W - 32, H - 10,
                 B.GOLD_DIM, ls=1.6, anchor="end"))
    o.append("</svg>")

    svg = "".join(o)
    (HERE / "_build").mkdir(exist_ok=True)
    (HERE / "_check").mkdir(exist_ok=True)
    (HERE / "_build" / "telemetry.svg").write_text(svg)
    png = HERE / "_check" / "telemetry.png"
    subprocess.run(["resvg", "--zoom", "2", str(HERE / "_build" / "telemetry.svg"), str(png)], check=True)
    print(f"telemetry.svg {len(svg) / 1024:.0f} KB  -> {png.name}")
    for k, f in mono.items():
        if f.missing:
            print(f"WARN missing glyphs in {k}: {sorted(f.missing)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
