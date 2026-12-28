"""PDF export via WeasyPrint.

Optional dependency: if WeasyPrint (or its system libraries) is unavailable the
app keeps working and the PDF route degrades to 503, with the download button
hidden. Rendering is fully offline — all CSS is inlined and images are data URIs.
"""

from __future__ import annotations

import base64
import html as _html
import os
from typing import Optional

HIDE_WATERMARK_ENV = "ADTESTPRO_HIDE_WATERMARK"
WATERMARK_TEXT = "AdTestPro · adtest.pro"
_TRUTHY = frozenset({"1", "true", "yes", "on"})


def engine_available() -> bool:
    try:
        import weasyprint  # noqa: F401
        return True
    except Exception:
        return False


def watermark_enabled() -> bool:
    """Return True unless commercial/white-label opt-out env flag is truthy."""
    raw = os.getenv(HIDE_WATERMARK_ENV, "").strip().lower()
    return raw not in _TRUTHY


def watermark_svg(text: str = WATERMARK_TEXT) -> str:
    """Build a full-page A4 staggered diagonal SVG watermark (794x1123 at 96dpi).

    All six rotated labels stay strictly inside the safe interior margin
    (>=134px left/right, >=88px top/bottom) with background-repeat: no-repeat
    so zero glyphs clip at page or margin edges. Low ink opacity (0.06) keeps
    charts, tables, and small tabular numbers crisp and legible above.
    """
    escaped = _html.escape(text, quote=True)
    positions = (
        (235, 200), (565, 345),
        (235, 515), (565, 660),
        (235, 830), (565, 975),
    )
    labels = "".join(
        f'<text x="{x}" y="{y}" transform="rotate(-32 {x} {y})">{escaped}</text>'
        for x, y in positions
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="794" height="1123" viewBox="0 0 794 1123">'
        '<g fill="#16181d" fill-opacity="0.06" '
        'font-family="DejaVu Sans, -apple-system, BlinkMacSystemFont, sans-serif" '
        'font-size="19" font-weight="600" letter-spacing="0.8" '
        'text-anchor="middle" dominant-baseline="middle">'
        f'{labels}'
        '</g>'
        '</svg>'
    )


def watermark_data_uri(text: str = WATERMARK_TEXT) -> str:
    """Encode the diagonal watermark SVG as an offline data URI."""
    encoded = base64.b64encode(watermark_svg(text).encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def render_pdf(html: str, base_url: Optional[str] = None) -> bytes:
    """Render a self-contained HTML string to PDF bytes (strictly data:-URI offline)."""
    from weasyprint import HTML, URLFetcher

    offline_fetcher = URLFetcher(allowed_protocols=("data",), allow_redirects=False)
    return HTML(string=html, base_url=base_url or "", url_fetcher=offline_fetcher).write_pdf()
