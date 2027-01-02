# Records, saved runs and updates

## Keep a high score

For a record, use `cx.save.keep_max("best", points)` after the score changes. It returns true for the first score or a new record. Equal or lower scores leave it alone. For a race time use `keep_min` instead. Read the record with `cx.save.read<u64>("best") ?? 0` where the menu shows it. The host writes save changes after the frame, so no file operation belongs in the game rule.

This complete small example checks the save value in memory, without a window or a file:

<!-- program: high_score -->
```blood
namespace guide.high_score

test "a kept score survives a worse result" {
    let cx = sack.Ctx {}
    let points: u64 = 3
    assert cx.save.keep_max("best", points)
    assert !cx.save.keep_max("best", points - 1)
    assert cx.save.keep_max("best", points + 1)
    assert cx.save.read<u64>("best") == .Some(4)
}
```

## 9. Save the whole run and go on later

<!-- find: checkpoint the game, save and continue, resume the complete run. -->

`sack.snapshot` turns the world and the context into bytes. `sack.restore` reads them back, and the run goes on as if it had never stopped. A snapshot from another build of the game is refused, and the message names the field that changed.

<!-- program: saving -->
```blood
namespace guide.saving

@derive(Copy, sack.Component)
pub struct Dice { pub shows: u64 = 1, pub again: sack.Timer = sack.Timer.new() }

@derive(sack.World)
pub struct Table { pub ids: sack.Entities = sack.Entities.new(), pub dice: sack.Store<Dice> = sack.Store.new(), pub sum: u64 = 0 }

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Table, mut cx: sack.Ctx) }

/// Rolls every dice four times a second.
@derive(System)
fn roll(mut dice: sack.Store<Dice>, mut sum: u64, mut rng: sack.Rng, time: sack.Time) {
    sack.each(mut dice) { _, mut d => if d.again.every(time, 0.25) {
        d.shows = 1 + rng.below(6)
        sum += d.shows
    } }
}

impl sack.Game for Table {
    fn start(mut cx: sack.Ctx) -> Table {
        let w = Table {}
        for _ in 0..3 {
            let e = w.ids.spawn()
            w.dice.add(e, Dice {})
        }
        w
    }
    fn fixed_update(mut w: Table, mut cx: sack.Ctx) { System_for_roll(mut w, mut cx) }
}

test "a run that is read back rolls the same numbers" {
    let t = sack.headless<Table>(seed: 5)
    t.step(100)
    let saved = sack.snapshot(t.world, t.cx)?
    t.step(200)

    let later = sack.headless<Table>()
    sack.restore(mut later.world, mut later.cx, saved)?
    later.step(200)
    assert later.world.sum == t.world.sum && later.dump() == t.dump()

    // Bytes that are not a snapshot change nothing, and the error says why.
    let went = try sack.restore(mut later.world, mut later.cx, [1, 2, 3])
    assert went is .Err(e) && e.text().contains("not a snapshot") && later.dump() == t.dump()
}

fn checkpoint(mut save: sack.Save) {
    save.keep_run("checkpoint")
}

fn continue_run(mut save: sack.Save) {
    save.resume_run("checkpoint")
}

test "a checkpoint resumes the saved world after another frame" {
    let t = sack.headless<Table>(seed: 5)
    t.step(60)
    checkpoint(mut t.cx.save)
    t.step(1)
    let sum = t.world.sum
    t.step(60)
    continue_run(mut t.cx.save)
    t.step(1)
    assert t.world.sum == sum
}

test "Table holds together" { assert sack.try_game<Table>() == "" }
```

A game rarely calls the two itself. A system with `mut save: sack.Save` does it with one line each:

| Line | What it does |
|---|---|
| `save.keep_run("slot 1")` | Saves the run after this frame, with the other save data |
| `save.resume_run("slot 1")` | Goes on with that run after this frame. `start` may call it too |
| `save.has_run("slot 1")` | Says whether there is a run to go on with, for a menu or in `start` |
| `save.has_old_run("slot 1")` | Says whether there is a run from an older version, which cannot go on |
| `save.run_trouble()` | Says why the last of these did not work, or nothing |
| `save.write("farm", farm)` | Keeps progress, and outlives a version. A farm or an idle game uses this one, and reads it in `start` |

A saved run is for going on where the player stopped. It is lost when a new version of the game changes a component. A menu says so in its own words when a run is lost. Ask before you build it, because it cannot borrow `cx` while `show` has it:

```
let (go_on, old) = (cx.save.has_run("slot 1"), cx.save.has_old_run("slot 1"))
let sent = w.ui.show(mut cx) { mut v =>
    if go_on { v.button("Go on", .GoOn) } else if old { v.text("Your last run is from an older version. Begin a new one.") }
}
```

