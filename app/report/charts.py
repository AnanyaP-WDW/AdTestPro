"""Server-rendered chart helpers.

Everything the report visualises is HTML + CSS except the dimension radar, which
needs a real polygon. That one is emitted as a self-contained SVG data URI so the
identical markup renders in both the browser and WeasyPrint.
"""

from __future__ import annotations

import base64
import math
from typing import Optional, Sequence

# Neutral palette that reads on both the light and dark report surfaces.
_GRID = "#c9cac3"
_AXIS = "#8a8f98"
_INK = "#454a53"
_ACCENT = "#1e4bc8"
_FILL = "rgba(30, 75, 200, 0.16)"


def _esc(text: str) -> str:
    return (str(text).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def data_uri(svg: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def _wrap_label(label: str, max_chars: int = 14) -> list[str]:
    """Split long multi-word axis labels across two lines so side labels never clip."""
    if len(label) <= max_chars or " " not in label:
        return [label]
    words = label.split()
    mid = len(label) / 2
    best_i, best_diff = 1, float("inf")
    for i in range(1, len(words)):
        left = " ".join(words[:i])
        diff = abs(len(left) - mid)
        if diff < best_diff:
            best_i, best_diff = i, diff
    return [" ".join(words[:best_i]), " ".join(words[best_i:])]


def radar_svg(labels: Sequence[str], values: Sequence[Optional[float]], *,
              max_value: float = 5.0, width: int = 380, height: int = 270) -> Optional[str]:
    """Return an SVG data URI for a dimension profile, or None if unusable.

    Needs at least 3 axes with values; fewer is not a meaningful polygon.
    Uses generous horizontal margins so side axis labels (e.g. Credibility,
    Information sufficiency) never clip on web or PDF.
    """
    points = [(str(label), v) for label, v in zip(labels, values) if v is not None]
    if len(points) < 3 or max_value <= 0:
        return None

    cx = width / 2
    cy = height / 2
    radius = min(width, height) * 0.32
    n = len(points)
    angles = [(-math.pi / 2) + (2 * math.pi * i / n) for i in range(n)]

    def xy(angle: float, r: float) -> tuple[float, float]:
        return (cx + r * math.cos(angle), cy + r * math.sin(angle))

    def poly(r: float) -> str:
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in (xy(a, r) for a in angles))

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
             f'width="{width}" height="{height}" role="img">',
             f"<title>Dimension profile: "
             + "; ".join(f"{_esc(label)} {v:.2f} of {max_value:g}" for label, v in points)
             + "</title>"]
    # rings
    for level in range(1, int(max_value) + 1):
        r = radius * level / max_value
        parts.append(f'<polygon points="{poly(r)}" fill="none" stroke="{_GRID}" '
                     'stroke-width="1"/>')
    # spokes
    for a in angles:
        x, y = xy(a, radius)
        parts.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{x:.1f}" y2="{y:.1f}" '
                     f'stroke="{_GRID}" stroke-width="1"/>')
    # data polygon
    data_r = [radius * min(float(v), max_value) / max_value for _, v in points]
    data_poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in
                         (xy(a, r) for a, r in zip(angles, data_r)))
    parts.append(f'<polygon points="{data_poly}" fill="{_FILL}" stroke="{_ACCENT}" '
                 'stroke-width="2" stroke-linejoin="round"/>')
    for a, r in zip(angles, data_r):
        x, y = xy(a, r)
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.8" fill="{_ACCENT}"/>')
    # axis labels (wrapped when long; neutral ink reads on light, dark, and PDF)
    for a, (label, _v) in zip(angles, points):
        x, y = xy(a, radius + 14.0)
        anchor = "middle"
        if x > cx + 2:
            anchor = "start"
        elif x < cx - 2:
            anchor = "end"
        lines = _wrap_label(label)
        if len(lines) == 1:
            parts.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="{_AXIS}" font-size="11" '
                         f'font-weight="600" font-family="sans-serif" text-anchor="{anchor}" '
                         f'dominant-baseline="middle">{_esc(lines[0])}</text>')
        else:
            start_y = y - 6.0
            parts.append(
                f'<text x="{x:.1f}" y="{start_y:.1f}" fill="{_AXIS}" font-size="10.5" '
                f'font-weight="600" font-family="sans-serif" text-anchor="{anchor}" '
                f'dominant-baseline="middle">'
                f'<tspan x="{x:.1f}" dy="0">{_esc(lines[0])}</tspan>'
                f'<tspan x="{x:.1f}" dy="12">{_esc(lines[1])}</tspan></text>'
            )
    parts.append("</svg>")
    return data_uri("".join(parts))


