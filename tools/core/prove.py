#!/usr/bin/env python3
"""Usage: python3 tools/core/prove.py SACK

Checks the check. With names, such as `python3 tools/core/prove.py SACK newcomer`, only those parts of it run. SACK is the program that `blood build sack_tool.main -o SACK` makes.

- `sack check` must name every line in tools/core/impure that ends in `// leak` or `// forgotten`, and nothing
  else in those games.
- A game from `sack new` must pass it. With a mistake planted, the check must fail and say what to do.
- A game from `sack new --3d` must pass it too.
- `sack play` must print lines that work when somebody pastes them, win the new game, keep that run, and say what stopped
  it when a star is out of reach.
- A game that is split into packages, one of them three folders deep, in a workspace with one more package that the game
  does not use, must pass, be profiled, and have its forgotten system and its clock named in the package where they are.
- Four more ways to name a package, one package inside of the folder of another, one pattern for all of them, and every
  package of the engine that `sack add` can bring must be seen by each command as Blood sees them. `sack add` writes into a
  list in every form so that Blood finds the package there, or leaves the file alone and says what to write.
- What a newcomer does first must work: `sack new` in the root of the repository, `sack add`, a game that loads its assets
  itself, a name of a file that is not there, `sack design` without a window, and `sack run` on a system without one.
- `sack profile` must name two planted slow systems first, count their memory exactly, find that one does three
  times the work of the other, and leave the state at the end of the run as it is without the profiler.

- `sack shot` must answer a mistyped switch and `--help` without a build, and take the pictures of four games of a project
  at the same time, each its own. The test that `sack add shot` prints must keep a picture, also when somebody runs it from inside of `game`.

- `sack run --inspect` must make a copy that compiles, and in that copy, where the engine measures, the tests of
  `engine/inspect` must find out which system changed what.

The named parts run side by side, in a folder that is removed afterwards. Needs `blood` on PATH.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def sack(program, folder, *args):
    """The exit code of a `sack` command, and all that it prints."""
    run = subprocess.run([program, *args], cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", env={**os.environ, "BLOODSACK": ROOT})
    return run.returncode, run.stdout


def planted(program, tmp):
    """Every marked line is named, and no other."""
    folder = f"{tmp}/planted"
    shutil.copytree(f"{ROOT}/engine/sack", f"{folder}/engine/sack", ignore=shutil.ignore_patterns("*_tests.blood"))
    shutil.copy(f"{ROOT}/package.lock", folder)
    pin = re.search(r'toolchain: "(.*?)"', read(f"{ROOT}/workspace.blood")).group(1)
    want = {}
    for package, name in (("leaks", "games"), ("mill", "mill"), ("module", "module")):
        text = read(f"{ROOT}/tools/core/impure/{name}.blood")
        games, tests = text[: text.index('test "')], text[text.index('test "'):]
        os.makedirs(f"{folder}/{package}")
        write(f"{folder}/{package}/{name}.blood", games)
        write(f"{folder}/{package}/{name}_tests.blood", f"namespace {package}\n\n{tests}")
        write(f"{folder}/{package}/package.blood", f'Package {{\n    name: "{package}"\n    caps: []\n    deps: [Dep {{ name: "sack" }}]\n}}\n')
        for at, line in enumerate(games.split("\n")):
            if mark := re.search(r"// (leak|forgotten)(?:: (.*))?$", line):
                want[f"{package}/{name}.blood:{at + 1}"] = mark.group(2) or "Two runs with the same input can differ"
    write(f"{folder}/workspace.blood", f'Workspace {{\n    toolchain: "{pin}"\n    members: ["engine/*", "leaks", "mill", "module"]\n}}\n')
    code, out = sack(program, folder, "check", "--quick", "leaks", "mill", "module")
    named = {m.group(1): m.group(2) for m in re.finditer(r"^(\w+/\w+\.blood:\d+): (.*)$", out, re.M)}
    if code != 1 or set(named) != set(want) or any(want[at] not in named[at] for at in want) or f"sack: {len(want)} things to correct" not in out:
        return [f"the marked lines are {sorted(want)}, and `sack check` ended with {code} and said:\n{out}"]
    print(f"prove: `sack check` named all {len(want)} planted lines, and nothing else")
    return []


def new_game(program, tmp):
    """A new game passes without a note. Then five mistakes are made in it, three of them at once, and the
    answer to each must have the text beside it."""
    code, out = sack(program, tmp, "new", "stars")
    if code != 0:
        return [f"`sack new` ended with {code}:\n{out}"]
    folder = f"{tmp}/stars"
    wrong = [f"a new game has no {name}" for name in ("docs/guide.md", "docs/api.md") if not os.path.exists(f"{folder}/{name}")]
    topics = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../docs/guide"))
    for at, _, names in os.walk(topics):
        for name in names:
            source = os.path.join(at, name)
            page = "docs/guide/" + os.path.relpath(source, topics).replace(os.sep, "/")
            if not os.path.isfile(f"{folder}/{page}") or open(source, "rb").read() != open(f"{folder}/{page}", "rb").read():
                wrong.append(f"a new game has no identical copy of {page}")
    code, out = sack(program, folder, "check")
    if code != 0 or "ok: all is well" not in out or "note:" in out:
        return wrong + [f"`sack check` must pass on a new game without a note. It ended with {code}:\n{out}"]
    game, tests = read(f"{folder}/game/game.blood"), read(f"{folder}/game/game_tests.blood")
    # A line that a package reports is no failure of its own. `sack.try_game` finds it, and all of them are shown.
    three = game + """
