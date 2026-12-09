# Architecture Overview

Flint is a 57-member Cargo workspace: 56 engine crates and the `tools/arch-analyzer` binary. The 19 crates under `crates/` are the **kernel**, which every game has. The other 37 live under `packages/<name>/crates/` and belong to the 31 **packages** a game picks from. Dependencies run one way, from the binaries down to `flint-core`.

This page is the map. Read the first three diagrams and you know where everything is. The rest is reference.

| If you want to know | Read |
|---|---|
| What the parts are and how they stack | this page |
| What runs in one frame, and in what order | [A Frame, Start to Finish](frame.md) |
| How a scene file becomes a world and then a picture | [From Files to a Frame](files-to-frame.md) |
| Which crate depends on which | [Crate Dependency Graph](crate-graph.md) |
| What a package is and how a game lists one | [Packages](../concepts/packages.md) |

## The shape in one picture

A Flint game is a folder of files. A **host** is a program that reads those files and runs the engine over them. The engine is a kernel that is always there, and packages that are there when the game lists them.

```mermaid
flowchart TB
    you(["You, or a coding agent"])
    subgraph files["A game is files"]
        direction LR
        f1["scenes<br/>.scene.toml"]
        f2["schemas<br/>components, archetypes"]
        f3["scripts<br/>.rhai"]
        f4["assets<br/>glTF, PNG, sound"]
        f5["flint.toml<br/>the project, its packages"]
    end
    subgraph hosts["Hosts: programs that run the engine"]
        direction LR
        h1["flint<br/>the CLI"]
        h2["flint-player<br/>desktop"]
        h3["the web player<br/>wasm"]
        h4["flint-android"]
        h5["a game's own binary"]
    end
    subgraph kernel["The kernel: in every game"]
        direction TB
        k1["Play<br/>the frame loop, scripts, input, the Package API"]
        k2["Draw<br/>the wgpu renderer and its style frame"]
        k3["World<br/>scenes, schemas, the ECS, queries, constraints, assets"]
        k4["flint-core<br/>ids, transforms, errors, the file layer"]
        k1 --> k2 --> k3 --> k4
    end
    subgraph pkgs["Packages: what the game lists"]
        direction TB
        p1["standard<br/>physics, audio, animation, particles, terrain, sprites, the styles, ..."]
        p2["feature<br/>living, music, rhythm, vehicle, rig-2d, ai"]
    end
    you -- "writes" --> files
    you -- "runs" --> hosts
    files -- "read by" --> hosts
    hosts -- "embed" --> kernel
    pkgs -- "register through flint-package" --> kernel
    class you you
    class f1,f2,f3,f4,f5 file
    class h1,h2,h3,h4,h5 host
    class k1,k2,k3,k4 kernel
    class p1,p2 pkg
```

<p class="diagram-key"><span class="file">a file</span><span class="host">a host</span><span class="kernel">the kernel</span><span class="pkg">a package</span></p>

Four things follow from this shape, and most of the engine's rules are one of them:

- **The files are the game.** A scene on disk is the source of truth. Every host re-reads it, and nothing lives only in an editor's memory. That is why an agent can build a game with a text editor and the CLI.
- **Every host runs the same engine.** `flint play` is `flint-player` embedded in the CLI, and the web page, the Android activity and a game's own binary all call the same launch code. A scene plays the same in each.
- **The kernel never names a package.** A package registers what it brings (a subsystem in the frame, a style, a script module, a command) through the small `flint-package` crate. Leave a package out and its code is not in the binary.
- **Components are data.** A component is a TOML value described by a schema file, not a Rust type, so a game adds one without compiling anything.

## Kernel and packages

A package is a name a game lists under `[packages]` in its `flint.toml`, and everything that name brings: crates, schemas, script modules, commands. Its **tier** says who has it without asking.

```mermaid
flowchart TB
    subgraph f["feature: in only when listed"]
        direction LR
        f1["living<br/>needs procgen"]
        f2["music<br/>needs audio"]
        f3["rhythm<br/>needs music, audio"]
        f4["vehicle<br/>needs physics"]
        f5["rig-2d<br/>needs animation,<br/>rig, sprite"]
        f6["ai<br/>needs procgen"]
    end
    subgraph s["standard: in unless set to false"]
        direction LR
        s1["simulation<br/>physics, first-person,<br/>animation, rig,<br/>flipbook, particles"]
        s2["world and sound<br/>terrain, grass, ocean,<br/>sprite, panels,<br/>procgen, audio"]
        s3["nine style families<br/>ascii, pencil, watercolor,<br/>kuwahara, contour, reality,<br/>display-bloom,<br/>palette-style, invert"]
        s4["debug-hud<br/>the F3 and F4 panels"]
    end
    subgraph k["kernel: always in"]
        direction LR
        engine["engine<br/>the 19 crates under crates/"]
    end
    g["a game's own packages<br/>packages/ in the game's repository"]
    f -- "build on" --> s
    s -- "build on" --> k
    g -- "build on" --> k
    class engine kernel
    class s1,s2,s3,s4,f1,f2,f3,f4,f5,f6,g pkg
```

One list has three effects, and they always agree:

| `[packages]` decides | So a left-out package |
|---|---|
| which schema folders load | has components that don't validate (`unlisted-package`) |
| which script modules exist | has functions that aren't in the script API |
| which crates `flint build` links | has no code in the game's binaries |

[Packages](../concepts/packages.md) has the table of all 30 and the rules. `flint package list` prints it from the manifests.

## How the kernel's crates stack

An arrow means "depends on". Only the direct edges are drawn (a crate also reaches everything below the crates it points at), so the picture is the whole kernel.

```mermaid
flowchart TB
    cli["flint-cli<br/>the flint binary"]
    android["flint-android"]
    player["flint-player<br/>the frame loop"]
    viewer["flint-viewer<br/>the scene editor"]
    widgets["flint-widgets<br/>egui widgets, the F4 panel"]
    package["flint-package<br/>the Package API"]
    script["flint-script<br/>Rhai"]
    render["flint-render<br/>wgpu"]
    constraint["flint-constraint"]
    runtime["flint-runtime<br/>clock, input, events"]
    scene["flint-scene<br/>TOML scenes"]
    query["flint-query"]
    geometry["flint-geometry<br/>splines, waves, rays"]
    import["flint-import<br/>glTF"]
    ecs["flint-ecs<br/>the world"]
    asset["flint-asset"]
    schema["flint-schema"]
    pixels["flint-pixels"]
    core["flint-core"]
    pk(["36 package crates"])

    cli --> player
    cli --> viewer
    android --> player
    player --> package
    player --> query
    viewer --> widgets
    viewer --> constraint
    widgets --> package
    package --> script
    package --> render
    script --> runtime
    script --> geometry
    render --> geometry
    render --> scene
    render --> import
    render --> pixels
    constraint --> query
    runtime --> ecs
    geometry --> ecs
    query --> ecs
    scene --> ecs
    scene --> asset
    import --> asset
    ecs --> schema
    schema --> core
    asset --> core
    pk -. "build against" .-> package
    player -. "optional: the game's list" .-> pk
    cli -. "optional" .-> pk
    class cli,android,player host
    class viewer,widgets,package,script,render,constraint,runtime,scene,query,geometry,import,ecs,asset,schema,pixels,core kernel
    class pk pkg
```

Three seams in this stack are worth knowing by name:

