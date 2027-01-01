"""Render GitHub Stats Extended without relying on CSS animation support."""

from html import escape
from pathlib import Path
import re
from urllib.request import urlopen
from xml.etree import ElementTree


SOURCE = (
    "https://github-stats-extended.vercel.app/api?username=YumeYuka"
    "&show_icons=true&include_all_commits=true&role=OWNER,ORGANIZATION_MEMBER,COLLABORATOR"
)
OUTPUT = Path(__file__).resolve().parents[1] / "img" / "github-stats.svg"


def render_card(data):
    root = ElementTree.fromstring(data)
    rows = root.findall(".//*[@class='stagger']")
    rank = root.find(".//*[@data-testid='level-rank-icon']")
    # Extended stores the final ring position only in the animation keyframes.
    css = root.findtext("{*}style", "")
    offset = re.search(r"@keyframes rankAnimation\s*{[^}]+}\s*to\s*{\s*stroke-dashoffset:\s*([\d.]+)", css)
    if len(rows) != 5 or rank is None or not offset:
        raise ValueError("Expected five statistics and a rank from GitHub Stats Extended")

    header = escape(root.find(".//*[@data-testid='header']").text.strip())
    description = escape(root.findtext("{*}desc").strip())
    grade = escape(rank.text.strip())
    lines = []
    for index, row in enumerate(rows):
        icon = escape(row.find(".//{*}path").attrib["d"])
        label, value = (escape(node.text.strip()) for node in row.findall("{*}text"))
        lines.append(
            f'  <g transform="translate(24 {54 + index * 25})">\n'
            f'    <path fill="#ffb6d5" fill-rule="evenodd" d="{icon}"/>\n'
            f'    <text x="25" y="13">{label}</text>\n'
            f'    <text x="221" y="13">{value}</text>\n'
            f'  </g>'
        )

    stats = "\n".join(lines)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="445" height="190" viewBox="0 0 445 190"
     role="img" aria-labelledby="title description" fill="#ea4c89"
     font-family="'Segoe UI', Ubuntu, sans-serif" font-size="14" font-weight="700">
  <title id="title">{header}, Rank: {grade}</title>
  <desc id="description">{description}</desc>
  <rect x=".5" y=".5" width="444" height="189" rx="4.5" fill="none" stroke="#ff67b4"/>
  <text x="24" y="34" fill="#ff69b4" font-size="18" font-weight="600">{header}</text>
{stats}
  <g transform="translate(362 108)" fill="none" stroke="#ff69b4" stroke-width="6">
    <circle r="40" opacity=".2"/>
    <circle r="40" opacity=".8" stroke-linecap="round" transform="rotate(-90)"
            stroke-dasharray="250" stroke-dashoffset="{float(offset[1]):.3f}"/>
  </g>
  <text x="362" y="116" font-size="24" font-weight="800" text-anchor="middle">{grade}</text>
</svg>
"""


if __name__ == "__main__":
    with urlopen(SOURCE, timeout=30) as response:
        card = render_card(response.read())
    OUTPUT.write_text(card, encoding="utf-8", newline="\n")