@derive(System)
fn haunt(mut problems: sack.Problems) {
    for i in 0..5 { problems.note("ghosts", "number $i was refused, because it is not alive. Give it a body, or take it off the list of ghosts") }
}
"""
    for old, new in (("rng.range(-8.0, -5.0)", "rng.range(-8.0, -5.0) + (std.perf.now_ns() % 9).to_f32()"),
                     ("        System_for_draw_basket(w, mut cx)\n", "        System_for_haunt(w, mut cx)\n"), ("score.caught += 1\n", "score.caught += 2\n")):
        if old not in game:
            wrong.append(f"the new game has no `{old.strip()}` any more, so this script needs another place for its mistake")
        three = three.replace(old, new)
    rounds = [
        ([], three, tests, [
            "tests failed. The lines above say which",
            "`stars.drop_stars` calls `std.perf.now_ns`, which reads a clock",
            "Write `System_for_draw_basket(w, mut cx)` in `draw`, or delete the system",
            "ghosts: number 4 was refused",
            "sack: 3 things to correct"]),
        ([], game + "\nfn broken() -> u64 { true }\n", tests, ["game/game.blood:", "the compiler refuses the code above"]),
        (["--quick"], game, "namespace stars\n\ntest \"nothing\" { assert true }\n", [
            "Add `test \"World holds together\" { assert sack.try_game<World>() == \"\" }` to a file such as game/game_tests.blood"]),
    ]
    for args, its_game, its_tests, want in rounds:
        write(f"{folder}/game/game.blood", its_game)
        write(f"{folder}/game/game_tests.blood", its_tests)
        code, out = sack(program, folder, "check", *args)
        for text in want:
            if code != 1 or text not in out:
                wrong.append(f"`sack check` must fail and say: {text}\nIt ended with {code}:\n{out}")
    # A camera that looks elsewhere is no mistake that a test finds, and the check says that nobody sees the game.
    aim = "cx.window.pause_unfocused = true\n"
    if game.count(aim) != 1:
        return wrong + [f"the new game has no `{aim.strip()}` any more, so this script needs another place to turn the camera away"]
    write(f"{folder}/game/game.blood", game.replace(aim, aim + "        cx.camera.target = math.Vec2.new(9000.0, 0.0)\n"))
    write(f"{folder}/game/game_tests.blood", tests)
    code, out = sack(program, folder, "check")
    if code != 0 or "note: in `World` nothing shows. The game draws" not in out or "units around (9000, 0), and the first thing is at (" not in out:
        wrong.append(f"`sack check` must say that nothing of a game shows whose camera looks elsewhere. It ended with {code}:\n{out}")
    if not wrong:
        print("prove: a new game passes `sack check`, and five mistakes in it are answered")
    return wrong


def in_3d(program, tmp):
    """The small game in 3D is in order from the first minute, and plays."""
    os.makedirs(f"{tmp}/deep")
    code, out = sack(program, f"{tmp}/deep", "new", "--3d", "stars")
    folder = f"{tmp}/deep/stars"
    if code != 0 or "sack.Transform3" not in read(f"{folder}/game/game.blood"):
        return [f"`sack new --3d` must make a game in 3D. It ended with {code}:\n{out}"]
    code, out = sack(program, folder, "check")
    if code != 0 or "ok: all is well" not in out or "note:" in out:
        return [f"`sack check` must pass on a new game in 3D without a note. It ended with {code}:\n{out}"]
    # It has no file, and git keeps no empty folder. So whoever clones the game has no `assets`.
    os.rmdir(f"{folder}/assets")
    code, out = sack(program, folder, "check")
    if code != 0 or "ok: all is well" not in out or "note:" in out:
        return [f"`sack check` must pass on a new game in 3D that came out of git, without the folder `assets`. It ended with {code}:\n{out}"]
    code, out = sack(program, folder, "profile", "--frames", "60")
    if code != 0 or "stars.drop_stars in fixed_update" not in out:
        return [f"`sack profile` must measure the new game in 3D. It ended with {code}:\n{out}"]
    # A picture without a window: of a game that is played, twice the same, and with its menus.
    pictures = []
    for name in ("one", "two"):
        code, out = sack(program, folder, "shot", "--replay", "play.txt", "--at", "2", "--png", f"{name}.png")
        if code != 0 or f"{name}.png: 1280 by 720 pixels, 2.0 seconds after the start" not in out or "not drawn" in out:
            return [f"`sack shot` must save a picture of the new game in 3D that lacks nothing. It ended with {code}:\n{out}"]
        with open(f"{folder}/{name}.png", "rb") as f:
            pictures.append(f.read())
    if pictures[0] != pictures[1] or not pictures[0].startswith(b"\x89PNG"):
        return ["two pictures of the same moment must have the same bytes"]
    code, out = sack(program, folder, "shot", "--pgn", "x.png")
    if code != 2 or "there is no switch `--pgn`" not in out:
        return [f"`sack shot --pgn` must end with 2 and name the switch. It ended with {code}:\n{out}"]
    # A game that calls `phys3.step` has called all there is, and one that has the part and calls nothing hears of it.
    sack(program, folder, "add", "phys3")
    game = read(f"{folder}/game/game.blood")
    field, move = "    pub score: Score = Score {}\n", "        sack.move3(mut cx, mut w.transform, w.velocity)\n"
    if game.count(field) != 1 or game.count(move) != 1:
        return ["the new game in 3D has another world, so this script needs another place for its physics"]
    game = game.replace(field, field + "    pub phys: phys3.Part = phys3.Part {}\n")
    for text, told in ((game.replace(move, move + "        phys3.step(mut w.phys, mut w.transform, mut cx)\n"), False), (game, True)):
        write(f"{folder}/game/game.blood", text)
        code, out = sack(program, folder, "check", "--quick")
        if code != 0 or ("note: no hook of game calls `phys3." in out) != told:
            return [f"`sack check` must {'say that no hook calls' if told else 'not speak of'} the systems of phys3 here. It ended with {code}:\n{out}"]
    print("prove: a new game in 3D passes `sack check`, is measured, has its picture taken, and only a forgotten package has a note")
    return []


def first_hour(program, tmp):
    """The guide's three edits work in each starter, and the actual movement recording proves the speed."""
    guide = read(f"{ROOT}/docs/guide.md")
    suns = re.findall(r"```text\n(scene\.(?:shape|model).*?)\n```", guide, re.S)
    if len(suns) != 2:
        return ["the first page must show one complete sun expression for each starter"]
    for deep in (False, True):
        name = "first_deep" if deep else "first_flat"
        code, out = sack(program, tmp, "new", name, *(["--3d"] if deep else []))
        if code:
            return [f"the first-page project could not be made:\n{out}"]
        folder = f"{tmp}/{name}"
        source = read(f"{folder}/game/game.blood")
        draws = "draws3" if deep else "draws2"
        distance = "1.75" if deep else "4.0"
        sun = """
        let .Some(sun) = t.scene.draws3.find({ d => d.color == sack.Color.YELLOW }) else { assert false; return }
        let .Some(pixel) = t.scene.pixel_of(sun.pos) else { assert false; return }
        assert pixel.x > 0.0 && pixel.x < t.scene.camera.view.x * 0.5
        assert pixel.y > 0.0 && pixel.y < t.scene.camera.view.y * 0.5
""" if deep else "assert t.scene.draws2.any({ d => d.color == sack.Color.YELLOW && d.pos.x < 0.0 && d.pos.y > 0.0 })"
        replay = 'let t = sack.replay<World>(sack.Recording.parse(std.sys.Fs.read_text("move.txt")?)?, headless.files()?)?'
        checks = f"""
namespace {name}
test "first page movement stops halfway before the edge" {{
    provide {{ std.sys.Host }} {{
        {replay}
        let who = t.world.basket.first() ?? {{ assert false; return }}
        assert t.world.transform.get(who) is .Some(at) && (at.pos.x - {distance}).abs() < 0.01
    }}
}}
test "first page colour belongs to the player" {{
    provide {{ std.sys.Host }} {{
        {replay}
        assert t.scene.{draws}.any({{ d => d.color == sack.Color.ORANGE }})
    }}
}}
test "first page sun stays in the upper left" {{
    provide {{ std.sys.Host }} {{
        {replay}
        {sun}
    }}
}}
"""
        write(f"{folder}/game/first_page_tests.blood", checks)
        command = ["blood", "test", "game/first_page_tests.blood", "--show-output"]
        before = subprocess.run(command, cwd=folder, capture_output=True, text=True, encoding="utf-8")
        if before.returncode == 0 or "failed=3" not in before.stdout + before.stderr:
            return [f"all three first-page tests must detect the unedited {name} starter:\n{before.stdout}{before.stderr}"]
        colour = "sack.Color.rgb(0.2, 0.5, 1.0)" if deep else "sack.Color.rgb(0.45, 0.75, 1.0)"
        speed = "scale(7.0)" if deep else "* 15.5"
        slower = "scale(3.5)" if deep else "* 8.0"
        anchor = "scene.sky.ground = sack.Color.rgb(0.04, 0.05, 0.12)" if deep else "scene.background = sack.Color.rgb(0.04, 0.05, 0.12)"
        if any(source.count(old) != 1 for old in (colour, speed, anchor)):
            return [f"the first page no longer matches the {name} starter"]
        changed = source.replace(colour, "sack.Color.ORANGE").replace(speed, slower).replace(anchor, anchor + "\n    " + suns[deep])
        write(f"{folder}/game/game.blood", changed)
        after = subprocess.run(command, cwd=folder, capture_output=True, text=True, encoding="utf-8")
        if after.returncode:
            return [f"the three documented {name} edits must pass their movement, colour and sun tests:\n{after.stdout}{after.stderr}"]
    print("prove: all three guide edits fail before and pass after, in 2D and 3D; move.txt proves the speeds")
    return []


