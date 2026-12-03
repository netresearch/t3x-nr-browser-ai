#!/usr/bin/env -S uv run --script
# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: Netresearch DTT GmbH
# /// script
# requires-python = ">=3.11"
# dependencies = ["cairosvg", "fonttools[woff]"]
# ///
"""Render the social preview cards.

One 1200x630 card per language, built from the headline the page itself renders,
so the preview cannot say something the page does not. Output is committed:
og:image has to resolve, and the card only changes when the headline does.

The card uses the Lufox colours, the Lufox logo file unchanged and the Lufox
fonts. cairosvg finds fonts only through fontconfig, which cannot read woff2,
so the woff2 files of the locked @fontsource packages are converted to TrueType
in a temporary directory that a private fontconfig file points at. Run
`npm ci` first. The script stops if fontconfig does not resolve a family to
the converted file, instead of rendering a card in a fallback font.

    uv run demo/render_og.py
"""

from __future__ import annotations

import base64
import html
import json
import os
import subprocess
import tempfile
from pathlib import Path

from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CONTENT = HERE / "content"
LOGO = HERE / "lufox_horizontal_schwarz-blau.svg"

FONTS = {
    # family: woff2 file in node_modules
    "Manrope": ROOT / "node_modules/@fontsource/manrope/files/manrope-latin-800-normal.woff2",
    "IBM Plex Sans": ROOT / "node_modules/@fontsource/ibm-plex-sans/files/ibm-plex-sans-latin-400-normal.woff2",
}

BACKGROUND = "#F5F3EE"
BLUE = "#2563EB"
INK = "#15171C"
MUTED = "#3D4048"

SUBTITLE = {
    "en": "On-device answers about one page — no chat endpoint, no API key",
    "de": "On-Device-Antworten zu einer Seite – keine Chat-Schnittstelle, kein API-Schlüssel",
}


def install_fonts(directory: Path) -> None:
    """Convert the woff2 fonts and point fontconfig at them, before cairo loads."""
    for family, source in FONTS.items():
        if not source.is_file():
            raise SystemExit(f"{source} is missing; run npm ci first")
        font = TTFont(source)
        font.flavor = None
        # The @fontsource subsets carry the family name of the variable master
        # (Manrope's reads "Manrope ExtraLight ExtraBold"); name the face after
        # the family it is, so fontconfig matches it by that name.
        names = font["name"]
        names.names = [record for record in names.names if record.nameID not in (16, 17)]
        for record in names.names:
            if record.nameID == 1:
                record.string = family
        font.save(directory / (source.stem + ".ttf"))
    config = directory / "fonts.conf"
    config.write_text(
        '<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n'
        f"<fontconfig><include ignore_missing=\"yes\">/etc/fonts/fonts.conf</include>"
        f"<dir>{html.escape(str(directory))}</dir>"
        f"<cachedir>{html.escape(str(directory / 'cache'))}</cachedir></fontconfig>\n",
        encoding="utf-8",
    )
    os.environ["FONTCONFIG_FILE"] = str(config)
    for family, source in FONTS.items():
        resolved = subprocess.run(
            ["fc-match", "--format=%{file}", family],
            check=True, capture_output=True, text=True, env=os.environ,
        ).stdout
        if Path(resolved).name != source.stem + ".ttf":
            raise SystemExit(f"fontconfig resolves {family} to {resolved}, not the converted font")


def wrap(text: str, width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if len(candidate) > width and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def card(title: str, subtitle: str, logo: str) -> str:
    lines = wrap(title, 26)
    tspans = "".join(
        f'<tspan x="72" dy="{0 if index == 0 else 78}">{html.escape(line)}</tspan>'
        for index, line in enumerate(lines)
    )
    # Anchor the block so one-line and three-line titles both sit sensibly,
    # and a four-line title still starts below the rule under the logo.
    baseline = max(226, 330 - (len(lines) - 1) * 39)
    # The logo file's viewBox is 1340.4 x 335.4; 52px high keeps its ratio.
    logo_width = round(52 * 1340.4 / 335.4, 1)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1200" height="630" viewBox="0 0 1200 630">
  <rect width="1200" height="630" fill="{BACKGROUND}"/>
  <rect width="1200" height="10" fill="{BLUE}"/>
  <image x="72" y="56" width="{logo_width}" height="52" xlink:href="data:image/png;base64,{logo}"/>
  <rect x="72" y="140" width="120" height="8" fill="{BLUE}"/>
  <text x="72" y="{baseline}" font-family="Manrope" font-size="66"
        font-weight="800" letter-spacing="-2" fill="{INK}">{tspans}</text>
  <text x="72" y="558" font-family="IBM Plex Sans" font-size="26"
        fill="{MUTED}">{html.escape(subtitle)}</text>
</svg>"""


def main() -> None:
    with tempfile.TemporaryDirectory() as directory:
        install_fonts(Path(directory))
        import cairosvg  # noqa: PLC0415 - fontconfig must be configured first

        # cairosvg does not scale a nested SVG image to its box, so the logo file
        # is rasterised on its own, unchanged, at twice the size it is shown.
        logo = base64.b64encode(
            cairosvg.svg2png(bytestring=LOGO.read_bytes(), output_height=104)
        ).decode("ascii")

        for lang in ("en", "de"):
            content = json.loads((CONTENT / f"{lang}.json").read_text(encoding="utf-8"))
            target = HERE / f"og-browser-ai-{lang}.png"
            cairosvg.svg2png(
                bytestring=card(content["hero"]["title"], SUBTITLE[lang], logo).encode("utf-8"),
                write_to=str(target),
                output_width=1200,
                output_height=630,
            )
            print(f"Wrote {target}")


if __name__ == "__main__":
    main()