- **`flint-package` is the only door for a package.** A package's crate depends on it and never on `flint-player` or `flint-cli`. The two launchers list package crates as optional dependencies, written by a script from the manifests, and `flint build` turns on the ones the game lists.
- **`flint-script` does not depend on `flint-render`, and neither depends on a package.** Scripts change the game by writing the world or by queuing a command for the host. See [From Files to a Frame](files-to-frame.md#a-scripts-call-becomes-an-effect).
- **`flint-core` holds the file layer.** Every runtime read goes through `flint_core::vfs`, which is how the same code reads a folder on the desktop and a `.flintpack` bundle in the browser.

The complete table, with every package crate and every optional edge, is generated on [Crate Dependency Graph](crate-graph.md).

## The hosts

| Host | What it is | Runs |
|---|---|---|
| `flint` (`flint-cli`) | The command line. Most commands are headless and print one JSON document with `--json`. | `check`, `validate`, `query`, `render`, `playtest`, `capture`, `gen`, `bundle`, `export`, and the windows: `edit`, `play` |
| `flint-player` | The standalone desktop player | One game, in a window |
| The web player | `flint-player` built for `wasm32` with trunk | A `.flintpack` bundle from any static server ([Publishing to the Web](../guides/publishing-to-the-web.md)) |
| `flint-android` | A `GameActivity` (`FlintActivity`) around the player | Assets extracted from the APK ([Deploying to Android](../guides/android.md)) |
| A game's own binary | A crate that embeds `PlayerApp` and installs `PlayerExtension`s | The game, with its own Rust beside its scripts ([Player Extensions](../guides/player-extensions.md)) |

`flint play` and `flint-player` share one launch (`flint_player::launch`) and one set of options (`PlayOptions`), which the web page fills from its query string and Android from a profile file. A flag means the same wherever it was read.

## Workspace Structure

```
flint/
├── crates/                     # The kernel: 19 crates
│   ├── flint-cli/              # The flint binary (clap). Entry point for every command
│   ├── flint-player/           # The player: the frame loop, the stages, the HUD
│   ├── flint-android/          # Android entry point (GameActivity, APK asset extraction)
│   ├── flint-package/          # The Package API: the Subsystem trait, its contexts, the run's typed Resources
│   ├── flint-viewer/           # The scene editor: egui inspector, gizmos, undo, hot reload
│   ├── flint-widgets/          # The kernel's egui: widgets, a headless frame, F4's Rendering & Effects panel
│   ├── flint-script/           # Rhai scripting: ScriptEngine, ScriptSync, hot reload
│   ├── flint-render/           # The wgpu renderer: PBR, shadows, post-processing, the style frame
│   ├── flint-runtime/          # GameClock, InputState, EventBus, GameStateMachine, saves, pads
│   ├── flint-constraint/       # Constraint definitions and validation
│   ├── flint-query/            # The query language (pest)
│   ├── flint-scene/            # TOML scenes: load and save
│   ├── flint-import/           # File importers (glTF/GLB with skins)
│   ├── flint-asset/            # Content-addressed asset storage and catalog
│   ├── flint-geometry/         # Ocean waves, splines, swept profiles, ray meshes
│   ├── flint-pixels/           # Texel loops on load (RGBA widening, mip chains), optimized in debug builds
│   ├── flint-ecs/              # The world: stable ids, names, hierarchy, the component index
│   ├── flint-schema/           # Component, archetype and scene-table schemas
│   └── flint-core/             # EntityId, Transform, Vec3, FlintError, the vfs
├── packages/                   # One folder a package: package.toml, schemas/, crates/, docs/
│   ├── engine/                 # The kernel's manifest and schemas (its crates are crates/ above)
│   ├── physics/                # flint-physics: Rapier bodies, colliders, joints
│   ├── first-person/           # flint-first-person: the walker and its eye
│   ├── audio/                  # flint-audio: Kira sound; flint-audio-worklet: the browser's mixer
│   ├── animation/              # flint-animation: clips on one clock, sequences, tweens
│   ├── rig/                    # flint-rig: skeletons, node clips, blending, two-bone IK
│   ├── flipbook/               # flint-flipbook: sprite-sheet clips
│   ├── particles/              # flint-particles: emitters, effects, the effect editor
│   ├── terrain/                # flint-terrain: heightmap ground, splat layers, the terrain editor
│   ├── grass/                  # flint-grass: compute grass over a ground
│   ├── ocean/                  # flint-ocean: the sea, lakes, rivers, contact foam
│   ├── sprite/                 # flint-sprite: billboards, 2D quads, 2D text
│   ├── panels/                 # flint-panels: comic panels
│   ├── procgen/                # flint-procgen: generators and specs; flint-procgen-cli: `flint gen`, the spec editors
│   ├── debug-hud/              # flint-debug-ui: the F3 panel roster and the HUD the player asks
│   ├── ascii/                  # flint-ascii           ┐
│   ├── pencil/                 # flint-pencil          │
│   ├── watercolor/             # flint-watercolor      │
│   ├── kuwahara/               # flint-kuwahara        │ the nine style families:
│   ├── contour/                # flint-contour         │ each registers its styles and looks
│   ├── reality/                # flint-reality         │ on the kernel's style frame
│   ├── display-bloom/          # flint-display-bloom   │
│   ├── palette-style/          # flint-palette-style   │
│   ├── invert/                 # flint-invert          ┘
│   ├── user-styles/            # flint-user-styles: a scene's own styles, the style source the frame asks
│   ├── living/                 # flint-living: living props; flint-wooze: the wooze field
│   ├── music/                  # flint-music: suites, buses, tempo maps, the conductor
│   ├── rhythm/                 # flint-rhythm: charts and judging; flint-input-capture: 1 kHz pads; flint-rhythm-game: its parts
│   ├── vehicle/                # flint-vehicle: raycast wheels, arcade assists, the chase camera
│   ├── rig-2d/                 # flint-rig-2d: cutout clips, mesh-deformed sprites
│   └── ai/                     # flint-asset-gen, flint-procgen-ai, flint-ai-core: AI assets and specs
├── schemas/                    # The kernel's component, archetype and scene-table definitions
├── scripts/                    # ci.sh, the docs and package checks, the claim tool
├── tools/
│   ├── arch-analyzer/          # syn-based analyzer: writes the crate table and the graph's JSON
│   └── arch-viewer/            # A static page that draws that JSON as an interactive graph
├── tests/fixtures/             # Frozen scenes the goldens and CLI tests load
├── showcase_game/              # The Overgrown Ruins, a game kept in the checkout
└── docs/                       # ADRs, design notes, and this book's clone at docs/book
```

The book you are reading is its own repository, [chrischaps/flint-book](https://github.com/chrischaps/flint-book), cloned at `docs/book`. A package's pages live with the package, in `packages/<name>/docs/`. [Contributing](../contributing.md) has the map of both.

## Design Decisions

### Dynamic Components

The most significant architectural choice: components are stored as `toml::Value` rather than Rust types. This means:

- **Archetypes are runtime data**, not compiled types
- New components can be defined in TOML without recompiling
- The schema system validates component data against definitions
- Trade-off: less compile-time safety, more flexibility

### Stable Entity IDs

Entity IDs are 64-bit integers that each world hands out from its own counter and never recycles. A scene spawns its entities in name order, so the same scene gets the same ids in every run, and a host that replaces its world (a transition, a reload) starts the next world past the last one's ids. Each world keys its own maps by `EntityId`: there is no second handle to translate to.

### Scene as Source of Truth

The TOML file on disk is canonical. In-memory state is derived from it. The `flint edit` viewer (with `--watch`) re-parses the entire file on change rather than attempting incremental updates. This is simpler and avoids synchronization bugs.

### Fixed-Timestep Physics

The game loop uses a fixed-timestep accumulator (1/60 s by default). Physics steps at a constant rate whatever the frame rate, so a run is repeatable. Scripts, animation and particles run once a frame. [A Frame, Start to Finish](frame.md) shows where each sits.

### Packages Through One API

No kernel crate names a package, and a script in CI fails a pull request that makes one do so. A package joins the frame, the renderer, the script API and the command line by registering on `flint-package`. That is what lets a game leave any of them out, and what lets a game write a package of its own in its repository ([ADR 0136](https://github.com/chrischaps/Flint/blob/main/docs/adr/0136-the-package-model.md), [ADR 0137](https://github.com/chrischaps/Flint/blob/main/docs/adr/0137-the-public-package-api.md)).

### Error Handling

All crates use `thiserror` for error types. Each crate defines its own error enum and a `Result<T>` type alias. Errors propagate upward through the crate hierarchy.

## Technology Choices

| Component | Technology | Rationale |
|-----------|------------|-----------|
| Language | Rust | Performance, safety, game ecosystem |
| ECS | flint-ecs (its own maps) | Components are TOML values, so a typed ECS stored nothing (#691) |
| Rendering | wgpu 30 | Cross-platform, modern GPU API |
| Windowing | winit 0.30 | `ApplicationHandler` trait pattern |
| Physics | Rapier 3D 0.22 | Mature Rust physics, character controller |
| Audio | Kira 0.11 | Rust-native, game-focused, spatial audio |
| GUI | egui 0.36 | Immediate-mode, easy integration with wgpu; also drives the debug panels and player HUD |
| Gamepads | gilrs + gilrs-core | Frame-rate polling and a script's `rumble()` through `flint-runtime`'s `pad`; direct 1 kHz polling and clock-stamped rumble in `flint-input-capture` |
| Audio decoding | symphonia, hound | Stem decoding and WAV output for offline suite renders in `flint-music` |
| Noise / RNG | noise, rand, rand_chacha | Deterministic procgen and terrain generation |
| Node editor | egui-snarl | The texture pipeline editor inside `flint edit` |
| Native dialogs | rfd | File pickers in the editors |
| Scene format | TOML | Human-readable, diffable, good Rust support |
| Query parser | pest | PEG grammar, good error messages |
| Scripting | Rhai 1.24 | Sandboxed, embeddable, Rust-native |
| AI generation | ureq | Lightweight HTTP client for provider APIs |
| CLI framework | clap (derive) | Ergonomic, well-documented |
| Error handling | thiserror + anyhow | Typed errors in libraries, flexible in binary |

## Crate Details

One section a crate, the kernel's first in the order they stack, then each package's. Each says what the crate holds and what it depends on. For how they run together, see [A Frame, Start to Finish](frame.md).

### flint-core

Fundamental types shared by all crates. Minimal external dependencies (`thiserror`, `serde`, `sha2`).

- `EntityId` --- stable 64-bit entity identifier
- `ContentHash` --- SHA-256 based content addressing
- `Transform`, `Vec3`, `Color` --- geometric primitives
- `FlintError` --- base error type

What only some features read lives a layer up, so an edit there doesn't rebuild every crate (#754): the wooze field is `flint-wooze`, and the ocean's wave spectrum, spline sampling and ray meshes are `flint-geometry`.

### flint-wooze

The wooze field (#213): how woozy any place in a scene is, one function of position and time that living props, shallow wooze, woozy grass and the shading boil all read. Also the `shallow_wooze` component's name. Depends on `flint-core` and `flint-ecs`. The living props read it, and so does procgen's `living` part; the player, the viewer and the CLI reach it only through flint-living's parts (#1558): a build without the living package links none of it. The renderer takes the field's answers as frame data and links none of it either (#1330). Without the field, procgen still reads and settles a scene's `[wooze]` table, and `flint check` holds it to its schema alone (#1516).

### flint-geometry

- `ocean` --- the Gerstner wave spectrum, the one source of the ocean surface for the renderer and for scripts' buoyancy
- `spline` --- Catmull-Rom path sampling with twist
- `ray_mesh` --- rays against the triangles a game draws (ADR 0105)
- `components` --- the `ocean`, `ocean_contact`, `water_body` and `spline` component names

Depends only on `flint-core`.

### flint-schema

Loads component and archetype definitions from TOML files. Provides a registry for introspection. Supports field types (`bool`, `i32`, `i64`, `f32`, `f64`, `string`, `vec2`, `vec3`, `vec4`, `color`, `transform`, `enum`, `entity_ref`) with validation constraints. Since the scene loader started applying field defaults and validating on load, the registry is consulted at runtime as well as by `flint validate`.

### flint-ecs

The world, in maps of its own (#691; it once wrapped a hecs world that stored nothing):
- One record per `EntityId`: the entity's name and its dynamic components
- Named entity lookup both ways, each a map access
- Parent-child links both ways, children in name order; despawning an entity takes its subtree
- A component index (component name to the entities that have it) that every write keeps: `get_components_mut` hands out a `ComponentsMut` guard, not the map
- A per-world ID counter, and ordered walks (`entities_with_component` by id, `all_entities` by name), so a scene loads the same way every run

### flint-scene

TOML serialization and deserialization for scenes. Handles the mapping between on-disk format and in-memory ECS world.

### flint-query

PEG parser (pest) for the query language. Parses queries like `entities where archetype == 'door'` and executes them against the ECS world.

Supported operators: `==`, `!=`, `>`, `<`, `>=`, `<=`, `contains`

### flint-constraint

Constraint engine that validates scenes against declarative TOML rules. Supports required components, value ranges, reference validity, and custom query rules. Includes an auto-fix system with cascade detection.

### flint-asset

Content-addressed asset storage with SHA-256 hashing. Manages an asset catalog with name/hash/type/tag indexing. Supports resolution strategies (strict, placeholder).

### flint-import

File importers for bringing external assets into the content-addressed store. Supports glTF/GLB with mesh, material, and texture extraction.

### flint-pixels

The loops that touch every texel of a texture on its way to the GPU: widening a decoded image to RGBA8 and box-filtering its mip chain (colour averaged in linear light). They live outside `flint-render` so the workspace's dev profile can build them at `opt-level = 3` with the image decoders, glTF and SHA-256, while the renderer stays unoptimized and quick to rebuild. A debug `flint render` of a scene with a 32 MB model went from 19 s to 2.6 s, its pixels unchanged (#326). No dependencies.

### flint-render

wgpu 30 PBR renderer with:
- **Cook-Torrance shading** --- physically-based BRDF with roughness/metallic workflow
- **Cascaded shadow mapping** --- directional light shadows across multiple distance ranges
- **glTF mesh rendering** --- imported models rendered with full material support
- **Billboard sprite pipeline** --- camera-facing quads with sprite sheet animation and binary alpha
- **Camera modes** --- orbit (scene viewer) and first-person (player), sharing view/projection math
- **Headless mode** --- render to PNG for CI and automated screenshots

### flint-viewer

egui-based GUI inspector built on top of `flint-render`:
- Entity tree with selection, transform gizmos, undo/redo, TOML write-back
- Component property editor
- Constraint violation overlay
- Hot-reload via file watching (`flint edit --watch`)
- F4 is the Rendering & Effects menu, `flint-widgets`' panel; the viewer links no package for it (#1583)

### flint-widgets

The kernel's egui (#1583), drawn by the CLI's windows, the scene viewer and the debug HUD alike:
- The shared widgets: the frame-time graph (`FrameGraph`, its bands and hitch counters), the curve and gradient editors, `section`, `mixed_slider` and the drag helpers
- `run_headless_frame`, the one egui frame a test runs (#944)
- The renderer's controls: the Rendering & Effects panel (`RenderDebugPanel`, `RENDER_DEBUG_PANEL`, ADR 0053), the style editor (`StylesEditor`) and the corner cards for styles that fail (`paint_style_errors`, `paint_style_drops`). The viewer's F4 is this panel, and the player's F4 is the same one, which the debug HUD shows
- Depends on `flint-package` (the panel trait, the graph's data), `flint-render`, `flint-scene` and `flint-schema`. It was the debug-hud package's crate until #1583, which re-exports all of it at the old paths

### flint-debug-ui

The `debug-hud` package's crate (`packages/debug-hud/crates/flint-debug-ui`, #1559): the player's summonable debug overlay:
- The `DebugPanel` trait (`name`, `ui`, `sync(&mut PanelCtx)`, `world_lines(&WorldView, ..)`, `weight`, `is_open`, `toggle`, `layout`, `outlives_scene`, dirty tracking), `PanelLayout::{SideRight, Bottom}`, `DebugPanels`, and `ScenePanels`, whose makers are lent a `PanelScene` (the world and the scene's path, #1837), re-exported from `flint_package::panels`: the vocabulary is the kernel's, so a package (the living package's Living Props panel, #1558) or the player adds a panel without naming this crate, and draws the panel's own world lines
- `assign_columns()` balances open panels across three side columns by each panel's `weight()`
- Panel roster: Rendering & Effects (`RENDER_DEBUG_PANEL`, F4, `flint-widgets`' own), Camera, Styles, and `ComponentPanel`, drawn from any component schema whose fields say `panel = ...` (#744)
- `widgets`: `flint-widgets` re-exported, so a package's panel names either
- `player` feature: `player::PACKAGE`, a `flint_package::Package` that registers the run's `DebugHud` (`flint_package::hud`): it makes the engine's panels at each scene, syncs them each frame, lays them out over the game, drives F3 and F4, paints the corner cards (scripts and styles that fail) and draws F2's graph from the frames the player hands it. flint-player's `debug-hud` feature turns it on and its build script lists it from the manifest's `[rust]`
- Depends on `flint-package`, `flint-widgets`, `flint-render` (it mirrors and writes through to renderer state), `flint-ecs`, `flint-schema`, `flint-scene` and, with `player`, `flint-script`. The Particles panel is the particles package's since #1622, the Grass panel the grass package's since #1742 and the Ocean Debug panel, with its parity probe, the ocean package's since #1837, each at the kernel's `ScenePanels` point
- A game drops it with `debug-hud = false`: the run has no panels, and F3, F4 and the graph are not offered. The game's `flint` leaves it out too (flint-cli's `debug-hud` feature, #1583), and its editors are the same without it

### flint-first-person

The `first-person` package's crate (`packages/first-person/crates/flint-first-person`, ADR 0138 decision 4, #1618): physics' built-in character controller until then, now one package among the controllers and cameras a game picks from. Book: [First-person walking](../concepts/physics-and-runtime.md#first-person-walking).
- `CharacterController` --- kinematic first-person movement with gravity, jumping, sprint, stepping and ground snap, swept through physics' world; `ACTIONS`, the six action names it reads, and `find_player`, the first `character_controller` by name
- `player` feature: `player::PACKAGE`, whose subsystem (built for a scene with a player, after physics' builder) writes the kernel's `PlayerView` at the entry, takes the look and the jump press at `Stage::Scripts`, walks at the step's `Control` stage and places the eye at `Stage::View`
- Depends on `flint-core`, `flint-ecs`, `flint-runtime`, `flint-physics` and, with `player`, `flint-package`: the kernel and the package it requires

### flint-invert

The `invert` package's crate (`packages/invert/crates/flint-invert`, [ADR 0143](https://github.com/chrischaps/Flint/blob/main/docs/adr/0143-the-style-frame-stays-the-kernels-and-the-styles-leave.md), #1915): the first style family to leave the renderer, and the shape the others follow. Book: [Invert](../concepts/invert.md).
- `STYLE` --- the invert style's descriptor, its pass, and its shader composed from the frame's public prelude and its own `invert.wgsl` (`stylize::kit::Wgsl::compose`), with the chain place it had as a built-in
- `player` feature: `player::PACKAGE`, which registers the style on the Package API (`Registry::style`) and says what a scene loses when `[packages]` leaves it out
- Depends on `flint-render` and, with `player`, `flint-package`: the kernel only

### flint-palette-style

The `palette-style` package's crate (`packages/palette-style/crates/flint-palette-style`, [ADR 0143](https://github.com/chrischaps/Flint/blob/main/docs/adr/0143-the-style-frame-stays-the-kernels-and-the-styles-leave.md), #1916): the second style family out of the renderer, and the first that reads the kernel's palettes. The package is `palette-style` because the kernel keeps palettes; the style is still `palette`. Book: [Stylize Passes, Palette](../concepts/stylize-passes.md#palette).
- `STYLE` --- the palette style's descriptor and pass, its shader composed from the frame's public prelude, its own `quantize.wgsl` and the frame's matcher (`stylize::prelude::PALETTE`), with the chain place it had as a built-in
- `player` feature: `player::PACKAGE`, which registers the style on the Package API (`Registry::style`) and says what a scene loses when `[packages]` leaves it out
- Depends on `flint-render` and, with `player`, `flint-package`: the kernel only

### The other style families

Seven more crates follow the shape `flint-invert` and `flint-palette-style` set ([ADR 0143](https://github.com/chrischaps/Flint/blob/main/docs/adr/0143-the-style-frame-stays-the-kernels-and-the-styles-leave.md)): each is one standard package's crate, holds its styles' descriptors, passes and WGSL composed from the style frame's public prelude, registers them with `Registry::style` (and its looks with `Registry::look`) behind a `player` feature, and depends on `flint-render` and, with `player`, `flint-package`. None has a render feature or a subsystem. A game drops one with `<package> = false`, and a scene that names its style then draws as the plain scene and says so once. Book: [Stylize Passes](../concepts/stylize-passes.md).

### flint-ascii

The `ascii` package's crate (`packages/ascii/crates/flint-ascii`): the ASCII style, the frame in glyphs from the kernel's glyph atlas, per entity with the `ascii_style` component, with its `edges` debug view and two looks.

### flint-pencil

The `pencil` package's crate (`packages/pencil/crates/flint-pencil`): the pencil style, hatching and contours on paper, per entity with `pencil_style`, and five looks.

### flint-watercolor

The `watercolor` package's crate (`packages/watercolor/crates/flint-watercolor`): the watercolor style, washes on paper, per entity with `watercolor_style`, and its look.

### flint-kuwahara

The `kuwahara` package's crate (`packages/kuwahara/crates/flint-kuwahara`): the Kuwahara style, the frame painted in brush pools, the `[post_process]` `kuwahara_*` keys, and the `ink_wash` look.

### flint-contour

The `contour` package's crate (`packages/contour/crates/flint-contour`): the contour style, ink lines from depth and luminance edges that can boil, and the `[post_process]` `contour_*` keys.

### flint-reality

The `reality` package's crate (`packages/reality/crates/flint-reality`): the reality styles (`matrix`, `blood`, `drunk`, `tron`, `underwater`), and the styles behind the deprecated render modes, whose `--render-mode` flags are this package's too.

### flint-display-bloom

The `display-bloom` package's crate (`packages/display-bloom/crates/flint-display-bloom`): the display bloom style, a glow over the displayed picture that crosses glyph cells.

### flint-user-styles

The `user-styles` package's crate (`packages/user-styles/crates/flint-user-styles`, [ADR 0143](https://github.com/chrischaps/Flint/blob/main/docs/adr/0143-the-style-frame-stays-the-kernels-and-the-styles-leave.md), #1929): a game's own styles, `styles/*.shader.toml` and their WGSL ([ADR 0112](https://github.com/chrischaps/Flint/blob/main/docs/adr/0112-user-authored-styles.md)). Book: [User-Authored Styles](../concepts/user-styles.md).
- `SOURCE` --- the style source the kernel's style registry asks (`flint_render::stylize::source::StyleSource`): a scene's styles loaded, reloaded on a save, their errors, and a file checked or packed without a GPU
- The format and its checks: the composed prelude, naga's checks into `file:line:col`, the loop guard and its proofs, the web's packed guarded modules, the uniformity warnings, images and options, passes and targets
- `player` feature: `player::PACKAGE`, which registers the source on the Package API (`Registry::style_source`) and says what a scene loses when `[packages]` leaves it out; `cli` feature: `flint style new`, `check` and `prelude`
- Depends on `flint-core`, `flint-render`, `flint-pixels` and, with `player` or `cli`, `flint-package`: the kernel only

### flint-grass

The `grass` package's crate (`packages/grass/crates/flint-grass`): compute grass, tufts scattered for each camera over a ground, drawn indirect, bent and swaying. Book: [Grass on Any Ground](../concepts/grass-ground.md).
- `render` feature: `GrassFeature`, a render feature on the renderer's seam ([ADR 0141](https://github.com/chrischaps/Flint/blob/main/docs/adr/0141-the-render-feature-seam.md)). Its compute pass runs before the shadows, and its blades cast into them
- The `grass_ground` component, and the terrain's `grass.*` keys (the manifest's `[provides] fields`). A terrain's grass is its `[with.terrain]` part and woozy grass its `[with.living]` part
- A game drops it with `grass = false`: neither launcher links it, no grass pipeline is built, and a scene's `grass_ground` is `unlisted-package`

### flint-ocean

The `ocean` package's crate (`packages/ocean/crates/flint-ocean`): the sea, lakes and rivers, and the foam round what floats. Book: [Ocean](../concepts/ocean.md).
- `render` feature: `OceanFeature`, the render feature that draws the `ocean` and each `water_body`, and the contact foam of `ocean_contact`
- The wave spectrum itself is the kernel's (`flint-geometry`), so the renderer and a script's buoyancy read one surface
- The `ocean` script module (`ocean_height` among it), and the Ocean Debug panel at the kernel's `ScenePanels` point
- A game drops it with `ocean = false`: it links none of it, and a scene with water says it draws no water

### flint-sprite

The `sprite` package's crate (`packages/sprite/crates/flint-sprite`): sprites as billboards and as 2D quads, with their 2D text, anchors, fills and parallax. Book: [2D Sprites](../concepts/sprites-2d.md).
- `SpriteFeature`, the render feature that draws at the scene pass's sprite band, after the billboards and before the blended meshes, with a 2D-draw point other packages join (`flint-rig-2d`'s deformed sprites)
- The `sprite`, `ui_text`, `screen_anchor`, `ui_fill` and `parallax` components, the `sprite` archetype, and the `sprite` and `screen_ui` script modules
- A game drops it with `sprite = false`, and `flipbook` and `rig-2d`, which require it, go too

### flint-panels

The `panels` package's crate (`packages/panels/crates/flint-panels`): comic panels. A scene's `[panels]` table lays the frame out as a page of views, each with its own camera and look; the renderer encodes the whole frame once a view and the package composes the page. The `panels` script module moves and restyles them. Book: [Comic Panels](../concepts/comic-panels.md).

### flint-vehicle

The `vehicle` package's crate (`packages/vehicle/crates/flint-vehicle`, [ADR 0140](https://github.com/chrischaps/Flint/blob/main/docs/adr/0140-the-vehicle-package.md), #1628): the first package written against the Package API rather than moved onto it. Book: [Vehicles](../concepts/vehicles.md).
- `player` feature: `player::PACKAGE`, whose subsystem drives each `vehicle` in a scene. In `Subsystem::fixed_update` it sets the wheels of Rapier's `DynamicRayCastVehicleController` from `vehicle_input`, updates it against the last step's colliders (the vehicle's own body left out), and applies the assists (yaw, grip, upright, scrub), the drag, the modifiers and the one-shot push as impulses that the step about to run integrates. At `Stage::PreScripts` it writes `vehicle_state` and each wheel's state, and a player-driven vehicle's input from its actions. At `Stage::View` its chase camera (`player::chase`, #1631) places the kernel's eye behind the vehicle with a `chase_camera`, from the pose the frame's last step left (a frame's earlier steps' poses at the start of the next step's `fixed_update`), so the shot moves once a step. At `Stage::Physics` it poses the wheel children and returns the modifiers to neutral
- The `vehicle` script module (`vehicle_place`, `vehicle_wheels`, `vehicle_ids`), and the Vehicles panel at the kernel's `ScenePanels` point, which the player fills only where it has the debug HUD
- Depends on `flint-package` (which lends the physics, Rapier and egui), `flint-core`, `flint-ecs`, `flint-runtime` and `flint-script`: the kernel alone

### flint-runtime

Game loop infrastructure for interactive scenes:
- `GameClock` --- fixed-timestep accumulator (1/60s default)
- `InputState` and `InputConfig` --- keyboard/mouse/gamepad tracking with TOML-configured action bindings
- `EventBus` --- the frame's game events; the player owns it, physics pushes its contacts into it, and extensions, style changes and scripts push their own
- `RuntimeSystem` trait --- `initialize` and `update`, shared by scripts, audio, animation and particles; the player calls each by type (there is no registry)
- `GameStateMachine` --- a stack of game states (play, pause, menu), each a `StateConfig` of `SystemPolicy` (`Run` or `Pause`) by system name; `register_state` refuses a name the host has no system for
- `PersistentStore` --- key-value data that survives scene transitions
- `pad` --- the gamepad backend every pad reader goes through: gilrs with the `gamepad` feature (off by default here; the player's turns it on), else a stand-in that never finds a backend
- `PadRumble` --- a script's `rumble(pad, strength, seconds)`: both motors through gilrs's force-feedback server, in 50 ms ticks

### flint-physics

Rapier 3D integration:
- `PhysicsWorld` --- manages Rapier rigid body and collider sets, raycasting via `EntityRaycastHit`
- `PhysicsSync` --- bridges TOML component data to Rapier bodies, maintains collider-to-entity mapping
- `move_character_masked` --- the sweep a controller moves a collider with; `drive(entity)` marks a kinematic body its controller moves itself, so the step leaves it be
- Uses kinematic bodies for player control, static bodies for world geometry. The first-person walker is `flint-first-person`'s since #1618

### flint-audio

Kira 0.11 integration for game audio:
- `AudioEngine` --- wraps Kira AudioManager, handles sound loading and listener positioning
- `AudioSync` --- bridges TOML `audio_source` components to Kira spatial tracks
- `AudioTrigger` --- maps game events (collision, interaction) to sound playback
- Spatial 3D audio with distance attenuation, non-spatial ambient loops
- Graceful degradation when no audio device is available (headless/CI)

### flint-audio-worklet

The web player's mixer, run in the browser's audio thread (#136). Mixing on the main thread made every long frame a late buffer on a phone, so this crate is a second, small wasm that runs Kira inside an `AudioWorkletProcessor`. It knows nothing of Flint: the page posts it sounds as samples and one batch of `protocol::Command`s a frame, and the processor asks it for 128 frames at a time. `Mixer` is plain Rust, tested natively; the C ABI the processor's JavaScript calls is wasm-only. `trunk` builds it with `cargo build -p flint-audio-worklet --target wasm32-unknown-unknown --profile worklet` before each web build.

### flint-music

Music for any game, with no game rules in it:
- `SuiteManifest` (tempo map, sections, as many stem buses as the suite has, named by the manifest and mixed in the order it declares them), with `validate_manifest` / `validate_manifest_assets` checking it and its stems on disk
- `Conductor`, `TempoMap`, `MusicalPosition` --- beat/bar arithmetic and the `ClockBridge` that maps the audio clock onto game time
- `SuiteSession`, `BusMixer`, `Scheduler` / `EventScript` --- stems sample-locked on one clock tick, per-bus gain, low-pass and detune, bus events on the musical grid
- `latency` --- the newest output-latency measurement and tap calibration on record
- `render_offline` / `write_wav` --- headless suite rendering behind `flint music render`
- Depends only on `flint-core` and `flint-audio` plus kira, symphonia, hound, toml_edit
- The `music` package's own crate, in its folder (`packages/music/crates/flint-music`, #1555): its `player` feature is the scene's music subsystem (`flint_music::player`, a `flint_package::Package` with a chart-judge registration point the rhythm package fills), its `cli` feature the `flint music validate|play|render` commands (`flint_music::cli`). The player's and the CLI's build scripts list both from the package folder, so neither names the crate

### flint-rhythm

The rhythm-game layer over `flint-music` ("linear composition, adaptive playback"). Originated in Starchild, engine-generic:
- `Chart` (continuous input curves, discrete pulses, scene cues) and the rhythm contract a judged suite keeps (the six buses, `[reintegration]`, a judgment window per section): `validate_manifest` runs flint-music's checks and adds its own, `validate_chart` cross-checks a chart against its suite
- `ChartSession` / `ChartCore` --- the per-frame judgment loop producing `ConductedFrame` values that scripts read through the `conducted_*` API
- `Coherence`, `Judge`, `Ladder` / `LadderDriver`, `Reintegrator` --- the disintegration ladder, hysteresis, and the seam that brings the ensemble back in
- `GradientDriver`, `HapticsDriver` --- error-driven audio gradient, rumble entrainment
- `SessionWriter` / `read_session` / `synthesize` --- `.session.jsonl` recording, replay, and synthetic input profiles
- Depends on `flint-music` and `flint-core`
- The `rhythm` package's, in its folder (`packages/rhythm/crates/flint-rhythm`, #1556), with flint-input-capture and flint-rhythm-game

### flint-input-capture

A dedicated thread that owns `Gilrs` and polls it at 1 kHz (`CaptureConfig::poll_hz`), stamping each event with a latency-compensated suite sample from the `ClockBridge` and emitting `flint-rhythm` `InputEvent`s over a channel:
- `VerbMap::{Prototype, Full}` maps sticks, buttons and triggers onto the chart verb space (`lean`, `sway`, `pulse`, `press`, `flick`, `pressure_l/r`); charts never see buttons
- `measure_granularity` reports the driver's real poll cadence; `rumble` drives haptics directly over XInput
- Uses the gilrs XInput backend on Windows because the default WGI backend delivers nothing to console apps
- Reads pads through `flint-runtime`'s `pad`, as the player does; nothing outside the rhythm layer needs this crate
- Depends on `flint-core`, `flint-music`, `flint-rhythm` and `flint-runtime`
- The `rhythm` package's (`packages/rhythm/crates/flint-input-capture`, #1556)

### flint-rhythm-game

The `rhythm` package's two parts on the Package API (`packages/rhythm/crates/flint-rhythm-game`, #1556), its own crate because the session needs both flint-rhythm and flint-input-capture, and flint-input-capture depends on flint-rhythm:
- `player` feature: `player::PACKAGE`, a `flint_package::Package` that fills the music package's chart judge with `RhythmSubsystem`. The subsystem starts a `ChartSession` on the shared Kira manager, takes the pads (`Pads::take`) for the 1 kHz capture, drains it at `Stage::Clock`, sets the `conducted_*` snapshot and the music clock at `PreScripts`, and lays the disintegration ladder's post values at `Procgen` over the scene's `[post_process]` (`SceneCtx::post`). With `debug-hud` it adds the Music Guide and Manifest Map panels and their keys
- `cli` feature: `cli::extensions()`, `flint music calibrate` and `flint music chart play|replay` under the music package's `music`, and the rhythm contract `music validate` checks
- flint-player's `rhythm` feature turns `player` on and flint-cli's turns `cli` on. Both build scripts list the crate from the manifest's `[rust]`, so neither names it
- Depends on `flint-package`, `flint-music`, `flint-rhythm`, `flint-input-capture` and, by feature, `flint-script`, `flint-render`, `flint-debug-ui`, winit and wgpu

### flint-animation

The `animation` package's crate (`packages/animation/crates/flint-animation`, ADR 0139, #1620): clips on one clock.
- **Property clips** --- `AnimationClip` with keyframe tracks targeting transform properties (position, rotation, scale) or custom fields. Step, Linear, and CubicSpline interpolation. Clips defined in `.anim.toml` files.
- **Clip kinds** --- `ClipKind`, which another package registers on the `player::ClipKinds` point (the rig's skeletal and node kinds, the flipbook's), each run at its slot after the core's own on the same `animator` rules; a kind's `pose` runs at `Stage::Pose` and its `skins` go to the GPU
- `player` feature: the subsystem (`Stage::Tweens`, `Stage::Animate`, `Stage::Pose`), the `animation` and `tween` script modules and `HeadlessAnimation` for `flint render --anim-time` (the `CapturePoses` point)
- `AnimationSync` bridges ECS `animator` components to property playback
- The layers' and crossfades' state and timed `.sequence.toml` playback with `on_sequence_cue` callbacks

### flint-rig

The `rig` package's crate (`packages/rig/crates/flint-rig`, ADR 0139, #1621): what a clip drives when it drives a pose of named parts.
- **Skeletons and their clips** --- `Skeleton` and `SkeletalClip` types for glTF skin/joint hierarchies, sampled into bone matrices that flint-render's GPU skinning reads as plain data. glTF `CUBICSPLINE` samplers import with tangents and hemisphere-continuous quaternion keys
- **Layers and crossfades** --- the layer stack (additive / override, per-joint masks, weight fades) composed joint by joint (`blend.rs`)
- **Node clips** --- a model's child nodes moved by name, on the joint tracks skeletal clips use
- **Two-bone IK and bone probes** --- `IkPass` (ADR 0070) and `publish_bone_probes`, the skeletal kind's pose
- `SkeletalKind`, `NodeKind` and `Rig`, the rig's calls on an `AnimationSystem`
- `player` feature: both kinds on animation's `ClipKinds` point, a spawned model's skeleton, the still's IK (`StillPose`); `cli` feature: the model previewer, `flint edit <model>.glb`, through the viewer's `ModelEditors` point

### flint-rig-2d

The `rig-2d` package's crate (`packages/rig-2d/crates/flint-rig-2d`, ADR 0139 section 13, #1625): 2D skeletal animation on the rig package's skeleton of `bone` entities.
- **Cutout clips** --- `.cutout.toml` bone tracks (rotate in degrees about Z, translate, scale, all from the setup pose) and events, folded into the rig's `SkeletalClip`s, so crossfades and layers blend a cutout joint by joint
- `CutoutKind` --- a clip kind at slot 15 on animation's clock: one skeleton a `cutout` root, its composed pose written onto the bones, its base clip's passed events to `on_animation_event`
- **Mesh deform** --- `sprite_mesh`: a sprite on a grid, each vertex weighted to two bones at most with a smoothstep across each joint, skinned on the GPU with the core's `skin_transform`
- `player` feature: the kind on animation's `ClipKinds` point, and the deform draw (`DeformDraw`) on the sprite package's 2D-draw point, sorted among the sprites by `layer`

### flint-flipbook

The `flipbook` package's crate (`packages/flipbook/crates/flint-flipbook`, ADR 0139 section 6): sprite-sheet clips as a clip kind on the animation package's clock.
- `SpriteAnimClip` --- `.sprite.toml` clips: frames on a sheet, each with its `duration_ms`, and a loop mode (`loop`, `ping_pong`, `once`)
- `FlipbookKind` --- follows each sprite's `animator` (or the retired `sprite_animator`, for one release), steps its frames and writes `sprite.source_rect` when the frame changes
- `player` feature: the kind on animation's `ClipKinds` point and the `flipbook` script module (`play_sprite`, `stop_sprite`, `set_sprite_speed`, `is_sprite_playing`)

### flint-particles

The `particles` package's crate (`packages/particles/crates/flint-particles`, #1622): the particle simulation for visual effects. The renderer keeps the GPU half (`flint_render::particles`: the instance, the blend, `ParticleDraw`, and `ParticleSource`, what a host steps); this crate builds the draws:
- **ParticlePool** --- swap-remove array for O(1) particle death, contiguous alive iteration
- **ParticleSync** --- bridges ECS `particle_emitter` components to the simulation, auto-discovers new emitters each frame
- **ParticleSystem** --- top-level `RuntimeSystem` that ticks simulation in `update()` (variable-rate, not fixed-step)
- **ParticlePipeline** --- wgpu render pipeline with alpha and additive variants, storage buffer for instances
- Emission shapes: point, sphere, cone, box. Value-over-lifetime interpolation for size and color.
- `player` feature: `player::PACKAGE`, which puts the run's `ParticleSystem` in its resources, a subsystem that loads each scene's effects and steps them at `Stage::Animation`, the `particle` script module (its calls are module commands the subsystem takes) and the F3 Particles panel
- `cli` feature: `cli::extensions()`, which registers the effect editor `flint edit <x>.particles.toml` opens and the `flint_package::particles::Particles` point the render's captures, `flint check`'s `bad-emitter` and the scene viewer step through
- A game drops it with `particles = false`: neither binary links it, a scene's emitters emit nothing (said once), and `flint check` names the package for one

### flint-script

Rhai scripting engine for runtime game logic:
- `ScriptEngine` --- compiles `.rhai` files, manages per-entity `Scope` and `AST`, dispatches callbacks
- `ScriptSync` --- discovers entities with `script` components, monitors file timestamps for hot-reload
- `ScriptSystem` --- `RuntimeSystem` implementation running in `update()` (variable-rate)
- Full API: entity CRUD, input, time, audio, animation, physics (raycast, camera), math, events, logging, UI draw
- `ScriptCommand` pattern --- every effect on the host (sound, styles, scenes, the camera's and post-processing's per-frame requests), carried out through one `ScriptHost` interface by `host::apply`, the one dispatcher the player and `flint render --scripts` share ([ADR 0116](https://github.com/chrischaps/Flint/blob/main/docs/adr/0116-declared-script-api.md), #697)
- `DrawCommand` pattern --- immediate-mode 2D draw primitives (text, rect, circle, line, sprite) rendered via egui
- `ScriptCallContext` with raw `*mut FlintWorld` pointer for world access during call batches, reached only through `try_world`/`call.world()`; `unsafe` is in `context.rs` alone
- Depends on `flint-physics` for raycast and camera direction access

### flint-asset-gen

AI asset generation pipeline:
- `GenerationProvider` trait with pluggable implementations (Flux, Meshy, ElevenLabs, Mock)
- `StyleGuide` --- TOML-defined visual vocabulary (palette, materials, geometry constraints) for prompt enrichment
- `SemanticAssetDef` --- maps intent (description, material, wear level) to generation requests
- Batch scene resolution with strategies: `AiGenerate`, `HumanTask`, `AiThenHuman`
- `validate_model()` --- reads a GLB with `flint_procgen::read_model` and runs `flint_procgen::validate_model` with the style's constraints (`StyleGuide::validation_constraints`): the checks `flint gen --validate` runs
- `BuildManifest` --- provenance tracking (provider, prompt, content hash) for all generated assets
- `FlintConfig` --- layered configuration for API keys and provider settings
- `Calls` --- what every provider request goes through: one `flint-ai-core` transport and retry policy, the run's `CostMeter` (asked before each paid call with the units it bills, recorded once the provider accepts it) and the job store. Providers are tested end to end over a `ScriptedTransport`
- `JobStore` --- a Meshy model (a preview task, then a refine of it, #1187) is a `GenerationJob` in `.flint/jobs/` from the moment Meshy accepts (and bills) the preview, naming both tasks (`remote_id`, `refine_id`) and updated as each is polled; `GenerationProvider::resume` finishes one a run didn't see through, from either stage

### flint-procgen

Procedural generation framework, the procgen package's own crate (`packages/procgen/crates/flint-procgen`, #1557):
- `Generator` trait --- pluggable generator interface with `generate()`, `param_schema()`, `estimate_cost()`
- `GeneratorRegistry` --- register and look up generators by type name
- `ProcGenSpec` --- TOML spec format with metadata, seed config, and generator parameters
- Built-in generators: `tree_v1` (L-system/space colonization trees), `texture_v1` (PBR texture maps), `creature_v1`, `form_v1` (one abstract living form on a spine)
- `ProcGenCache` --- LRU cache keyed by (spec_hash, seed) with memory budget, over a `DiskCache` tier in `.flint/procgen-cache/` that keeps outputs between runs
- Algorithmic building blocks: noise (Perlin, simplex, Worley, FBM), L-system engine, mesh builder, space colonization
- The living side of a generator: `LivingGenerator` (a structure and its poses), `LivingRig`, `LivingSkeleton`, `LivingPose`, and the `[living]` / `[wooze]` scene tables. What runs them over time is `flint-living`
- The package's part of the player, behind its `player` feature (`player/`): `PACKAGE`, which a launcher lists; the run's resolver in the resources; the `AssetMaker` the kernel calls at a scene's load, for spawned entities and each frame (catalog > procgen > file > placeholder); `GpuSink`; and `LoadSteps`, where living's props join the load

### flint-procgen-cli

The procgen package's part of the `flint` command line (`packages/procgen/crates/flint-procgen-cli`, #1557). The commands stay the kernel's, so `flint --help` is the same in every build; what the package brings it registers as points (`flint_package::cli::Points`):
- `SpecGen` --- `flint gen <spec>`: generate, validate, register, batch; it asks the ai package's steps (`AiSteps`) and living's contact sheet (`StripSheet`) by points of its own
- `SpecEditors` --- the procgen previewer and the texture node editor a `.procgen.toml` opens in (`flint edit`, `gen-preview`, `tex-edit`)
- `SpecChecks` --- what `flint check` asks of a spec: it parses, its params fit its generator, a terrain spec's issues

### flint-living

Living props at run time (#1024), split out of `flint-procgen` so that only a game with living props links the scheduler; the living package's crate (`packages/living/crates/flint-living`, #1558), whose parts are features:
- `LivingProps` --- every lineage (one skeleton and rig a spec and lineage seed) and every prop on it, each with its ring of poses a few steps ahead of its clock, its echoes and its knobs' layers
- The seam with the resolver: a host keeps `LivingProps` beside its `ProcGenResolver`, which lends it its specs (`living_spec`), its generators and what its queue left of the frame budget (`budget_left_ms`); `add_prop`, `process`, `step_now`, `process_beside` and `settle` take the resolver
- `BlendFrame` / `blend_prop` --- each frame's two-pose blend per part, written only where something moved
- Knobs (`tune_*`, `LivingScope`, `LivingLayers`) and the A/B fork (`fork`, `swap_cache`, `redraw_all`)
- `player` --- the package's part of the player: `player::PACKAGE`, the living subsystem (the wooze field and its clock, the shading boil, shallow wooze, woozy grass, the hand tuning, the A/B), the `living`, `wooze` and `debug` script modules, its step of procgen's load and its settle of `[living]` / `[wooze]`
- `debug-hud` --- the F3 Living Props panel (`panel`), with the debug-hud package listed too (the manifest's `[with.debug-hud]`)
- `cli` --- `cli::extensions()`: no command of its own; it fills `flint render`'s stage point, `flint check`'s table checks, `gen --strip` and the scene viewer's field clocks

### flint-procgen-ai

AI-assisted procedural generation (tool-time only):
- `ProcGenAgent` trait --- `interpret_spec()`, `create_spec_from_prompt()`, `refine_spec()`; object-safe (`Box<dyn ProcGenAgent>`)
- `MockAgent` --- local and deterministic (no network, no key): specs start from the generator's `param_schema()` defaults, a small keyword table shapes them ("tall", "autumn", "brick"), and `"tree"` resolves to `tree_v1`
- `schema` --- `repair_params` fixes what `flint_procgen::validate_params` (the one validator, #718: unknown and ignored params, types, ranges, enums, hex colours, required keys, at every depth) reports about a spec's params; `interpret_spec` reports those issues as suggestions with a repaired `revised_spec`
- `AnthropicAgent` --- asks Claude over the Messages API (`ureq`, API version `2026-10-21`, default model `claude-opus-5-5`). The system prompt holds the generator's `param_schema()` verbatim, the spec format and a valid example, and it is the same for every call to that generator, so it is cached. Each reply's params are checked against the schema and then actually generated (an empty mesh counts as a failure). A failed reply goes back with the validator's report for another round, up to `max_iterations`; after that the schema repair clamps what it can. `refine_spec` sends the reference image as base64, beside a picture of what the spec builds now: a texture's own pixels, or whatever the caller's `Previewer` draws (`with_previewer`; `flint-cli` renders meshes with the headless model renderer, so this crate stays free of `flint-render`). With both images it measures their distance (`measure::distance`: mean colour, luminance histogram, 16x16 layout) and loops, rendering each round's result and sending it back while the distance falls, up to `refine_rounds`; the closest spec is returned. `Report.distances` holds the distance per round and `Report.kept` the round returned. The `*_reported` methods return a `Report` with each round's issues and token usage. 429/529/5xx responses are retried (honouring `retry-after`); 401 is not.
- `AgentConfig` --- `Debug` redacts the API key and serialization skips it; `ANTHROPIC_API_KEY` takes precedence over a key in the config; optional `effort`
- `cargo run -p flint-procgen-ai --example walkthrough -- out/` writes create/refine specs for `flint gen`; `--example claude_live -- out/` does the same against the real API (spends tokens)
- Its transport, retry loop and cost meter are `flint-ai-core`'s

### flint-ai-core

What every paid AI call in the tools goes through, shared by `flint-procgen-ai`, `flint-asset-gen` and the CLI (#721; tool-time only):
- `http` --- the one-method `Transport` (GET and POST, byte bodies), `UreqTransport`, and `ScriptedTransport`, which replays canned responses and keeps every request, so a provider is tested with no network
- `retry` --- one `RetryPolicy`: 408, 429, 5xx and 529 and network failures are retried, waiting the base delay and then twice that, or the provider's `retry-after`, at most a minute
- `cost::PriceTable` --- the prices as data: `prices.toml` in the crate (Anthropic's per-token rates by model; Flux per megapixel, ElevenLabs per second, Meshy per credit), under a project's `.flint/prices.toml`. An unknown model is priced as the dearest
- `CostLedger` --- `.flint/ai_costs.jsonl` at the project root, one JSON object per paid call (the procgen agent's older `.flint/procgen_costs.json` is read beside it); `CostSummary` is the report `flint gen --cost-report` and `flint asset costs` print
- `CostMeter` --- `admit` (a token-billed reply: caps `max_tokens` or refuses) and `admit_call` (a call priced per unit) before a call, `record` / `record_call` after it; refuses with `cost ceiling reached` before any call that could pass `--max-cost`

### flint-terrain

The `terrain` package's crate (`packages/terrain/crates/flint-terrain`, #1623): heightmap ground for outdoor 3D games.
- Chunked mesh generation from grayscale PNG heightmaps, the spec format (`.terrain.toml`) and its one bake
- RGBA splat-map blending for up to 4 texture layers, grass over the splat map
- The plain data it makes is the kernel's (flint-geometry): the chunk mesh, the grass settings, the height grid and `GroundField`, and the `SceneGround` it hands its host
- `render` feature: a scene's terrain built into a renderer (`scene::bind_terrain`); with no feature it links no renderer
- `player` feature: `player::PACKAGE`, which registers the kernel's scene binder (run after `bind_scene` in the player, the viewer and `flint render`), its ground reader (the same ground with no renderer: `flint playtest`), a subsystem and the `terrain` script module (`terrain_height`)
- `cli` feature: the terrain editor, on the kernel's `TerrainEditors` point (`flint edit x.terrain.toml`)
- A game drops it with `terrain = false`: neither launcher links it, and a scene's `terrain` is `unlisted-package`

### flint-android

Android entry point (excluded from default workspace members):
- `GameActivity` integration (`FlintActivity`)
- APK asset extraction
- Build via `cargo ndk -p flint-android`; min API 26

### flint-package

The Package API ([ADR 0137](https://github.com/chrischaps/Flint/blob/main/docs/adr/0137-the-public-package-api.md)): what a package's crate builds against, so it depends on this small kernel crate and never on `flint-player` or `flint-cli`. It depends only on kernel crates (flint-core, flint-ecs, flint-runtime, flint-script, flint-render, flint-scene, flint-schema), never on a package's, and names no standard package's crate (#1616): physics, the sound and the particles reach a hook through its `resources`.
- `Subsystem`: a package's running part, with a hook for each moment of a run (a scene coming and going, each `Stage` of the frame, each fixed physics step, a script's command, a debug key, a click, the frame's renderer inputs and encoder, the HUD's root `egui::Ui`, the exit report), each defaulting to nothing
- The contexts each hook is lent (`SceneCtx`, `StageCtx`, `FixedCtx`, `FrameCtx`, `EncodeCtx`, `ReportCtx`): every field a kernel type
- `Subsystem::fixed_update(&mut FixedCtx)`: once for each fixed physics step that steps (two in a frame at 30 Hz, none on most frames at 144), after the character controller and the physics sync-in and before Rapier's step, so a force it applies is integrated by that step. `FixedCtx` lends the world, the step's `dt`, its index in the frame, held input, the event bus, the game state's policy and the resources, physics' state among them: `flint_physics::of_mut(ctx.resources)` (`PhysicsSystem::body_of`, `bodies_mut`, `colliders`, `queries`, and `rapier_mut` for all three at once, as Rapier's ray-cast vehicle controller takes them); no scripts, renderer, camera or sound. A paused state and a capture (`flint render`, which runs no physics) skip it. `flint_physics::rapier` is the engine's Rapier
- `Resources` (`flint_core::resources`, re-exported): the run's typed values, one per Rust type, through which one package lends state to another without the kernel naming either (procgen's resolver to living's props; the debug HUD's `DebugPanels` to any subsystem with a panel). A missing one means the package isn't in the build. The standard packages' state is here too (ADR 0138 decision 1, #1616): physics' `PhysicsSystem` in every context, the sound's `AudioEngine` while the host lends it (`flint_audio::engine::of_mut`), and the particles' `ParticleSystem` in a panel's `PanelCtx`
- `Stage` (re-exported as `flint_player::Stage`), `Note` (what a debug key says on screen), `Pads`, `PlayerInput` and `Button` (a click without winit), and `egui`, re-exported so a package builds against the engine's

The player keeps the ordered list of subsystems and lends each context from its own fields. Registration comes next (#1552).

### flint-player

Standalone player binary that wires together runtime, physics, audio, animation, particles, scripting, music sessions, and rendering. The `player_app` module is decomposed into named lifecycle files ([ADR 0062](https://github.com/chrischaps/Flint/blob/main/docs/adr/0062-player-app-split-into-lifecycle-files.md)): `init` (construction and loading), `frame` (the per-frame loop), `events` (window and key handling), `transition` (scene transitions), `scene_loading`, `script_commands`, `input_config`, `hud_render`, `debug_panels`, `music_session`, `music_guide_panel`, and `timeline_panel`.
- Full game loop: clock tick, fixed-step physics, audio sync, animation advance, script update, first-person rendering
- Scene loading with physics body creation from TOML collider/rigidbody components
- Audio source loading and spatial listener tracking
- Skeletal animation with bone matrix upload to GPU each frame
- Rhai script system with event dispatch (collisions, triggers, actions, interactions)
- Script-driven 2D HUD overlay via `DrawCommand` pipeline (replaces hardcoded HUD)
- Billboard sprite rendering for Doom-style entities
- First-person controls (WASD, mouse look, jump, sprint, interact, fire)
- Optional asset catalog integration for runtime name-based asset resolution
- Package subsystems by registration: the music package's session and the rhythm package's chart judge (`flint-rhythm-game`) are listed from the manifests, so the player names neither; the player lends its pads (`Pads`) to whichever takes them
- Summonable debug overlay (F3 scene panels, F4 Rendering & Effects, Music Guide and Manifest Map strips) behind the `debug-hud` feature
- One launch (`player_args.rs`, #705): `flint_player::PlayerArgs` is every kernel flag (a package's own, living's `--compare`, joins from the run's registry, #1585), `flint_player::launch` turns them into a running `PlayerApp`, and both `flint-player` (which adds `--bundle`) and `flint play` call it, so the two take the same flags and play a scene the same
- One set of options (`play_options.rs`, #1142): the desktop's flags (`PlayerArgs::options`), the web page's query string (`PlayOptions::from_query`) and Android's `dev_profile.toml` each build a `flint_player::PlayOptions`, and `PlayOptions::apply` sets the `PlayerApp` from it, so a value means the same whichever host read it. A bad value stops the desktop before its window opens. The page and Android warn of it and play on with the default

### flint-cli

Binary crate with clap-derived command definitions. Routes commands to the appropriate subsystem crate. Commands: `init`, `entity`, `scene`, `query`, `schema`, `script`, `edit`, `validate`, `check`, `frame`, `profile`, `examples`, `env`, `bundle`, `export`, `music`, `goldens`, `prefab`, `asset`, `package`, `build`, `play`, `playtest`, `capture`, `gen`, `render`, `dxc` and `style`. `music` holds the rhythm-game tools (`validate`, `play`, `render`, `calibrate`, `chart play`, `chart replay`), top-level commands until #709; their old names ran for one release and are gone since #1141. The pre-`edit` tools (`serve`, `preview`, `gen-preview`, `tex-edit`, `terrain-edit`, `spline-edit`) survive as hidden subcommands. [The CLI reference](../cli-reference/overview.md) covers each one.

### tools/arch-analyzer

A workspace member outside `crates/`: a `syn`-based static analyzer (`flint-arch-analyzer`) that walks every crate's `Cargo.toml` and source, and writes crate, dependency-edge and per-crate metrics JSON to `tools/arch-viewer/arch-data.json`. `tools/arch-viewer` is a static HTML/JS page that renders that JSON as an interactive dependency graph. Neither is a default workspace member, and neither is a runtime dependency of the engine.

## Further Reading

- [A Frame, Start to Finish](frame.md): what runs in a frame, and in what order
- [From Files to a Frame](files-to-frame.md): how a scene loads, and how a script's call becomes an effect
- [Crate Dependency Graph](crate-graph.md): every crate and what it depends on
- [Packages](../concepts/packages.md): the package model in full
- [Design Principles](../philosophy/design-principles.md): the principles behind these decisions