def _monotone_tangents(xs: Sequence[float], ys: Sequence[float]) -> list[float]:
    """Fritsch-Carlson monotone cubic tangents so curves never overshoot baseline."""
    n = len(xs)
    if n < 2:
        return [0.0] * n
    slopes = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [0.0] * n
    m[0] = slopes[0]
    m[-1] = slopes[-1]
    for i in range(1, n - 1):
        d0, d1 = slopes[i - 1], slopes[i]
        if d0 == 0.0 or d1 == 0.0 or (d0 > 0) != (d1 > 0):
            m[i] = 0.0
        else:
            m[i] = 2.0 * d0 * d1 / (d0 + d1)
    # Clamp endpoint tangents to prevent overshoot on steep edges.
    for idx, slope in ((0, slopes[0]), (n - 1, slopes[-1])):
        if slope == 0.0:
            m[idx] = 0.0
        elif abs(m[idx]) > 3.0 * abs(slope):
            m[idx] = 3.0 * slope
    return m


def distribution_svg(
    label: str,
    counts: Sequence[int],
    mean: Optional[float] = None,
    *,
    disagreement: bool = False,
    width: int = 320,
    height: int = 138,
) -> Optional[str]:
    """Return a self-contained SVG frequency distribution curve over ratings 1..5.

    Uses monotone cubic Bezier interpolation with shaded area, exact point counts,
    and a dashed mean marker so unimodal, skewed, and polarized shapes read cleanly
    on light surfaces, dark surfaces, and WeasyPrint PDFs.
    """
    vals = [max(0, int(c)) for c in counts]
    if len(vals) != 5 or sum(vals) == 0:
        return None

    pad_l, pad_r, pad_t, pad_b = 22.0, 18.0, 34.0, 26.0
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    bottom = pad_t + plot_h
    max_c = max(vals)

    xs = [pad_l + (i / 4.0) * plot_w for i in range(5)]
    ys = [bottom - (c / max_c) * plot_h for c in vals]
    tangents = _monotone_tangents(xs, ys)

    stroke = "#d97706" if disagreement else "#3b72f6"
    fill = "rgba(217, 119, 6, 0.22)" if disagreement else "rgba(59, 114, 246, 0.20)"
    mean_color = "#d97706" if disagreement else "#6485da"

    # Build smooth monotone path from rating 1 -> 5.
    curve_segs = [f"M {xs[0]:.1f},{ys[0]:.1f}"]
    for i in range(4):
        dx = xs[i + 1] - xs[i]
        c1x = xs[i] + dx / 3.0
        c1y = max(pad_t, min(bottom, ys[i] + tangents[i] * dx / 3.0))
        c2x = xs[i + 1] - dx / 3.0
        c2y = max(pad_t, min(bottom, ys[i + 1] - tangents[i + 1] * dx / 3.0))
        curve_segs.append(
            f"C {c1x:.1f},{c1y:.1f} {c2x:.1f},{c2y:.1f} {xs[i + 1]:.1f},{ys[i + 1]:.1f}"
        )
    curve_d = " ".join(curve_segs)
    area_d = f"{curve_d} L {xs[-1]:.1f},{bottom:.1f} L {xs[0]:.1f},{bottom:.1f} Z"

    title_bits = ", ".join(f"{i + 1}: {c}" for i, c in enumerate(vals))
    mean_txt = f"; mean {mean:.2f}" if mean is not None else ""
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img">',
        f"<title>{_esc(label)} rating distribution ({title_bits}{mean_txt})</title>",
    ]

    # Subtle horizontal gridlines + baseline (neutral alpha reads on light and dark).
    for frac in (0.0, 0.5, 1.0):
        gy = bottom - frac * plot_h
        opacity = "0.45" if frac == 0.0 else "0.22"
        parts.append(
            f'<line x1="{pad_l:.1f}" y1="{gy:.1f}" x2="{pad_l + plot_w:.1f}" y2="{gy:.1f}" '
            f'stroke="{_AXIS}" stroke-opacity="{opacity}" stroke-width="1"/>'
        )

    # Shaded area + smooth frequency curve.
    parts.append(f'<path d="{area_d}" fill="{fill}"/>')
    parts.append(
        f'<path d="{curve_d}" fill="none" stroke="{stroke}" '
        'stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
    )

    # Dashed mean reference line + compact top label.
    if mean is not None and 1.0 <= mean <= 5.0:
        mx = pad_l + ((mean - 1.0) / 4.0) * plot_w
        parts.append(
            f'<line x1="{mx:.1f}" y1="{pad_t - 16:.1f}" x2="{mx:.1f}" y2="{bottom:.1f}" '
            f'stroke="{mean_color}" stroke-width="1.3" stroke-dasharray="3,3"/>'
        )
        lx = max(pad_l + 22.0, min(pad_l + plot_w - 22.0, mx))
        parts.append(
            f'<text x="{lx:.1f}" y="11" fill="{mean_color}" font-size="10" '
            f'font-weight="700" font-family="sans-serif" text-anchor="middle">'
            f'avg {mean:.2f}</text>'
        )

    # Rating points + integer counts + 1..5 x-axis labels.
    for i, (x, y, c) in enumerate(zip(xs, ys, vals)):
        if c > 0:
            is_peak = c == max_c
            r = 4.6 if is_peak else 3.5
            parts.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{stroke}" '
                'stroke="#ffffff" stroke-opacity="0.7" stroke-width="1.2"/>'
            )
            cy = y - 9.0
            parts.append(
                f'<text x="{x:.1f}" y="{cy:.1f}" fill="{stroke}" font-size="10" '
                f'font-weight="700" font-family="sans-serif" text-anchor="middle">{c}</text>'
            )
        else:
            parts.append(
                f'<circle cx="{x:.1f}" cy="{bottom:.1f}" r="2.2" '
                f'fill="{_AXIS}" fill-opacity="0.55"/>'
            )
        parts.append(
            f'<text x="{x:.1f}" y="{height - 8}" fill="{_AXIS}" font-size="11" '
            f'font-weight="600" font-family="sans-serif" text-anchor="middle">{i + 1}</text>'
        )

    parts.append("</svg>")
    return data_uri("".join(parts))


