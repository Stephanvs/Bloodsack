"""Keep wrapping engine layers from duplicating their whole provider stack."""
from pathlib import Path
import re

from layer_state import TOKENS


ROOT = Path(__file__).resolve().parents[2]
# These backend pairs occur once below author layers, so their cost is fixed.
KNOWN = {
    ("engine/platform/careful.blood", "platform.Careful"): (
        frozenset({"gpu.Driver", "platform.Cards"}),
        "Device-loss protection wraps the driver and card opening once at the bottom."),
    ("engine/platform/in_turn.blood", "platform.InTurn"): (
        frozenset({"gpu.Driver", "platform.Cards"}),
        "SDL command ownership wraps the driver and card opening once at the bottom."),
    ("engine/vulkan/driver.blood", "vulkan.Beside"): (
        frozenset({"gpu.Driver", "gpu.PipelinePlanning", "platform.Cards"}),
        "The optional Vulkan backend replaces three device services once at the bottom."),
    ("engine/vulkan/trace.blood", "vulkan.Traced"): (
        frozenset({"vulkan.Vk", "vulkan.RayCalls"}),
        "The optional Vulkan call recorder wraps two foreign services once at the bottom."),
}


def definitions(text):
    """Return namespace, services, bundles and layer headers outside comments/text."""
    tokens = [(m.group("token"), m.start()) for m in TOKENS.finditer(text) if m.group("token")]
    namespace, services, bundles, layers = "", set(), {}, []

    def name(at):
        parts = [tokens[at][0]]
        at += 1
        while at + 1 < len(tokens) and tokens[at][0] == ".":
            parts.append(tokens[at + 1][0])
            at += 2
        return ".".join(parts), at

    def close(at, left, right):
        depth = 1
        at += 1
        while at < len(tokens) and depth:
            depth += (tokens[at][0] == left) - (tokens[at][0] == right)
            at += 1
        return at

    def names(at, stops):
        out = []
        while at < len(tokens) and tokens[at][0] not in stops:
            token = tokens[at][0]
            if re.fullmatch(r"[A-Za-z_]\w*", token):
                item, at = name(at)
                out.append(item)
            elif token == "(":
                at = close(at, "(", ")")
            else:
                at += 1
        return out, at

    at = 0
    while at + 1 < len(tokens):
        token, offset = tokens[at]
        if token not in {"namespace", "service", "bundle", "layer"} or at and tokens[at - 1][0] == ".":
            at += 1
            continue
        kind = token
        item, at = name(at + 1)
        qualified = f"{namespace}.{item}" if namespace and not item.startswith(namespace + ".") else item
        if kind == "namespace":
            namespace = item
        elif kind == "service":
            services.add(qualified)
        elif kind == "bundle":
            if at + 1 < len(tokens) and tokens[at][0] == "=" and tokens[at + 1][0] == "{":
                members, at = names(at + 2, {"}"})
                bundles[qualified] = (namespace, members)
        else:
            if at < len(tokens) and tokens[at][0] == "(":
                at = close(at, "(", ")")
            if at >= len(tokens) or tokens[at][0] != ":":
                continue
            provided, at = names(at + 1, {"needs", "fails", "{"})
            needed = []
            if at + 1 < len(tokens) and tokens[at][0] == "needs" and tokens[at + 1][0] == "{":
                needed, at = names(at + 2, {"}"})
            layers.append((qualified, namespace, provided, needed, text.count("\n", 0, offset) + 1))
    return services, bundles, layers


def check(sources, known=KNOWN):
    services, bundles, layers = set(), {}, {}
    for path, text in sources.items():
        if not any(word in text for word in ("layer ", "service ", "bundle ")):
            continue
        found, groups, headers = definitions(text)
        services.update(found)
        bundles.update(groups)
        for header in headers:
            layers[header[0]] = (path, *header[1:])

    def expand(item, namespace, seen=frozenset()):
        local = f"{namespace}.{item}"
        if local in services or local in bundles or local in layers:
            item = local
        if item in seen:
            return set()
        if item in bundles:
            ns, members = bundles[item]
        elif item in layers:
            _, ns, provided, needed, _ = layers[item]
            members = provided + needed
        else:
            return {item}
        return set().union(*(expand(member, ns, seen | {item}) for member in members))

    errors, used = [], set()
    for layer, (path, namespace, provided, needed, line) in layers.items():
        own = set().union(*(expand(item, namespace) for item in provided))
        need = set().union(*(expand(item, namespace) for item in needed))
        edges = own & need
        if len(edges) < 2:
            continue
        key = (path, layer)
        if key in known and edges == known[key][0]:
            used.add(key)
        else:
            errors.append(f"{path}:{line}: {layer} wraps {', '.join(sorted(edges))}. Keep one downward service edge: put the operations in one service. Multiple edges multiply Blood 0.0.27 provider evidence at every layer.")
    for key in known.keys() - used:
        errors.append(f"{key[0]}: remove the stale layer-edge exception for {key[1]}")
    return errors


def main():
    sources = {}
    paths = [*(ROOT / "engine").rglob("*.blood"), *(ROOT / "engine").rglob("*.blood.in")]
    for path in sorted(paths):
        if path.name.endswith(("_tests.blood", "_bench.blood")) or any(part in path.parts for part in ("vendor", "refusals", "render-refusals")):
            continue
        sources[path.relative_to(ROOT).as_posix()] = path.read_text(encoding="utf-8")
    errors = check(sources)
    for error in errors:
        print(error)
    if not errors:
        print(f"PASS layer edges: one downward service per engine layer; {len(KNOWN)} fixed backend exceptions")
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())
