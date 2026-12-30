"""Renders the README figures as plain SVG (no plotting library) from `metrics.json`.    python assets/make_figures.py

`metrics.json` is exported from the production system every night. The timings in `performance()` are one-off benchmarks and the
banner artwork is an illustration.
"""
from __future__ import annotations

import json
import math
from datetime import date
from html import escape
from pathlib import Path

OUT = Path(__file__).parent
DATA = json.loads((OUT / "metrics.json").read_text(encoding="utf-8"))
SURFACE, CARD, LINE, GRID = "#0f1623", "#172133", "#2b3a52", "#243047"
INK, SOFT, BLUE, TEAL = "#eef3fa", "#a3b3c8", "#338ced", "#00a888"
SANS = "'Segoe UI', -apple-system, 'Helvetica Neue', Arial, sans-serif"
MONO = "Consolas, Menlo, 'DejaVu Sans Mono', monospace"


def text(x, y, s, size=20, color=INK, weight=400, anchor="start", font=SANS, spacing=0):
    return (f'<text x="{x:.0f}" y="{y:.0f}" font-family="{font}" font-size="{size}" font-weight="{weight}" fill="{color}" '
            f'text-anchor="{anchor}" letter-spacing="{spacing}">{escape(s)}</text>')


def box(x, y, w, h, fill=CARD, stroke=LINE, r=14):
    return f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="{r}" fill="{fill}" stroke="{stroke}"/>'


def path(points, color, width=2.0, extra=""):
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in points)
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round" {extra}/>'


def save(name, width, height, title, parts):
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" '
            f'aria-label="{escape(title)}"><title>{escape(title)}</title><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" '
            f'markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{SOFT}"/></marker></defs>')
    body = "\n".join([f'<rect width="{width}" height="{height}" rx="20" fill="{SURFACE}"/>', *parts])
    (OUT / name).write_text(f"{head}\n{body}\n</svg>\n", encoding="utf-8", newline="\n")


def short(n):
    return f"{math.floor(n / 1e5) / 10:.1f}M" if n >= 1e6 else f"{n // 1000:,}K" if n >= 10_000 else f"{n:,}"


def banner():
    x0, x1, top = 660, 1226, 62
    curves = []
    for k in range(6):
        delay, late = (0.36 + 0.015 * k, False) if k < 5 else (0.80, True)
        pts = []
        for i in range(101):
            t = i / 100
            level = 1 / (1 + math.exp(-(t - delay) * (38 if not late else 60)))
            wobble = 5 * math.sin(9 * t + 1.7 * k) + 3 * math.sin(23 * t + k)
            pts.append((x0 + t * (x1 - x0), top + 40 + 118 * level + wobble * (0.5 if late else 1) + 4 * (k - 2) * (not late)))
        curves.append(pts)
    middle = [sum(c[i][1] for c in curves[:5]) / 5 for i in range(101)]
    late = curves[5]
    window = range(41, 87)
    area = [(late[i][0], late[i][1]) for i in window] + [(late[i][0], middle[i]) for i in reversed(window)]
    parts = [f'<path d="M{" L".join(f"{x:.1f} {y:.1f}" for x, y in area)}Z" fill="{TEAL}" opacity="0.20"/>']
    parts += [path(c, "#5d7391", 1.8, 'opacity="0.8"') for c in curves[:5]]
    parts += [path(late, BLUE, 3.2)]
    mid = 60
    parts += [text(late[mid][0], (late[mid][1] + middle[mid]) / 2 + 7, "value window", 20, INK, 600, "middle"),
              text(x1, late[74][1] - 22, "one price lags behind", 18, SOFT, 400, "end"),
              text(x0 + 20, top + 178, "the market reprices", 18, SOFT)]
    parts += [text(54, 96, "odds-value-scanner", 46, INK, 700, font=MONO, spacing=-1),
              text(54, 142, "Near-real-time pricing engine that finds", 25, SOFT),
              text(54, 175, "mispriced sports markets and validates", 25, SOFT),
              text(54, 208, "every model out of sample", 25, SOFT)]
    stats = [(str(DATA["sources"]), "live odds sources"), ("~60 s", "full market scan"), (short(DATA["price_changes"]), "price changes stored"),
             (f"{DATA['checks'] // 100 * 100:,}+", "automated checks")]
    parts.append(f'<path d="M54 262H1226" stroke="{LINE}"/>')
    for i, (value, label) in enumerate(stats):
        parts += [text(54 + i * 300, 312, value, 36, INK, 700), text(54 + i * 300, 342, label, 19, SOFT)]
    save("banner.svg", 1280, 376, "odds-value-scanner: a near-real-time pricing engine for sports markets", parts)


