# Playtesting

`flint playtest` answers the question an agent asks after every change: *does the game still play?* It plays a scene the way `flint play` does, with physics, the character controller, scripts, animation, particles and transitions, but with no window, no GPU and no sound device, on a fixed clock. Then it says what happened as one JSON report and exits 1 when anything failed.

```bash
flint playtest flint-examples/phase4_runtime.scene.toml \
    --input-script flint-examples/playtests/phase4_runtime.playtest.txt --exit-after 8
```

```text
PASS flint-examples/phase4_runtime.scene.toml: ended by exit_after at 8.000 s, 481 frames
  checks 10 of 10 held; assertions 1 places, 0 failed; script errors 0; warnings 0 at load, 0 while running
```

A screenshot shows what a frame looked like. A playtest shows what the game *did*: whether the player reached the bar, whether the bartender answered, whether the door opened. It says so in words a test can read, and the same run gives the same bytes every time.

To follow this guide you need a scene that loads (`flint check` says so). An input script or a test script is what turns the run from a smoke test into a test.

The run takes a scene, an input script and any test scripts, and plays the player's own frames with no window, GPU or sound device, each frame a fixed step of game time (1/60 s unless `--frame-step` says otherwise). It ends at the first of a script's verdict, `quit_game()`, a failed transition, `--exit-after` or `--timeout`, then writes its report and exits 0 or 1. The sections below take each part in turn.

```mermaid
flowchart TB
    scene["the scene<br/>and its project"] --> run
    inp["--input-script<br/>keys, pads, the pointer,<br/>expect and wait lines"] --> run
    ts["--test-script<br/>Rhai checks on an entity<br/>named playtest"] --> run
    run["the player's own frames<br/>no window, no GPU, no sound device<br/>a fixed step of game time a frame"]
    run --> ends{"ends at the first of:<br/>test_pass or test_fail, quit_game,<br/>a failed transition,<br/>--exit-after, --timeout"}
    ends --> rep["the report<br/>JSON with --json or --report"]
    rep --> ok(["exit 0<br/>nothing failed"])
    rep --> bad(["exit 1<br/>a check or assertion that failed, test_fail,<br/>any script error, a failed transition, a timeout,<br/>with --strict a load warning or a flint check finding"])
    class scene,inp,ts,rep file
    class run,ends kernel
```

<p class="diagram-key"><span class="file">files in and out</span><span class="kernel">the run</span></p>

## A playtest is an input script that asks questions