What outlives a run, such as a record, belongs in the save data and not in the world. The world goes back to what it was. Read a record where you show it, with `save.read<Profile>("profile") ?? Profile {}`. A copy in the world would go back with the run, and the title would forget a win. `draw_title` in [`examples/saltglass/shell.blood`](https://github.com/Stephanvs/Bloodsack/tree/main/examples/saltglass/shell.blood) reads it that way. So do the files that `cx.files.read` brought, and one that was still on its way is asked for again. What the player chose for this computer stays as it is now: the keys in `input.bindings`, `cx.wish(..)`, `window.fullscreen`, the options and the language of a `gui.Ui`, and the output and the bus volumes of a `sound.Mixer`.

For a record, `cx.save.keep_min("best-seconds", seconds)` and `cx.save.keep_max("best-points", points)` keep the first typed value or a strict improvement, returning whether it is a new record. Equal or worse values write nothing; there is no invented high or low sentinel. They use the same old-save handling as `read` and `write`. Call them from `fixed_update` or `update`, where saving is allowed.

The clips of a mixer, the assets of the package `assets`, and rigs are not in a snapshot. They stay as the running game loaded them, so load them before you go on with a run.

A button that was down at the save and is up when the run goes on gives `released` once, so nothing stays held. `input.interrupted()` says that the player did not let go of it.

A resource with `sack.Dump` written by hand needs `save`, `load` and `shape` too. `@derive(sack.Saved)` does the work of all three, also for private fields, and each is one line that calls it. The doc comment of `sack.Saved` shows them. `sack.try_game` names the field that lacks them.

### When the next version saves something else

A player who gets an update still has the save of the version before. `save.read` takes from it all that fits the type as it is now:

| The type has now | The player gets |
|---|---|
| a new field | its default, or `.None` for an `Option` |
| a field less | the rest |
| a larger kind of number, or a new variant of an enum | the old value |
| no room for the old value: a number that is too large, a variant that is gone | the default of that field. An entry of a list or a map is left out |
| another name for a field | the default, unless the field says its old name with `alias` |

So give every field a default. Leave the defaults out only where parts must fit together: a field without one is needed whole, and when a single value in it does not fit, the struct around it is not read at all. A list or a map without a default is needed whole in the same way.

A save that does not fit takes a few times as long to read as one that does, until the game writes it anew. For a profile nobody notices: 6 KB take a quarter of a millisecond. A large land of some megabytes takes 0.1 to 0.2 s, so read it once in `start` and not in every picture.

<!-- program: updates -->
```blood
namespace guide.updates

/// What outlives a run. In version 1.0 `victories` was `wins`, and the two names were one field `name`.
@derive(Eq, Show, std.Json)
pub struct Profile {
    @std.Json(alias: "wins") pub victories: u32 = 0
    pub first: str = ""
    pub last: str = ""
    /// The old field stays as an `Option` until its value has moved.
    @std.Json(omit_empty) pub name: Option<str> = .None
    pub garden: Garden = Garden { width: 1, plants: [0] }
}

/// These two belong together, so neither has a default.
@derive(Eq, Show, std.Json)
pub struct Garden { pub width: u32, pub plants: Vec<u8> }

/// Reads the profile, and moves what an older version kept elsewhere.
fn profile_of(save: sack.Save) -> Profile {
    let p = save.read<Profile>("profile") ?? Profile {}
    if p.name is .Some(whole) {
        let parts: Vec<str> = whole.split(" ")
        p.first = parts[0].clone()
        if parts.len() > 1 { p.last = parts[1].clone() }
        p.name = .None
    }
    p
}

/// The file with the saves, as version 1.0 left it on a disk. Never change it, and add the next one below it.
const V1_0: str = r#"[{"key":"profile","text":"{\"wins\":41,\"name\":\"Ada Lovelace\",\"garden\":{\"width\":2,\"plants\":[3,1]}}"}]"#

test "a player of 1.0 keeps all of their progress" {
    assert sack.old_save<Profile>(V1_0, "profile") == ""
}

@derive(sack.World)
pub struct Title { pub ids: sack.Entities = sack.Entities.new() }
impl sack.Game for Title { fn start(mut cx: sack.Ctx) -> Title { Title {} } }

test "the old name moves into the two new fields" {
    let t = sack.headless<Title>(saves: sack.salvage(V1_0).entries)
    let p = profile_of(t.cx.save)
    assert p.victories == 41 && p.first == "Ada" && p.last == "Lovelace" && p.garden.plants == [3, 1]
    t.cx.save.write("profile", p)
    t.step(1)
    assert t.cx.save.file().contains("victories") && !t.cx.save.file().contains("name") && t.problem_text() == ""
}
```

`old_save` answers with a line for each value that is not read, so a field that was renamed without `alias` shows up in the test and not at a player's. When a field is gone on purpose, say so: `gone: ["combo", "bag[].weight"]`, where `[]` stands for every entry of a list or a map.

For the constant, copy the `saves.json` of a game that you have played. It is in the folder with the name that you gave `platform.play`: in `%APPDATA%` on Windows, in `~/.local/share` on Linux, and in `~/Library/Application Support` on macOS. Or print `t.cx.save.file()` in a test.

Nothing is lost for good. Before a game writes over a save that its type does not read whole, a copy of it goes to `profile/old`, in the same file and at the same moment, and the next one to `profile/old2`. When the game first writes that key, `sack run` prints a line for each value that did not fit, and `t.problem_text()` has them in a test. A field that the type does not know shows in `old_save` alone. A later version can still fetch a copy with `save.read<Profile>("profile/old")`. There are at most five. The first one stays for ever, because it is from before the first change, and of the others the newest four. So leave the names from `profile/old` to `profile/old5` to the engine.

A damaged file is another matter, and rare, because the engine writes a second file and renames it when the disk has it. Then all entries that are whole are read, and the file as it was stays beside the new one as `saves.damaged.json`. Your player does not see what `sack run` prints, so tell them on the title page: `let damage = cx.save.damage()` before `show`, and `if damage != "" { v.text(damage) }` in it.

## What next

[Back to the first hour](../guide.md), or continue with [Tests, pictures and finding mistakes](testing.md).
