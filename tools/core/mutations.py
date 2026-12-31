#!/usr/bin/env python3
"""Usage: python3 tools/core/mutations.py [NAME...]

Breaks the engine on purpose, one place at a time, and checks that its tests notice. Each break is made in
a copy, must still pass the compiler, and must make a test of the named file fail. The same file must
pass with the engine as it is, because a test that fails anyway would notice everything. A break that no test
notices is a hole in the tests. Some changes must not even compile, and the compiler must say why. With names
it tries only those. Three lanes work side by side, or as many
as JOBS says. Needs `blood` on PATH.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Name, file, what is there, what is there instead, the test file that must notice. A file without a folder is in
# engine/sack. With one, such as `phys3/part.blood`, it is in that package, and so are its tests. A longer one, such as
# `tools/sack/members.blood`, begins at the root of the repository.
BREAKS = [
    ("a piece of physics is not done", "phys3/part.blood", "{ run_job(p.space, mut desk.space.work.hand) }", "{}", "heavy"),
    ("the first hook is lost", "game.blood", "    Game.fixed_update(mut world, mut cx)\n", "", "heavy"),
    ("work is left for the end of the step", "game.blood", "{ fixed_step_with(mut world, mut cx, tick) { mut w, mut call => on_this_thread(mut w, mut call) } }", "{ fixed_step_with(mut world, mut cx, tick) { mut _w, mut _call => () } }", "heavy"),
    ("a desk begins with the work of the world", "world.blood", "let value = if crew && ", "let value = if false && ", "heavy"),
    ("each desk is a copy of the world", "heavy.blood", "let made = if desks.is_empty() {", "let made = if true {", "heavy"),
    ("the second module does the pieces of the first", "world.blood", "$third - $before) } else { $trade }", "$third) } else { $trade }", "heavy"),
    ("alive ignores the generation", "entity.blood", "es.live[at] && es.gens[at] == e.gen", "es.live[at]", "ids"),
    ("the numbers of worlds are dropped", "entity.blood", "Entities { world: world.to_u32() << GEN_BITS }", "Entities {}", "ids"),
    ("a dead entity keeps what it was given", "store.blood", "        if !es.alive(e) { s.remove(e) }\n", "", "ids"),
    ("a lookup ignores the generation", "store.blood", "s.sparse[at].gen == e.gen { .Some", "s.sparse[at].gen != 0 { .Some", "ids"),
    ("an old id wins over a new one", "store.blood", "{ return e.gen >= gen }", "{ return true }", "ids"),
    ("a removal forgets what it moved", "store.blood", "    s.sparse[moved.slot.to_u64()].place = i.to_u32()\n", "", "ids"),
    ("a join trusts the order of its stores", "store.blood", "    off == 0\n", "    off == 0 || at > 0\n", "ids"),
    ("the finder mixes up cells", "collide.blood", "f.keys[i] == key && ", "", "engine"),
    ("a long frame simulates all of it", "game.blood", "MAX_STEPS: u64 = 5", "MAX_STEPS: u64 = 500", "engine"),
    ("presses in a pause fire after it", "game.blood", "    if cx.time.paused || away { input_drop_tick(mut cx.input) }\n", "", "engine"),
    ("an event is heard again and again", "events.blood", "    q.shown[at] = q.to\n", "", "queued"),
    ("a state is entered in every run", "state.blood", "    s.last[at] = .Some(s.current.clone())\n", "", "queued"),
    ("a snapshot forgets the random numbers", "kept.blood", '| "Ctx.rng" | "Ctx.last" => .Some(.Game)', '| "Ctx.last" => .Some(.Game)\n        "Ctx.rng" => .Some(.Gone)', "snapshot"),
    ("a key that was held at the save is stuck", "kept.blood", '| "Input.for_frame" => .Some(.Game)', '| "Input.for_frame" | "Input.down" => .Some(.Game)', "snapshot"),
    ("a file that was on its way is not asked for again", "kept.blood", "for s in f.slots if s.file.is_none() ]", "for s in f.slots if false ]", "snapshot"),
    ("a snapshot forgets who heard an event", "snapshot.blood", "q.shown[i] = from.u64()?", "let _ = from.u64()?", "snapshot"),
    ("a button that came up in between is never let go", "input.blood", "if i.down.contains(b) { continue }", "if i.down.contains(b) || true { continue }", "snapshot"),
    ("the player's keys go back with the run", "kept.blood", '"Input.now" | "Input.for_tick"', '"Input.bindings" | "Input.now" | "Input.for_tick"', "snapshot"),
    ("a shape hides that nobody wrote it", "snapshot.blood", "    if shapeless(shape) is .Some(at) { fail unsaved().within(at) }\n", "", "snapshot"),
    ("a type is described without its arguments", "snapshot.blood", "    s.now = s.now[..from].clone()\n    s.enter(path)", "    s.now = s.now[..from].clone()\n    s.enter(path.split(\"<\")[0])", "snapshot"),
    ("the dead hang on the living", "links.blood", "        if !ids.alive(e) && !is_dying(ids, e) {", "        if false {", "links"),
    ("the trial never comes back to the window", "trial.blood", "[.FocusGained]", "[]", "trial"),
    ("a gate that is asked early hides a system", "design.blood", "FEW_GATES: u64 = 10", "FEW_GATES: u64 = 0", "design"),
    ("a store takes the first id for one of its world", "store.blood", "{ gen >> GEN_BITS == 0 } else", "{ false } else", "ids"),
    ("nobody hears of a write between the halves", "phys3/part.blood", "            note_written(mut owners, e, \"phys3.Body\")\n", "", "heavy"),
    ("a write between the halves counts", "phys3/part.blood", "    undo_writes(mut p.owners, mut transform, mut p.body)\n", "", "heavy"),
    ("what is missing is a mistake at once", "problems.blood", "    m.before.contains(line)\n", "    true\n", "problems"),
    ("a second look in one hook counts", "problems.blood", "        if hook == m.hook { return }\n", "", "problems"),
    ("a step that runs twice is no mistake", "heavy.blood", "if c.whole && c.moved > cx.time.dt * 1.001 {", "if false {", "heavy"),
    ("a restore counts the hooks anew", "snapshot.blood", "    cx.run.hooks = hooks\n", "", "heavy"),
    ("the last numbers of a list are lost", "snapshot.blood", "    for k in wide..xs.len() { out.bytes.put_u32_le(at + k * 4, xs[k].to_bits()) }\n", "", "snapshot"),
    ("a ring that grows forgets what it held", "sound/reverb.blood", "old[base + (head - age) % had] }", "0.0 }", "effects"),
    ("a click that is over before the step does not fire", "input.blood", "(i.down.contains(b) || i.now.pressed.contains(b)) }", "i.down.contains(b) }", "files"),
    ("a click is held and let go at once", "input.blood", "{ !i.now.released.contains(b) && (", "{ (", "files"),
    ("the end of a game reaches no hook of its own", "game.blood", "    let last = input.closed || cx.window.leaving\n", "    let last = input.closed\n", "files"),
    ("an autosave writes over the run that goes on", "devices.blood", "    if resuming is .Some(key) && cx.save.entries.any({ e => e.key == key && is_run(e.text) }) { keys.retain { k => k != key } }\n", "", "snapshot"),
    ("`start` does not know the shape of the world", "sim.blood", "    cx.save.shape = world_shape<G>()\n", "", "snapshot"),
    ("an echo takes a time that its ring does not hold", "sound/reverb.blood", "d.faded == 0 && (silent || ring_holds(d.since, d.head, want))", "d.faded == 0", "effects"),
    ("a room takes a size that its lines do not hold", "sound/reverb.blood", "ring_holds(r.lines_since, r.head, line_len(LINES - 1, size) + 1)", "true", "effects"),
    ("an echo that is silent keeps its old time", "sound/reverb.blood", "let silent = d.loud <= d.since || d.head - d.loud >= want", "let silent = false", "effects"),
    ("a save that is not read whole is saved over", "devices.blood", "        set_aside<T>(mut s, key)\n", "", "old_saves"),
    ("a second update saves over the copy of the first", "old_saves.blood", "        s.put(names[free], text)\n", "        s.put(names[0], text)\n", "old_saves"),
    ("a list without a default loses an entry", "old_saves.blood", "                if short {\n", "                if false {\n", "old_saves"),
    ("a value is tried without the fields that its object needs", "old_saves.blood", "if object { lead.object(need.short()) }", "if object { lead.object([]) }", "old_saves"),
    ("of two fields with one name the later one counts", "old_saves.blood", "    for i in 0..parts.len() {\n        if n.gone.contains(i)", "    for j in 0..parts.len() {\n        let i = parts.len() - 1 - j\n        if n.gone.contains(i)", "old_saves_chance"),
    ("what one variant reads counts for all of them", "old_saves.blood", "\"$variant${known.tag_in<T>(lead, text, parts, variant)}\"", "\"$variant\"", "old_saves"),
    ("a name in a save is taken letter by letter", "old_saves.blood", "    k == name || (k.contains(", "    k == name || false && (k.contains(", "old_saves"),
    ("a field that needs another one hides what is in it", "old_saves.blood", "lead.object(known.others<T>(inside, needs, name, text[s.value..s.to], inner_variant))", "inside.clone()", "old_saves_chance"),
    ("one misfit costs the whole save", "devices.blood", "return mend<T>(e.text).value }", "return (try std.json.decode<T>(e.text)).ok() }", "old_saves"),
    ("each misfit has the rest of the save read again", "old_saves.blood", "            most = std.num.max(most, size) * 2\n", "            most = body.len()\n", "old_saves_work"),
    ("a run is saved over a profile", "devices.blood", "if !there.is_empty() && !is_run(there) {", "if false {", "old_saves"),
    ("a key that is twice in a file stays twice", "old_saves.blood", "        let _ = try s.entries.remove(at)\n", "", "old_saves"),
    ("a file that took the place of another is not found", "files.blood", "    if at != last { f.places.insert(", "    if false { f.places.insert(", "files"),
    ("a forgotten file leaves the others in the wrong places", "files.blood", "    if f.places.len() != f.slots.len() {\n", "    if f.places.is_empty() {\n", "files"),
    ("a jump slides", "between.blood", "    (Pace { way, on, ..p }, true)\n", "    (Pace { way, on, ..p }, false)\n", "between"),
    ("the second jump in a row slides", "between.blood", "    (Pace { way, on, ..p }, true)\n", "    (Pace { way, on, last: far, ..p }, true)\n", "between"),
    ("a pose for other bones is blended with the old one", "between.blood", "let others = xs.len() != ys.len() || a.joints.of != b.joints.of", "let others = xs.len() != ys.len()", "between"),
    ("the last of two places on somebody counts for all", "between.blood", "{ if Moves.is_flat<T>() { answer(s, mut x.plane) } else { answer(s, mut x.space) } }", "{ answer(s, mut x.plane); answer(s, mut x.space) }", "between_rules"),
    ("a child slides when its parent jumps", "links.blood", "{ x.jumps(l.order[i]) }", "{}", "between"),
    ("what `update` writes is written over", "between.blood", "        let bits = Moves.take(mut s.way.from_[i], mut s.way.to[i], s.way.shown[i], s.dense[at])\n", "        let bits = 0u32\n", "between"),
    ("the places in between stay in the world", "game.blood", "    back_to_truth(mut world, mut cx)\n", "", "between"),
    ("a picture that covers two steps forgets how things moved", "game.blood", "if !between && cx.time.behind_ns < TICK_NS {", "if !between {", "between"),
    ("a wall is taken for wind", "between.blood", "next.found_sum * 2.0 >= next.start_sum", "false", "between"),
    ("a snapshot forgets the step before", "between.blood", "    out.u64(kept.len())\n    for i in kept {", "    out.u64(0)\n    for i in kept[0..0] {", "between"),
    ("an angle goes the long way round", "between.blood", "    a + (std.f32.rem_euclid(b - a + std.f32.PI, std.f32.TAU) - std.f32.PI) * share\n", "    a + (b - a) * share\n", "between"),
    ("a floor that begins anew runs backwards", "between.blood", "let is_back = on == p.on && longest > none &&", "let is_back = false &&", "between_rules"),
    ("an orb jumps on somebody who runs", "between.blood", "let is_back = on == p.on && longest > none &&", "let is_back = longest > none &&", "between_rules"),
    ("a parent that stops makes its child a stranger", "between.blood", "            s.way.moves[c].pace.on = true\n            continue\n", "            continue\n", "between_chance"),
    ("a fast floor runs backwards", "between.blood", "far > longest * 1.21", "far > longest * 4.0", "between_rules"),
    ("what trembles by the last bit has a direction", "between.blood", "longest > none && p.way.dot(p.way) > none &&", "longest > 0.0 &&", "between_chance"),
    ("a ball that meets the floor in the middle of a step jumps", "between.blood", "let longest = std.f32.max(p.last, p.prior)", "let longest = p.last", "between_rules"),
    ("the last bit of a place far away is a jump", "between.blood", " && far > least * least * 0.0004", "", "between_rules"),
    ("a barrel jumps when its turret turns", "between.blood", "        s.way.moves[c].pace.way = rest\n", "", "between_rules"),
    ("a barrel goes straight while its turret turns", "between.blood", "s.way.moves[c].rounds = s.way.moves[p].rounds || Moves.turns(s.way.from_[p], s.way.to[p])", "s.way.moves[c].rounds = false", "between_rules"),
    ("a recoil goes the way over the ground", "between.blood", "let end = Moves.carried(s.way.to[p], s.way.shown[p], Moves.place(s.way.to[c]))", "let end = Moves.place(s.way.to[c])", "between_rules"),
    ("a hat floats ahead of whoever was put elsewhere", "between.blood", "(c.rounds || c.jumped) &&", "c.rounds && !c.jumped &&", "between_rules"),
    ("a hat floats ahead of whoever goes straight", "between.blood", "(c.rounds || c.jumped) &&", "c.rounds &&", "between_chance"),
    ("a snapshot forgets who goes round", "between.blood", "        s.way.moves[c].rounds = true\n", "", "between_rules"),
    ("a shot swings around with whoever fired it", "between.blood", "        if rest.dot(rest) >= way.dot(way) * 2.25 { continue }\n", "", "between_rules"),
    ("what a hook has written goes along with the parent", "between.blood", "        s.way.moves[i].loose = true\n        let (start, end)", "        let (start, end)", "between_chance"),
    ("what was changed between two frames goes along with the parent", "between.blood", "            s.way.moves[i].loose = true\n", "", "between_chance"),
    ("a number that a hook has set is a way", "between.blood", "judge(free_of(m.pace.way, b.held), b.pace, least, m.pace.on)", "judge(m.pace.way, b.pace, least, m.pace.on)", "between_chance"),
    ("a camera at the edge of the level jumps up and down", "between.blood", "judge(free_of(way, l.held), ", "judge(way, ", "between_rules"),
    ("a camera jumps when it looks elsewhere", "between.blood", "    fn leads() -> bool { false }\n", "    fn leads() -> bool { true }\n", "between_rules"),
    ("a ring that begins anew is seen to shrink", "between.blood", "if (b - a).abs() > 0.5 * std.f32.max(a.abs(), b.abs()) { b } else { mid(a, b, share) }", "mid(a, b, share)", "between_rules"),
    ("the switch keeps the way of an earlier step", "game.blood", "if !between && cx.time.behind_ns < TICK_NS {", "if cx.time.behind_ns == 0 {", "between_rules"),
    ("a tool draws a package's things a step ahead", "debug.blood", "solid: ShownAt.of(cx.debug.shown, false)", "solid: ShownAt {}", "between_rules"),
    ("a `fit` in the step is taken for a zoom of the game", "devices.blood", "    if !on_way { heed_own_zoom(mut c) }\n", "    heed_own_zoom(mut c)\n", "between_rules"),
    ("a snapshot brings an old `fit` back", "game.blood", "    heed_own_zoom(mut cx.camera)\n", "", "between_rules"),
    ("two beside each other lie one above the other", "views.blood", "return if wide && !rows { (2, 1) } else { (1, 2) }", "return (1, 2)", "views"),
    ("five parts are taken for four", "views.blood", "let long = (count + 1) / 2", "let long = count / 2", "views"),
    ("a part does not know where it begins", "views.blood", "    out.corner = math.Vec2.new(area[0].to_f32(), area[1].to_f32())\n", "", "views"),
    ("the pointer counts from the corner of the window in every part", "devices.blood", "pixel.sub(c.corner).sub(c.view.scale(0.5))", "pixel.sub(c.view.scale(0.5))", "views"),
    ("what the views change is lost for `cx.camera`", "views.blood", "        cx.camera = changed_since(cx.camera, cx.views.was, cx.views.shared)\n", "", "views"),
    ("a system with the views sees an old camera", "system.blood", "{ [quote { sack.share_camera(mut $last) }] } else { [] }", "{ [] } else { [] }", "views"),
    ("a part begins with nothing", "views.blood", "changed_since(put_into(cx.camera, area), put_into(was, area), cx.views.panes[i].camera)", "cx.views.panes[i].camera", "views"),
    ("a part has no place before the next hook", "views.blood", "    v.fresh = true\n    lay_out(mut v, v.shared.view)\n", "    v.fresh = true\n", "views"),
    ("a full window has something free", "views.blood", "    if count == 0 || count >= across * down { return .None }\n", "", "views"),
    ("those who stay begin anew when somebody comes", "views.blood", "{ if x.player == p { pane = x.clone() } }", "{}", "views"),
    ("the camera of a part stands still", "game.blood", "        step_camera(mut p.camera, on_way, cx.time.dt)\n", "        let _ = on_way\n", "views"),
    ("the camera of a part is a step ahead", "between.blood", "{ p.go_on_way(share) }", "{}", "views"),
    ("the camera of a part stays where the picture had it", "between.blood", "{ p.go_back() }", "{}", "views"),
    ("what a hook does with the camera of a part is lost", "between.blood", "    for p in mut cx.views.panes { p.last.take_over(p.camera) }\n", "", "views"),
    ("a snapshot forgets how the cameras of the parts went", "views.blood", "last: load_part(mut from, \"last\")?, fresh: false", "last: { let _: AimStep = load_part(mut from, \"last\")?; AimStep {} }, fresh: false", "views"),
    ("the parts have the old size after a snapshot", "snapshot.blood", "    lay_out_again(mut cx.views, cx.camera)\n", "", "views"),
    ("each looks through the first camera of all", "components.blood", "if scene.views[i].player != Option.Some(c.player) { continue }", "if i > 0 && seen != 0 { continue }", "views"),
    ("a head is missing in a picture that several share", "views.blood", "{ for d in mut cx.scene.draws3 { d.hidden_from = 0 } }", "{}", "views"),
    ("everybody sees their own head", "components.blood", "hidden_from: scene.hide_from(m.hidden_from)", "hidden_from: 0", "views"),
    ("a cutscene is seen in parts", "views.blood", "    if v.whole { return }\n", "", "views"),
    ("marks lie over the first part alone", "debug_draw.blood", "[lens_through(s, v.camera, v.eye) for v in s.views]", "[lens_through(s, s.camera, s.eye) for v in s.views]", "views"),
    ("a dump of a game for one has fields that it does not need", "dump.blood", "    if now != then { out.push", "    if true { out.push", "views"),
    ("nobody says that two pull at one camera", "views.blood", "            v.moved_for = .Some(p)\n", "", "views"),
    ("a step that runs again moves the cameras", "net/step.blood", "    if move cameras is .Some(before) { cx.put_cameras(move before) }\n", "    let _ = cameras\n", "between"),
    ("the picture of a session forgets the step before", "net/world.blood", "{ show.push(quote { sack.Store.keep_way(mut $at, mut $there) }) }", "{}", "between"),
    ("a match alone is not shown between two steps", "net/solo.blood", "{ sack.World.between(mut w.game, mut x) }", "{}", "between"),
    ("the picture of a session forgets what a package has noted", "net/world.blood", "if !local { parts.push(f.name.clone()) }", "if false { parts.push(f.name.clone()) }", "between"),
    ("a cape is a step ahead of its hero", "soft/part.blood", "    if x.begins() { for s in mut p.space.slots { if s.live { s.piece.note_before(p.space.rows) } } }\n", "", "between"),
    ("a cape slides through a portal", "soft/piece.blood", "    if b.on[i] == 0 { return", "    if b.share < 1.0 { return", "between"),
    ("the far end of a rope swings around with whoever turns", "soft/piece.blood", "let least = way.dot(way) * 2.25", "let least = std.f32.MAX", "between"),
    ("a rope is gripped where the picture shows it", "soft/space.blood", "frame.to_local(s.slots[i].piece.true_point(at.to_u64()))", "frame.to_local(s.slots[i].piece.point(at.to_u64()))", "between"),
    ("a rope is looked for where the picture shows it", "soft/space.blood", "if p.true_point(i.to_u64()).distance(at) <= reach]", "if p.point(i.to_u64()).distance(at) <= reach]", "between"),
    ("the picture turns a body that a rope pulls", "soft/step.blood", "feels[k].twist.add(p.true_point(i).sub(", "feels[k].twist.add(p.point(i).sub(", "between"),
    ("a rope slides after a hook of the game's own", "soft/part.blood", "} else if h.jumped { h.now } else {", "} else {", "between"),
    ("a hook that goes fast jumps in every step", "soft/piece.blood", "{ pace = x.pace }", "{}", "between"),
    ("a cape is where its hero will be", "soft/part.blood", "                Pose.at(t.pos, t.rotation)\n            } else", "                let _ = t\n                h.now\n            } else", "between"),
    ("a damaged note of a piece is read", "soft/saved.blood", "    for i in k.before.on { if i.to_u64() > k.before.holders.len() { far = true } }\n", "", "saved"),
    ("a cape that `update` moves lags behind", "soft/part.blood", "if x.ends() && p.stepped.has_moved() {", "if x.ends() {", "between"),
    ("a rig is a step ahead", "cine/part.blood", "    p.live3.stepped.look(x)\n", "", "between"),
    ("a flame is a step ahead of its torch", "fx/part.blood", "a.share = if a.asleep { 1.0 } else { share }", "a.share = 1.0", "between"),
    ("particles of an effect that sleeps shake", "fx/part.blood", "a.share = if a.asleep { 1.0 } else { share }", "a.share = share", "between"),
    ("particles shake while the game stands still", "fx/part.blood", "let share = p.stage.stepped.share()", "let share = x.share() ?? 1.0", "between"),
    ("a flame stays behind when its torch is put elsewhere", "fx/part.blood", "a.shown = if a.owner is .Some(e) { carried(x, e, a.flat, a.run.stood) } else { a.run.place_at(share) }", "a.shown = a.run.place_at(share)", "between"),
    ("a flame in the plane follows a place in space", "fx/part.blood", "{ if a.flat { x.follow2(e) } else { x.follow3(e) } }", "{ x.follow3(e) }", "between"),
    ("an effect that the game puts elsewhere slides", "fx/part.blood", "    if x.ends() && p.stage.stepped.has_moved() { p.stage.find_jumps(x) }\n", "", "between"),
    ("what `update` does with an effect is shown a step late", "fx/stage.blood", "if x.share < 1.0 && !x.run.is_put() { x.shown }", "if x.share < 1.0 { x.shown }", "between"),
    ("an effect goes the way again on which `update` has put it", "fx/part.blood", "    if x.begins() { for a in mut p.stage.acts { a.run.begin() } }\n", "", "between"),
    ("a card turns a flame a step ahead", "fx/orders.blood", "let q = place.rotation.normalize_or_identity()", "let q = r.place.rotation.normalize_or_identity()", "between"),
    ("a card has a light a step ahead", "fx/orders.blood", "place.pos.x, place.pos.y, place.pos.z, place.scale,", "r.place.pos.x, r.place.pos.y, r.place.pos.z, place.scale,", "between"),
    ("a trail folds back at its particle", "fx/picture.blood", "    if late > 0.0 && part == 0 {", "    if false {", "between"),
    ("children outlive their parent", "links.blood", "&& !ids.alive(x.parent) { ids.kill", "&& false { ids.kill", "links"),
    ("a grandchild is carried before its parent", "links.blood", "{ moved.push(l.order[i]) }", "{}", "links"),
    ("a field inside of a field takes its place", "snapshot.blood", "    if out.depth > 0 { return }\n", "", "garage"),
    ("the first variant of a saved enum is no variant", "fields.blood", 'if form.starts_with(" | ") { form[3..form.len()].clone() } else { form.clone() }', "form.clone()", "garage"),
    ("a type may read something else than it wrote", "edits.blood", "!std.bytes.eq(back.bytes, x.bytes)", "false", "garage"),
    ("a number becomes infinite", "fields.blood", "!x.is_finite() || kind != \"f64\" && !x.to_f32().is_finite()", "!x.is_finite()", "garage"),
    ("a text with a space is no longer one word", "edits.blood", "if b <= 32 ||", "if b < 32 ||", "garage"),
    ("a change in a match alone reaches only the steps", "net/solo.blood", "{ x.also(mut w.game) } else", "{} else", "edit"),
    ("a change is made on one machine of a match", "net/server.blood", "{ x.refuse(NOT_HERE_ALONE) }", "{ sack.World.edit(mut _w.game, mut x) }", "edit"),
    # The inspector, against the rules in chance_tests.blood. The build measures, or nobody knows which system ran.
    ("the inspector takes the clicks of a recording", "inspect/run.blood", "    let out = script.frames[frame].clone()\n", "    let out = script.frames[frame].clone()\n    out.events.retain { e => e != .Down(.MouseLeft) }\n", "chance"),
    ("a recording goes on with the keys of who looks", "inspect/run.blood", "    out.snapshot = false\n", "    out.snapshot = false\n    for e in given.events { out.events.push(e) }\n    out.events.push(.Down(.W))\n", "chance"),
    ("a file is lost by going back", "inspect/run.blood", "    for f in back.forgotten { for x in f.files { s.inspector.late.files.push(x.clone()) } }\n", "", "chance"),
    ("a file is lost by going back twice", "inspect/run.blood", "    s.inspector.late.files = move files\n", "", "chance"),
    ("a gamepad is lost by going back", "inspect/run.blood", "{ sack.add_event(mut i.late.events, .Pad(n), .PadAdded) }", "{}", "chance"),
    ("the window keeps its old size after going back", "inspect/run.blood", "{ i.late.resized = .Some(size) }\n}", "{}\n}", "chance"),
    ("the host keeps what was saved later", "inspect/run.blood", "    s.saves = s.run.cx.save.instead_of(later)\n", "", "chance"),
    ("a problem comes twice", "inspect/past.blood", "    c.problems = std.mem.replace(mut cx.problems, sack.Problems.new())\n", "", "chance"),
    ("a problem is told before its time", "inspect/run.blood", "for p in i.problems if p.tick <= now]", "for p in i.problems]", "chance"),
    ("the game stops where no step was", "inspect/run.blood", "    let there = stepped ||", "    let there = true ||", "chance"),
    ("a change by hand is blamed on the hook", "inspect/past.blood", "by.push(YOU.clone())", 'by.push("")', "chance"),
    ("a new thing has the story of another one", "inspect/past.blood", "if !old && k > 0 && runs[n].len()", "if false && runs[n].len()", "chance"),
    ("a system is left out of the story", "inspect/past.blood", "found_after(world, cx, input, n + 1, e, known)", "found_after(world, cx, input, n, e, known)", "chance"),
    ("a file that a recording waited for is asked for by nobody", "inspect/run.blood", "        if s.script.own_files { s.run.cx.ask_for_files_again() }\n", "", "chance"),
    ("a file from behind the end of a recording is lost by going back", "inspect/run.blood", "if target + i >= recorded { for x in", "if false { for x in", "chance"),
    ("the test that every game has fails because of a tool", "trial.blood", "    for p in first.cx.problems.list {", "    for x in try_edits(mut second.world) { out.push(x.what.clone()) }\n    for p in first.cx.problems.list {", "forms"),
    ("a choice with values of its own is taken apart", "edits.blood", " && !choices.contains(component)", "", "forms"),
    ("a package inside of another one is a part of it", "tools/sack/packages.blood", "    all.filter { f => !inner.any { i => f.starts_with(i) } }\n", "    all\n", "packages"),
    ("the game of another folder is taken for this one", "tools/sack/packages.blood", " && found.folder == folder { return found }", " { return found }", "packages"),
    ("a package with its source is overlooked", "tools/sack/manifest.blood", '{ b[s..end].starts_with(".Blood") || b[s..end].starts_with(".Git") }', "{ s > 0 }", "packages"),
    ("a name with room before its colon is overlooked", "tools/sack/manifest.blood", "let colon = past_room(b, i + name.len())", "let colon = i + name.len()", "packages"),
    ("a field that nobody can change is told its choices", "edits.blood", ' || closed.contains("${c.path}.${f.name}")', "", "forms"),
    ("a comma at the end of a list stays there", "tools/sack/manifest.blood", '"${manifest[from..last]}${if there.is_empty() { "" } else { ", " }}', '"${manifest[from..room]}${if there.is_empty() { "" } else { ", " }}', "sack_tool"),
    ("a list that Blood does not read is written into", "tools/sack/manifest.blood", "if !apart || !b", "if !b", "sack_tool"),
    ("a mark shows one step too long", "debug.blood", "m.gone > tick && m.born < tick", "m.gone >= tick && m.born < tick", "marked"),
    ("a step that runs again draws twice", "debug.blood", "m.gone > tick && m.born < tick", "m.gone > tick", "marked"),
    ("a hook wipes what another one drew", "debug.blood", "{ m.stage != stage } else", "{ false } else", "marked"),
    ("one who has the whole picture sees their own head", "scene.blood", "return [SceneView { player: .Some(Player { number: 0 }), camera: s.camera", "return [SceneView { camera: s.camera", "views"),
    ("a place in a part is where the first eye of all sees it", "debug_draw.blood", "{ eyes(v.camera, v.eye).pixel_of(at) }", "{ eyes(v.camera, Eye3 {}).pixel_of(at) }", "views"),
    ("what a tool puts over a part is in the first one", "scene.blood", "{ s.views[part].over.push(d) }", "{ s.views[0].over.push(d) }", "views"),
    ("a click looks through the first camera of all", "inspect/run.blood", "under(scene, part, i.sizes, at)", "under(scene, scene.parts()[0], i.sizes, at)", "parts"),
    ("a click counts from the corner of the window in every part", "inspect/pick.blood", "math.Vec2.new((share.x - v.from_.x) / (v.to.x - v.from_.x)", "math.Vec2.new(share.x / (v.to.x - v.from_.x)", "pick"),
    ("a click beside all parts is one into the first", "inspect/pick.blood", "        return .Some((v.clone(), at))\n    }\n    .None\n", "        return .Some((v.clone(), at))\n    }\n    .Some((scene.parts()[0].clone(), share))\n", "pick"),
    ("a click finds what its player does not see", "inspect/pick.blood", "if part.shows(d) && meets(", "if meets(", "parts"),
    ("a frame is around what its player does not see", "inspect/pick.blood", "        if !part.shows(d) { return out }\n", "", "parts"),
    ("a click does not know how a model is stretched", "inspect/pick.blood", "let (back, size) = (d.rotation.conjugate(), size_of(d))", "let (back, size) = (d.rotation.conjugate(), math.Vec3.splat(d.scale))", "pick"),
    ("a frame does not know how a model is stretched", "inspect/pick.blood", "let (b, size) = (box_of(scene, sizes, d), size_of(d))", "let (b, size) = (box_of(scene, sizes, d), math.Vec3.splat(d.scale))", "pick"),
    ("a mirrored model is where it would be without the mirror", "inspect/pick.blood", "if x.abs() < 0.0001 { 0.0001 } else { x }", "if x.abs() < 0.0001 { 0.0001 } else { x.abs() }", "pick"),
    ("two models at one place are one when only their stretch differs", "inspect/whose.blood", "space(real(s, d.scale), d.stretch)", "real(s, d.scale)", "parts"),
    ("the frame is in the first part alone", "inspect/run.blood", "    for n in 0..parts.len() {\n        let .Some((low, high)) = frame_of", "    for n in 0..1u64 {\n        let .Some((low, high)) = frame_of", "parts"),
    ("the panel stays where it is", "inspect/panel.blood", "at: if b.left { .Left } else { .Right }", "at: .Right", "parts"),
    ("a part has a frame of what is beside it", "inspect/run.blood", "        if high.x <= 0.0 || high.y <= 0.0 || low.x >= view.x || low.y >= view.y { continue }\n", "", "parts"),
    ("every part has the numbers of the profiler", "profile/profile.blood", "size.x * 0.5 - from.x * window.x", "size.x * 0.5", "profile"),
    ("the numbers of the profiler are at the lower edge of the upper parts", "profile/profile.blood", "let window = math.Vec2.new(c.view.x / share.x, c.view.y / share.y)", "let window = c.view", "profile"),
    ("a line is cut in the wrong place behind the eye", "debug_draw.blood", "q.lerp(p, (CLOSE - q.z) / (p.z - q.z))", "q.lerp(p, (p.z - CLOSE) / (p.z - q.z))", "marked"),
    ("a line goes on beyond the picture", "debug_draw.blood", "        to = std.num.min(to, std.num.max(x, y))\n", "", "marked"),
    ("a ball at the edge of the picture is left out", "debug_draw.blood", "* l.wide + r * (1.0 + l.wide)", "* l.wide", "marked"),
    ("words that are written in each step pile up", "debug_draw.blood", "    if p.words.any({ w => w.0 == text && w.1.distance(spot) < LETTER }) { return }\n", "", "marked"),
    ("a line of the picture stays in it", "game.blood", "        take_lines(mut cx.debug, mut cx.scene)\n", "", "debug"),
    ("a line in 3D lies on the plane of the 2D camera", "debug.blood", "    s.spatial = true\n", "", "debug"),
    ("bodies that sleep hide where they touch", "phys3/seen.blood", "add_pushes(s, p, g.manifolds[k.to_u64()], p.body_a, mut some)", "()", "debug"),
    ("a body that sleeps looks awake", "phys3/seen.blood", "{ .Sleeps } else { .Moves }", "{ .Moves } else { .Moves }", "debug"),
    ("the arrow of a push has a number of its own", "phys3/debug.blood", "-push_length(x.impulse)", "-push_length(x.impulse * 4.0)", "debug"),
    ("a body in the plane that sleeps looks awake", "phys2/seen.blood", "{ .Sleeps } else { .Moves }", "{ .Moves } else { .Moves }", "debug"),
    ("the ears look the other way", "sound/debug.blood", "head.pos.add(head.forward())", "head.pos.sub(head.forward())", "debug"),
    ("a thing in space faces to its side", "debug.blood", "{ s.forward() }", "{ s.right() }", "debug"),
    ("going back shows the marks of later", "inspect/run.blood", "    s.marks = back.marks.clone()\n", "", "chance"),
    ("a match hides what its packages know", "net/solo.blood", "{ sack.World.debug(w.game, mut d) }", "{}", "edit"),
    ("nobody says that too much ran", "inspect/past.blood", "        out.unknown = true\n", "", "past"),
    ("an eye that looks down is turned about", "debug_draw.blood", "else if ahead.y < 0.0 { math.Vec3.NEG_Z }", "else if ahead.y < 0.0 { math.Vec3.Z }", "debug"),
    ("an eye that looks up is turned about", "debug_draw.blood", "{ math.Vec3.NEG_Z } else { math.Vec3.Z }", "{ math.Vec3.NEG_Z } else { math.Vec3.NEG_Z }", "debug"),
    ("the map of a shadow turns about at noon", "render/view.blood", "sun.toward, sack.upward(sun.toward))", "sun.toward, if sun.toward.y.abs() > 0.999 { math.Vec3.Z } else { math.Vec3.Y })", "view"),
    ("an effect of a tool has a rule of its own for what is up", "vfx/view.blood", "let (ahead, right, up) = sack.Eye3 { pos: eye, target }.axes()", "let ahead = target.sub(eye).try_normalize() ?? math.Vec3.NEG_Z\n    let right = ahead.cross(if ahead.y.abs() > 0.999 { math.Vec3.Z } else { math.Vec3.Y }).normalize_or_zero()\n    let up = right.cross(ahead)", "view"),
    ("the sketch has no shadow at noon", "shot/light.blood", "toward.cross(sack.upward(toward))", "toward.cross(math.Vec3.Y)", "solid"),
    ("a label has a rule of its own for what is up", "gui/over.blood", "let (z, x, y) = eye.axes()", "let z = eye.target.sub(eye.pos).try_normalize() ?? math.Vec3.NEG_Z\n    let x = z.cross(if z.y.abs() > 0.999 { math.Vec3.Z } else { math.Vec3.Y }).normalize_or_zero()\n    let y = x.cross(z)", "over"),
    ("a click has a rule of its own for what is up", "inspect/pick.blood", "priv fn ray(scene: sack.Scene, at: math.Vec2) -> math.Vec3 {\n    let (ahead, right, up) = scene.eye.axes()", "priv fn ray(scene: sack.Scene, at: math.Vec2) -> math.Vec3 {\n    let ahead = scene.eye.target.sub(scene.eye.pos).normalize_or_zero()\n    let right = ahead.cross(if ahead.y.abs() > 0.999 { math.Vec3.Z } else { math.Vec3.Y }).normalize_or_zero()\n    let up = right.cross(ahead)", "pick"),
    ("the renderer stands its camera upright by a rule of its own", "render/view.blood", "look_to_rh(e.pos, toward, sack.upward(toward))", "look_to_rh(e.pos, toward, if toward.y.abs() > 0.999 { math.Vec3.Z } else { math.Vec3.Y })", "view"),
    ("marks take a field of view that the renderer does not have", "debug_draw.blood", "std.num.clamp(e.fov, 1.0, 170.0)", "e.fov", "debug"),
    ("light is mixed as numbers", "shot/picture.blood", "light: [render.linear(i.to_f32() / 255.0) for i in 0..256u64]", "light: [i.to_f32() / 255.0 for i in 0..256u64]", "flat"),
    ("light that adds covers", "shot/picture.blood", ".Add => p.lay(i, r, g, b, 0.0)", ".Add => p.lay(i, r, g, b, a)", "flat"),
    ("a filter that is half there takes all of its light", "shot/picture.blood", "{ was * (1.0 - a + x) }", "{ was * x }", "flat"),
    ("two projectors on one wall add up", "shot/picture.blood", "{ was * (1.0 - x) + x }", "{ was + x }", "flat"),
    ("a circle is a box", "shot/flat.blood", "if shape.round { half.x } else { 0.0 }", "0.0", "flat"),
    ("a shape turns the wrong way", "shot/flat.blood", "p.block(at, half, -d.rotation,", "p.block(at, half, d.rotation,", "flat"),
    ("an image turns the wrong way", "shot/flat.blood", "p.sprite(b, at, half, -d.rotation,", "p.sprite(b, at, half, d.rotation,", "flat"),
    ("an image is not mirrored", "shot/flat.blood", "if half.x < 0.0 { (part[2] * w, part[0] * w) }", "if false { (part[2] * w, part[0] * w) }", "flat"),
    ("a turned part shows its neighbour", "shot/flat.blood", "std.num.clamp(u + (ox * q.cos + oy * q.sin) * su, low_u, high_u)", "u + (ox * q.cos + oy * q.sin) * su", "flat"),
    ("a small image takes one pixel of many", "shot/flat.blood", "1.0, MOST_SAMPLES).to_u64()", "1.0, 1.0).to_u64()", "flat"),
    ("the zoom is left out of a shape", "shot/flat.blood", "shape.half.y * d.scale.y.abs()).scale(camera.zoom)", "shape.half.y * d.scale.y.abs())", "flat"),
    ("text begins at its place and has not its middle there", "shot/flat.blood", "f.measure(words.text, size) * 0.5", "f.measure(words.text, size) * 0.0", "flat"),
    ("the lines of the HUD lie on each other", "shot/flat.blood", "if k < i { above += labels[k].how.size * 1.25 }", "", "flat"),
    ("nobody hears of a thing that is nowhere", "shot/flat.blood", "            nowhere += 1\n            continue\n        }\n        match d.look", "            continue\n        }\n        match d.look", "flat"),
    ("nobody hears of a missing image", "shot/shot.blood", "    shelf.tell(scene.images, mut p)\n", "", "flat"),
    ("a border is as wide as the box", "shot/menus.blood", "std.num.clamp(0.5 - outside - b.border, 0.0, 1.0)", "cover", "menus"),
    ("a clip cuts nothing", "shot/menus.blood", "let o = r.overlap(clip).overlap(", "let o = r.overlap(", "menus"),
    ("a menu of another window is not stretched", "shot/menus.blood", "let grow = math.Vec2.new(p.width.to_f32() / q.width, p.height.to_f32() / q.height)", "let grow = math.Vec2.ONE", "menus"),
    ("a menu keeps its first letters", "shot/menus.blood", "else { return }\n    m.stamp = fonts.stamp()", "else { return }\n    if !m.texels.is_empty() { return }\n    m.stamp = fonts.stamp()", "menus"),
    ("nobody hears of a UI without a picture", "shot/menus.blood", "        p.leave_out(\"the menus, because the UI has no picture yet. Call `ui.show(mut cx) { mut v => .. }` in the hook `update`\")\n", "", "menus"),
    ("what is drawn last is in front", "shot/solid.blood", "if !(n >= l.near[row + x]) || n <= 0.0 { continue }", "if n <= 0.0 { continue }", "solid"),
    ("neighbours share their edge", "shot/solid.blood", "std.num.min(std.f64.ceil(right - 0.5).to_u64(), l.width.to_u64())", "std.num.min(std.f64.ceil(right + 0.5).to_u64(), l.width.to_u64())", "solid"),
    ("what lies behind the eye is not cut away", "shot/solid.blood", "if !cut {", "if true {", "solid"),
    ("backs show and fronts do not", "shot/solid.blood", "if area * hand.to_f64() >= 0.0 &&", "if area * hand.to_f64() < 0.0 &&", "solid"),
    ("a mirrored thing is inside out", "shot/solid.blood", "let hand: f32 = if stand.mirrored() { -1.0 } else { 1.0 }", "let hand: f32 = 1.0", "solid"),
    ("a missing model has its own colour", "shot/light.blood", "if shelf.has_figure(path) { d.color } else { PINK }", "d.color", "solid"),
    ("the sun throws no shadow", "shot/light.blood", "s.left_at(at, normal) } else { 1.0 }", "1.0 } else { 1.0 }", "solid"),
    ("a shadow falls the other way", "shot/light.blood", "near: s.end - p.dot(s.toward) }", "near: s.end + p.dot(s.toward) }", "solid"),
    ("the sun lights the far side", "shot/light.blood", "let steep = -suns[i].toward.dot(normal)", "let steep = suns[i].toward.dot(normal)", "solid"),
    ("a lamp has no end", "shot/light.blood", "let fade = (1.0 - r2 * r2) * (1.0 - r2 * r2)", "let fade = 1.0", "solid"),
    ("nobody hears of what is left out", "shot/light.blood", "p.leave_out(many(scene.cards.len(), \"card\"))", "{}", "solid"),
    ("a pose moves nothing", "shot/solid.blood", "if fits { all.view_of()[from_..from_ + n] }", "if false { all.view_of()[from_..from_ + n] }", "models"),
    ("a pose for other bones bends too", "shot/solid.blood", " && (f.skeleton == 0 || d.skeleton == 0 || f.skeleton == d.skeleton)", "", "models"),
    ("glass hides what is behind it", "shot/solid.blood", "DOTS[(y % 4) * 4 + x % 4] >= 1.0 - part", "true", "models"),
    ("a sheet with two sides has one", "shot/solid.blood", "&& !g.coats[f.coat.to_u64()].two_sided { return }", "{ return }", "models"),
    ("nothing glows", "shot/light.blood", ".scale(e.exposure).add(coat.glow.scale(e.glow))", ".scale(e.exposure)", "models"),
    ("a picture on a model does not repeat", "shot/bitmap.blood", "(place - std.f32.floor(place)) * side.to_f32() - 0.5", "std.num.clamp(place, 0.0, 1.0) * side.to_f32() - 0.5", "models"),
    ("a picture on a model does not get smaller far away", "shot/light.blood", "if under > 1.0 { std.f32.log2(under) + 0.5 } else { 0.0 }", "0.0", "models"),
    ("a picture on a model stands on its head", "shot/models.blood", "Step.around(place.y, h", "Step.around(1.0 - place.y, h", "models"),
    ("the pictures of two models are mixed up", "shot/shelf.blood", "k.picture = .Some(first + i)", "k.picture = .Some(first + i + 1)", "models"),
    ("a model stands where its file begins", "shot/models.blood", "else { stands[i] }", "else { math.Mat4.IDENTITY }", "models"),
    ("the camera does not adapt to the day", "shot/light.blood", "exposure: if exposure.is_finite() { exposure } else { 1.0 }", "exposure: 1.0", "models"),
    ("the camera does not look at its picture", "shot/light.blood", "let much = std.num.max(off.abs() - CALM, 0.0) * TAKES", "let much: f32 = 0.0", "models"),
    ("a lamp in a corner closes the camera", "shot/light.blood", "all.to_f32() * 0.95)", "all.to_f32())", "models"),
    ("a game that nobody sees hears nothing", "shot/shot.blood", "else { !p.is_even() }\n", "else { true }\n", "blank"),
    ("models that nobody sees count as seen", "shot/shot.blood", "{ seen > 0 ||", "{ true ||", "blank"),
    ("a game that is all menus is told that it is dark", "shot/blank.blood", "if scene.has_space() || !p.is_even() { return \"\" }", "if scene.has_space() { return \"\" }", "blank"),
    ("a clear picture does not make a stain clear", "shot/solid.blood", "let part = cover * if veil is .Some(q) {", "let part = cover * if veil is .Some(q) && q.from_ > 0.0 {", "models"),
    ("a ghost does not fade by its colour", "shot/solid.blood", "let part = std.num.clamp(s.opacity, 0.0, 1.0) * if alpha.is_finite()", "let part = std.num.clamp(s.opacity, 0.0, 1.0) * if true { 1.0 } else if alpha.is_finite()", "models"),
    ("leaves have no holes", "shot/solid.blood", "{ part >= q.from_ }", "{ true }", "models"),
    ("glass throws a shadow", "shot/light.blood", "            if k.cover is .Fade | .Glass { .. } { continue }\n", "", "models"),
    ("nobody hears of what fades", "shot/models.blood", "if look.cover is .Fade | .Glass { .. } {", "if look.cover is .Glass { .. } {", "models"),
    ("a painted surface takes the exposure", "shot/light.blood", "return color.add(coat.glow", "return color.scale(e.glow).add(coat.glow", "models"),
    ("an edge of a tile is where its last digits say", "shot/flat.blood", "std.f32.floor(low * 256.0 + 0.5) / 256.0 - 0.5", "low - 0.5", "flat"),
    ("a quarter turn keeps the width", "shot/flat.blood", "if std.f32.sin(turn).abs() > 0.5 {", "if false {", "flat"),
    ("nobody hears that the view was cut", "shot/shot.blood", "if view.x > MOST_SIDE.to_f32() ||", "if false && view.x > MOST_SIDE.to_f32() ||", "flat"),
    ("of two things in one place the first one shows", "shot/solid.blood", "!(n >= l.near[row + x])", "!(n > l.near[row + x])", "solid"),
    ("a turn that is no number counts as none", "shot/solid.blood", " + d.rotation.x + d.rotation.y + d.rotation.z + d.rotation.w", "", "solid"),
    ("bright colours never turn pale", "shot/light.blood", "let pale = 1.0 - 1.0 /", "let pale = 0.0 / ", "solid"),
    ("the first picture is kept without a word", "shot/compare.blood", "    if !(std.sys.Fs.exists(place) ?? false) {\n", "    if !(std.sys.Fs.exists(place) ?? false) {\n        let _ = p.save(place)\n        if p.width > 0 { return \"\" }\n", "compare"),
    ("faint things over a large area come and go", "shot/compare.blood", "(FAINT, faint, ", "(FAINT, 1000000, ", "compare"),
    ("a picture may differ anywhere", "shot/compare.blood", "if d.pixels <= most {", "if true {", "compare"),
    ("the last digits count", "shot/compare.blood", "pub steps: u8 = 8", "pub steps: u8 = 0", "compare"),
    ("a picture of another size is compared all the same", "shot/compare.blood", "if kept.width != p.width || kept.height != p.height {", "if false {", "compare"),
    ("the new picture is not saved", "shot/compare.blood", "if p.save(new) is .Some(why) { return why }", "", "compare"),
    ("a game that comes into the picture later is told that it is dark", "shot/host.blood", "APART * LOOKS, ..run", "APART, ..run", "host"),
    ("nobody hears that nothing shows", "shot/host.blood", "            t.why = why.clone()\n", "", "host"),
    ("a recording goes on after the moment", "shot/host.blood", ">= how.at { f.ends = true }", ">= how.at { }", "host"),
    ("the size of the window is left out", "shot/host.blood", "if how.size != math.Vec2.ZERO { f.view = how.size }", "", "host"),
    ("the menus of the game are lost", "shot/host.blood", "            s.there = true\n", "", "host"),
    ("a picture without menus says nothing", "shot/host.blood", "if menus.is_none() && ", "if false && ", "host"),
    ("a picture in which nothing shows says nothing", "shot/host.blood", "if !dark.is_empty() {", "if false {", "host"),
    ("every part has the camera of the first", "shot/shot.blood", "part.seen_by(scene, v, shelf, font)", "part.seen_by(scene, scene.views[0], shelf, font)", "parts"),
    ("a player sees the inside of their own head", "shot/light.blood", "        if d.hidden_from.to_u32() & who != 0 { continue }\n", "", "parts"),
    ("a window is as large as its first part", "shot/shot.blood", "if scene.views.is_empty() { return scene.camera.view }", "if true { return scene.camera.view }", "parts"),
    ("the size of the window is a guess although somebody knows it", "shot/host.blood", "let p = draw_in(view, out.scene,", "let p = draw_in(out.scene.camera.view.scale(2.0), out.scene,", "host"),
    ("a game without the folder assets fails", "headless/headless.blood", "if folder == \"assets\" && !(std.sys.Fs.exists(place) ?? true) { return out }", "", "files"),
    ("a kept picture has another limit than a new one", "shot/compare.blood", "image.Caps { max_pixels: MOST_SIDE.to_u64() * MOST_SIDE.to_u64() }", "image.Caps.default()", "compare"),
    ("every game of a package gets the menus of main", "tools/sack/shot.blood", "if !s.starts(game) {", "if false {", "shot"),
    ("nobody hears of a second UI", "tools/sack/shot.blood", "if !others.is_empty() {", "if false {", "shot"),
    ("a free place has the colour of the game", "shot/shot.blood", "else { sack.Color.BLACK })", "else { scene.background })", "parts"),
    ("a recording is not cut", "headless/headless.blood", " || s.frame + 1 == s.how.cut", "", "headless"),
    ("a test goes on without a file that nobody can read", "headless/headless.blood", "if !real.is_empty() && !lies_in(real, home) { continue }", "if (try std.sys.Fs.read(real)) is .Err(_) || !lies_in(real, home) { continue }", "files"),
    ("a path begins where the test was started", "headless/headless.blood", "return if first { path.clone() } else {", "return if true { path.clone() } else {", "files"),
    ("two games are built in one folder", "tools/sack/profile.blood", "\"build/.$what/$name\"", "\"build/.$what\"", "profile"),
    ("a closure inside of the brackets is overlooked", "tools/sack/shot.blood", "if c == '{' && depth == 0 && closure_at", "if false && closure_at", "shot"),
    ("the first file with a window counts", "tools/sack/shot.blood", "bones(text).contains(\"fn $name(\") { return s }", "bones(text).contains(\"fn $name(\") || true { return s }", "shot"),
    ("nobody hears that the asset folder is a guess", "tools/sack/shot.blood", "if !own && !s.unsure {", "if true {", "shot"),
    ("nobody takes the checksum with the bytes", "files.blood", "if !file.bytes.is_empty() { file.sum = .Some(sum_of(file.bytes)) }", "", "files"),
    ("an empty file is taken for a look", "files.blood", "if !file.bytes.is_empty() { file.sum", "if file.ok() { file.sum", "files"),
    ("a recording takes the checksum again", "record.blood", "if !known { hash = file.checksum() }", "if !known { hash = hash_of(file.bytes) }", "files"),
    ("a file is copied on its way into the game", "host.blood", "        files_arrive(mut cx.files, mut input)\n", "", "lend"),
    ("a job comes back when a thread is done", "jobs.blood", "(s.clock == clock || s.clock == .Either) && now >= s.due && now > s.left", "(s.clock == clock || s.clock == .Either) && (s.done.is_some() || now >= s.due) && now > s.left", "jobs"),
    ("a job without time comes back in the same step", "jobs.blood", " && now >= s.due && now > s.left", " && now >= s.due", "jobs"),
    ("a third of a second costs a step", "jobs.blood", "ns - 1000.0 - ns * 0.0000001", "ns", "jobs"),
    ("jobs stand still in a pause", "game.blood", "    cx.time.awake_ns += elapsed\n", "    if !cx.time.paused { cx.time.awake_ns += elapsed }\n", "jobs"),
    ("a job that nobody did comes back as it left", "jobs.blood", "            own.run()\n", "", "jobs"),
    ("a thread takes the only one of a job", "jobs.blood", "let own = if saved { j.sent[i].asked.clone() }", "let own = if false { j.sent[i].asked.clone() }", "jobs"),
    ("a save has a job that wants none", "jobs.blood", "            if !s.saved { continue }\n", "", "jobs"),
    ("a saved job forgets when it is due", "jobs.blood", "            out.u64(s.due)\n", "            out.u64(s.left)\n", "jobs"),
    ("a job of the other hook comes back too", "jobs.blood", "(s.clock == clock || s.clock == .Either) && ", "", "jobs"),
    ("nobody hears of two hooks", "jobs.blood", "            if j.mixed {\n", "            if false {\n", "jobs"),
    ("nobody hears of a job that waits", "jobs.blood", "now - s.due > LONG_DUE", "false", "jobs"),
    ("the first field gets all threads", "jobs.blood", "j.sent.find_index({ s => s.is_new() && r.soonest == .Some(s.time_left(r.time)) })", "j.sent.find_index({ s => s.is_new() })", "job_order"),
    ("a check with threads is content without a job", "jobs.blood", "            if !next.found { break }\n            add_desks(mut desks, w, n + 1)\n", "            add_desks(mut desks, w, n + 1)\n            if !next.found { break }\n", "jobs"),
]

# Name, file, what is there, what is there instead, what the compiler must say. Such a change is no mistake
# that a test could notice, so the engine must not compile.
REFUSED = [
    ("a new field in the window", "devices.blood", "pub struct Window {\n", "pub struct Window {\n    pub gamma: f32 = 1.0\n",
     "no snapshot knows what to do with `Window.gamma`"),
    ("a new field in the context", "game.blood", "pub struct Ctx {\n", "pub struct Ctx {\n    pub weather: u32 = 0\n",
     "no snapshot knows what to do with `Ctx.weather`"),
]


def blood(folder, *args):
    run = subprocess.run(["blood", "--db", f"{folder}/db", *args], cwd=folder, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    return run.returncode, run.stdout


def split(file):
    """The package and the file in it: `phys3/part.blood`, and `world.blood` for the core."""
    package, _, name = file.rpartition("/")
    return package or "sack", name


def home(package):
    """Where a package lies, seen from the root of the repository."""
    return package if "/" in package else f"engine/{package}"


def with_needs(packages):
    """These packages and all that they need."""
    out, todo = set(), list(packages)
    while todo:
        name = todo.pop()
        if name in out or not os.path.isdir(f"{ROOT}/{home(name)}"):
            continue
        out.add(name)
        with open(f"{ROOT}/{home(name)}/package.blood", encoding="utf-8") as f:
            lines = [line for line in f if not line.lstrip().startswith("//")]
        todo += re.findall(r'Dep \{ name: "(\w+)"', "".join(lines))
    return out


# What makes a build measure, as `sack profile` does it. The inspector needs that.
MEASURING = [
    ("pub const MEASURES: bool = false // sack profile", "pub const MEASURES: bool = true"),
    ("{ Reading {} } // sack profile", "{ Reading { ns: std.perf.now_ns(), allocs: std.perf.heap_allocs(), bytes: std.perf.heap_bytes() } }"),
]


def workspace(folder, packages=("sack",)):
    """A workspace with nothing but the engine's core, and these packages with what they need on top of it."""
    os.makedirs(folder)
    members = sorted(with_needs({"sack", *packages}))
    for package in members:
        shutil.copytree(f"{ROOT}/{home(package)}", f"{folder}/{package}")
    if "inspect" in packages:
        path = f"{folder}/sack/costs.blood"
        with open(path, encoding="utf-8") as f:
            text = f.read()
        for off, on in MEASURING:
            text = text.replace(off, on)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    shutil.copy(f"{ROOT}/package.lock", folder)
    with open(f"{ROOT}/workspace.blood", encoding="utf-8") as f:
        pin = re.search(r'toolchain: "(.*?)"', f.read()).group(1)
    with open(f"{folder}/workspace.blood", "w") as f:
        f.write(f'Workspace {{\n    toolchain: "{pin}"\n    members: [{", ".join(f'"{m}"' for m in members)}]\n}}\n')