The input script `flint-player --input-script` plays (keys, pads, the mouse, touch; [the format](../cli-reference/overview.md#player-screenshots-hud-included)) takes two more verbs, `expect` and `wait`. Here is the tavern's, checked in beside the scene and run by `cargo test`:

```text
# Before anything moves
0.0  expect tavern_kitchen_door door.locked == true
0.0  expect bartender interactable.enabled == true

# To the bar: A strafes toward +X
0.2  down   KeyA
0.2  wait   player transform.position.x > 3.6 within 3
0.2  up     KeyA
0.3  expect bartender animator.speed > 1.3        # the bartender is alert
0.4  tap    KeyE                                  # "Welcome to the Rusty Flint!"
0.6  expect log bartender_greeted == true

# Up the hall to the front door
0.9  down   KeyW
0.9  wait   player transform.position.z > 8.6 within 6
0.9  up     KeyW
1.1  tap    KeyE
1.3  wait   event door_opened within 1
1.4  expect 1 entities where door.locked == true  # the kitchen's, still
```

An **`expect`** is asked once, on the first frame at or after its time. A **`wait`** is asked every frame from its time until it holds, and holds back every line after it. Those lines then play as much later as it waited, so `0.2 up KeyA` lets go of the key the frame the player reaches the bar, however long the walk took. A `wait` that doesn't hold `within` its seconds (10 by default) fails, and the lines after it go on from there. A script written with waits doesn't have to know how fast the character walks.

What a line asks is a [flint-query](../concepts/queries.md) condition, the same `field op value` that `flint query "entities where ..."` takes:

| Line | Holds when |
|------|------------|
| `expect <entity> <condition>` | the named entity meets the condition: `player transform.position.z > 1` |
| `expect entities where <condition>` | at least one entity does |
| `expect no entities where <condition>` | none does |
| `expect <n> entities where <condition>` | exactly *n* do |
| `expect persist <key> <op> <value>` | the `persist_*` store holds it: `persist coins >= 3` |
| `expect log <key> <op> <value>` | a script's `test_log(key, value)` last said it |
| `expect event <name>` | a `fire_event` (or the engine's own event) of that name has fired. For a `wait`, since the check before it settled, so `tap KeyE` then `wait event door_opened` sees the door the tap opened |
| `expect frame hud contains "<text>"` | a text the HUD drew on the last frame contains it (`lacks` for none does) |
| `expect frame style <name> on` | the style reached the last frame drawn (`off`: it didn't) |
| `expect frame draws <entity>` | the camera drew the entity or a part of it (a model's nodes) on the last frame; `frame draws no <entity>`: it drew none of it |

A field may name one element of a vector, by axis (`transform.position.y`, `velocity.x`: `x`, `y`, `z`, `w`) or by index from 0 (`transform.position[1]`, `path.points[3].x`); a path that finds nothing, past an array's end, is a check that doesn't hold ([Field Paths](../concepts/queries.md#field-paths)). The operators are `==`, `!=`, `<`, `<=`, `>`, `>=` and `contains`, and a value is a number, `true`/`false` or a quoted string.

The same lines work in `flint play --input-script`: there a failed check is printed with the exit report and the run exits 1.

## Seeing the frame: `--render`

A plain playtest draws nothing, which keeps it quick and runnable anywhere. `--render` gives it a renderer drawing into an offscreen texture instead of a window: the same player, the same frames, but each one drawn, scene and HUD, and never shown. Models load, so a missing one warns as it would in play. Then a playtest can keep pictures and ask what was drawn:

```bash
flint playtest flint-examples/phase4_runtime.scene.toml --render \
    --input-script playtests/bar.playtest.txt --exit-after 2 --width 960 --height 540
```

```text
0.2  down   KeyA
0.2  wait   player transform.position.x > 3.6 within 3
0.2  up     KeyA
0.3  wait   frame hud contains "Talk to Bartender" within 1
0.3  expect frame draws bartender
0.3  screenshot shots/at-the-bar.png
```

A **`screenshot <file>`** line writes the next frame drawn as a PNG, at the line's time (after any `wait` before it); `--screenshot <file>` with `--screenshot-at <s>` or `--screenshot-every <s>` does the same from the command line, as `flint play`'s flags do. Paths are from the working directory, and the frame is `--width` x `--height` pixels. A screenshot that is never written fails the run (`kind: "screenshot"`), and so does `--screenshot` without `--render`.

A **`frame`** line asks the last frame drawn, so it sees what was on screen at its time. `frame hud` reads the HUD's draw list (what `on_draw_ui` and the UI documents gave it), which a run without `--render` keeps too. `frame style` and `frame draws` ask the renderer, so without `--render` they fail, saying there was no frame. `frame draws` is the camera's culls: a draw with no bounds (a procedural `bounds` box, a wireframe) is never culled, so it always reads drawn. A `#` starts a comment, so a text a line looks for can't hold one.

Two rendered runs of the same scene, script and flags write the same report and the same PNGs, byte for byte.

### Filming at another size: `--pixels-per-point`

A HUD is laid out in points. With no flag a playtest takes the game's `[project.ui]` layout over the frame, and without one it is one pixel a point: a 1920-pixel frame is a 1920-point screen, so a HUD laid out for 1280 points draws two thirds the size. `--pixels-per-point <scale>` (as `flint-player`'s flag), or `--points-wide <n>` (as a shot list's `points_wide` says it, the scale being `--width / n`; with `--points-high`, the smaller of the two), keeps `--width` x `--height` as the frame's pixels and gives scripts the screen in points: `screen_width()`, the `draw_*` calls, the UI documents and `mouse_x()` read points, and the HUD, egui and point-sized styles (ASCII cells) draw at the scale. Screenshots, `frame` checks and an input script's `mouse` and `click` lines stay in pixels.

```bash
flint playtest scenes/show.scene.toml --render --width 1920 --height 1080 --points-wide 1280 \
    --screenshot-every 0.0333 --screenshot shots/f.png
```

Scripts see a 1280 x 720 screen, and the frame of a still scene is byte for byte the one `flint capture` films at `points_wide = 1280`. The text line says the points (`drew 31 frames at 1920x1080 (1280x720 points at 1.5 pixels a point), ...`), and the report's `render` gains `pixels_per_point`.

## Scripts have a say too

Four functions let a game's own scripts take part (the [test module](../reference/script-api.md#test)):

```rhai
fn on_interact() {
    // played, these say nothing unless the assertion fails
    test_assert(distance(self_entity(), get_entity("player")) <= 3.5,
                "the bartender only talks within reach");
    test_log("bartender_greeted", true);
}

fn on_update() {
    if get_field(get_entity("boss"), "health", "value") <= 0 {
        test_pass();          // end the playtest here, passing
    }
}
```

- `test_assert(cond, message)` fails the run when `cond` is false. Each place (file, line, message) is one entry in the report, however many frames it ran in: how often it held, how often it failed, and when it first failed.
- `test_fail(message)` ends the run failing; `test_pass()` ends it passing (unless something already failed). The first of the two stands.
- `test_log(key, value)` puts a value in the report's `log`, where an `expect log` line can read it.

In `flint play` they cost almost nothing: `test_assert` logs its failure once per place, `test_fail` logs once, and neither ends the game.

## The playtest's own scripts: `--test-script`

A check that needs logic (count the coins, compare two entities, watch a value over time) is too much for an `expect` line, and putting it in a game script mixes test code into the game. `--test-script <file>` keeps it beside the input script instead:

```bash
flint playtest scenes/level1.scene.toml --input-script playtests/walk.playtest.txt \
    --test-script playtests/coins.rhai --timeout 10
```

```rhai
// playtests/coins.rhai: never shipped, never named by the scene
let last_x = -1000.0;

fn on_update() {
    let x = get_position(get_entity("player")).x;
    test_assert(x >= last_x, "the player never walks back");
    last_x = x;

    let taken = 0;
    for coin in find_entities_with("coin") {
        if get_field(coin, "coin", "taken") == true { taken += 1; }
    }
    test_log("coins", taken);
    if taken == 3 { test_pass(); }
}
```

The playtest spawns an entity named `playtest` in the scene and attaches the file to it, loaded beside the scene's own scripts, so its top level and `on_init` run with theirs (in name order, as every script's do) and it has the whole script API. The path is from the working directory, as `--input-script`'s is; it is not searched for. The flag repeats: the second script's entity is `playtest_2`, the third's `playtest_3`, and each assertion and verdict in the report names its file and entity. `--dump playtest` shows the entity, which has a `script` component naming the file and nothing else. Each scene the run enters gets the scripts afresh, so their variables start over after a transition; what they recorded with `test_*` is kept for the run.

A file that isn't there stops the run before it starts (`start_failed`). One that doesn't compile is a script error at its line, and so is a scene that already has an entity named `playtest`. `--strict` holds the test scripts to the script API before the run, as it holds the scene's, so a misspelt function is a `preflight` failure even on a line the run never reaches.

## Steering it with a timeline: `--expression-timeline`

A scene a timeline steers (a showcase's director that takes `{"station": 6, "cut": true}` and moves the camera there) is played headless with the same file the player takes:

```bash
flint playtest demos/cascade/cascade.scene.toml --render     --expression-timeline demos/cascade/shots/timelines/06_dominoes.timeline.json     --screenshot shots/dominoes.png --screenshot-at 9
```

Each state reaches the scripts' `on_expression(state)` on the frame its `t` falls in, on the playtest's stepped clock, exactly as `flint-player --expression-timeline` delivers it on the game clock; an input script's `expect` lines and the scripts' `test_*` calls see what it did. Physics steps in a playtest, which `flint render --expression-timeline` doesn't, so this is the headless way to look at a station whose bodies have to fall first. A timeline that is missing or doesn't parse is a run that didn't start (`start_failed`), naming the file. There is no `--expression-listen`: a playtest runs as fast as it steps, so nothing outside the process could time a state to it.

## Starting from a save: `--save-from`

A playtest begins with an empty `persist_*` store, which tests a new player. To test a returning one, a save from an older version of the game, or a save that got corrupted, start it from a file:

```bash
flint playtest scenes/menu.scene.toml --save-from saves/v1_halfway.toml \
    --input-script playtests/continue.txt --json
```

The file's text becomes the default slot's and is loaded the way the player loads a save: its `[meta] version` is read, and when it is below the game's `[project] save_version`, the scripts' `on_persist_migrate(from)` runs before any `on_init`. A file that doesn't parse leaves the store empty and `persist_corrupt()` set, as in play. The run still writes nothing. `persist_save()` and slot switches go to memory, a corrupt file is set aside in memory rather than renamed `.bak`, and the file keeps the bytes it had. The report checks this: its `save.untouched` is false, and the run fails with a `save_from` failure, if the file changed while the run was going. A `--save-from` file that isn't there is a run that didn't start (`start_failed`), not an empty store.

The report's `persist` is the store at the end, and `save` says what the load found:

```json
"save": {
  "file": "saves/v1_halfway.toml", "loaded": "read", "keys": 2,
  "version": 1, "game_version": 2, "version_at_end": 2, "untouched": true
}
```

`loaded` is `read` or `corrupt` (with the parse `error`). `version_at_end` is the game's version once a script migrated the data, and stays at the file's when nothing did. An input script can check what the migration made with `expect persist gold == 30`.

## Hearing the sound

There's no sound card, but there is a mixer: kira with nothing on the other end, rendered a frame's game time at a time. Nothing is heard, and everything a script asks of the sound answers as it does in `flint play`: a one-shot plays for its length over its pitch, a loop until it is stopped, a fade takes its time, a bus ducks under another, `is_sound_playing` is true while the sound plays and `audio_position` moves with game time. So a script that queues voice lines on `is_sound_playing` starts each on the frame the last one ends, and its timing can be checked.

The report's `sound` counts what started, and the text says it in the audio package's `[sound]` lines, the ones `flint-player --exit-after` prints (they are its [exit lines](#a-packages-own-lines), so the report's `subsystems` has them too):

```text
PASS game.scene.toml: ended by test_pass at 2.817 s, 170 frames
  checks 0 of 0 held; assertions 3 places, 0 failed; script errors 0; warnings 0 at load, 0 while running
  [sound] 9 sounds started, 4 at once at most; 0 past their max distance, 0 stolen by the cap, 0 still decoding
  [sound] by bus: music 1, sfx 8
```

A test script reads the counts as the run goes, as the frame began: `sounds_playing()` (sounding now), `sounds_started()` (since the run began) and `sounds_started(name)` (that sound, found by its name as `play_sound` finds it).

```rust
// playtests/belfry.rhai
fn on_update() {
    if total_time() > 2.8 {
        test_assert(sounds_started("bell") == 8, "the carillon rang eight bells a row");
        test_pass();
    }
}
```

A sound a script, source or trigger names that is nowhere is in the report's `missing_sounds`; under `--strict` it fails the run. More in [Audio](../concepts/audio.md#sound-in-a-playtest).

## How a run ends and what fails it

A run ends at the first of these:

| `ended` | When |
|---------|------|
| `test_pass` / `test_fail` | a script called one |
| `quit_game` | a script called `quit_game()` |
| `scene_failed` | a scene transition failed |
| `exit_after` | game time reached `--exit-after` (10 s when neither it nor `--timeout` is given, unless a test script decides the run: below) |
| `timeout` | game time reached `--timeout`, a failure: the run should have ended itself by then |
| `start_failed` | the scene didn't load |

With neither `--exit-after` nor `--timeout`, the run still ends at 10 s, but what that end means depends on the test scripts. A `--test-script` that calls `test_pass()` anywhere in its file decides the run, so reaching 10 s without its verdict is a `timeout`, a failure that names the script, and the report's `awaits_verdict` lists it. A test script that only asserts or calls `test_fail()` doesn't decide the run, and the run passes at 10 s if nothing failed. A lap that a referee passes at 12 s therefore fails at 10 s rather than passing before the lap is done: give it `--timeout 30`, or `--exit-after 10` to pass at the end anyway. The call is found in the script's code, so a `test_pass()` in a comment doesn't count, and neither does one inside a module the script imports.

It **fails** on a failed `test_assert`, a `test_fail`, an `expect` or `wait` that didn't hold, **any** script error (load, compile or run time, each with its file and line), a failed transition, a timeout, and with `--strict`, any warning while the scene loaded and any sound named that is nowhere. `--strict` also runs [`flint check`](../cli-reference/overview.md#the-check-command) on the scene first and fails on what it finds, which catches what a run with no renderer can't see, such as a model that isn't there.

## The report

`--json` puts it on stdout, `--report out.json` in a file (both at once is fine). Every list is in a fixed order and every time is game time, so two runs of the same scene, script and flags give byte-identical reports. Add `--timings` for the wall clock, which then makes each run differ.

```json
{
  "passed": false,
  "ended": "exit_after",
  "failures": [
    { "kind": "script_error", "file": "scripts/game.rhai", "line": 4,
      "message": "director in on_update: Array index 5 out of bounds: only 2 elements" }
  ],
  "checks": [
    { "line": 2, "verb": "wait", "text": "player transform.position.x > 3.6",
      "due": 0.2, "at": 0.967, "passed": true, "found": "transform.position.x = 3.6657" }
  ],
  "assertions": [], "verdict": null, "script_errors": [ ... ],
  "warnings": { "counted": true, "at_load": 0, "while_running": 0, "messages": [] },
  "log": {}, "persist": {}, "entities": {},
  "perf": { "frames": 61, "fixed_steps": 60, "frame_step": 0.0167, "game_time": 1.0 }
}
```

| Key | What |
|-----|------|
| `failures` | every reason it failed: `kind` (`assertion`, `test_fail`, `check`, `script_error`, `scene`, `timeout`, `start`, `load_warning`, `sound`, `screenshot`, `save_from`, `preflight`), the message, and the file and line where there is one |
| `checks` | each `expect` and `wait`: its line, when it was due and settled, whether it held, and what was found (`2 matches: door1, door2`, `no entity named \`dor\``) |
| `assertions`, `verdict`, `log` | what scripts said |
| `awaits_verdict` | the test scripts that call `test_pass()`, when neither `--exit-after` nor `--timeout` was given, which made the default end a timeout; left out when there are none |
| `script_errors` | as `flint render --report json` lists them: file, line, column, entity, callback, message, count |
| `warnings` | the engine's warnings by message, counted while loading and while running (a library's, such as the Vulkan loader's, are left out, as the load summary leaves them out) |
| `persist` | the `persist_*` store at the end |
| `entities` | with `--dump <name>` (repeatable), that entity's components at the end |
| `perf` | frames, fixed physics steps and game time |
| `render` | with `--render`: the frame's `width` and `height` in pixels, `pixels_per_point` when it isn't 1, `frames` drawn, and the renderer's `draw_calls` and `culled_draws` summed over them |
| `screenshots` | each PNG written: `file`, `at` (game time), `width`, `height` |
| `sound` | what the sound did, on the game clock: `started`, `by_sound` (by the name each sound is kept under), `by_bus`, `most_at_once`, `playing_at_end`, and when there are any `missing_sounds`, `unknown_buses` and `ducks` (how many times each bus went down); left out of a build without the audio package |
| `save` | with `--save-from`: the file, what loading it found, its version, the game's and the data's at the end, and whether the file is `untouched` |
| `subsystems` | each package's exit lines by the name of the subsystem that said them (`"audio": ["[sound] ..."]`), in the order it said them; left out when none said anything ([A package's own lines](#a-packages-own-lines)) |

### A package's own lines

A package's subsystem can end a run with lines of its own, the ones `flint-player --exit-after` prints after its `[perf]` lines: the audio package's `[sound]` counts, the living package's `[living]` and `[wooze]` lines, or what a networking package might say, `[net] online in <room>: 412 states sent, 409 heard`. A playtest prints them after its own lines and keeps them in the report's `subsystems`, by subsystem, so a referee reads `report["subsystems"]["net"]` instead of every game repeating them through `test_log`.

The report must read the same every run, so a playtest asks for the lines the game's clock decides. Without `--timings`, a subsystem leaves out what the wall clock decides, its milliseconds and what a time budget settled: living's line is then the scene's shape (`[living] 38 props on 12 lineages, 8 poses a ring`), with no ring counts against its pose budget and no blending times. `--timings` brings them back, and the run then differs from the last. A package's subsystem reads which it is from `ReportCtx::repeatable` in its `exit_report`.

## What a playtest leaves out

A playtest is the player without the presentation. Without `--render` there's no renderer, so models aren't loaded and nothing a script reads off a drawn frame (`raycast_meshes`, `world_to_screen`'s last view) means anything. A `terrain` is still ground: its heights are read with no GPU, so the player stands on it and `terrain_height()` answers as it does in `flint play`; with it, the frame is drawn but never presented, and the F2 to F4 panels, GPU timing and frame captures stay off. There's no sound device, but the sound is mixed on the game clock with nothing heard ([Hearing the sound](#hearing-the-sound)). Saves stay in memory: a playtest starts with no save file, or with the one `--save-from` names, and writes none. Hot reload is off. `random()` is seeded as in any stepped run (`--seed` picks another), and scripts see a screen of `--width` x `--height` points. A script that reads `timestamp()` still sees the wall clock, and its run won't repeat.

## Flags

| Flag | |
|------|--|
| `--input-script <file>` | Keys, pads, the pointer, and `expect` / `wait` lines |
| `--test-script <file>` | The playtest's own Rhai checks, on an entity named `playtest` (repeatable: `playtest_2` ...) |
| `--expression-timeline <file>` | Feed `on_expression` from this timeline at its game times |
| `--exit-after <s>` | End here, passing if nothing failed (default 10, a timeout when a test script calls `test_pass()`) |
| `--timeout <s>` | End here as a failure |
| `--frame-step <s>` | Game seconds a frame (default 1/60) |
| `--seed <n>` | `random()`'s seed |
| `--strict` | A load warning fails it; so does what `flint check` finds |
| `--dump <entity>` | That entity's components at the end (repeatable) |
| `--report <file>` | Write the JSON report there too |
| `--timings` | Wall-clock times in the report, and a package's wall-clock figures in its lines |
| `--width`, `--height` | The screen scripts see, in points (1280 x 720); with `--render`, the frame's pixels |
| `--pixels-per-point <f32>`, `--points-wide <n>`, `--points-high <n>` | The scale: scripts see `--width` x `--height` over it, and with `--render` the HUD draws at it. Without them, the game's `[project.ui]` layout over the frame, else one pixel a point |
| `--render` | Draw every frame offscreen: models load, the HUD is painted, screenshots and `frame` checks see it |
| `--screenshot <file>` | Write the frame at `--screenshot-at` as a PNG (needs `--render`) |
| `--screenshot-at <s>` | When (default 0) |
| `--screenshot-every <s>` | Numbered frames every so many seconds from then |
| `--save-from <file>` | Start from this save, loaded as the player loads one; the file is left as it is |
| `--expression-timeline <file>` | Feed the scripts' `on_expression` from this timeline on the run's game clock (the format is `flint-player --expression-timeline`'s) |
| `--schemas <dir>` | As for every command |