def architecture():
    w, gap, x0 = 286, 26, 29
    stages = [("INGEST", "Async data collection", ["REST polling", "gRPC-web / Protobuf streams", "WebSocket feeds", "Adaptive rate-limited queue"]),
              ("RESOLVE", "Entity matching", ["One schema for all markets", "Fuzzy team-name matching", "Kick-off time windows", "Mirrored-fixture detection"]),
              ("PRICE", "Fair probability", ["Power-method de-vigging", "Leave-one-out consensus", "Logit-space blending", "Memoised root finding"]),
              ("DECIDE", "Signal and sizing", ["Expected value after tax", "Gradient-boosted rating", "Live price re-check", "Fractional Kelly stake"])]
    learn = [("Journal", ["Every candidate stored", "SQLite in WAL mode"]), ("Point-in-time features", ["Market snapshots", "No look-ahead"]),
             ("Walk-forward training", ["Cluster bootstrap", "Permutation control"]), ("Champion / challenger", ["Promoted only if better", "on unseen matches"])]
    at = lambda i: x0 + i * (w + gap)  # noqa: E731
    parts = [text(x0, 48, "LIVE PIPELINE", 18, TEAL, 700, spacing=2)]
    for i, (tag, title, lines) in enumerate(stages):
        parts += [box(at(i), 66, w, 226), text(at(i) + 20, 100, f"{i + 1}  {tag}", 17, BLUE, 700, spacing=1.5), text(at(i) + 20, 134, title, 23, INK, 600)]
        parts += [text(at(i) + 20, 172 + 30 * j, line, 18.5, SOFT) for j, line in enumerate(lines)]
        if i:
            parts.append(path([(at(i) - gap + 2, 179), (at(i) - 3, 179)], SOFT, 2, 'marker-end="url(#arrow)"'))
    parts.append(text(x0, 352, "LEARNING LOOP", 18, TEAL, 700, spacing=2))
    for i, (title, lines) in enumerate(learn):
        parts += [box(at(i), 370, w, 126), text(at(i) + 20, 406, title, 22, INK, 600)]
        parts += [text(at(i) + 20, 440 + 28 * j, line, 19, SOFT) for j, line in enumerate(lines)]
        if i:
            parts.append(path([(at(i) - gap + 2, 433), (at(i) - 3, 433)], SOFT, 2, 'marker-end="url(#arrow)"'))
    down, up, left = at(3) + 80, at(3) + 206, at(0) + 206
    parts += [path([(down, 293), (down, 322), (left, 322), (left, 366)], SOFT, 2, 'marker-end="url(#arrow)"'),
              path([(up, 369), (up, 296)], SOFT, 2, 'marker-end="url(#arrow)"'),
              text(left + 22, 312, "outcomes and closing prices", 17, SOFT), text(up - 12, 346, "new model", 17, SOFT, anchor="end")]
    parts += [text(x0, 550, "OPERATIONS", 18, TEAL, 700, spacing=2), box(x0, 568, 4 * w + 3 * gap, 62)]
    for i, item in enumerate(["Standby with auto-failover", "Daily off-site backups", "Independent watchdogs", "Checksummed releases"]):
        parts.append(text(at(i) + 20, 606, item, 20, INK, 500))
    save("architecture.svg", 1280, 656, "Architecture: ingest, resolve, price, decide, with a learning loop and operations layer", parts)


def results():
    names = ("below 0%", "0 to 3%", "3 to 7%", "7 to 13%", "13 to 20%", "over 20%")
    rows = [(name, 100 * g["predicted"], 100 * g["realised"], 100 * g["low"], 100 * g["high"], g["bets"])
            for name, g in zip(names, DATA["calibration"], strict=True) if g]
    v0 = 10 * math.floor(min(min(r[1:5]) for r in rows) / 10)
    v1 = 10 * math.ceil(max(max(r[1:5]) for r in rows) / 10)
    left, right, top, step = 262, 806, 178, 50
    sx = lambda v: left + (v - v0) / (v1 - v0) * (right - left)  # noqa: E731
    bottom = top + step * len(rows) - 8
    parts = [text(40, 52, "Predicted edge tracks realised return", 27, INK, 700),
             text(40, 82, f"Return before tax, {sum(r[5] for r in rows):,} logged bets on two-sided markets, 90% CI", 19, SOFT),
             f'<path d="M48 112h0M48 104v16" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>', text(64, 118, "predicted", 18, SOFT),
             path([(172, 112), (212, 112)], BLUE, 2.5), f'<circle cx="192" cy="112" r="7" fill="{BLUE}" stroke="{SURFACE}" stroke-width="2"/>', text(222, 118, "realised", 18, SOFT),
             text(40, 152, "Predicted edge", 17, SOFT), text(248, 152, "Bets", 17, SOFT, anchor="end")]
    for v in range(v0, v1 + 1, 10 if v1 - v0 <= 90 else 20):
        parts += [f'<path d="M{sx(v):.1f} {top - 14}V{bottom}" stroke="{SOFT if v == 0 else GRID}" stroke-width="1"/>',
                  text(sx(v), bottom + 26, f"{v:+d}%" if v else "0%", 17, SOFT, anchor="middle")]
    for i, (name, pred, real, lo, hi, n) in enumerate(rows):
        y = top + step * i + 12
        parts += [text(40, y + 6, name, 19, INK), text(248, y + 6, f"{n:,}", 19, SOFT, anchor="end"),
                  path([(sx(lo), y), (sx(hi), y)], BLUE, 2.5), f'<circle cx="{sx(real):.1f}" cy="{y}" r="7.5" fill="{BLUE}" stroke="{SURFACE}" stroke-width="2"/>',
                  f'<path d="M{sx(pred):.1f} {y - 13}v26" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>']
    parts.append(f'<path d="M846 40V{bottom + 28}" stroke="{LINE}"/>')
    base, full, y0 = 886, 1236, 178
    ax = lambda v: base + (v - 0.5) / 0.3 * (full - base)  # noqa: E731
    parts += [text(base, 52, "ML rating adds real signal", 27, INK, 700), text(base, 82, "AUC for beating the closing price,", 19, SOFT), text(base, 106, "on higher-value bets", 19, SOFT)]
    for v in (0.5, 0.6, 0.7, 0.8):
        parts += [f'<path d="M{ax(v):.1f} {y0 - 14}V{bottom}" stroke="{SOFT if v == 0.5 else GRID}"/>', text(ax(v), bottom + 26, f"{v:.1f}", 17, SOFT, anchor="middle")]
    for i, (name, v, color) in enumerate([("Gradient boosting", DATA["rating"][2], BLUE), ("Sorting by expected value", DATA["rating"][3], "#5d7391")]):
        y = y0 + 40 + i * 112
        x2 = ax(v)
        parts += [f'<path d="M{base} {y}H{x2 - 4:.1f}a4 4 0 0 1 4 4v16a4 4 0 0 1 -4 4H{base}z" fill="{color}"/>',
                  text(base + 2, y - 12, name, 19, INK), text(x2 + 10, y + 19, f"{v:.3f}", 21, INK, 700)]
    parts.append(text(base + 8, bottom - 12, "0.5 = chance", 17, SOFT))
    save("results.svg", 1280, 540, f"Predicted edge against realised return in six groups; the machine learning rating reaches AUC {DATA['rating'][2]:.3f} against {DATA['rating'][3]:.3f}", parts)


