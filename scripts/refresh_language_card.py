"""Render the profile's language cards from Kura's live percentages."""

from html import escape
from pathlib import Path
import re
from urllib.request import Request, urlopen
from xml.etree import ElementTree


SOURCE = (
    "https://kura.typeflu.workers.dev/api/top-langs?username=YumeYuka"
    "&theme=tokyonight&hide_border=true&bg_color=00000000"
    "&title_color=393541&text_color=514a5c&layout=compact&langs_count=8"
)
IMAGE_DIR = Path(__file__).resolve().parents[1] / "img"
PALETTES = {
    "light": ("#393541", "#514a5c", "#76658e"),
    "dark": ("#e3dce9", "#c0b9ca", "#a391bf"),
}
SHADES = (1, 0.78, 0.64, 0.53, 0.45, 0.38, 0.32, 0.27)
CARD_WIDTH = 376
CARD_HEIGHT = 161
PADDING = 24
BAR_Y = 42
BAR_HEIGHT = 6


def parse_languages(data):
    root = ElementTree.fromstring(data)
    if root.tag != "{http://www.w3.org/2000/svg}svg":
        raise ValueError("Kura did not return an SVG card")

    languages = []
    for label in root.findall(".//*[@data-testid='lang-name']"):
        text = "".join(label.itertext()).strip()
        match = re.fullmatch(r"(.+?)\s+(\d+(?:\.\d+)?)%", text)
        if not match:
            raise ValueError(f"Missing language percentage: {text}")
        name, percent = match.groups()
        languages.append((name, percent))

    if not languages or len(languages) > len(SHADES):
        raise ValueError("Expected one to eight languages from Kura")
    if any(float(percent) > 100 for _, percent in languages):
        raise ValueError("A language percentage exceeds 100")
    if len({name for name, _ in languages}) != len(languages):
        raise ValueError("Kura returned duplicate languages")
    return languages


def render_card(languages, palette):
    title, text, accent = palette
    total = sum(float(percent) for _, percent in languages)
    if not 99.9 <= total <= 100.1:
        raise ValueError("Language percentages do not add up to 100")

    segments = []
    labels = []
    content_width = CARD_WIDTH - 2 * PADDING
    column_width = (content_width - PADDING) // 2
    bar_x = PADDING
    column_size = (len(languages) + 1) // 2
    for index, (name, percent) in enumerate(languages):
        shade = SHADES[index]
        bar_width = content_width * float(percent) / total
        segments.append(
            f'    <rect x="{bar_x:.3f}" y="{BAR_Y}" width="{bar_width:.3f}" '
            f'height="{BAR_HEIGHT}" fill="{accent}" opacity="{shade}"/>'
        )
        bar_x += bar_width

        column, row = divmod(index, column_size)
        x = PADDING + column * (column_width + PADDING)
        y = 74 + row * 19
        label = escape(name)
        fit = ' textLength="70" lengthAdjust="spacingAndGlyphs"' if len(name) > 12 else ""
        labels.append(
            f'  <g fill="{text}">\n'
            f'    <circle cx="{x + 3.5}" cy="{y - 4}" r="3.5" fill="{accent}" opacity="{shade}"/>\n'
            f'    <text x="{x + 12}" y="{y}"{fit}>{label}</text>\n'
            f'    <text x="{x + column_width}" y="{y}" text-anchor="end" font-weight="600">{percent}%</text>\n'
            f'  </g>'
        )

    description = escape(", ".join(f"{name} {percent}%" for name, percent in languages))
    bar_markup = "\n".join(segments)
    label_markup = "\n".join(labels)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_WIDTH}" height="{CARD_HEIGHT}" viewBox="0 0 {CARD_WIDTH} {CARD_HEIGHT}"
     role="img" aria-labelledby="title description"
     font-family="system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="11.5">
  <title id="title">使用言語</title>
  <desc id="description">{description}</desc>
  <defs>
    <radialGradient id="glow" cx="12%" cy="15%" r="65%">
      <stop stop-color="{accent}" stop-opacity=".08"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="corner" x1="0" y1="0" x2="{CARD_WIDTH}" y2="{CARD_HEIGHT}" gradientUnits="userSpaceOnUse">
      <stop offset="82%" stop-color="{title}" stop-opacity="0"/>
      <stop offset="100%" stop-color="{title}" stop-opacity=".04"/>
    </linearGradient>
    <clipPath id="bar"><rect x="{PADDING}" y="{BAR_Y}" width="{content_width}" height="{BAR_HEIGHT}" rx="{BAR_HEIGHT / 2:g}"/></clipPath>
  </defs>
  <rect width="{CARD_WIDTH}" height="{CARD_HEIGHT}" rx="12" fill="url(#glow)"/>
  <rect width="{CARD_WIDTH}" height="{CARD_HEIGHT}" rx="12" fill="url(#corner)"/>
  <text x="{PADDING}" y="28" fill="{title}" font-size="16" font-weight="700">使用言語</text>
  <g clip-path="url(#bar)">
{bar_markup}
  </g>
{label_markup}
</svg>
"""


def main():
    request = Request(
        SOURCE,
        headers={
            "Accept": "image/svg+xml",
            "User-Agent": "YumeYuka-Language-Card/1.0 (+https://github.com/YumeYuka/YumeYuka)",
        },
    )
    with urlopen(request, timeout=20) as response:
        languages = parse_languages(response.read())

    for mode, palette in PALETTES.items():
        card = render_card(languages, palette)
        (IMAGE_DIR / f"github-languages-{mode}.svg").write_text(card, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
