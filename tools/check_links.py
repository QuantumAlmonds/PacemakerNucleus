"""Verify repository-relative Markdown links used by the reviewer guides."""
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
for source in [ROOT / "README.md", *(ROOT / "docs").glob("*.md")]:
    for target in re.findall(r'\]\(([^)]+)\)', source.read_text()):
        url = urlsplit(target)
        if url.scheme or not url.path:
            continue
        if not (source.parent / unquote(url.path)).exists():
            raise SystemExit(f"{source.name}: missing link {target}")