def growth():
    parts = []
    for k, (title, series, color) in enumerate([("Recorded price changes", DATA["price_changes_by_day"], BLUE), ("Bets logged for training", DATA["bets_by_day"], TEAL)]):
        x0 = 40 + k * 622
        x1, y0, y1 = x0 + 500, 236, 104
        days = [date.fromisoformat(d) for d in series]
        values = list(series.values())
        step = next(s for s in (1000, 2000, 5000, 10_000, 20_000, 50_000, 100_000, 200_000, 500_000, 1_000_000, 2_000_000, 5_000_000, 10_000_000) if values[-1] / s <= 4)
        full = max(values[-1], step)
        span = max((days[-1] - days[0]).days, 1)
        points = [(x0 + (d - days[0]).days / span * (x1 - x0), y0 - v / full * (y0 - y1)) for d, v in zip(days, values, strict=True)]
        parts += [text(x0, 48, title, 23, INK, 700), text(x0, 74, "cumulative, live system", 17, SOFT)]
        parts += [f'<path d="M{x0} {y0 - v / full * (y0 - y1):.1f}H{x1}" stroke="{SOFT if v == 0 else GRID}"/>' for v in range(0, int(full) + 1, step)]
        area = " L".join(f"{x:.1f} {y:.1f}" for x, y in points)
        parts += [f'<path d="M{x0} {y0} L{area} L{x1} {y0}Z" fill="{color}" opacity="0.12"/>', path(points, color, 2.5),
                  f'<circle cx="{points[-1][0]:.1f}" cy="{points[-1][1]:.1f}" r="6" fill="{color}" stroke="{SURFACE}" stroke-width="2"/>',
                  text(x1 + 14, points[-1][1] + 8, short(values[-1]), 23, INK, 700)]
        for d, x, anchor in ((days[0], x0, "start"), (days[-1], x1, "end")):
            parts.append(text(x, y0 + 28, f"{d.day} {d:%b}", 17, SOFT, anchor=anchor))
    save("growth.svg", 1280, 288, f"Dataset growth: {DATA['price_changes']:,} price changes and {list(DATA['bets_by_day'].values())[-1]:,} logged bets", parts)


def performance():
    tiles = [("Database write", "4.6 ms", "0.1 ms", "write-ahead logging"), ("Model inference", "89 ms", "4 ms", "single-core execution"),
             ("Full market evaluation", "15.7 s", "5.1 s", "memoisation, early exit")]
    parts, w, gap = [], 390, 26
    for i, (name, before, after, how) in enumerate(tiles):
        x = 29 + i * (w + gap)
        parts += [box(x, 26, w, 158), text(x + 24, 62, name, 20, SOFT), text(x + 24, 118, before, 28, SOFT), text(x + 124, 117, "→", 28, SOFT),
                  text(x + 166, 120, after, 44, INK, 700), text(x + 24, 160, how, 19, TEAL, 600)]
    save("performance.svg", 1280, 210, "Performance work: database write 4.6 to 0.1 ms, model inference 89 to 4 ms, market evaluation 15.7 to 5.1 s", parts)


if __name__ == "__main__":
    banner()
    architecture()
    results()
    growth()
    performance()
