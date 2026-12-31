"""Plants one fault at a time in a copy of the asset packages, and says whether their tests notice.

usage: python3 examples/asset_check/planted.py [--rules] [--only TEXT] [--jobs N]. Run it from the workspace root.

Each row of FAULTS is a mistake that somebody could make: what it is, the file, the right text and the wrong
one. The right text must be in the file exactly once, so a row that has gone stale is told. The tests that count
are those of the packages themselves. They run once without any fault first, and must all pass. The exit code is 1
when a fault went unnoticed. `--rules` plants only the faults that the lives of `rules_tests.blood` have to find alone.
"""
import glob, os, re, shutil, signal, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

A, P, J, B = "engine/assets/", "engine/png/png.blood", "engine/jpeg/jpeg.blood", "engine/bc/"
SUITES = ["engine/assets", "engine/bc", "engine/png", "engine/jpeg"]
# The same without the lives, which take minutes. A fault of FAULTS has to be found by a small test.
SMALL = [p.replace(os.sep, "/") for p in sorted(glob.glob("engine/assets/*_tests.blood")) if not p.endswith("rules_tests.blood")] + SUITES[1:]
FAULTS = [
    # Pictures and their smaller sizes
    ("even sRGB mips are half as bright again", A + "texture.blood", "to_srgb(t, light * 0.25)", "to_srgb(t, light * 0.5)"),
    ("uneven sRGB mips are averaged as bytes", A + "texture.blood", "let value = if srgb { t.linear[d[at + c].to_u64()] } else { d[at + c].to_f32() }", "let value = if srgb { t.linear[d[at + c].to_u64()].sqrt() } else { d[at + c].to_f32() }"),
    ("an odd size gives a mip one pixel too wide", A + "texture.blood", "        let w = std.num.max(mips[last].w / 2, 1)\n", "        let w = std.num.max((mips[last].w + 1) / 2, 1)\n"),
    ("green and blue are swapped in small sRGB mips", A + "texture.blood", "        for c in 0..3 {\n            let light", "        for c in [0u64, 2, 1] {\n            let light"),
    ("numbers in a picture are averaged as colours", A + "loader.blood", "grow_chain(mut l.mips, l.kind == .Color, t)", "grow_chain(mut l.mips, true, t)"),
    ("clear pixels tint their neighbours", A + "texture.blood", "if a > 0.0 { seen[c] / a } else { plain[c] }", "plain[c]"),
    ("the weights of an odd size are mirrored", A + "texture.blood", "weight: [(n - i).to_f32() / all, n.to_f32() / all, (i + 1).to_f32() / all]", "weight: [(i + 1).to_f32() / all, n.to_f32() / all, (n - i).to_f32() / all]"),
    # Models
    ("a normal map is read as colours", A + "link.blood", "        mark_use(x.normal_map, mut data)\n", "        mark_use(x.normal_map, mut color)\n"),
    ("a glow map is read as numbers", A + "link.blood", "        mark_use(x.emissive_map, mut color)\n", "        mark_use(x.emissive_map, mut data)\n"),
    ("a clip loses its last key", A + "gltf.blood", "        tracks.push(Track { node: c.node,", "        if times.len() > 1 && c.curve != .Cubic {\n            times.truncate(times.len() - 1)\n            values.truncate(times.len() * width.to_u64())\n        }\n        tracks.push(Track { node: c.node,"),
    ("a clip is as long as its last track", A + "gltf.blood", "if times[times.len() - 1] > duration { duration = times[times.len() - 1] }", "duration = times[times.len() - 1]"),
    ("an index past 65,535 wraps round", A + "gltf.blood", "        .U32 | .F32 => std.bytes.load_u32_le(d, at),\n", "        .U32 | .F32 => std.bytes.load_u32_le(d, at) & 0xFFFF,\n"),
    ("the small form stores indices past 65,535 in 16 bits", A + "small.blood", "indices: s.positions.len() < 65535", "indices: s.positions.len() < 70000"),
    ("a bind matrix is read by rows", A + "gltf.blood", "math.Vec4.new(n[m], n[m + 1], n[m + 2], n[m + 3])", "math.Vec4.new(n[m], n[m + 4], n[m + 8], n[m + 12])"),
    ("whole numbers are a 256th and not a 255th", A + "gltf.blood", "d[at].to_f32() / 255.0", "d[at].to_f32() / 256.0"),
    ("the side of a tangent is turned round", A + "gltf.blood", "along.extend(if t.w < 0.0 { -1.0 } else { 1.0 })", "along.extend(if t.w < 0.0 { 1.0 } else { -1.0 })"),
    ("texture coordinates turn the wrong way", A + "gltf_schema.blood", "math.Vec2.new(s.offset.x + c * x - n * y, s.offset.y + n * x + c * y)", "math.Vec2.new(s.offset.x + c * x + n * y, s.offset.y - n * x + c * y)"),
    ("wrapping across and down are swapped", A + "gltf_schema.blood", 'get_whole(n, "wrapT", place)', 'get_whole(n, "wrapS", place)'),
    ("a fifth influence replaces the largest one", A + "gltf.blood", "if w[q] < w[to] { to = q }", "if w[q] > w[to] { to = q }"),
    ("interleaved vertices are read as if packed", A + "gltf_schema.blood", "let stride = if v.stride == 0 { size } else { v.stride }", "let stride = size"),
    ("a model without a material factor is not metal", A + "gltf_schema.blood", 'm.metallic = get_number(p, "metallicFactor", here)? ?? 1.0', 'm.metallic = get_number(p, "metallicFactor", here)? ?? 0.0'),
    # Packed pictures
    ("red and green of a normal map are swapped", B + "one.blood", "            out.push_u64_le(pack_one(b, 0))\n            out.push_u64_le(pack_one(b, 1))\n", "            out.push_u64_le(pack_one(b, 1))\n            out.push_u64_le(pack_one(b, 0))\n"),
    ("a mask is packed from green", A + "texture.blood", ".Bc4 => bc.encode_bc4(m.rgba, m.w, m.h)", ".Bc4 => bc.encode_bc4(m.rgba, m.w, m.h, 1)"),
    ("light loses its brightest half", A + "texture.blood", "std.num.min(x, 65504.0)", "std.num.min(x, 1.0)"),
    # Sounds
    ("silence of 8 bits is 127", A + "sound.blood", "d[at].to_i32() - 128", "d[at].to_i32() - 127"),
    ("24 bits lose their lowest byte", A + "sound.blood", "3 => std.bytes.load_i24_le(d, at),", "3 => std.bytes.load_i24_le(d, at) >> 8 << 8,"),
    ("a baked sound is a little too quiet", A + "bake.blood", ").to_f32() / 32768.0)", ").to_f32() / 32769.0)"),
    # The store
    ("the last piece of a picture is not marked", A + "upload.blood", "                    sent.last = false\n", ""),
    ("a list is left out of a finished game", A + "link.blood", "        else if e.list is .Some(x) { out.push(File { path, bytes: std.bytes.of_str(x.text) }) }\n", ""),
    ("a manifest passes over what a material needs", A + "manifest.blood", "                needs.push(shipped_path(x.path, x.kind))\n", "                if gains_by_baking(x.kind) { needs.push(shipped_path(x.path, x.kind)) }\n"),
    ("a hash that is remembered counts more than the disk", A + "load.blood", "        if a.seen.get_cloned(f.path) is .Some(s) && s.frame + SEEN_FOR > a.frame && s.hash == f.hash {\n", "        if a.seen.get_cloned(f.path) is .Some(s) && s.frame + SEEN_FOR > a.frame && s.hash != f.hash { return fall_back(mut a, at, \"is old\") }\n        if a.seen.get_cloned(f.path) is .Some(s) && s.hash == f.hash {\n"),
    ("what a job takes is counted twice when it needs more", A + "room.blood", "    let j = share_of(a.entries[at]).room\n", "    let j = a.entries[at].job.room\n"),
    ("a second try has less room than the first one needed", A + "room.blood", "    let n = if sure { a.entries[at].need } else { n }\n", ""),
    ("an old picture of a model that failed says nothing", A + "load.blood", "            a.entries[i].why = .Some(\"is in `${a.entries[at].path}`, which failed: $why\")\n", "            if !has_value(a.entries[i]) { a.entries[i].why = .Some(why.clone()) }\n"),
    ("a file that is back as it was is not read", A + "load.blood", "        a.entries[at].files = own_files(a.entries[at])\n        a.entries[at].sources = []\n", ""),
    ("a saved game keeps an old picture that nobody needed", A + "store.blood", "was[i] & 1 != 0 && needed[i] && here is", "was[i] & 1 != 0 && here is"),
    ("a picture is not looked for when its model has failed and nobody needs that", A + "store.blood", "a.entries[k.to_u64()].why.is_some() && is_needed(a, k.to_u64()) {", "a.entries[k.to_u64()].why.is_some() {"),
    ("a store waits for a later step after it went back", A + "store.blood", "    if tick != a.tick {\n", "    if tick > a.tick {\n"),
    ("what is loaded ahead and has no room is missing", A + "store.blood", ".Waiting => if may_come(a, at) { .Some(\"\") } else { .None }", ".Waiting => if may_come(a, at) { .Some(\"\") } else { .Some(\"has no room\") }"),
    ("a picture is left out for a model that is not in the list", A + "store.blood", "lack_of(a, k.to_u64()).is_some() { continue }", "!has_value(a.entries[k.to_u64()]) { continue }"),
    ("watch: a file that somebody is still writing is loaded at once", A + "store.blood", "        if hash == look.now {\n            note_again", "        if hash != look.now {\n            note_again"),
    ("watch: a file that goes on changing counts as written", A + "store.blood", "        if hash == look.now {\n            note_again", "        if look.now != 0 {\n            note_again"),
    ("watch: a file that is being written holds up the others", A + "store.blood", "        if a.looks.count({ l => l.now == 0 }) >= LOOKS * 4 { break }\n", "        if a.looks.len() >= LOOKS { break }\n"),
    ("watch: a file that cannot be read counts as a changed one", A + "store.blood", "        if hash == 0 || !a.is_behind(look.path, hash) { continue }", "        if !a.is_behind(look.path, hash) { continue }"),
    ("watch: a store does not hear that its program watches", A + "store.blood", "    if a.watch || files.is_watched() {", "    if a.watch {"),
    ("the skins of a model are taken for the first one", A + "types.blood", "    let list = b.skins[skin.to_u64()]\n", "    let list = b.skins[0]\n"),
    ("a joint that was bound in two poses gets one row", A + "types.blood", " && same_place(is, want) { return k.to_u32() }", " { return k.to_u32() }"),
    ("a hidden mesh is put at its place of no size", A + "types.blood", "place: if back.is_some() { places[i] } else { math.Mat4.IDENTITY }", "place: places[i]"),
    ("a model without its pictures asks for them", A + "link.blood", "    if a.entries[at].bare {\n", "    if false {\n"),
    ("a model never gets the pictures that it was loaded without", A + "store.blood", "        if !is_idle(a, at) { ask(mut a, at) }\n    }\n    a.entries[at].used", "    }\n    a.entries[at].used"),
    ("watch: two stores that watch take the answers from each other", A + "store.blood", "if a.round.is_empty() && a.frame >= a.next_round {", "if a.round.is_empty() {"),
    ("watch: a file is loaded again for ever because of an asset that made way", A + "store.blood", "has_value(e) || own_state(a, at) is .Failed { .. } || e.wanted && !may_come(a, at)", "true"),
    ("watch: a picture that waits for room has its model loaded for ever", A + "store.blood", "    a.entries[at].sources = []\n    a.entries[at].why = .None\n    a.entries[at].instead = .None\n    a.entries[at].refused = 0\n", "    a.entries[at].why = .None\n    a.entries[at].instead = .None\n    a.entries[at].refused = 0\n"),
    ("watch: a text that was read in the middle is not named", A + "store.blood", "        if l.now > 1 && a.frame < l.since + SOON {", "        if l.now > 2 && a.frame < l.since + SOON {"),
    ("watch: a text that was read in the middle is named for ever", A + "store.blood", "        if l.now > 1 && a.frame < l.since + SOON {", "        if l.now > 1 {"),
    ("watch: a store that loads does not look", A + "store.blood", "    a.looks = still\n", "    a.looks = still\n    if a.waiting() > 0 { return }\n"),
    ("watch: a store that trusts baked files loads one again for ever", A + "store.blood", "    if e.job.number != 0 || a.trust_baked && e.baked { return [] }\n", "    if e.job.number != 0 { return [] }\n"),
    ("watch: a file that waits for room is not looked at", A + "store.blood", "own_state(a, at) is .Failed { .. } || e.wanted && !may_come(a, at) {", "own_state(a, at) is .Failed { .. } {"),
    ("one large file says that all are large", A + "room.blood", "if count > 0 { sum / count }", "if count > 0 { sum }"),
    ("room that is on its way goes to somebody else", A + "room.blood", "make_room(mut a, at, n + promised, mut pool)", "make_room(mut a, at, n, mut pool)"),
    # Readers that work in steps
    ("a PNG row starts its second filter one byte early", P, "        1 => for i in left..len {", "        1 => for i in (left + 1)..len {"),
    ("a JPEG takes blue for red", J, "let (cb, cr) = (blue[x].to_i32() - 128, red[x].to_i32() - 128)", "let (cb, cr) = (red[x].to_i32() - 128, blue[x].to_i32() - 128)"),
]