def pictures(program, tmp):
    """Four games of a project have their pictures taken at once, each its own, and a test keeps one."""
    os.makedirs(f"{tmp}/pictured")
    _, out = sack(program, f"{tmp}/pictured", "new", "stars")
    folder = f"{tmp}/pictured/stars"
    # Whoever asks or mistypes does not wait for a build.
    code, out = sack(program, folder, "shot", "--siez", "640x360")
    if code != 2 or "there is no switch `--siez`" not in out:
        return [f"`sack shot --siez` must end with 2 and name the switch. It ended with {code}:\n{out}"]
    code, out = sack(program, folder, "shot", "--help")
    known = re.findall(r"^\| `(--\w+)", read(f"{ROOT}/tools/sack/README.md").split("## What does it look like?")[1].split("## ")[0], re.M)
    if code != 0 or len(known) < 5 or any(f"  {switch} " not in out for switch in known):
        return [f"`sack shot --help` must list the switches of the README, {known}. It ended with {code}:\n{out}"]
    if os.path.exists(f"{folder}/build"):
        return ["`sack shot --help` and a mistyped switch must not build anything"]
    # Three more games with a night of another colour each. One has another form of `main` and another asset folder too.
    names = ["stars", "moons", "suns", "dust"]
    shutil.copytree(f"{folder}/assets", f"{folder}/art")
    game, manifest = read(f"{folder}/game/game.blood"), read(f"{folder}/game/package.blood")
    call = 'platform.play_with<World>("stars", platform.DesktopOptions {}) { w => screen.show(w.front.ui) }'
    night = "scene.background = sack.Color.rgb(0.04, 0.05, 0.12)"
    if game.count(call) != 1 or game.count(night) != 1:
        return [f"the new game has no `{call}` or no `{night}` any more, so this script needs other places for its games"]
    for i, name in enumerate(names[1:]):
        os.makedirs(f"{folder}/{name}")
        text = game.replace(night, night.replace("0.04", f"0.{i + 2}")).replace("namespace stars", f"namespace {name}").replace("drop_stars", f"drop_{name}")
        if name == "moons":
            text = text.replace(call, 'platform.play_with("moons", platform.DesktopOptions { assets: "art" }, { w: World => screen.show(w.front.ui) })')
        write(f"{folder}/{name}/game.blood", text)
        write(f"{folder}/{name}/package.blood", manifest.replace('"stars', f'"{name}'))
    members = read(f"{folder}/workspace.blood")
    write(f"{folder}/workspace.blood", members.replace('"game"', '"game", "moons", "suns", "dust"'))

    def taken(name, file):
        code, out = sack(program, folder, "shot", *([] if name == "stars" else [name]), "--replay", "play.txt", "--png", file)
        if code != 0 or any(word in out for word in ("not drawn", "no menus", "a guess", "pink", "nothing shows")):
            return f"it ended with {code}:\n{out}".encode()
        with open(f"{folder}/{file}", "rb") as f:
            return f.read()

    # All at once, and then one after the other, when nobody can be in the way.
    with ThreadPoolExecutor(4) as pool:
        together = list(pool.map(lambda name: taken(name, f"{name}-together.png"), names))
    alone = [taken(name, f"{name}-alone.png") for name in names]
    for name, one, other in zip(names, together, alone):
        for picture in (one, other):
            if not picture.startswith(b"\x89PNG"):
                return [f"`sack shot` must save a picture of `{name}` with its menus and its files, also beside three others. {picture.decode(errors='replace')}"]
        if one != other:
            return [f"`sack shot` of `{name}` beside three other games saved another picture than it does alone{', that of `' + names[alone.index(one)] + '`' if one in alone else ''}"]
    if len(set(alone)) != 4:
        return ["the four games must look different, or this proof says nothing"]
    with ThreadPoolExecutor(4) as pool:
        designs = list(pool.map(lambda name: sack(program, folder, "design", "game" if name == "stars" else name), names))
    for name, (code, out) in zip(names, designs):
        if code != 0 or f"`drop_{name}`" not in out or any(f"`drop_{other}`" in out for other in names if other != name):
            return [f"`sack design` of `{name}` beside three other games must describe that game. It ended with {code}:\n{out}"]
    # Somebody does what `sack add` says: the lines between the text, without the two spaces before each.
    code, out = sack(program, folder, "add", "shot")
    manifest = read(f"{folder}/game/package.blood")
    if code != 0 or "for its tests" not in out or 'name: "shot"' not in manifest.split("test_deps")[1]:
        return [f"`sack add shot` must name it in `test_deps`. It ended with {code}:\n{out}\n{manifest}"]
    lines = [line[2:] for line in out.split("\n") if line.startswith("  ")]
    write(f"{folder}/game/look_tests.blood", "namespace stars\n\n" + "\n".join(lines) + "\n")
    kept = f"{folder}/game/shots/play.png"
    for place, passes in ((folder, False), (folder, True), (f"{folder}/game", True)):
        run = subprocess.run(["blood", "test", "-k", "looks as it did"], cwd=place, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
        if (run.returncode == 0) != passes or not os.path.exists(kept) or os.path.exists(f"{folder}/game/game") or (not passes and "is new, because there was none" not in run.stdout):
            return [f"the test that `sack add shot` prints must {'pass' if passes else 'fail once'} in {place}. It ended with {run.returncode}:\n{run.stdout[-3000:]}"]
    print("prove: four games at once have their own pictures, and a test keeps one, from whichever folder it is run")
    return []


def second_game(program, tmp):
    """A package with two games, one of which keeps its pages to itself: nobody hears of a file that they did not write."""
    os.makedirs(f"{tmp}/twins")
    sack(program, f"{tmp}/twins", "new", "stars")
    folder = f"{tmp}/twins/stars"
    game, tests = read(f"{folder}/game/game.blood"), read(f"{folder}/game/game_tests.blood")
    if game.count("    pub front: ") != 1:
        return ["the new game has its pages elsewhere, so this script needs another place for `priv`"]
    game = game.replace("    pub front: ", "    priv front: ")
    write(f"{folder}/game/game.blood", game)
    code, out = sack(program, folder, "shot", "--replay", "play.txt")
    if code != 0 or "not drawn: the menus, because the program that draws does not build with `w.front.ui`" not in out or "rejected" in out:
        return [f"`sack shot` must save a picture without the menus when their field is `priv`, and say so. It ended with {code}:\n{out}"]
    write(f"{folder}/game/cave.blood", "namespace stars\n\n@derive(sack.World)\npub struct Cave { pub ids: sack.Entities = sack.Entities.new() }\n\nimpl sack.Game for Cave { fn start(mut cx: sack.Ctx) -> Cave { Cave {} } }\n")
    write(f"{folder}/game/game_tests.blood", tests + '\ntest "the cave holds together" { assert sack.try_game<Cave>() == "" }\n')
    code, out = sack(program, folder, "check")
    if code != 0 or "ok: all is well" not in out or "rejected" in out or "nobody looked" in out:
        return [f"`sack check` must look at both games of a package. It ended with {code}:\n{out}"]
    # What `headless.files` has to say about a folder that is not there reaches whoever runs the test.
    write(f"{folder}/game/lost_tests.blood", 'namespace stars\n\ntest "a wrong folder" { let _ = provide { std.sys.Host } { headless.files("asets")? } }\n')
    run = subprocess.run(["blood", "test", "-k", "a wrong folder"], cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    if run.returncode == 0 or "could not read the folder `asets`: there is no such folder" not in run.stdout:
        return [f"a test that names a wrong folder must fail and say why. It ended with {run.returncode}:\n{run.stdout[-2000:]}"]
    print("prove: two games of one package, and one that keeps its pages to itself, are checked without a word about other files")
    return []


def player(program, tmp):
    """The game plays itself, from the lines that `sack play` prints to the run that a test can keep."""
    os.makedirs(f"{tmp}/played")
    _, out = sack(program, f"{tmp}/played", "new", "stars")
    folder = f"{tmp}/played/stars"
    code, out = sack(program, folder, "play")
    if code != 1 or "sack add play" not in out or "game/playable.blood" not in out or "  impl play.Playable for World {" not in out:
        return [f"`sack play` must print the lines to write in a new game. It ended with {code}:\n{out}"]
    # Somebody does what it says: the command, and the lines without the two spaces before each.
    lines = [line[2:] for line in out.split("\n") if line.startswith("  ")]
    lines.remove("sack add play")
    text = "\n".join(lines) + "\n"
    code, out = sack(program, folder, "add", "play")
    if code != 0:
        return [f"`sack add play` ended with {code}:\n{out}"]
    write(f"{folder}/game/playable.blood", text)
    code, out = sack(program, folder, "play", "--steps", "2000", "--seeds", "1")
    if code != 1 or "Nobody won in 2," not in out or "See it with: sack run --replay play/stars-farthest.txt" not in out:
        return [f"the printed lines must work as they are, and nobody wins with `false`. `sack play` ended with {code}:\n{out}"]
    if "-> bool { false }" not in text:
        return ["`sack play` prints other lines, so this script needs another place for what winning is"]
    write(f"{folder}/game/playable.blood", text.replace("{ false }", "{ w.score.caught >= 5 }"))
    code, out = sack(program, folder, "play")
    won = f"{folder}/play/stars.txt"
    if code != 0 or "Won after " not in out or "See it with: sack run --replay play/stars.txt" not in out or not os.path.exists(won):
        return [f"`sack play` must win the new game. It ended with {code}:\n{out}"]
    code, out = sack(program, folder, "play")
    if code != 0 or "The run in play/stars.txt still wins" not in out:
        return [f"the second time `sack play` must play the run that won. It ended with {code}:\n{out}"]
    # A test keeps the run. The game says to whoever breaks it that nobody can win any more.
    write(f"{folder}/game/kept_tests.blood", 'namespace stars\n\nconst RUN: str = r#"' + read(won) + """"#

test "five stars can still be caught" {
    let files: Map<str, Vec<u8>> = Map.new()
    provide { std.sys.Host } { files.insert(STAR.path.clone(), std.sys.Fs.read("assets/${STAR.path}")?) }
    assert play.finish<World>(files: files, old: RUN, seeds: 0).text() == ""
}
""")
    code, out = sack(program, folder, "check")
    if code != 0 or "ok: 5 tests pass" not in out or "ok: all is well" not in out:
        return [f"a game that keeps its run must be in order, and `sack check` ended with {code}:\n{out}"]
    game = read(f"{folder}/game/game.blood")
    if game.count("abs() < 2.0") != 1:
        return ["the new game catches its stars in another way, so this script needs another place for its fault"]
    write(f"{folder}/game/game.blood", game.replace("abs() < 2.0", "abs() < 0.0"))
    code, out = sack(program, folder, "play", "--steps", "20000", "--seeds", "2")
    if code != 1 or not out.count("The old run does not win any more.") == 1 or "Nobody won in " not in out:
        return [f"without a star to catch `sack play` must say what stopped it. It ended with {code}:\n{out}"]
    print("prove: `sack play` prints lines that work, wins the new game, and says when nobody can win any more")
    return []


PACKAGE = 'Package {\n    name: "NAME"\n    version: "0.1.0"\n    caps: []\n    deps: [DEPS]\n}\n'

# Two systems in a package of the game's own. Nobody calls the second.
FOES = """namespace foes

@derive(sack.Component)
pub struct Foe { pub left: u64 = 3 }

@derive(sack.Unbound)
pub fn chase(mut foe: sack.Store<Foe>) { sack.each(mut foe) { _, mut f => f.left = path.further(f.left) } }

@derive(sack.Unbound)
pub fn never(mut foe: sack.Store<Foe>) { sack.each(mut foe) { _, mut f => f.left += 2 } }
"""


def split_game(program, tmp):
    """A game that is made of packages of its own is checked and measured as a whole."""
    os.makedirs(f"{tmp}/split")
    _, out = sack(program, f"{tmp}/split", "new", "stars")
    folder = f"{tmp}/split/stars"
    dep = '    deps: [Dep { name: "sack" }'
    manifest, game = read(f"{folder}/game/package.blood"), read(f"{folder}/game/game.blood")
    members = '    members: ["game", "engine/*", "tools/*"]'
    first, hook = "    pub ids: sack.Entities = sack.Entities.new()\n", "    fn fixed_update(mut w: World, mut cx: sack.Ctx) {\n"
    workspace = read(f"{folder}/workspace.blood")
    for text, what in ((manifest.replace("\n", " "), 'Dep { name: "sack" }'), (workspace, members), (game, first), (game, hook)):
        if what not in text:
            return [f"the new game has no `{what.strip()}` any more, so this script needs another place for its packages"]
    for path, name, deps, text in (("foes", "foes", 'Dep { name: "sack" }, Dep {\n        name: "path"\n    }', FOES), ("editor", "editor", 'Dep { name: "sack" }', "namespace editor\n"),
                                   ("mods/ai/ways/path", "path", 'Dep { name: "sack" }', "namespace path\n\npub fn further(n: u64) -> u64 { n + 1 }\n")):
        os.makedirs(f"{folder}/{path}")
        write(f"{folder}/{path}/package.blood", PACKAGE.replace("NAME", name).replace("DEPS", deps))
        write(f"{folder}/{path}/{name}.blood", text)
    write(f"{folder}/workspace.blood", workspace.replace(members, '    members: [\n        "game", // The game itself.\n        "foes", "editor", "mods/**",\n        "engine/*", "tools/*"\n    ]'))
    write(f"{folder}/game/package.blood", manifest.replace('Dep { name: "sack" }', 'Dep { name: "sack" }, Dep { name: "foes" }', 1))
    write(f"{folder}/game/game.blood", game.replace(first, first + "    pub foe: sack.Store<foes.Foe> = sack.Store.new()\n").replace(hook, hook + "        foes.Unbound_for_chase(mut cx.run, mut w.foe)\n"))
    wrong = []
    line = 1 + FOES.split("\n").index("pub fn never(mut foe: sack.Store<Foe>) { sack.each(mut foe) { _, mut f => f.left += 2 } }")
    code, out = sack(program, folder, "check", "--quick")
    if code != 1 or f"foes/foes.blood:{line}: no hook calls the system `foes.never`" not in out or "sack: one thing to correct" not in out:
        wrong.append(f"`foes.never` in line {line} is called by nobody, and `sack check` ended with {code} and said:\n{out}")
    write(f"{folder}/foes/foes.blood", FOES[: FOES.index("@derive(sack.Unbound)\npub fn never")].replace("path.further(f.left)", "path.further(f.left) + std.perf.now_ns() % 2"))
    code, out = sack(program, folder, "check", "--quick")
    if code != 1 or "foes/foes.blood:7: `foes.chase` calls `std.perf.now_ns`, which reads a clock" not in out:
        wrong.append(f"`foes.chase` reads a clock, and `sack check` ended with {code} and said:\n{out}")
    write(f"{folder}/foes/foes.blood", FOES[: FOES.index("@derive(sack.Unbound)\npub fn never")])
    # Its only test has the type on the left. The time of the game goes on when somebody presses Play. A test has no files, so a
    # page before the title and one after it say so, and each of the three wants its Enter.
    write(f"{folder}/game/game_tests.blood", 'namespace stars\n\ntest "it runs" {\n    let t: sack.Sim<World> = sack.headless()\n    t.step(5)\n    let before = t.cx.time.tick\n    for _ in 0..3 { t.tap(.Enter); t.step(9) }\n    assert t.cx.time.tick > before\n}\n')
    code, out = sack(program, folder, "check")
    if code != 0 or "ok: all is well" not in out or "ok: `World` depends on the seed" not in out:
        wrong.append(f"the split game is in order, and `sack check` ended with {code} and said:\n{out}")
    # `--quick` runs the tests that play the game, and one of them fails.
    write(f"{folder}/game/game_tests.blood", 'namespace stars\n\ntest "it runs" {\n    let t: sack.Sim<World> = sack.headless()\n    t.step(5)\n    let before = t.cx.time.tick\n    for _ in 0..3 { t.tap(.Enter); t.step(9) }\n    assert t.cx.time.tick == before\n}\n')
    code, out = sack(program, folder, "check", "--quick")
    if code != 1 or "1 test failed" not in out or "all is well" in out:
        wrong.append(f"a test that plays the game fails, and `sack check --quick` ended with {code} and said:\n{out}")
    code, out = sack(program, folder, "profile", "--frames", "60", "--profile", "costs.txt")
    if code != 0 or "foes.chase in fixed_update, foes/foes.blood:7" not in out or not os.path.exists(f"{folder}/costs.txt"):
        wrong.append(f"`sack profile` must measure the split game and write costs.txt. It ended with {code}:\n{out}")
    if not wrong:
        print("prove: a game that is split into packages is checked and measured as a whole")
    return wrong


# A package with one system.
IDLE = """namespace NAME

@derive(sack.Unbound)
pub fn idle(mut time: sack.Time) { time.paused = false }
"""
PLAIN = 'Package {\n    name: "NAME"\n    caps: []\n    deps: [Dep { name: "sack" }]\n}\n'

# How a game names a package that lies in mods/foes, how that package writes its own manifest, and its name.
WAYS = {
    "with its source": ('Dep { name: "NAME", source: .Workspace }', PLAIN, "foes"),
    "with room before the colons": ('Dep { name : "NAME" }', 'Package { name : "NAME", caps : [], deps : [Dep { name : "sack" }] }\n', "foes"),
    "over several lines": ('Dep {\n            name: "NAME"\n        }', 'Package {\n    deps: [\n        Dep {\n            name: "sack"\n        }\n    ]\n    name: "NAME"\n}\n', "foes"),
    "by its folder": ('Dep { name: "foes", source: .Path { path: "../mods/foes" } }', PLAIN, "enemies"),
}

# The manifest of a game in every form of its list that somebody has thought of. `HEAD` is a package with its name.
HEAD = 'Package {\n    name: "stars"\n'
LISTS = {
    "all on one line": 'Package { name: "stars", deps: [Dep { name: "sack" }] }\n',
    "room before the colons": HEAD + '    deps : [Dep { name : "sack" }]\n}\n',
    "no room at all": HEAD + '    deps:[Dep{name:"sack"}]\n}\n',
    "the list on the next line": HEAD + '    deps:\n        [Dep { name: "sack" }]\n}\n',
    "the name on the next line": HEAD + '    deps: [Dep { name:\n "sack" }]\n}\n',
    "an entry over several lines": HEAD + '    deps: [\n        Dep {\n            name: "sack"\n            caps: []\n        }\n    ]\n}\n',
    "its source": HEAD + '    deps: [Dep { name: "sack", source: .Workspace }]\n}\n',
    "a comma at the end": HEAD + '    deps: [Dep { name: "sack" },]\n}\n',
    "a comma with room": HEAD + '    deps: [ Dep { name: "sack" } , ]\n}\n',
    "a comma on a line of its own": HEAD + '    deps: [\n        Dep { name: "sack" }\n        ,\n    ]\n}\n',
    "commas at the ends of lines": HEAD + '    deps: [\n        Dep { name: "sack" },\n    ]\n}\n',
    "the bracket behind the last": HEAD + '    deps: [\n        Dep { name: "gpu" }\n        Dep { name: "sack" }]\n}\n',
    "the first behind the bracket": HEAD + '    deps: [Dep { name: "gpu" },\n        Dep { name: "sack" }\n    ]\n}\n',
    "two on a line": HEAD + '    deps: [\n        Dep { name: "gpu" }, Dep { name: "sack" }\n    ]\n}\n',
    "empty lines": HEAD + '    deps: [\n\n        Dep { name: "sack" }\n\n    ]\n}\n',
    "comments with brackets": HEAD + '    deps: [ // what it needs, [ and "\n        Dep { name: "sack" } // the last ] } "\n        // Dep { name: "old" }\n    ]\n}\n',
    "a comment behind the list": HEAD + '    deps: [Dep { name: "sack" }] // Dep { name: "replay" }\n}\n',
    "tabs": HEAD + '\tdeps: [\n\t\tDep { name: "sack" }\n\t]\n}\n',
    "the ends of lines of Windows": (HEAD + '    deps: [\n        Dep { name: "sack" }\n    ]\n}\n').replace("\n", "\r\n"),
    "one line with the end of Windows": (HEAD + '    deps: [Dep { name: "sack" }]\n}\n').replace("\n", "\r\n"),
    "the list before the name": 'Package {\n    deps: [\n        Dep {\n            name: "sack"\n        }\n    ]\n    name: "stars"\n}\n',
    "the long name of a Dep": HEAD + '    deps: [pkg.Dep { name: "sack" }]\n}\n',
    "nothing in it": HEAD + "    deps: []\n}\n",
    "nothing in its lines": HEAD + "    deps: [\n    ]\n}\n",
    "only a comment": HEAD + "    deps: [\n        // nothing yet\n    ]\n}\n",
    "a comment behind its bracket": HEAD + "    deps: [ // nothing yet\n    ]\n}\n",
    "no list": HEAD + "}\n",
    "a list in a text": HEAD + '    windows: Windows { product: "x \\" deps: [" }\n    deps: [Dep { name: "sack" }]\n}\n',
    "brackets in its comment": "/// A { [ thing.\n" + HEAD + '    deps: [Dep { name: "sack" }]\n}\n',
    "test_deps first": HEAD + '    test_deps: [Dep { name: "gpu" }]\n    deps: [Dep { name: "sack" }]\n}\n',
    "two without a comma": HEAD + '    deps: [Dep { name: "gpu" } Dep { name: "sack" }]\n}\n',
}


def manifests(program, tmp):
    """Blood reads a manifest in many forms, and every command has to see the same packages in it."""
    os.makedirs(f"{tmp}/manifests")
    base = f"{tmp}/manifests/stars"
    _, out = sack(program, f"{tmp}/manifests", "new", "stars")
    first, members, hook = '        Dep { name: "sack" }\n', 'members: ["game", "engine/*", "tools/*"]', "    fn fixed_update(mut w: World, mut cx: sack.Ctx) {\n"
    for path, what in (("game/package.blood", first), ("workspace.blood", members), ("game/game.blood", hook)):
        if what not in read(f"{base}/{path}"):
            return [f"the new game has no `{what.strip()}` any more, so this script needs another place for its packages:\n{out}"]

    def package(folder, path, name, manifest=PLAIN):
        os.makedirs(f"{folder}/{path}", exist_ok=True)
        write(f"{folder}/{path}/package.blood", manifest.replace("NAME", name))
        write(f"{folder}/{path}/{name}.blood", IDLE.replace("NAME", name))

    def change(path, old, new):
        write(path, read(path).replace(old, new, 1))

    def blood_reads(folder, *words):
        run = subprocess.run(["blood", *words], cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
        return "" if run.returncode == 0 else run.stdout[:600]

    def one_way(way):
        dep, manifest, name = WAYS[way]
        folder, wrong = f"{tmp}/manifests/{name}{len(way)}", []
        shutil.copytree(base, folder)
        change(f"{folder}/workspace.blood", members, 'members : ["game", "mods/**", "engine/*", "tools/*"]')
        package(folder, "mods/foes", name, manifest)
        # It lies inside of the other one, and the game does not use it.
        package(folder, "mods/foes/minds", "minds")
        change(f"{folder}/game/package.blood", first, f'        {dep.replace("NAME", name)}\n{first}')
        code, out = sack(program, folder, "check", "--quick")
        if code != 1 or f"no hook calls the system `{name}.idle`" not in out or "minds" in out or "sack: one thing to correct" not in out:
            wrong.append(f"a package that is named {way}: `sack check` must find its system that nobody calls, and nothing else. It ended with {code}:\n{out}")
        change(f"{folder}/game/game.blood", hook, f"{hook}        {name}.Unbound_for_idle(mut cx.run, mut cx.time)\n")
        code, out = sack(program, folder, "check", "--quick")
        if code != 0 or "ok: a hook calls every system, 5 systems in all" not in out or "ok: all is well" not in out:
            wrong.append(f"a package that is named {way}: the game is in order, and `sack check` ended with {code}:\n{out}")
        code, out = sack(program, folder, "profile", "--frames", "30")
        if code != 0 or f"{name}.idle" not in out:
            wrong.append(f"a package that is named {way}: `sack profile` must measure its system. It ended with {code}:\n{out}")
        if "NAME" in dep:
            _, out = sack(program, folder, "add", "replay")
            change(f"{folder}/game/package.blood", 'Dep { name: "replay" }', dep.replace("NAME", "replay"))
            before = read(f"{folder}/game/package.blood")
            code, out = sack(program, folder, "add", "replay")
            refused = blood_reads(folder, "check")
            if code != 3 or "is already in this project" not in out or read(f"{folder}/game/package.blood") != before or refused:
                wrong.append(f"a package that is named {way}: `sack add` must see that it is there. It ended with {code}:\n{out}{refused}")
        return wrong

    def inside():
        """Both the package and the one in its folder are used, and one system is forgotten."""
        folder = f"{tmp}/manifests/inside"
        shutil.copytree(base, folder)
        change(f"{folder}/workspace.blood", members, 'members: ["game", "mods/**", "engine/*", "tools/*"]')
        package(folder, "mods/foes", "foes")
        package(folder, "mods/foes/minds", "minds")
        change(f"{folder}/game/package.blood", first, f'        Dep {{ name: "foes" }}\n        Dep {{ name: "minds" }}\n{first}')
        change(f"{folder}/game/game.blood", hook, f"{hook}        foes.Unbound_for_idle(mut cx.run, mut cx.time)\n")
        code, out = sack(program, folder, "check", "--quick")
        if code != 1 or out.count("`minds.idle`") != 1 or "sack: one thing to correct" not in out:
            return [f"a package inside of the folder of another one: its system is to be named once. `sack check` ended with {code}:\n{out}"]
        return []

    def lists():
        """`sack add` writes into a list so that Blood finds the package there, or leaves the file alone and says what to write."""
        folder, wrong, left = f"{tmp}/manifests/lists", [], []
        shutil.copytree(base, folder)
        sack(program, folder, "add", "replay")
        path = f"{folder}/game/package.blood"
        for form, text in LISTS.items():
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            good = blood_reads(folder, "pkg", "info", "stars") == ""
            code, out = sack(program, folder, "add", "replay")
            with open(path, encoding="utf-8", newline="") as f:
                after = f.read()
            if not good:
                if code == 0 or after != text:
                    wrong.append(f"a list with {form}: Blood refuses it, so `sack add` must not touch it. It ended with {code}:\n{out}{after}")
                continue
            info = subprocess.run(["blood", "pkg", "info", "stars", "--json"], cwd=folder, stdout=subprocess.PIPE, text=True, encoding="utf-8").stdout
            if after == text:
                left.append(form)
                if code != 0 or 'Dep { name: "replay" }' not in out:
                    wrong.append(f"a list with {form}: `sack add` must say what to write. It ended with {code}:\n{out}")
            elif code != 0 or '"replay"' not in info or after.count('Dep { name: "replay" }') != 1 + text.count('// Dep { name: "replay" }'):
                wrong.append(f"a list with {form}: Blood must find what `sack add` wrote. It ended with {code}:\n{out}{info}{after}")
        if left != ["no list"]:
            wrong.append(f"`sack add` can write into every list that is there, and it left these alone: {left}")
        return wrong

    def everything():
        """One pattern names all packages, so a copy of the project must not lie where Blood looks for them."""
        folder, wrong = f"{tmp}/manifests/everything", []
        shutil.copytree(base, folder)
        change(f"{folder}/workspace.blood", members, 'members: ["**"]')
        for words in (["check"], ["design"], ["profile", "--frames", "30"], ["check"]):
            code, out = sack(program, folder, *words)
            refused = blood_reads(folder, "check")
            if code != 0 or refused:
                return [f"with `members: [\"**\"]` a project must stay in order after `sack {' '.join(words)}`, which ended with {code}:\n{out}{refused}"]
        # Every package of the engine, with all that it needs.
        for name in sorted(os.listdir(f"{ROOT}/engine")):
            if not os.path.exists(f"{ROOT}/engine/{name}/package.blood"):
                continue
            code, out = sack(program, folder, "add", name)
            refused = blood_reads(folder, "pkg", "info", name)
            if code not in (0, 3) or refused:
                wrong.append(f"`sack add {name}` must bring all that it needs. It ended with {code}:\n{out}{refused}")
        refused = blood_reads(folder, "check")
        if refused:
            wrong.append(f"with every package of the engine the project must compile:\n{refused}")
        return wrong

    with ThreadPoolExecutor(4) as pool:
        jobs = [pool.submit(everything), pool.submit(inside), pool.submit(lists)] + [pool.submit(one_way, way) for way in WAYS]
        wrong = [w for job in jobs for w in job.result()]
    if not wrong:
        print(f"prove: {len(WAYS)} ways to name a package, one inside of another, {len(LISTS)} forms of a list and every package of the engine are seen as Blood sees them")
    return wrong


# The first game in the comment of engine/assets, with the test that every game has.
POSTER = """namespace posters

const CLICK: sack.Sound = sack.Sound { path: "Catch.wav" }

@derive(sack.World)
pub struct World {
    pub ids: sack.Entities = sack.Entities.new()
    pub store: assets.Assets
    pub picture: assets.Handle<assets.ColorTexture>
}

impl sack.Game for World {
    fn start(mut cx: sack.Ctx) -> World {
        let store = assets.Assets.new()
        let picture = store.load<assets.ColorTexture>("star.png")
        cx.audio.play(CLICK)
        World { store, picture }
    }
    fn update(mut w: World, mut cx: sack.Ctx) { w.store.exchange(mut cx) }
    fn draw(w: World, mut cx: sack.Ctx) {
        let .Some(texture) = w.store.get(w.picture) else { return }
        cx.scene.shape(sack.Shape2.rect(math.Vec2.ZERO, texture.mips[0].w.to_f32(), texture.mips[0].h.to_f32()))
    }
}

pub fn main() -> u8 needs { platform.Computer } { provide { platform.Native } { platform.play<World>("posters") } }
"""


def newcomer(program, tmp):
    """The first steps, as four people took them who had only the guide."""
    wrong = []
    os.makedirs(f"{tmp}/first")
    folder = f"{tmp}/first/posters"
    bare = {k: v for k, v in os.environ.items() if k != "BLOODSACK"}
    # Somebody stands in the root of the repository, and nothing says where the engine is.
    run = subprocess.run([program, "new", folder], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", env=bare)
    if run.returncode != 0:
        return [f"`sack new` in the root of the repository ended with {run.returncode}:\n{run.stdout}"]
    run = subprocess.run([program, "new", "x"], cwd=f"{tmp}/first", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", env=bare)
    if run.returncode != 4 or "engine/sack/package.blood and package.lock" not in run.stdout:
        wrong.append(f"far from the repository `sack new` must say what it looked for. It ended with {run.returncode}:\n{run.stdout}")
    # `render` is in every project, and the manifest does not name it. `phys2` is in neither.
    for package in ("render", "phys2"):
        code, out = sack(program, folder, "add", package)
        if code != 0 or f"The first lines of engine/{package}/package.blood" not in out or f'Dep {{ name: "{package}" }}' not in read(f"{folder}/game/package.blood"):
            wrong.append(f"`sack add {package}` must name it in the manifest. It ended with {code}:\n{out}")
    # Somebody has put a sound there. Its name in the game has another letter.
    write(f"{folder}/assets/catch.wav", "a sound")
    # Several at once, and none of them when one is misspelled.
    code, out = sack(program, folder, "add", "nav", "nowhere")
    if code != 2 or "the engine has no package `nowhere`" not in out or os.path.exists(f"{folder}/engine/nav"):
        wrong.append(f"`sack add nav nowhere` must copy nothing and say which one is not there. It ended with {code}:\n{out}")
    code, out = sack(program, folder, "add", "nav", "render", "fx")
    named = read(f"{folder}/game/package.blood")
    if code != 0 or "engine/render is already in this project" not in out or any(f'Dep {{ name: "{p}" }}' not in named for p in ("nav", "fx")):
        wrong.append(f"`sack add nav render fx` must bring what is not there yet. It ended with {code}:\n{out}")
    write(f"{folder}/game/game.blood", POSTER)
    write(f"{folder}/game/game_tests.blood", 'namespace posters\n\ntest "World holds together" { assert sack.try_game<World>() == "" }\n')
    line = 1 + POSTER.split("\n").index('const CLICK: sack.Sound = sack.Sound { path: "Catch.wav" }')
    code, out = sack(program, folder, "check", "--quick")
    if code != 1 or f"game/game.blood:{line}: a `sack.Sound` names `Catch.wav`" not in out or "The file there is `catch.wav`" not in out or "sack: one thing to correct" not in out:
        wrong.append(f"`sack check` must name the file that is not there, and nothing else. It ended with {code}:\n{out}")
    write(f"{folder}/game/game.blood", POSTER.replace("Catch.wav", "catch.wav"))
    code, out = sack(program, folder, "check")
    if code != 0 or "ok: all is well" not in out:
        wrong.append(f"a game that loads its assets is in order, and `sack check` ended with {code}:\n{out}")
    write(f"{folder}/game/game.blood", POSTER.replace("catch.wav", "catch.wav").replace("w.store.exchange", "System_for_look(w, mut cx); w.store.exchange") + """
@deriver(sack.derive_wired)
pub trait System { fn run(mut w: World, mut cx: sack.Ctx) }

@derive(System)
fn look(input: sack.Input) {}
""")
    code, out = sack(program, folder, "design")
    if code != 0 or "look" not in out or "Input" not in out:
        wrong.append(f"`sack design` must print the systems on every system. It ended with {code}:\n{out}")
    code, out = sack(program, folder, "run", "--help")
    if code != 0 or "--offscreen" not in out or "--frames" not in out:
        wrong.append(f"`sack run --help` must list the switches without starting the game. It ended with {code}:\n{out[:1500]}")
    if sys.platform.startswith("linux"):
        code, out = sack(program, folder, "run", "--offscreen", "--frames", "2")
        has_sdl = os.path.isfile(f"{folder}/engine/platform/vendor/sdl3/linux-static/lib/libSDL3.a")
        if (has_sdl and code != 0) or (not has_sdl and (code != 4 or "build-sdl.sh" not in out)):
            wrong.append(f"`sack run --offscreen --frames 2` must run with SDL, or name build-sdl.sh when SDL is missing. It ended with {code}:\n{out[:1500]}")
    if not wrong:
        print("prove: the first steps of a newcomer work, and a file that is not there is named")
    return wrong


# `brood` and `ponder` do the same work, and `ponder` three times as much. `hoard` asks for memory 1,001 times.
# It is one piece of code for both, because the compiler would build a faster loop for one of them.
SLOW = """
@inline(never)
fn count_to(n: u64, start: u64) -> u64 {
    let x = start + 1
    for i in 0..n { x = (x * 1103515245 + i) % 2147483648 }
    x
}

@derive(System)
fn brood(mut score: Score) { if count_to(100000, score.caught) == 7 { score.missed += 1 } }

@derive(System)
fn ponder(mut score: Score) { if count_to(300000, score.caught) == 7 { score.missed += 1 } }

@derive(System)
fn hoard(mut score: Score) {
    let all: Vec<Vec<u64>> = Vec.with_capacity(1000)
    for i in 0..1000u64 { all.push([i, i]) }
    if all.len() == 7 { score.missed += 1 }
}

@derive(System)
fn scribble(mut debug: sack.Debug, score: Score) {
    debug.text("caught ${score.caught}", math.Vec2.ZERO, seconds: 1.0)
    debug.circle(math.Vec2.ZERO, 5.0)
}
"""


def profiler(program, tmp):
    """`sack profile` blames the right systems, counts their memory, and changes nothing."""
    os.makedirs(f"{tmp}/profiled")
    code, out = sack(program, f"{tmp}/profiled", "new", "stars")
    folder = f"{tmp}/profiled/stars"
    before = read(f"{folder}/game/game.blood")
    calls = "        System_for_steer(mut w, mut cx)\n"
    game = before.replace(calls, calls + "".join(f"        System_for_{s}(mut w, mut cx)\n" for s in ("brood", "ponder", "hoard")) + "        System_for_scribble(w, mut cx)\n") + SLOW
    # A system may run before the first hook does.
    begin = "    w.new_baskets.add(BasketKind {})\n"
    game = game.replace(begin, begin + "    System_for_hoard(mut w, mut cx)\n")
    # The work that threads share has a row of its own.
    step = "    fn fixed_update(mut w: World, mut cx: sack.Ctx) {\n"
    game = game.replace(step, "    fn heavy_update(mut w: World, mut cx: sack.Ctx, heavy: (mut World) -> ()) { heavy(mut w) }\n" + step)
    if game.count("System_for_hoard") != 2 or "fn heavy_update" not in game:
        return ["the new game has another `start` or `fixed_update`, so this script needs other places for its slow systems"]
    write(f"{folder}/game/game.blood", game)
    costs = read(f"{folder}/engine/sack/costs.blood")
    run = ["--frames", "600", "--seed", "5"]
    code, out = sack(program, folder, "profile", *run, "--dump", "measured.json")
    if code != 0:
        return [f"`sack profile` ended with {code}:\n{out}"]
    wrong = []
    rows = re.findall(r"^ +[\d.]+ +\d+ %.*  (\S+) in (\w+), (\S+):(\d+)$", out, re.M)
    lines = game.split("\n")
    want = [("stars.ponder", "fn ponder"), ("stars.brood", "fn brood")]
    for (name, start), row in zip(want, rows):
        if row[0] != name or row[2] != "game/game.blood" or not lines[int(row[3]) - 1].startswith(start):
            wrong.append(f"the table must have {name} here, and has {row}:\n{out}")
    heavy = next(i + 1 for i, line in enumerate(lines) if "fn heavy_update" in line)
    if f"  `heavy` in `heavy_update`, on one thread, game/game.blood:{heavy}\n" not in out:
        wrong.append(f"the table must have a row for `heavy`, which line {heavy} calls:\n{out}")
    numbers = [line.split("\t") for line in read(f"{folder}/build/stars-profile.txt").split("\n")]
    systems = {n[1]: [int(x) for x in n[3:]] for n in numbers if n[0] == "system" and n[1]}
    whole = next(int(n[2]) for n in numbers if n[0] == "run")
    runs, _, _, _, allocs, _ = systems["stars.hoard"]
    if allocs != runs * 1001:
        wrong.append(f"`hoard` asks for memory 1,001 times in each of its {runs} runs, and the profiler counted {allocs}")
    # The least time of each, because other programs only ever add to a time.
    ratio = systems["stars.ponder"][3] / systems["stars.brood"][3]
    if not 2.9 < ratio < 3.1:
        wrong.append(f"`ponder` does three times the work of `brood`, and the profiler says {ratio:.2f} times")
    # The line of a hook has its systems in it. `update` also builds the pages. The other hooks of this game do nothing
    # else, so the rest is the profiler's.
    own = {}
    for n in numbers:
        if n[0] == "system":
            own[n[2]] = own.get(n[2], 0) + (-int(n[7]) if n[1] else int(n[7]))
    if len(own) != 4 or any(n for hook, n in own.items() if hook != "update"):
        wrong.append(f"only `update` of this game asks for memory outside of its systems, and the profiler counted {own}, so it counts its own")
    if sum(s[1] for s in systems.values()) > whole:
        wrong.append("the systems took more time than the whole frames")
    if read(f"{folder}/engine/sack/costs.blood") != costs or "= false // sack profile" not in costs:
        wrong.append("`sack profile` changed the engine of the project")
    # The same program without the clock. This one draws for debugging, and the other has no code for that.
    write(f"{folder}/build/.profile/stars/engine/sack/costs.blood", costs)
    write(f"{folder}/build/.profile/stars/engine/sack/debug.blood", read(f"{folder}/engine/sack/debug.blood"))
    build = subprocess.run(["blood", "build", "sack_probe.main", "--release", "-o", "../../plain.exe"], cwd=f"{folder}/build/.profile/stars",
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    plain = [f"{folder}/build/plain.exe", *run, "--random"]
    if build.returncode != 0 or subprocess.run([*plain, "--dump", "plain.json"], cwd=folder).returncode != 0:
        return wrong + [f"the program without the clock does not run:\n{build.stdout}"]
    if read(f"{folder}/measured.json") != read(f"{folder}/plain.json") or len(read(f"{folder}/plain.json")) < 200:
        wrong.append("a run with the profiler and without debug drawing must end in the same state as one the other way round")
    for name, there in (("stars-profile.exe" if os.name == "nt" else "stars-profile", False), ("plain.exe", True)):
        with open(f"{folder}/build/{name}", "rb") as f:
            if (b"debug marks at once" in f.read()) != there:
                wrong.append(f"build/{name} must {'have' if there else 'not have'} code that draws for debugging")
    told = subprocess.run([*plain, "--profile", "x.txt"], cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    if told.returncode != 1 or "`sack profile` makes one that does" not in told.stdout:
        wrong.append(f"a program without the clock must refuse `--profile`, and said:\n{told.stdout}")
    for args, exit_code, text in ((["--frams", "9"], 2, "there is no switch `--frams`"), (["nowhere"], 3, "there is no package in `nowhere`")):
        code, out = sack(program, folder, "profile", *args)
        if code != exit_code or text not in out:
            wrong.append(f"`sack profile {' '.join(args)}` must end with {exit_code} and say: {text}\nIt ended with {code}:\n{out}")
    if not wrong:
        print(f"prove: `sack profile` blames the planted systems (3 times the work reads as {ratio:.2f}), counts memory exactly, and changes no bit of the run")
    return wrong


def hand_builder(program, tmp):
    """The testing page's hand selects, places, turns, sizes, reviews and saves without coordinates."""
    page = read(f"{ROOT}/docs/guide/testing.md").split("### Build a level with a hand file", 1)[1]
    source = re.search(r"<!-- program: hand_builder -->\s*```blood\n(.*?)\n```", page, re.S).group(1)
    source += "\n" + re.search(r"<!-- window: hand_builder -->\s*```blood\n(.*?)\n```", page, re.S).group(1)
    hand = re.search(r"```text\n(sack recording 1.*?)\n```", page, re.S).group(1)
    code, out = sack(program, tmp, "new", "workshop", "--3d")
    if code:
        return [out]
    folder = f"{tmp}/workshop"
    code, out = sack(program, folder, "add", "worlds")
    if code:
        return [out]
    source = source.replace("namespace guide.hand_builder", "namespace workshop")
    # Starter tests belong to its old game; this example supplies its own test.
    os.remove(f"{folder}/game/game_tests.blood")
    write(f"{folder}/game/game.blood", source)
    before = "Crate first { at: [-2, 0, 0] } // stays\n"
    write(f"{folder}/assets/props.level", before)
    write(f"{folder}/build-hand.txt", hand + "\n")
    code, out = sack(program, folder, "run", "--inspect", "--offscreen", "--hand", "build-hand.txt", "--record", "game-run.txt")
    if code:
        return [f"the guide's hand failed:\n{out}"]
    after = read(f"{folder}/assets/props.level")
    if not after.startswith(before) or "scale: 1.15" not in after or not re.search(r"at: \[2(?:\.0)?, 0(?:\.0)?, 0(?:\.0)?\]", after):
        return [f"the hand did not preserve the old crate and save the new pose:\n{after}\n{out}"]
    if any(word in read(f"{folder}/game-run.txt") for word in ('press "', 'fill "', 'inspect.hand.parse')):
        return ["widget commands escaped into the game recording"]
    # A missing name must fail at the hand's own line, using the same executable.
    write(f"{folder}/bad-hand.txt", 'sack recording 1\npress "Missing control"\n')
    executable = f"{folder}/build/workshop-inspect.exe" if os.name == "nt" else f"{folder}/build/workshop-inspect"
    run = subprocess.run([executable, "--offscreen", "--hand", "bad-hand.txt"], cwd=folder,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    if run.returncode == 0 or "line 2:" not in run.stdout or "Available widgets:" not in run.stdout:
        return [f"missing control did not refuse clearly:\n{run.stdout}"]
    print("prove: the complete guide hand selects, places, turns, sizes, reviews and saves; missing labels refuse; game recording has no widget commands")
    return []


def inspector(program, tmp):
    """The copy with the inspector compiles, and there it knows who changed what."""
    os.makedirs(f"{tmp}/looked")
    code, out = sack(program, f"{tmp}/looked", "new", "stars")
    folder = f"{tmp}/looked/stars"
    code, both = sack(program, folder, "run", "--inspect", "--profile")
    if code != 2 or "go one at a time" not in both:
        return [f"`sack run --inspect --profile` must end with 2. It ended with {code}:\n{both}"]
    # Keep one optimized inspector build and offscreen run in CI too.
    code, out = sack(program, folder, "run", "--inspect", "--offscreen", "--frames", "2")
    if code != 0:
        return [f"the release inspector did not build and run (exit {code}):\n{out}"]
    copy = f"{folder}/build/.inspect/stars"
    if not os.path.exists(f"{copy}/engine/platform/begin.blood"):
        return [f"`sack run --inspect` made no copy:\n{out}"]
    # A game's copy has no packages that only tests need, so the tests that use them stay out.
    extra = re.findall(r'name: "(\w+)"', read(f"{ROOT}/engine/inspect/package.blood").split("test_deps:")[1].split("]")[0])
    for name in os.listdir(f"{ROOT}/engine/inspect"):
        if name.endswith("_tests.blood") and not any(f"{package}." in read(f"{ROOT}/engine/inspect/{name}") for package in extra):
            shutil.copy(f"{ROOT}/engine/inspect/{name}", f"{copy}/engine/inspect/{name}")
    for args in (["check"], ["test", "engine/inspect"], ["test", "engine/fx/editing_live_tests.blood"]):
        run = subprocess.run(["blood", *args], cwd=copy, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
        if run.returncode != 0:
            return [f"`blood {' '.join(args)}` fails in the copy with the inspector:\n{run.stdout[:3000]}"]
    if "inspect.run_with_files<G>" not in read(f"{copy}/engine/platform/begin.blood") or "inspect" in read(f"{folder}/engine/platform/package.blood"):
        return ["the inspector must be in the copy, and not in the project"]
    print("prove: the inspector copy compiles, and inspector and live-effect tests pass")
    return []


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if sys.argv[1:] in (["-h"], ["--help"]) else 2)
    program = os.path.abspath(sys.argv[1])
    parts = [f for f in (planted, new_game, in_3d, first_hour, hand_builder, pictures, second_game, player, split_game, manifests, newcomer, profiler, inspector) if not sys.argv[2:] or f.__name__ in sys.argv[2:]]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, ThreadPoolExecutor(11) as pool:
        wrong = [w for part in pool.map(lambda f: f(program, tmp), parts) for w in part]
    for w in wrong:
        print(f"prove: {w}")
    sys.exit(1 if wrong else 0)


main()
