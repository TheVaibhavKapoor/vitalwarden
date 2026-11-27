"""Assemble the playground into _site/."""
import shutil
from pathlib import Path

root = Path(__file__).resolve().parent.parent
site = root / "_site"
shutil.rmtree(site, ignore_errors=True)
shutil.copytree(root / "playground", site)
shutil.copytree(root / "vitalwarden", site / "py" / "vitalwarden", ignore=shutil.ignore_patterns("__pycache__"))
(site / ".nojekyll").touch()
print(f"Built {site}")