S, R, L, U = A + "store.blood", A + "room.blood", A + "plan.blood", A + "upload.blood"
# Faults that the reviews found in the store, and others of their kind. The lives in `rules_tests.blood` have to find each
# of them, without the help of any other test.
RULES = [
    ("a saved game remembers the size of what is not there", S, '    @sack.Saved(skip: "a restore counts what is here")\n    size: u64 = 0\n', "    size: u64 = 0\n"),
    ("a quick renderer makes room sooner", L, "    let left = a.copy_step\n", "    let left = if a.parcels.is_empty() { a.copy_step * 4 } else { a.copy_step }\n"),
    ("what finds no room holds up what is behind it", R, "                most = n - std.num.min(n, short)\n", "                if n > 0 { return }\n                most = n - std.num.min(n, short)\n"),
    ("more is evicted while room is on its way", R, "    let left = all - comes_free(a)\n", "    let left = all\n"),
    ("packed pictures count as they lie in their file", A + "loader.blood", "holds_blocks(l.bytes, l.kind) { 6 } else { 2 })", "holds_blocks(l.bytes, l.kind) { 2 } else { 2 })"),
    ("pieces that the renderer still holds go with their picture", L, "    if !p.lent {\n", "    if p.number > 0 {\n"),
    ("a model that lost its shapes stays on the card", L, "        a.entries[at].card = 0\n        say_freed(mut a, at)\n", "        a.entries[at].card = 0\n"),
    ("a load that nobody needs keeps its room", R, "e.size + e.card + e.arriving + e.job.room }", "e.size + e.card + e.arriving }"),
    ("the numbers of versions go back in a restore", S, "    old.count = a.count\n", ""),
    ("an asset that was too large is marked as failed", R, "        drop_job(mut a, at)\n        return false\n", "        drop_job(mut a, at)\n        if n > a.limit { fail_load(mut a, at, too_large(a.entries[at].kind, n, a.limit)) }\n        return false\n"),
    ("a new file has the need of the old one", S, "        a.entries[at].need = 0\n        // What nobody", "        // What nobody"),
    ("a loading screen waits for what cannot come", S, "    !(e.stuck && a.ruled == .Some(a.limit)) && !is_too_large(a, at)\n", "    !is_too_large(a, at)\n"),
    ("a slow renderer is told to free what it has just copied", L, "std.num.max(read, a.entries[at].given_in)", "read"),
    ("an asset that comes back at once is freed all the same", U, "        let _ = try a.freed.remove(k)\n", ""),
    ("a file is asked for although nobody needs it any more", R, " if a.entries[w.entry.to_u64()].job.number == w.job]", "]"),
    ("a job that needs more than it got goes on", R, "(n > a.limit || make_room(mut a, at, n - std.num.min(n, j), mut Option<Vec<u64>>.None) != .Now)", "n > a.limit"),
    ("a lowered limit counts for new assets alone", R, "    shrink(mut a)\n", ""),
    ("the store forgets what is on the card", R, "card: e.card + e.arriving, room", "card: 0, room"),
    ("an asset may go while a frame still reads it", R, "a.entries[at].touched + std.num.max(a.in_flight, 1) > a.frame + 1 }", "a.entries[at].touched + 1 > a.frame + 1 }"),
    ("a picture that was replaced leaves the card at once", L, "        if a.entries[at].card > 0 { a.fading.push((a.entries[at].card, frame + a.in_flight)) }\n", ""),
    ("an evicted model keeps the pictures of its old version", S, "    set_needs(mut a, at, [])\n", ""),
    ("a file of unknown size is never tried behind a large one", R, "                if probes { continue }\n", "                if probes || most < n { continue }\n"),
    ("a changed file is not read again after a restore", S, "now.source != then.source || now.wanted || now.why.is_some()", "now.source != then.source"),
    ("a picture inside a model does not hear of a new file", S, " && file_of_entry(e) != path", ""),
    ("the pictures of a model get room before the model is counted", A + "link.blood", "    a.entries[at].size = size_of(a.entries[at])\n    drop_job(mut a, at)\n    if a.track_uploads { list_uploads(mut a, at) }\n    note_most(mut a)\n    match a.entries[at].kind {\n        .Model => link_images(mut a, at),\n", "    drop_job(mut a, at)\n    if a.entries[at].kind == .Model { link_images(mut a, at) }\n    a.entries[at].size = size_of(a.entries[at])\n    if a.track_uploads { list_uploads(mut a, at) }\n    note_most(mut a)\n    match a.entries[at].kind {\n"),
    # From the third review
    ("the store can load nothing at all", A + "load.blood", "    a.entries[at].files = own_files(a.entries[at])\n    a.entries[at].baked =", "    a.entries[at].files = own_files(a.entries[at])\n    if a.frame < 1_000_000_000 { return fail_load(mut a, at, \"it does not load today\") }\n    a.entries[at].baked ="),
    ("no text can be loaded", A + "loader.blood", "        .Text => { l.text = .Some(read_text(bytes)?) },\n", "        .Text => { fail bad(\"\", \"is a text\") },\n"),
    ("each picture in a model reads the file by itself", S, "priv fn brought_by(a: Assets, at: u64) -> Option<u64> {\n", "priv fn brought_by(a: Assets, at: u64) -> Option<u64> {\n    if a.frame < 1_000_000_000 { return .None }\n"),
    ("what nobody asks for is reported", S, "        let told = lines.any({ x => x.is_some() }) && is_told(a, i)\n", "        let told = lines.any({ x => x.is_some() })\n"),
    ("a picture that nobody needs is read again after a change", S, "if is_needed(a, at) { ask(mut a, at) } else { drop_value(mut a, at) }", "ask(mut a, at)"),
    ("a picture that was taken out of a model goes on being read", A + "link.blood", "(m.1 >= lies_here.len() || !lies_here[m.1]) { drop_value(mut a, i) }", "(m.1 >= lies_here.len() || !lies_here[m.1]) { a.entries[i].since = 0 }"),
    ("all files of unknown size are asked for at once", R, "a.entries[at].need == 0 && unknown >= unknown_at_once(a.limit)", "a.entries[at].need == 0 && unknown >= 1000"),
    ("bytes need three times their size", A + "loader.blood", "        .Bytes => l.file\n", "        .Bytes => l.file * 3 + 1024\n"),
    ("a model needs room for arrays that it does not have", A + "gltf.blood", "let given = 12 + (if p.uv0.is_some() { 8 } else { 0 }) + (if p.uv1.is_some() { 8 } else { 0 }) + (if p.color.is_some() { 16 } else { 0 }) + (if p.joints.len() > 0 { 24 } else { 0 })", "let given = 12 + 8 + 8 + 16 + 24"),
    ("a baked sound needs less than it takes", A + "loader.blood", "(l.kind == .Model || l.kind == .Sound)", "l.kind == .Model"),
    ("the sum keeps what a job took", A + "load.blood", "    a.entries[at].job = Job {}\n    recount(mut a, at)\n", "    a.entries[at].job = Job {}\n"),
    ("an asset that was touched once is in use when it is loaded ahead", S, "std.num.max(a.entries[at].touched, touched)", "std.num.max(a.entries[at].touched, if a.entries[at].touched > 0 { used + 1 } else { touched })"),
    ("work on a thread never stops to ask for room", A + "load.blood", "    while w.step() { if !known && w.loader.is_sized() { return } }\n", "    while w.step() { if !known && !w.more { return } }\n"),
    ("the pictures that were copied out of a model do not count", A + "loader.blood", " + model_size(g.schema.model) + pictures_in(g.schema.model) }", " + model_size(g.schema.model) }"),
    ("what a fixed step touched falls out of use before the next one", S, "    for i in a.view.clone() {\n", "    for i in a.touched_now.clone() {\n"),
    ("what is stuck is known only when nothing moves", R, "short > a.sum.room && a.frame", "!a.entries.any({ e => e.touched > 0 && e.touched + std.num.max(a.in_flight, 1) > a.frame + 1 && e.used < a.frame }) && a.frame"),
    ("room that others will give back counts as gone", R, "short > a.sum.room && a.frame", "a.frame"),
    ("work that a thread has is forgotten when its asset is asked for anew", A + "load.blood", "    if a.entries[at].job.out { a.strays.push(", "    if a.entries[at].job.out && a.limit == 1 { a.strays.push("),
    ("what has just made way is loaded again at once", R, "        if !a.entries[at].wanted { continue }\n", ""),
    ("a circle counts as loaded", S, "return if circle_at(a, at) is .Some(way) { State.Failed { why: way } } else { .Ready } }", "return .Ready }"),
]


