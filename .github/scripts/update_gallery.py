"""Rebuilds the "Through the lens" gallery in README.md from davidetarsi.com.

The site has no album API, so albums are discovered from its sitemap: a page is
an album when its social preview image lives in the photo bucket under a folder
with the same name as the page. Other pages (contacts, software) also have
preview images, but from a different folder or from the site itself.
"""

import html
import re
import sys
import urllib.request
from pathlib import Path

SITE = "https://davidetarsi.com"
PHOTOS = "https://foto.davidetarsi.com"
README = Path(__file__).resolve().parents[2] / "README.md"
START, END = "<!-- gallery:start -->", "<!-- gallery:end -->"
COLUMNS = 3


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "davidetarsi-profile-gallery"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def meta(page, prop):
    match = re.search(rf'<meta property="og:{prop}" content="([^"]*)"', page)
    return html.unescape(match.group(1)) if match else None


def albums():
    sitemap = fetch(f"{SITE}/sitemap.xml")
    for url in re.findall(r"<loc>([^<]+)</loc>", sitemap):
        slug = url.rstrip("/").rsplit("/", 1)[-1]
        page = fetch(url)
        image, title = meta(page, "image"), meta(page, "title")
        if image and title and image.startswith(f"{PHOTOS}/{slug}/"):
            # Titles read "Sport — Davide Tarsi": the name is already in the README.
            yield url, image, title.split(" — ")[0]


def render(items):
    cells = [
        f'<td align="center" width="{100 // COLUMNS}%"><a href="{url}">'
        f'<img src="{image}" alt="{html.escape(title)}" width="240"></a>'
        f"<br><sub><b>{html.escape(title)}</b></sub></td>"
        for url, image, title in items
    ]
    rows = ["<tr>" + "".join(cells[i : i + COLUMNS]) + "</tr>" for i in range(0, len(cells), COLUMNS)]
    return "<table>\n" + "\n".join(rows) + "\n</table>"


def main():
    items = list(albums())
    if not items:
        # An empty result means the site changed or is down, not that every
        # album is gone: keep the current gallery instead of wiping it.
        sys.exit("No albums found on the site, README left unchanged")
    readme = README.read_text()
    before, rest = readme.split(START, 1)
    _, after = rest.split(END, 1)
    README.write_text(f"{before}{START}\n{render(items)}\n{END}{after}")
    print(f"{len(items)} albums: " + ", ".join(title for _, _, title in items))


if __name__ == "__main__":
    main()
