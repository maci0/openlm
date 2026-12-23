"""Write the manual and the files it links to into a directory for GitHub Pages."""

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = "https://github.com/maci0/openlm/blob/main/"


def build(out):
    out.mkdir(parents=True)

    def publish(match):
        attribute, path = match.groups()
        source = ROOT / path
        # GitHub renders folders, Markdown and source code. Pages does not.
        if source.is_dir() or source.suffix in (".md", ".py"):
            return attribute + REPOSITORY + path
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        return match[0]

    page = (ROOT / "assembly.html").read_text()
    icon = '<link rel="icon" href="docs/icon.svg" type="image/svg+xml">'
    page = page.replace("<title>", icon + "\n<title>", 1)
    # Links inside the page's JSON data have escaped quotes.
    page = re.sub(r'((?:href|src)=\\?")(?!https?:|[?#])([^"\\]+)', publish, page)
    (out / "index.html").write_text(page)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python manual/pages.py OUTPUT_DIRECTORY")
    build(Path(sys.argv[1]))
