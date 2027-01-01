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
    "light": ("#d62116", "#8b2319", (
        "#e52b1b", "#e87500", "#981d14", "#ffb319", "#454047", "#b6420c", "#83787a", "#532520",
    )),
    "dark": ("#ff4932", "#ffd4a3", (
        "#ff3b23", "#ffad16", "#b92317", "#ffdf5a", "#a7a3ad", "#f56813", "#ebe1d4", "#9f6651",
    )),
}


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

    if not languages or len(languages) > 8:
        raise ValueError("Expected one to eight languages from Kura")
    if any(float(percent) > 100 for _, percent in languages):
        raise ValueError("A language percentage exceeds 100")
    if len({name for name, _ in languages}) != len(languages):
        raise ValueError("Kura returned duplicate languages")
    return languages


def render_card(languages, palette):
    title, text, colors = palette
    total = sum(float(percent) for _, percent in languages)
    if not 99.9 <= total <= 100.1:
        raise ValueError("Language percentages do not add up to 100")

    segments = []
    labels = []
    bar_x = 24
    column_size = (len(languages) + 1) // 2
    for index, (name, percent) in enumerate(languages):
        accent = colors[index]
        bar_width = 252 * float(percent) / total
        segments.append(
            f'    <rect x="{bar_x:.3f}" y="51" width="{bar_width:.3f}" '
            f'height="7" fill="{accent}"/>'
        )
        bar_x += bar_width

        column, row = divmod(index, column_size)
        x = 24 + column * 135
        y = 86 + row * 21
        label = escape(name)
        fit = ' textLength="70" lengthAdjust="spacingAndGlyphs"' if len(name) > 12 else ""
        labels.append(
            f'  <g fill="{text}">\n'
            f'    <circle cx="{x + 3.5}" cy="{y - 4}" r="3.5" fill="{accent}"/>\n'
            f'    <text x="{x + 12}" y="{y}"{fit}>{label}</text>\n'
            f'    <text x="{x + 117}" y="{y}" text-anchor="end" font-weight="600">{percent}%</text>\n'
            f'  </g>'
        )

    description = escape(", ".join(f"{name} {percent}%" for name, percent in languages))
    bar_markup = "\n".join(segments)
    label_markup = "\n".join(labels)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="300" height="190" viewBox="0 0 300 190"
     role="img" aria-labelledby="title description"
     font-family="system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="11.5">
  <title id="title">使用言語</title>
  <desc id="description">{description}</desc>
  <defs>
    <clipPath id="bar"><rect x="24" y="51" width="252" height="7" rx="3.5"/></clipPath>
  </defs>
  <rect x=".5" y=".5" width="299" height="189" rx="4.5" fill="none" stroke="{colors[0]}"/>
  <text x="24" y="34" fill="{title}" font-size="16" font-weight="700">使用言語</text>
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
