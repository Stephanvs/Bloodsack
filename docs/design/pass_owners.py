"""Refuse frame layers that dispatch another layer's pass name in run."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
LEX = re.compile(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|[A-Za-z_]\w*|=>|==|!=|[^\s]', re.M)
WORD = re.compile(r'[A-Za-z_]\w*\Z')


def tokens(source, path):
    return [(m[0], m.start(), path) for m in LEX.finditer(source) if not m[0].startswith(('//', '/*'))]


def close(ts, at):
    pairs = {'{': '}', '(': ')', '[': ']'}
    end = pairs[ts[at][0]]
    depth, i = 1, at + 1
    while i < len(ts) and depth:
        depth += (ts[i][0] == ts[at][0]) - (ts[i][0] == end)
        i += 1
    return i


def body_start(ts, at):
    while at < len(ts):
        token = ts[at][0]
        if token in ('(', '[') or token == '{' and at and ts[at - 1][0] in ('needs', 'fails'):
            at = close(ts, at)
        elif token == '{':
            return at
        elif token == ';':
            return None
        else:
            at += 1
    return None


def definitions(source, path):
    ts = tokens(source, path)
    namespace, layers, functions = '', [], {}
    at = 0
    while at + 1 < len(ts):
        kind = ts[at][0]
        if kind == 'namespace':
            end = at + 1
            while end < len(ts) and (WORD.fullmatch(ts[end][0]) or ts[end][0] == '.'):
                # Namespace declarations end at a newline.
                if end > at + 1 and '\n' in source[ts[end - 1][1]:ts[end][1]]:
                    break
                end += 1
            namespace = ''.join(t[0] for t in ts[at + 1:end])
            at = end
            continue
        if kind in ('layer', 'fn') and WORD.fullmatch(ts[at + 1][0]):
            name = ts[at + 1][0]
            start = body_start(ts, at + 2)
            if start is not None:
                end = close(ts, start)
                body = ts[start + 1:end - 1]
                if kind == 'layer':
                    methods = {}
                    i = 0
                    while i + 1 < len(body):
                        if body[i][0] == 'fn':
                            begin = body_start(body, i + 2)
                            if begin is not None:
                                stop = close(body, begin)
                                methods[body[i + 1][0]] = body[i:stop]
                                i = stop
                                continue
                        if body[i][0] in ('{', '(', '['):
                            i = close(body, i)
                        else:
                            i += 1
                    layers.append((f'{namespace}.{name}', methods))
                else:
                    # Method names retain their receiver, so plain helper calls resolve without guessing.
                    stop = at + 2
                    while stop < len(ts) and ts[stop][0] != '(':
                        stop += 1
                    name = ''.join(t[0] for t in ts[at + 1:stop])
                    functions[f'{namespace}.{name}'] = ts[at:end]
                at = end
                continue
        at += 1
    return namespace, layers, functions


def check(sources):
    modules, functions, constants = {}, {}, {}
    for path, source in sources.items():
        namespace, layers, helpers = definitions(source, path)
        modules[path] = (namespace, layers)
        functions.update(helpers)
        for m in re.finditer(r'\bconst\s+(\w+)\s*:\s*str\s*=\s*("(?:\\.|[^"\\])*")', source):
            constants[f'{namespace}.{m[1]}'] = m[2][1:-1]

    def value(parts, namespace, aliases=None):
        expr = ''.join(t[0] for t in parts)
        if expr.startswith('"') and expr.endswith('"'):
            return expr[1:-1]
        if aliases and expr in aliases:
            return aliases[expr]
        if expr in constants:
            return constants[expr]
        if f'{namespace}.{expr}' in constants:
            return constants[f'{namespace}.{expr}']
        return f'({expr})'

    def reached(body, namespace, seen=None):
        seen = set() if seen is None else seen
        out = list(body)
        for i in range(len(body) - 1):
            if WORD.fullmatch(body[i][0]) and body[i + 1][0] == '(':
                name = f'{namespace}.{body[i][0]}'
                if name in functions and name not in seen:
                    seen.add(name)
                    out.extend(reached(functions[name], namespace, seen))
        return out

    def declared(body, namespace):
        names, aliases = set(), {}
        for i in range(len(body) - 3):
            if body[i][0] == 'let' and body[i + 2][0] == '=':
                end = i + 3
                while end < len(body) and body[end][0] not in (';', '{', '}'):
                    if end > i + 3 and '\n' in sources[body[end][2]][body[end - 1][1]:body[end][1]]:
                        break
                    end += 1
                aliases[body[i + 1][0]] = value(body[i + 3:end], namespace)
            if body[i][0] in ('pass', 'standard_pass', 'replace') and body[i + 1][0] == '(':
                arg = i + 2
                if body[i][0] == 'replace':
                    while arg < len(body) and body[arg][0] != ',':
                        arg += 1
                    arg += 1
                end = arg
                depth = 0
                while end < len(body):
                    token = body[end][0]
                    if depth == 0 and token in (',', ')'):
                        break
                    depth += token in ('{', '(', '[')
                    depth -= token in ('}', ')', ']')
                    end += 1
                if body[arg][0] == 'if':
                    names.update(t[0][1:-1] for t in body[arg:end] if t[0].startswith('"'))
                else:
                    names.add(value(body[arg:end], namespace, aliases))
            if body[i][0] == 'Pass' and [t[0] for t in body[i + 1:i + 4]] == ['{', 'name', ':']:
                names.add(value(body[i + 4:i + 5], namespace))
        return names

    owners = {}
    for path, (namespace, layers) in modules.items():
        for name, methods in layers:
            own = declared(reached(methods.get('list', []), namespace), namespace)
            if name == 'render.Standard':
                own.update(('opaque surfaces', 'edges'))  # Completed from its solid and multisample declarations.
            owners[name] = own
    all_names = set().union(*owners.values())
    errors, audited = [], []
    for path, (namespace, layers) in modules.items():
        for name, methods in layers:
            run = methods.get('run', [])
            # Gameplay systems also have run; only a renderer Frame dispatches named frame passes.
            signature = ''.join(t[0] for t in run[:next((i for i, t in enumerate(run) if t[0] == '{'), len(run))])
            frame = re.search(r'mut(\w+):(?:render\.)?Frame[,)]', signature)
            if not frame:
                continue
            audited.append(name)
            own = owners[name]
            run = reached(run, namespace)
            me = frame[1]
            caught = []
            for i in range(len(run) - 4):
                if [t[0] for t in run[i:i + 3]] != [me, '.', 'name']:
                    continue
                if run[i + 3][0] in ('==', '!='):
                    end = i + 4
                    if run[end][0].startswith('"'):
                        end += 1
                    else:
                        while end < len(run) and (WORD.fullmatch(run[end][0]) or run[end][0] == '.'):
                            end += 1
                        if end < len(run) and run[end][0] == '(':
                            end = close(run, end)
                    caught.append((value(run[i + 4:end], namespace), run[i][1], run[i][2]))
                if [t[0] for t in run[i + 3:i + 6]] == ['.', 'starts_with', '('] and i + 6 < len(run):
                    prefix = value(run[i + 6:i + 7], namespace)
                    for other in all_names:
                        if other.startswith(prefix) and other not in own:
                            caught.append((other, run[i][1], run[i][2]))
                if i and run[i - 1][0] == 'match' and run[i + 3][0] == '{':
                    end = close(run, i + 3)
                    depth, start = 1, i + 4
                    for j in range(start, end - 1):
                        token = run[j][0]
                        if token == '=>' and depth == 1:
                            # The arm pattern starts on its own line. Nested expressions are not dispatch patterns.
                            line_start = sources[run[j][2]].rfind('\n', 0, run[j][1]) + 1
                            pattern = [t for t in run[start:j] if t[1] >= line_start]
                            for index, t in enumerate(pattern):
                                if t[0].startswith('"'):
                                    caught.append((value([t], namespace), t[1], t[2]))
                                elif WORD.fullmatch(t[0]) and (index == 0 or pattern[index - 1][0] != '.'):
                                    stop = index + 1
                                    while stop + 1 < len(pattern) and pattern[stop][0] == '.' and WORD.fullmatch(pattern[stop + 1][0]):
                                        stop += 2
                                    resolved = value(pattern[index:stop], namespace)
                                    if not resolved.startswith('('):
                                        caught.append((resolved, t[1], t[2]))
                            start = j + 1
                        depth += (token == '{') - (token == '}')
            for caught_name, at, origin in caught:
                if caught_name not in own:
                    line = sources[origin].count('\n', 0, at) + 1
                    errors.append(f'{origin}:{line}: {name}.run catches {caught_name!r}, which its list does not declare. Use Plan.replace with a pass name of its own.')
    return sorted(set(errors)), sorted(audited)


def main():
    sources = {p.relative_to(ROOT).as_posix(): p.read_text(encoding='utf-8')
               for p in (ROOT / 'engine').rglob('*')
               if p.name.endswith(('.blood', '.blood.in')) and not p.name.endswith(('_tests.blood', '_bench.blood'))
               and p.name != 'shaders.blood' and 'vendor' not in p.parts and 'refusals' not in p.parts}
    errors, audited = check(sources)
    for error in errors:
        print(error)
    if not errors:
        print(f'PASS frame pass owners: {len(audited)} layers, including generated host templates')
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
