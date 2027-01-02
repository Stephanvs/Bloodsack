"""The guide entry page and every topic page, for checks and source generators."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def guide_paths(root=ROOT):
    root = Path(root)
    return [root / "docs/guide.md", *sorted((root / "docs/guide").rglob("*.md"))]


def guide_text(root=ROOT):
    return "\n\n".join(path.read_text(encoding="utf-8") for path in guide_paths(root))


def page_for(marker, root=ROOT):
    pages = [path for path in guide_paths(root) if marker in path.read_text(encoding="utf-8")]
    if len(pages) != 1:
        raise ValueError(f"guide marker {marker!r} must occur on one page, found {len(pages)}")
    return pages[0]


def guide_link_problems(root=ROOT):
    """Check local links between guide pages, including their heading or explicit anchors."""
    from urllib.parse import unquote, urlsplit

    paths = guide_paths(root)
    known = {path.resolve(): path.read_text(encoding="utf-8") for path in paths}
    wrong = []
    for path in paths:
        text = path.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^\s)]+)\)", re.sub(r"```.*?```", "", text, flags=re.S)):
            parts = urlsplit(target.strip("<>"))
            if parts.scheme or parts.netloc:
                continue
            to = (path.parent / unquote(parts.path)).resolve() if parts.path else path.resolve()
            guide_folder = (Path(root) / "docs/guide").resolve()
            if to != (Path(root) / "docs/guide.md").resolve() and not to.is_relative_to(guide_folder):
                continue
            if to.suffix.lower() != ".md":
                if not to.is_file():
                    wrong.append(f"{path.relative_to(root).as_posix()} links to missing guide file {target}")
                continue
            if to not in known:
                wrong.append(f"{path.relative_to(root).as_posix()} links to missing guide page {target}")
                continue
            if parts.fragment:
                headings = re.findall(r"^#+ (.*)$", known[to], re.M)
                anchors = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings}
                anchors.update(re.findall(r'<(?:a|span) id="([^"]+)"', known[to]))
                if unquote(parts.fragment) not in anchors:
                    wrong.append(f"{path.relative_to(root).as_posix()} links to missing guide anchor {target}")
    return wrong
