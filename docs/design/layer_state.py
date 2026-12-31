"""Refuse scalar layer state that Blood 0.0.27 cannot carry through inline game hooks."""
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]
NUMBERS = {f"{kind}{bits}" for kind in ("u", "i") for bits in (8, 16, 32, 64, 128)} | {"f32", "f64", "bool"}
TOKENS = re.compile(r'''(?P<skip>//[^\n]*|/\*[\s\S]*?\*/|r(?P<hash>\#{0,16})"[\s\S]*?"(?P=hash)|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|(?P<token>[A-Za-z_]\w*|[{}()\[\]:;=.])''')


def scalar_states(text):
    tokens = [(match.group("token"), match.start()) for match in TOKENS.finditer(text) if match.group("token")]
    found = []

    def close(at):
        depth = 1
        at += 1
        while at < len(tokens) and depth:
            depth += (tokens[at][0] == "{") - (tokens[at][0] == "}")
            at += 1
        return at

    i = 0
    while i < len(tokens):
        if (tokens[i][0] != "layer" or i > 0 and tokens[i - 1][0] == "."
                or i + 1 == len(tokens) or not re.fullmatch(r"[A-Za-z_]\w*", tokens[i + 1][0])):
            i += 1
            continue
        layer = tokens[i + 1][0]
        i += 2
        parens = 0
        while i < len(tokens):
            token = tokens[i][0]
            if token in ("(", "["):
                parens += 1
            elif token in (")", "]"):
                parens -= 1
            elif token == "{":
                if parens or tokens[i - 1][0] in ("needs", "fails"):
                    i = close(i)
                    continue
                break
            i += 1
        depth = 1
        i += 1
        while i < len(tokens) and depth:
            token, offset = tokens[i]
            if depth == 1 and token == "let" and i + 3 < len(tokens):
                name, colon, kind = (tokens[i + n][0] for n in (1, 2, 3))
                if colon == ":" and kind in NUMBERS:
                    found.append((text.count("\n", 0, offset) + 1, layer, name, kind))
            depth += (token == "{") - (token == "}")
            i += 1
    return found


def main():
    failed = False
    for path in sorted((ROOT / "engine").rglob("*.blood")):
        if path.name.endswith(("_tests.blood", "_bench.blood")) or "refusals" in path.parts or "vendor" in path.parts:
            continue
        for line, layer, name, kind in scalar_states(path.read_text(encoding="utf-8")):
            print(f"{path.relative_to(ROOT).as_posix()}:{line}: layer {layer} stores {name} as plain {kind}. Blood 0.0.27 refuses inline game hooks over scalar layer state; keep the value in a private record or Shared state instead. See engine/refusals/inline_scalar_layer.blood.")
            failed = True
    if not failed:
        print("PASS layer state: no explicit numeric or boolean state in engine layers")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