def read(p):
    return open(p, encoding="utf-8", newline="").read().replace("\r\n", "\n")


def run_tests(tree, tests, path="", text=""):
    """Runs the tests in a copy of the workspace, with one file changed when `path` says which."""
    shutil.copytree(".", tree, ignore=shutil.ignore_patterns(".blood*", ".git", ".scratch", "docs", "target"))
    try:
        if path:
            with open(os.path.join(tree, path), "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        shutil.copytree(".blood/pkgs", os.path.join(tree, ".blood/pkgs"), symlinks=True) if os.path.isdir(".blood/pkgs") else None
        r = subprocess.run(["blood", "test"] + tests, cwd=tree, capture_output=True, text=True, env=dict(os.environ, BLOOD_NO_VERDICT_CACHE="1"))
        return r.returncode, r.stdout + r.stderr
    finally:
        shutil.rmtree(tree)


def plant(k, row, base):
    what, path, right, wrong = row
    tests = ["--tag", "rules", "engine/assets"] if row in RULES else SMALL
    text = read(path)
    if text.count(right) != 1:
        return what, "STALE: the right text is there %d times in %s" % (text.count(right), path)
    code, out = run_tests(os.path.join(base, "f%d" % k), tests, path, text.replace(right, wrong))
    if code == 0:
        return what, "NOT NOTICED"
    if "refused=0" not in out:
        return what, "STALE: it does not compile: " + next((l for l in out.split("\n") if "rejected" in l), "?")[:160]
    names = re.findall(r"blood failure: (?:assert failed in |test )?(?:\w+:)?(?:\w+\.)?(.*?)(?: \(engine| returned|$)", out, re.M)
    return what, "noticed by %d: %s" % (len(names), names[0][:80] if names else "?")


def main():
    args = sys.argv[1:]
    only = args[args.index("--only") + 1] if "--only" in args else ""
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 3
    rows = [(k, f) for k, f in enumerate(RULES if "--rules" in args else FAULTS + RULES) if only in f[0]]
    bad = 0
    # Somebody who stops it does not want to be left with the copies.
    for name in ("SIGTERM", "SIGHUP"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), lambda *_: sys.exit(1))
    with tempfile.TemporaryDirectory(prefix="planted-") as base, ThreadPoolExecutor(jobs) as pool:
        code, out = run_tests(os.path.join(base, "right"), SUITES)
        if code != 0:
            print("The tests fail without any fault, so they can say nothing:\n" + "\n".join(l for l in out.split("\n") if "failure" in l or "rejected" in l or "passed=" in l)[:2000])
            return 1
        for what, result in pool.map(lambda r: plant(r[0], r[1], base), rows):
            bad += not result.startswith("noticed")
            print("| %s | %s |" % (what, result), flush=True)
    print("%d faults, %d not noticed or stale" % (len(rows), bad))
    return 1 if bad else 0


sys.exit(main())
