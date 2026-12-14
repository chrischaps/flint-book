# Packages

> **Package:** `engine`, the kernel: every game has it. `flint package` and `flint build` are kernel commands, in every build.

A game should carry only the engine it uses. A kart racer has no reason to link a rhythm judge, and a puzzle game has none to load the schemas of living props. So the engine comes in **packages**: a package is a name a game lists in its `flint.toml`, and everything that name brings with it. That means the crates linked into the player and the CLI, the components, archetypes and scene tables in the game's schemas, the script modules its scripts can call, and the commands that work on them. A package the game leaves out isn't there at all. Its components don't validate, its functions aren't in the script API, and its code isn't in the binary.

Each package has a manifest, `packages/<name>/package.toml`, that says what it owns. So a tool or an agent can ask what exists without compiling anything, and a test in the engine holds every crate, schema, script module and command of the tree to exactly one manifest. The design is [ADR 0136](https://github.com/chrischaps/Flint/blob/main/docs/adr/0136-the-package-model.md).

This page is for anyone who decides what a game is built from: which packages there are, how a game lists them, and what happens when a scene uses one the list leaves out.

One line of `[packages]` reaches everything the package's manifest names. With `living` as the example:

```mermaid
flowchart LR
    line["flint.toml, under packages<br/>the living line"] --> man["packages/living/package.toml<br/>what the package owns"]
    man --> sch["schemas<br/>living_prop, shallow_wooze,<br/>the living and wooze scene tables"]
    man --> mod["script modules<br/>living, wooze, debug"]
    man --> crt["crates, linked by flint build<br/>flint-living, flint-wooze"]
    man --> flg["command-line flags of its own"]
    man --> req["what it requires<br/>procgen comes along"]
    class line,man,sch file
    class mod,crt,flg,req pkg
```

<p class="diagram-key"><span class="file">a file</span><span class="pkg">the package's part of the game</span></p>

## The packages

| Package | Tier | What it brings | Comes with |
|---|---|---|---|
| `engine` | kernel | The kernel: the ECS, scenes, schemas, cameras, input, UI, the renderer and its style frame (the style mask, its two views, looks, palettes, the glyph atlas and user styles), scripting, the player and the CLI | |
| `physics` | standard | Rapier bodies, colliders and joints on the fixed step (`collider`, `rigidbody`, `joint`), and the `physics`, `physics_2d` and `nav` script modules | |
| `first-person` | standard | A first-person walker on Rapier's character controller (`character_controller`, the `player` archetype), and the eye the camera and listener follow | `physics` |
| `audio` | standard | Sound: the mixer and its buses, `audio_source` and `audio_trigger`, the `audio` script module, and the web's AudioWorklet | |
| `animation` | standard | Clips on one clock: `animator`, property clips, layers, crossfades, sequences and cues, `tween`, and the `animation` and `tween` script modules | |
| `flipbook` | standard | Sprite-sheet clips (`.sprite.toml`) played through `animator`, the `animated_sprite` archetype and the `flipbook` script module ([2D Sprites](sprites-2d.md)) | `animation`, `sprite` |
| `particles` | standard | Particle emitters and reusable effects: `particle_emitter`, `particle_effect`, the `particle` script module, the F3 Particles panel and the effect editor | |
| `rig` | standard | Skeletons and their clips from glTF, node clips, layers composed joint by joint, two-bone IK and bone probes (`skeleton`, `ik_two_bone`, `bone_probe`), and the model previewer, `flint edit <model>.glb` ([Animation](animation.md)) | `animation` |
| `terrain` | standard | Heightmap ground: chunks, splat-map layers, a heightfield, the `terrain` component and script module, the terrain's draws, and the terrain editor | |
| `grass` | standard | Compute grass over a ground: `grass_ground`, and a terrain's grass when `terrain` is in too ([Grass Ground](grass-ground.md)) | |
| `ocean` | standard | The sea, lakes and rivers (`ocean`, `water_body`), foam round what floats (`ocean_contact`), and the `ocean` script module ([Ocean](ocean.md)) | |
| `sprite` | standard | Sprites as billboards and 2D quads, with their 2D text, anchors, fills and parallax: `sprite`, `ui_text`, `screen_anchor`, `ui_fill`, `parallax`, and the `sprite` and `screen_ui` script modules ([2D Sprites](sprites-2d.md)) | |
| `panels` | standard | Comic panels: the `[panels]` table lays the frame out as a page of views, each with its own camera and look, and the `panels` script module ([Comic Panels](comic-panels.md)) | |
| `procgen` | standard | Models and textures made from procgen specs, at load and with `flint gen` | |
| `debug-hud` | standard | The player's F3/F4 debug panels | |
| `ascii` | standard | The ASCII style: the frame in glyphs, per entity with `ascii_style`, the `edges` debug view and two looks | |
| `pencil` | standard | The pencil style: hatching and contours on paper, per entity with `pencil_style`, and five looks | |
| `watercolor` | standard | The watercolor style: washes on paper, per entity with `watercolor_style`, and its look | |
| `kuwahara` | standard | The Kuwahara style: the frame painted in brush pools, and its `ink_wash` look | |
| `contour` | standard | The contour style: ink lines from depth and luminance edges, which can boil | |
| `reality` | standard | The reality styles (`matrix`, `blood`, `drunk`, `tron`, `underwater`) and the deprecated render modes' styles | |
| `display-bloom` | standard | The display bloom style: a glow over the displayed picture that crosses glyph cells | |
| `palette-style` | standard | The palette style (named `palette` in a scene): the picture in a palette's colours, flat, dithered or in blocks | |
| `invert` | standard | The invert style: the finished picture's negative | |
| `user-styles` | standard | A game's own styles, `styles/*.shader.toml` and their WGSL, loaded through a style source, and `flint style new`, `check` and `prelude` ([User-Authored Styles](user-styles.md)) | |
| `living` | feature | Living props and the wooze field: `living_prop`, `shallow_wooze`, `[living]`, `[wooze]`, and the `living`, `wooze` and `debug` script modules | `procgen` |
| `music` | feature | Music sessions: `music_session`, stems on buses, the conductor and the beat, and the `music` and `conducted` script modules | `audio` |
| `rig-2d` | feature | Cutout and mesh-deform 2D rigs: bone clips with events and blending, and skinned sprites (`cutout`, `sprite_mesh`) ([2D Skeletal Animation](skeletal-2d.md)) | `animation`, `rig`, `sprite` |
| `vehicle` | feature | Raycast-wheel vehicles on a Rapier body, with arcade assists, and the `vehicle` script module | `physics` |
| `ai` | feature | AI asset generation, AI-written procgen specs and the cost ledger | `procgen` |

One package lives outside the engine. `rhythm`, charts judged against the music with 1 kHz pad capture, is in its own repository, [chrischaps/flint-rhythm](https://github.com/chrischaps/flint-rhythm), the first package the engine doesn't carry (#2175). It comes with `music` and `audio`, and a game lists it by its source rather than by a version alone:

```toml
[packages]
music = "*"
rhythm = { version = "^0.1", git = "https://github.com/chrischaps/flint-rhythm" }
```

`flint build` fetches it and builds a `flint` and player with it. The engine's own manifest names it under `[outside]`, so an engine-only `flint` says where it lives wherever a game reaches for it: `rhythm = "*"` is a `bad-manifest` error whose hint is the line above, and `flint music chart` and `flint music calibrate` exit 2 with the same line.

The **tier** says who has a package without asking:

- **kernel**: every game. It is never listed and can't be left out.
- **standard**: every game unless its `[packages]` sets it to `false`.
- **feature**: only a game whose `[packages]` lists it.

`flint package list` prints this table from the manifests, with every crate, component, archetype, scene table, script module and command each one owns. Each concepts chapter of this book states its package on its first line, and the [Script API Reference](../reference/script-api.md) groups its modules by package.

## A game lists what it uses

`[packages]` in `flint.toml` lists the packages the game uses. `flint init` writes it empty, with a comment, so a new game is the kernel and the standard packages. The 2d template writes eighteen `= false` lines instead (`physics`, `first-person`, `rig`, `particles`, `terrain`, `grass`, `panels` and `ocean`, the nine [style packages](#the-style-frame-and-the-styles) and `user-styles`), each with a comment saying what deleting it brings back, and lists `sprite` as a range on the version the engine carries (`sprite = "^0.1.0"`), so a 2D game starts without what a flat game has no use for and keeps its sprites, sound, animation, flipbooks, procgen and the F3 panels:

```toml
[packages]
living = "*"        # a feature package: in only when listed
debug-hud = false   # a standard package: in unless set to false
```

- **With the table**, the game has the kernel, every standard package not set to `false`, every feature package listed, and what those come with (`living` brings `procgen`).
- **Without the table**, the game has every package, as before packages existed. A project that never writes it changes nothing.
- A value is a version requirement (`"*"` or `"^0.1"`), `false`, or a table naming where the package comes from ([below](#where-a-package-comes-from)). A requirement is checked against the package's version on disk, unless a source can meet it. `vehicle = "^0.9"` with vehicle at 0.1.0 is a `bad-manifest` error in `flint check`, `flint build` and every command that loads schemas, naming the line, both numbers and the package's `package.toml`, and its hint offers `vehicle = "^0.1"`, the range on the version on disk, or `"*"`. `"*"` is any version. A package's own `engine` range is held to the kernel's `api` the same way, and each `[requires]` range to the required package's version: `flint check`, `flint package list` and `flint build` name both numbers and both files.
- A package the game's engine doesn't know yet is not left out. A `flint` newer than the game's `engine/` subtree has packages the subtree has no manifest for; the list could not name one, so the player runs it, whatever its tier. After a `git subtree pull` the manifests know it, and the list says.

`flint init` also writes the table for the `flint` that runs it. A `flint` that a game's own `flint build` made can lack a standard package. FlintKart's sets `procgen = false`, for example. An empty table lists every standard package, so that `flint` would refuse the project it had just written: `flint check` and `flint render` would stop with `unbuilt-package`. So for each standard package the running `flint` lacks, init writes a line under a comment that names the `flint` file, and its summary lists the package under `Left out:`:

```toml
procgen = false        # not in the flint above
```

To have the package back, delete its line and run `flint build`, which builds a `flint` with what the table lists. A `flint` with every standard package writes the table as described above.

The list decides what the game's schemas and script API hold. A scene, prefab or script that uses a package the list leaves out is an `unlisted-package` error in `flint check`, `flint validate` and `flint script check`, and its hint is the line to add. That includes a field another package gives its meaning: a `music_session` with a `chart` in a game that lists `music` alone gets ``the field `music_session.chart` is read by the `rhythm` package, which this engine doesn't carry: it lives at https://github.com/chrischaps/flint-rhythm``, with the hint to add `rhythm = { version = "^0.1", git = "https://github.com/chrischaps/flint-rhythm" }` and run `flint build`. A name no package has, such as `livng = "*"`, is a `bad-manifest` error that says `did you mean `living`?`. The player agrees with `flint check` even when it was built with the package: `flint play` words the scene's load summary the same way, and runs none of a left-out package. Its props stand still, its script modules are "not enabled", and one line at the scene's entry names `[packages]` and the line to add. With `procgen = false` no spec is made: a model or texture a spec names loads from its file, as in a build without procgen, and the line counts the names (`the scene's 1 asset named by a spec (rock) load from files, where there are any`). `flint render` follows the same list. [Packages a game uses](../guides/building-a-game-project.md#packages-a-game-uses) has the rules in full and the commands' output.

A web bundle follows the same list. `flint bundle` packs and lists only the schema folders of the packages the game has, so a game that doesn't list `living` ships no `living_prop` and no `[wooze]`. A packed scene that uses a left-out package is refused with the same `unlisted-package` error and hint `flint check` gives, and nothing is written. A game with no `[packages]` table bundles as it always did, with every package's schemas.

## Where a package comes from

A package's folder comes from one of three places. By default it is the engine the game carries (its `engine/` subtree, or the checkout its schemas name). A `[packages]` line can name another:

```toml
[packages]
toy = { version = "^0.2", git = "https://github.com/someone/flint-toy" }   # the newest release tag that fits
vehicle = { version = "*", git = "https://github.com/chrischaps/Flint", tag = "vehicle-v0.1.0" }  # one release
spring = { version = "*", path = "../spring" }                              # a folder, from flint.toml's
sprite = "^0.3"                                                             # the engine's, or the default source
```

- **`git`** reads the repository's release tags: an annotated `<name>-v<version>` tag whose message opens with the package's manifest head ([Releasing a package](https://github.com/chrischaps/Flint/blob/main/scripts/CLAUDE.md#releasing-a-package-2117-adr-0145-sections-1-7-and-13)). `flint build` takes the newest release that meets the line, every `[requires]` range naming the package, and whose `engine` range admits this engine's API. A pre-release is taken only when the line names one. `tag = ".."` or `rev = ".."` pins one, and the line's `version` is held to it. The URL is `https://`, `ssh://`, `git@host:path` or `file://`.
- **`path`** is a folder holding a `package.toml`, relative to `flint.toml`. One at the version the engine carries with different files is refused, naming both folders: bump one of them.
- **A bare requirement** the carried package doesn't meet is looked up in the default source: `FLINT_PACKAGE_SOURCE`, else `[sources] default` in `flint.toml`, else the engine's repository.

```toml
[sources]
default = "https://github.com/someone/flint-fork"
```

**Only `flint build` fetches** (its `--dry-run` too, since the plan needs the versions). It keeps one bare mirror a repository in the user cache (`%LOCALAPPDATA%\flint\git\..`, or `$XDG_CACHE_HOME/flint/git/..`; `FLINT_PACKAGE_CACHE` moves it), fetched with `--filter=tree:0`, and fetches again only when what the mirror holds meets no line. `--offline` makes a needed fetch an error naming the source. The package is written out for this engine in the game's `.flint/packages/<name>-<version>/` (`.flint/` is in `flint init`'s `.gitignore`), each crate's `Cargo.toml` with nothing inherited from a workspace, its Flint dependencies pointed at this build's copies, and a Cargo version of its own (`0.2.0+g<commit>`), so it never meets the carried crate of its name. A carried package that depends on the replaced one is written out again beside it, pointed at the new copy. So is a game's own package whose crate depends on it, its manifest and crates only: the copy is what the launcher builds, and every other command still reads the package in the game's `packages/`, so an edit there shows without a build. A game's own binary whose `Cargo.toml` names the original crate is refused, with the line to write; so is a `[requires]` range the new version misses, naming both. The plan says which version it took and why, in one line:

```text
source    toy 0.2.0 from https://github.com/someone/flint-toy (toy-v0.2.0, 05cfa2fceb16): the newest release of "^0.2" for engine 0.1.0; 0.3.0 is newer and needs engine ^9.0 (this game's is 0.1.0)
```

Every other command reads `.flint/packages/` and never fetches: `flint package list` names each package's `source`, and `flint check`, `play` and `render` see the fetched package's schemas and script modules. With the folder missing, or written for another line, `flint check` reports a `bad-manifest` error naming `flint build`. The web player has no launcher for a fetched package yet: `flint build --web` and `flint export web` refuse a game that names a source.

### `flint.lock`: what resolved, committed

A tag can be moved and a range can match a newer release tomorrow, so two machines building one `flint.toml` could build two games. `flint build` (its `--dry-run` too) writes what it resolved beside `flint.toml`, in `flint.lock`, and the game commits it. Every game with a `[packages]` table has one, a game that takes nothing from a source too:

```toml
# Written by `flint build` (ADR 0145): the version, source and commit each
# package in the build resolved to. Commit it. `flint build` builds what it
# names while flint.toml still admits it; `flint build --locked` refuses any change.

[engine]
api = "0.1.0"
source = "subtree"
commit = "1a2b3c4d5e6f708192a3b4c5d6e7f8091a2b3c4d"

[packages.audio]
version = "0.1.0"
source = "engine"

[packages.toy]
version = "0.2.0"
source = "https://github.com/someone/flint-toy"
tag = "toy-v0.2.0"
commit = "05cfa2fceb16d1e0c2a3b4c5d6e7f8091a2b3c4d"
files = "sha256:9c1e..."
```

- **`[engine]`** is the kernel's API version, `subtree` for an engine carried at `engine/` (with the engine commit its last `git subtree pull` names) or `path` for any other.
- **A carried package** is its version and `source = "engine"`, so an engine pull rewrites only the lines whose versions moved, and that diff is the review of what the pull changed. A game's own package is `source = "game"`.
- **A git package** is its repository, tag, commit and `files`, a SHA-256 of its folder. **A path package** is `source = "path"`, its folder as `flint.toml` writes it, and `files`, which catches a folder edited without a version bump.

It is sorted, one table a package, LF on every platform, and written only when what resolved changed: two machines write the same bytes, a build that changes nothing writes nothing, and a merge conflict is one package's lines. While a line still admits the release the lock names, `flint build` keeps it over a newer one, and builds the locked commit even when its tag has since moved, saying so:

```text
source    toy: toy-v0.2.0 now names commit 5d0e71c2a9f3; flint.lock's 05cfa2fceb16 is built (take toy's table out of flint.lock to take the new one)
```

**`flint build --locked`** builds only what the lock names. It refuses a missing lock, a requirement the lock doesn't meet, a tag whose commit moved (it fetches each repository first to see), files that differ, and a carried version an engine pull moved, naming the package and both values:

```text
Error: --locked, and this build differs from flint.lock:
  toy: its files differ at version 0.2.1: flint.lock's sha256:4be1..., now sha256:a07c... (a folder edited without a version bump)
Run `flint build` without --locked to write the lock again, and commit it
```

CI and an agent on another machine build with it. `flint check` warns, `stale-lock`, when `flint.toml` (or the engine's packages, or a path package's files) and the lock disagree, and `flint build` clears it. `flint bundle` and `flint export web` say the same lines and pack no lock.

## Asking what is used

You don't have to work the list out by hand. `flint package used` reads the project's scenes, chunks, prefabs and scripts and names the package of each component, archetype, scene table and script call it finds, and of each procgen spec a scene names. It reads fields too. A package can give its meaning to a field of another package's component (its `[provides] fields`), so in a game built with `rhythm`, a `music_session` that sets `chart` names `rhythm` as well as `music`: rhythm is what judges the chart, and without it the scene plays as music alone. An engine-only `flint` doesn't name it here; `flint check` does, as above. `--write` adds what it found to `[packages]`, and keeps every line already there:

```bash
flint package used
flint package used --write
```

A standard package is in unless set to `false`, so a list of what was found still gives the game procgen. When nothing the scan reads names a procgen spec, `flint package used` also prints `procgen = false   # nothing scanned uses it` as a line to add. `--write` leaves that line for you to write, because it changes what `flint build` gives the game. `debug-hud` is never suggested, since no file can show the F3/F4 panels in use.

## Building the game

The list also decides what the binaries link. A `flint` or `flint-player` links what it was compiled with, whatever the list says, so after changing the list you build the game's own pair:

```bash
flint build --dry-run
```

`--dry-run` prints the plan: the packages in and out and why, the Cargo features of each binary, the exact `cargo build` command, and where the two binaries will land. `flint build` runs it (`--release` for optimized binaries), in the engine the game carries in `engine/`, or the checkout its schemas name. A binary that lacks a package the list names refuses to play or render that game, and `flint check` reports an `unbuilt-package` error whose hint is `flint build`. [Building the game](../guides/building-a-game-project.md#building-the-game-flint-build) has the output and the details.

## Adding a package, start to finish

Say a game wants living props. Its scene gains a `living_prop` entity, and then `flint check` leads the rest: each error it reports names the next step, until it reports none.

```mermaid
flowchart TB
    start(["a scene gains a living_prop"]) --> chk["flint check"]
    chk --> q{"what does<br/>it report?"}
    q -- "unlisted-package" --> l["list the package in flint.toml<br/>by hand, or flint package used --write"]
    l --> chk
    q -- "unbuilt-package" --> b["flint build<br/>a flint-player and a flint with living"]
    b --> chk
    q -- "no problems" --> p(["flint play and flint render<br/>draw the props"])
    class start,l,b you
    class chk kernel
```

<p class="diagram-key"><span class="you">what you do</span><span class="kernel">the kernel</span></p>

1. **`flint check` says what's missing.** The new entity is an `unlisted-package` error: `the component `living_prop` is the `living` package's, and [packages] doesn't list it`, with the hint `add `living = "*"` under [packages] in flint.toml`.
2. **List it.** Run `flint package add living`, which writes `living = "^0.1.0"` under `[packages]` in `flint.toml` and keeps every other line, or `flint package used --write`, which adds every package the project reaches. `procgen` comes along, since `living` needs it.
3. **Rebuild.** `flint check` now passes the scene and, while the old `flint` has no `living`, reports `unbuilt-package` with the hint to run `flint build`. Run it (`flint build --dry-run` first to see the plan). The first time, before the game has a `flint` of its own, run the engine's from the project root: `cargo run --manifest-path engine/Cargo.toml -p flint-cli -- build`.
4. **Play.** `flint check` is clean, and `flint play` and `flint render` draw the props.

Leaving a package out is the same in reverse. Remove its line, or set a standard package to `false`. `flint check` names every scene and script that still uses it, and `flint build` makes binaries without it.

## A package is a folder

An engine package lives in `packages/<name>/`: its `package.toml`, its crates under `crates/`, and its schemas under `schemas/`, laid out as the engine's are. Nothing outside that folder names it. The stock `flint-player` and `flint` read the manifests when they build. A manifest's `[rust]` table names the crate whose player part (`player::PACKAGE`) and commands (`cli::extensions()`) the launchers list, and the engine's schema folder brings every package's `schemas/` with it.

A player knows only the schemas of the packages it has. One built or launched without `living` reads no `packages/living/schemas`, whether the engine's tree on the disk holds it or a bundle packed it, and the web player carries only the schema text of the packages it was built with. Its load summary calls a `living_prop` an `unknown-component`.

What a player built without a package still says of it comes from the manifest too. A scene that uses the package's components or scene tables (its `[provides]`) hears one line when it's entered, with the manifest's `[without] does` and what to build: ``[living] this player is built without the `living` package: the scene's living_prop, [wooze] stand still; run `flint build` in the project for a player with it``. That line is the only thing said of those names. Such a player doesn't read the package's schemas, so the scene's load summary would otherwise call `living_prop` an `unknown-component`. It leaves them to the line instead, and `flint playtest` counts one warning for them. Where `[packages]` leaves the package out, the line gives the line to add before `flint build`, and the load still says `unlisted-package`. The `[without] policies` names are game-state names a game may give in every build, so a state that pauses `living` still registers where living isn't built. A package's own command-line flags are its own as well: living registers `--compare` and `--split` through the Package API (`Registry::player_args`), and a player built without it has neither.

```toml
[without]
does = "stand still"
policies = ["living"]
```

Cargo can't read a manifest, so one script writes the lines it needs. `scripts/package-sync.py` writes a generated block in `crates/flint-player/Cargo.toml` and `crates/flint-cli/Cargo.toml`: the `packages` feature (every package, which both binaries' defaults turn on), and for each package its feature and an optional dependency on its crate. Two more manifest tables become lines there. `[rust.devices]` names what the launchers' device features turn on in the package's crates, as `crate/feature`. The sound card, gamepads and the editors' file dialogs are the features `sound`, `gamepad` and `dialogs`, and a build without one has no such device library. (The sound card's was `audio` until the audio package took that name.) `[with.<other>]` names a part that needs another package listed too, and it's turned on only when both are. A game's own package takes the same two tables, which `flint build`'s launcher reads in place of the script ([A game's own packages](../guides/building-a-game-project.md#a-games-own-packages)):

```toml
# packages/procgen/package.toml
[rust]
player = "flint-procgen"
cli = "flint-procgen-cli"

[rust.devices]
dialogs = ["flint-procgen-cli/dialogs"]

[with.terrain]
features = ["flint-procgen/terrain"]
```

So a stock binary learns of a package from its manifest by two roads, and neither is an edit by hand: the script's generated Cargo lines say what to compile, and each launcher's build script lists the package's player part and commands in the binary.

```mermaid
flowchart TB
    m["packages/NAME/package.toml<br/>build features, rust, rust.devices, with.OTHER"] --> s["scripts/package-sync.py"]
    s --> p["crates/flint-player/Cargo.toml<br/>between the package-sync markers:<br/>a feature and an optional dependency<br/>for each package"]
    s --> c["crates/flint-cli/Cargo.toml<br/>the same two blocks"]
    m --> br["each launcher's build script<br/>lists the package's player part<br/>and its commands"]
    p --> bin(["the stock flint-player and flint"])
    c --> bin
    br --> bin
    class m,p,c file
    class s,br kernel
    class bin host
```

<p class="diagram-key"><span class="file">a file</span><span class="kernel">the engine's tooling</span><span class="host">a binary</span></p>

Adding a package is two steps:

```bash
# 1. create packages/<name>/ (package.toml, crates/, schemas/)
# 2. write the generated lines; the next cargo command adds the crate to Cargo.lock
python3 scripts/package-sync.py
```

Until the script runs, the launchers have no feature for the new package, and both binaries name the script. A `flint` built from the tree reads the folder's manifest, so a command the package provides exits 2: the package's folder is in `packages/`, neither launcher has a feature for it yet, and the step is `python3 scripts/package-sync.py` from the engine's root, then a build. `flint build` for a game that lists the package is refused the same way: neither flint-player nor flint-cli has its feature, so run the script in the engine it names, then `flint build` again. A game that lists the package hears the same from the checks that hold a list to the binary: `flint check` reports `unbuilt-package`, and `flint play`, `flint-player` and `flint render` refuse to run, each naming the script and the engine first and `flint build` after. A package the launchers already have, which the game left out, still gets the advice above: list it under `[packages]` and run `flint build`.

Removing one is deleting the folder and running the script again. Nothing else is edited by hand: no kernel crate's source names a package, the player's and the CLI's included (`scripts/package-names-check.py` holds every crate the engine's manifest lists, with a short list of exceptions, each waiting on the issue that removes it), and `scripts/ci.sh` fails on a stale block with `package-sync.py --check`, naming the command. The packages above are written the same way: no package's feature is written by hand in either `Cargo.toml`, and the script refuses one that is.

CI holds this on every pull request with a toy package (`tests/fixtures/packages/toy`). It has one component, a spring pulled in each fixed physics step, its own script module and a command, which is what a vehicle package needs. `scripts/package-toy.py` copies it into `packages/toy/`, runs the script, builds the stock binaries and plays a scene that uses it. Then it deletes the folder, builds again, and checks that the checkout is back byte for byte. A package that would need an edit anywhere else fails that build.

## One rule over the crate graph

What a package's crates may depend on is one rule, and `scripts/package-deps-check.py` holds the whole workspace to it on every pull request ([ADR 0138](https://github.com/chrischaps/Flint/blob/main/docs/adr/0138-the-standard-packages.md), decision 6). It reads `cargo metadata --no-deps` and every manifest: a crate belongs to the package whose `[provides] crates` names it, and the `engine` manifest's crates are the kernel's. Every normal and build dependency counts, optional or not, on any target; a dev-dependency doesn't, since a test links what it tests.

1. **A kernel crate depends on no package's crate.** The one allowance is the stock launchers' list: a line inside the `# package-sync:dependencies` block of `crates/flint-player/Cargo.toml` or `crates/flint-cli/Cargo.toml`, which the script writes, and it must be `optional`.
2. **A package's crate depends only on** the kernel, its own package's crates, the crates of a package its `[requires]` names, and, as an optional dependency that only the features its `[with.<other>]` lists turn on, the crates of that other package. `[requires]` is read as written: rig-2d uses animation's crate, so rig-2d lists `animation` although `rig` already brings it.
3. **Exceptions** are one list in the script, each naming the issue that ends it. One fails when its edge is gone, and when its issue is closed. One is left: procgen's wooze-field check, which reaches living's `flint-wooze` until #1659 moves it into living.

A failure names both crates, both packages and the fix:

```text
package-deps-check: flint-music (the `music` package) has a dependency on flint-living (the `living` package), which packages/music/package.toml's [requires] doesn't list: add `living = "*"` to its [requires], or make the dependency optional under `[with.living]`
```

`scripts/package-check.sh` builds what the rule allows: the player and the CLI with no package, the standard tier, each package alone with what it requires, and all of them.

## The style frame and the styles

Stylized rendering is split in two ([ADR 0143](https://github.com/chrischaps/Flint/blob/main/docs/adr/0143-the-style-frame-stays-the-kernels-and-the-styles-leave.md)). The **style frame** is the kernel's: the style mask and its views (`mask_view`, `edges_view`), the passes that blend, fade, reveal and tear a style in, looks, palettes, the glyph atlas, the `style` and `style_field` script modules and `flint style list`. The **styles** are values the frame draws, and each built-in family is a standard package of its own (the nine in the table above). A package registers its styles and looks on the Package API (`Registry::style`, `Registry::look`) and has no render feature and no subsystem. A game's own styles, the `.shader.toml` files, are the `user-styles` package's: it registers a style source (`Registry::style_source`), which the scene's style registry asks for the styles a scene can see, so the frame never reads a style file ([User-Authored Styles](user-styles.md)).

So a game takes the families it draws. A pixel-art game can keep `palette-style` and leave the other eight out, and the 2d template sets all nine to `false`. A scene that names a left-out style hears which package it is: `flint check` says `unlisted-package`, the player says once that the scene draws as the plain scene, and a script's `set_entity_style(e, "ascii")` is refused with ``no style named `ascii` (the `ascii` package's style, and [packages] in flint.toml leaves it out)``. The `style` and `style_field` modules keep working with no style package in: they name styles through the registry, so a game's own styles and user styles answer them.

`scripts/package-names-check.py` holds the line on every pull request. Its names come from the packages, so a new family is held with no edit: every style a manifest gives a table (`post_process.styles.<name>` in `[provides] fields`), each such package's components and each look under `packages/<name>/styles/`. Such a name as a word of any name in `flint-render` fails, as a file (`tron.rs`), a Rust or WGSL identifier (`tron_step`) or a Cargo feature, and so does one as a string in any kernel crate. `register_styles!` lists the frame's two views and nothing else, and no kernel crate compiles in a look. The few words that are the frame's own say why in the script: `matrix` is a camera's, `palette` the kernel's palettes. Every golden held byte for byte through the moves.

## The kernel alone

A game can leave every package out. CI's `kernel 2d` job (`scripts/package-kernel-2d.py`) runs `flint init --template 2d`, sets the rest of the standard tier to `false` too, and runs `flint build`. Then it checks that the build's cargo tree holds no package's crate and that `flint check` passes, and it plays the scene with `flint playtest` and an input script: WASD moves the sprite and the HUD draws. Built with no device option, the player links 298 crates with no package, 356 with the standard tier and 364 with every package.

## The renderer draws with no feature

The renderer's features are packages too: particles' and the terrain's draws, GPU skinning (with `rig`), the ocean, grass, sprites and comic panels each join the renderer through its render-feature seam ([ADR 0141](https://github.com/chrischaps/Flint/blob/main/docs/adr/0141-the-render-feature-seam.md)), and a game that leaves one out builds none of its pipelines. Three checks keep it that way on every pull request:

- **`flint-render` names no feature.** `scripts/package-names-check.py` fails when a package's name is a word of any name in the renderer's crate: a file (`ocean.rs`), a Rust or WGSL identifier (`OceanPipeline`, `grass_time`, `fn ocean_wave`) or a Cargo feature. A feature moved back into the renderer is found under its own name, whether or not it names its package. The few words still there are listed by file, each with its reason: the billboard the core draws for a sprite, the 2D band, a frame description's views.
- **The kernel draws alone.** CI's GPU job builds `flint` and `flint-player` with no package and runs the kernel's own golden cases (`crates/flint-cli/tests/golden/`); each package's cases live in its folder (`packages/<name>/goldens/`) and are skipped by name. Where a case belongs is read from its files, as `flint package used` reads a game: a component, a scene table, a script module, and a glTF model with skins, which only `rig` draws (its manifest's `[provides] model_parts = ["skin"]`). A list whose cases need a second package says so with `[suite] with = ["rig"]`.
- **Every golden holds with all.** The same job runs every list on the build with every package. No pull request that moved a feature out changed a golden's bytes.

`scripts/package-check.sh` builds each of these packages alone, with what it requires, and all together.

## Where the commands are

| Command | What it answers |
|---|---|
| `flint package list` | Every package of the engine, then the game's own: tier, version, requirements, build features, and what it owns. `--built` lists only those this `flint` was compiled with ([The `package` Command](../cli-reference/overview.md#the-package-command)) |
| `flint package used` | The packages the project's files use, by file and item (a skinned model names `rig`); `--write` lists them in `flint.toml` |
| `flint build` | Builds the project's `flint-player` and `flint` with the listed packages; `--dry-run` prints the plan ([The `build` Command](../cli-reference/overview.md#the-build-command)) |
| `flint script api` | The script functions the game has; in a project it ends naming the modules its list leaves out |
| `flint check` | `unlisted-package` for a use of a left-out package, `unbuilt-package` for a binary that lacks a listed one (and at each script call of its functions), `bad-manifest` for a line that names no package |
