"""Check the move-only guide split: python docs/guide_move.py [--ref COMMIT].

Later content edits may use --ref to check the original move commit. Paragraph
text and multiplicity must be retained; Markdown destinations and whitespace
may change. Fenced programs and commands must remain byte-identical.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess

from guide_pages import guide_paths

ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"^```[^\n]*\n.*?^```[^\n]*", re.M | re.S)


def content(text):
    paragraphs, blocks, at = [], [], 0
    for block in FENCE.finditer(text):
        paragraphs.extend(re.split(r"\n\s*\n", text[at:block.start()]))
        blocks.append(block[0])
        at = block.end()
    paragraphs.extend(re.split(r"\n\s*\n", text[at:]))
    normalized = [" ".join(re.sub(r"\]\([^)]*\)", "]", p).split()) for p in paragraphs if p.strip()]
    digest = lambda s: hashlib.sha256(s.encode()).hexdigest()
    return Counter(map(digest, normalized)), Counter(map(digest, blocks))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref")
    args = parser.parse_args()
    proof = json.loads((ROOT / "docs/design/research/guide-first-hour-move.json").read_text())
    original = subprocess.check_output(["git", "show", f"{proof['base']}:docs/guide.md"], cwd=ROOT).decode()
    original_paragraphs, original_blocks = content(original)
    if original_paragraphs != Counter(proof["paragraph_hashes"]) or original_blocks != Counter(proof["fenced_block_hashes"]):
        raise SystemExit("guide move: the ledger does not match the original guide")
    if args.ref:
        paths = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", args.ref, "--", "docs/guide.md", "docs/guide/"], cwd=ROOT).decode().splitlines()
        texts = [subprocess.check_output(["git", "show", f"{args.ref}:{p}"], cwd=ROOT).decode() for p in paths if p.endswith(".md")]
    else:
        texts = [p.read_text(encoding="utf-8") for p in guide_paths(ROOT)]
    paragraphs, blocks = Counter(), Counter()
    for text in texts:
        p, b = content(text)
        paragraphs.update(p)
        blocks.update(b)
    expected = Counter(proof["paragraph_hashes"])
    missing = expected - paragraphs
    duplicate = {key: paragraphs[key] - count for key, count in expected.items() if paragraphs[key] > count}
    if missing or duplicate or blocks != Counter(proof["fenced_block_hashes"]):
        raise SystemExit(f"guide move: {sum(missing.values())} missing paragraphs, {sum(duplicate.values())} extra original paragraphs; fenced blocks {'match' if blocks == Counter(proof['fenced_block_hashes']) else 'differ'}")
    print(f"guide move: {sum(expected.values())} original paragraphs retain their exact multiplicity; {sum(blocks.values())} fenced blocks byte-identical; nothing removed")


if __name__ == "__main__":
    main()
