"""Stage the static site with the version of the checked-out release."""

import html
import shutil
import sys
from pathlib import Path

target = Path("_site")
shutil.copytree("part2/site", target)
page = target / "index.html"
source = page.read_text(encoding="utf-8")
if source.count("__VERSION__") != 1:
    raise SystemExit("Expected one version placeholder")
page.write_text(source.replace("__VERSION__", html.escape(sys.argv[1])), encoding="utf-8")
