"""Stage the static site with the version of the checked-out release."""

import html
import re
import shutil
import sys
from pathlib import Path

target = Path("_site")
shutil.copytree("part2/site", target)
page = target / "index.html"
source = page.read_text(encoding="utf-8")
tag = html.escape(sys.argv[1])
pattern = r"""(\bid=["']version["'][^>]*>\s*)__VERSION__(\s*</)"""
source, count = re.subn(pattern, lambda m: m[1] + tag + m[2], source)
if count != 1:
    raise SystemExit("Expected one version element with its placeholder")
page.write_text(source, encoding="utf-8")