def refused(folder, changes):
    """What compiled among `changes`, or was refused with another text."""
    workspace(folder)
    wrong = []
    for name, file, old, new, text in changes:
        path = f"{folder}/sack/{file}"
        with open(path, encoding="utf-8") as f:
            whole = f.read()
        if whole.count(old) != 1:
            wrong.append(f"{name}: {file} has the text {whole.count(old)} times, and it must be there once: {old.strip()}")
            continue
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(whole.replace(old, new))
        code, out = blood(folder, "check", "sack")
        if code == 0 or text not in out:
            wrong.append(f"{name}: the compiler must say \"{text}\", and it says:\n{out[:1200]}")
        else:
            print(f"mutations: refused: {name}", flush=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(whole)
    return wrong


def lane(folder, breaks):
    """`unnoticed` in a workspace of its own. Each has a cache of some hundred megabytes, so it goes when the lane is through."""
    try:
        return unnoticed(folder, breaks)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def unnoticed(folder, breaks):
    """What went unnoticed among `breaks`, each tried in the workspace `folder`."""
    workspace(folder, {split(b[1])[0] for b in breaks})
    wrong = []
    for package, tests in sorted({(split(b[1])[0], b[4]) for b in breaks}):
        code, out = blood(folder, "test", f"{package}/{tests}_tests.blood")
        if code != 0:
            return [f"{package}/{tests}_tests.blood fails without any break, so nothing can be learned from it:\n{out[:1200]}"]
    for name, file, old, new, tests in breaks:
        package, inside = split(file)
        path = f"{folder}/{package}/{inside}"
        with open(path, encoding="utf-8") as f:
            whole = f.read()
        if whole.count(old) != 1:
            wrong.append(f"{name}: {file} has the text {whole.count(old)} times, and it must be there once: {old.strip()}")
            continue
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(whole.replace(old, new))
        _code, out = blood(folder, "test", f"{package}/{tests}_tests.blood")
        failed = re.search(r"failed=(\d+) skipped=\d+ refused=(\d+)", out)
        if not failed or failed.group(2) != "0":
            wrong.append(f"{name}: the broken engine does not compile, so this proves nothing:\n{out[:1200]}")
        elif failed.group(1) == "0":
            wrong.append(f"{name}: no test in {tests}_tests.blood notices")
        else:
            where = re.search(r"assert failed in .*? \((\S+?)\)|blood trap: (\S+)", out)
            print(f"mutations: noticed: {name} ({where.group(1) or where.group(2) if where else 'failed'})", flush=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(whole)
    return wrong


def main():
    if "-h" in sys.argv or "--help" in sys.argv:
        print(__doc__)
        return
    breaks = [b for b in BREAKS if not sys.argv[1:] or b[0] in sys.argv[1:]]
    changes = [r for r in REFUSED if not sys.argv[1:] or r[0] in sys.argv[1:]]
    if not breaks and not changes:
        sys.exit("mutations: no break has that name. They are:\n" + "\n".join(b[0] for b in BREAKS + REFUSED))
    jobs = min(int(os.environ.get("JOBS", "3")), max(len(breaks), 1))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, ThreadPoolExecutor(jobs) as pool:
        # Breaks with the same test file go to one lane, so that each lane compiles as little as it can.
        breaks.sort(key=lambda b: (split(b[1])[0], b[4]))
        size = max(-(-len(breaks) // jobs), 1)
        runs = [pool.submit(refused, f"{tmp}/refused", changes)] if changes else []
        runs += [pool.submit(lane, f"{tmp}/lane{n}", breaks[n * size:(n + 1) * size]) for n in range(jobs) if breaks]
        wrong = [w for run in runs for w in run.result()]
    for w in wrong:
        print(f"mutations: {w}")
    if wrong:
        sys.exit(1)
    print(f"mutations: ok, the tests notice all {len(breaks)} breaks, and {len(changes)} changes do not compile")


main()
