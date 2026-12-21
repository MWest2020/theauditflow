"""Docs checks: front matter, local links, and every requirement id in coverage."""

import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
docs = root / "docs"
errors = []

for page in sorted(docs.rglob("*.md")):
    text = page.read_text(encoding="utf-8")
    front = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not front:
        errors.append(f"{page.relative_to(root)}: no front matter")
    else:
        if not re.search(r"^status: (current|draft|deprecated)$", front[1], re.M):
            errors.append(f"{page.relative_to(root)}: bad or missing status")
        if not re.search(r"^last_reviewed: \d{4}-\d\d-\d\d$", front[1], re.M):
            errors.append(f"{page.relative_to(root)}: bad or missing last_reviewed")

for page in [root / "README.md", *sorted(docs.rglob("*.md"))]:
    for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", page.read_text(encoding="utf-8")):
        if "://" not in target and not target.startswith("mailto:") and not (page.parent / target).exists():
            errors.append(f"{page.relative_to(root)}: broken link {target}")

ID = re.compile(r"\bN?FO-\d{3}\b")
wanted = set(re.findall(r"^\| (N?FO-\d{3}) ", (docs / "reference/requirements.md").read_text(encoding="utf-8"), re.M))
coverage = docs / "reference/coverage.md"
covered = set(ID.findall(coverage.read_text(encoding="utf-8"))) if coverage.exists() else set()
if len(wanted) != 53:
    errors.append(f"requirements.md holds {len(wanted)} ids, expected 53")
errors += [f"coverage.md misses {i}" for i in sorted(wanted - covered)]
errors += [f"coverage.md names unknown id {i}" for i in sorted(covered - wanted)]

if errors:
    sys.exit("\n".join(errors))
print(f"docs: ok ({len(wanted)} requirements covered)")