def ab_delta_svg(
    dims: Sequence[dict],
    label_a: str = "Creative A",
    label_b: str = "Creative B",
    *,
    width: int = 640,
) -> Optional[str]:
    """Diverging paired-delta chart (B - A) with 95% bootstrap CI whiskers.

    Left of 0 favors Creative A; right of 0 favors Creative B. Holm-significant
    dimensions render in emerald/deep accent with an asterisk. Renders identically
    in browsers (light/dark) and WeasyPrint PDFs.
    """
    rows = [d for d in dims if d.get("mean_delta") is not None]
    if not rows:
        return None

    row_h = 34.0
    pad_l = 148.0
    pad_r = 78.0
    pad_t = 34.0
    pad_b = 26.0
    height = int(pad_t + len(rows) * row_h + pad_b)
    plot_w = width - pad_l - pad_r
    cx = pad_l + plot_w / 2.0

    # Adaptive symmetric x-range so whiskers never clip.
    extents = [abs(float(d["mean_delta"])) for d in rows]
    for d in rows:
        if d.get("ci_low") is not None:
            extents.append(abs(float(d["ci_low"])))
        if d.get("ci_high") is not None:
            extents.append(abs(float(d["ci_high"])))
    raw_max = max(extents) if extents else 1.0
    scale = 1.0
    for step in (1.0, 1.5, 2.0, 2.5, 3.0, 4.0):
        if raw_max <= step * 0.92:
            scale = step
            break
    else:
        scale = 4.0

    def x_for(val: float) -> float:
        clamped = max(-scale, min(scale, val))
        return cx + (clamped / scale) * (plot_w / 2.0)

    short_a = label_a[:16].rstrip() + ("…" if len(label_a) > 16 else "")
    short_b = label_b[:16].rstrip() + ("…" if len(label_b) > 16 else "")

    title_bits = "; ".join(
        f"{d.get('label', d.get('id', ''))} {d['mean_delta']:+.2f}" for d in rows
    )
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img">',
        f"<title>Paired score lift ({_esc(label_b)} minus {_esc(label_a)}): {_esc(title_bits)}</title>",
    ]

    # Top directional headers
    parts.append(
        f'<text x="{pad_l + 4:.1f}" y="15" fill="{_AXIS}" font-size="10.5" '
        f'font-weight="600" font-family="sans-serif" text-anchor="start">'
        f'← Favors {_esc(short_a)}</text>'
    )
    parts.append(
        f'<text x="{pad_l + plot_w - 4:.1f}" y="15" fill="{_AXIS}" font-size="10.5" '
        f'font-weight="600" font-family="sans-serif" text-anchor="end">'
        f'Favors {_esc(short_b)} →</text>'
    )

    # Vertical gridlines + zero line
    bottom = pad_t + len(rows) * row_h
    for tick in (-scale, -scale / 2.0, 0.0, scale / 2.0, scale):
        tx = x_for(tick)
        if tick == 0.0:
            parts.append(
                f'<line x1="{tx:.1f}" y1="{pad_t - 4:.1f}" x2="{tx:.1f}" y2="{bottom:.1f}" '
                f'stroke="{_AXIS}" stroke-width="1.3"/>'
            )
        else:
            parts.append(
                f'<line x1="{tx:.1f}" y1="{pad_t:.1f}" x2="{tx:.1f}" y2="{bottom:.1f}" '
                f'stroke="{_AXIS}" stroke-opacity="0.22" stroke-width="1" stroke-dasharray="2,3"/>'
            )
        lbl = "0" if tick == 0.0 else f"{tick:+.1f}"
        parts.append(
            f'<text x="{tx:.1f}" y="{height - 8}" fill="{_AXIS}" font-size="10" '
            f'font-weight="600" font-family="sans-serif" text-anchor="middle">{lbl}</text>'
        )

    # Rows: diverging bar + 95% bootstrap CI whisker + signed delta readout
    for idx, d in enumerate(rows):
        cy = pad_t + idx * row_h + row_h / 2.0
        delta = float(d["mean_delta"])
        sig = bool(d.get("significant"))
        label = str(d.get("label") or d.get("id") or "")
        if len(label) > 20:
            label = label[:19] + "…"

        # Subtle horizontal separator
        if idx > 0:
            sy = pad_t + idx * row_h
            parts.append(
                f'<line x1="{pad_l:.1f}" y1="{sy:.1f}" x2="{pad_l + plot_w:.1f}" y2="{sy:.1f}" '
                f'stroke="{_AXIS}" stroke-opacity="0.14" stroke-width="1"/>'
            )

        # Left dimension label
        parts.append(
            f'<text x="{pad_l - 10:.1f}" y="{cy:.1f}" fill="{_AXIS}" font-size="11.5" '
            f'font-weight="600" font-family="sans-serif" text-anchor="end" '
            f'dominant-baseline="middle">{_esc(label)}</text>'
        )

        # Bar fill color
        if delta > 0:
            bar_color = "#15803d" if sig else "#3b72f6"
            bar_fill = "rgba(21, 128, 61, 0.30)" if sig else "rgba(59, 114, 246, 0.25)"
        elif delta < 0:
            bar_color = "#7c3aed" if sig else "#64748b"
            bar_fill = "rgba(124, 58, 237, 0.28)" if sig else "rgba(100, 116, 139, 0.25)"
        else:
            bar_color = _AXIS
            bar_fill = "rgba(138, 143, 152, 0.2)"

        x0 = cx
        x1 = x_for(delta)
        bx = min(x0, x1)
        bw = max(2.0, abs(x1 - x0))
        parts.append(
            f'<rect x="{bx:.1f}" y="{cy - 7.5:.1f}" width="{bw:.1f}" height="15" rx="3" '
            f'fill="{bar_fill}" stroke="{bar_color}" stroke-width="1.3"/>'
        )

        # 95% Bootstrap CI whisker
        ci_lo = d.get("ci_low")
        ci_hi = d.get("ci_high")
        if ci_lo is not None and ci_hi is not None:
            wx1 = x_for(float(ci_lo))
            wx2 = x_for(float(ci_hi))
            parts.append(
                f'<line x1="{wx1:.1f}" y1="{cy:.1f}" x2="{wx2:.1f}" y2="{cy:.1f}" '
                f'stroke="{bar_color}" stroke-width="1.6"/>'
            )
            for wx in (wx1, wx2):
                parts.append(
                    f'<line x1="{wx:.1f}" y1="{cy - 4.5:.1f}" x2="{wx:.1f}" y2="{cy + 4.5:.1f}" '
                    f'stroke="{bar_color}" stroke-width="1.6"/>'
                )

        # Point marker on delta
        parts.append(
            f'<circle cx="{x1:.1f}" cy="{cy:.1f}" r="3.4" fill="{bar_color}"/>'
        )

        # Right signed delta + significance star
        star = "*" if sig else ""
        parts.append(
            f'<text x="{pad_l + plot_w + 10:.1f}" y="{cy:.1f}" fill="{bar_color}" font-size="11.5" '
            f'font-weight="700" font-family="sans-serif" text-anchor="start" '
            f'dominant-baseline="middle">{delta:+.2f}{star}</text>'
        )

    parts.append("</svg>")
    return data_uri("".join(parts))
