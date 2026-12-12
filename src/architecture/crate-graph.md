# Crate Dependency Graph

This page shows how Flint's crates depend on each other. Dependencies run one way: a crate depends only on crates below it, never the reverse. The table further down is complete and generated from each `Cargo.toml`. The two diagrams are the reading aid.

## The kernel

The 19 kernel crates, with only their direct edges drawn (a crate also reaches everything below the crates it points at). The [Architecture Overview](overview.md#how-the-kernels-crates-stack) explains the seams.

```mermaid
flowchart TB
    cli["flint-cli"]
    android["flint-android"]
    player["flint-player"]
    viewer["flint-viewer"]
    widgets["flint-widgets"]
    package["flint-package"]
    script["flint-script"]
    render["flint-render"]
    constraint["flint-constraint"]
    runtime["flint-runtime"]
    scene["flint-scene"]
    query["flint-query"]
    geometry["flint-geometry"]
    import["flint-import"]
    ecs["flint-ecs"]
    asset["flint-asset"]
    schema["flint-schema"]
    pixels["flint-pixels"]
    core["flint-core"]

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
    class cli,android,player host
    class viewer,widgets,package,script,render,constraint,runtime,scene,query,geometry,import,ecs,asset,schema,pixels,core kernel
```

## The packages

A package's crates build against the kernel through `flint-package`. Between packages, an arrow is a `[requires]` line in the package's manifest: listing the package at the tail brings the one at the head with it.

```mermaid
flowchart BT
    subgraph kernel["the kernel"]
        package["flint-package<br/>and the crates under it"]
    end
    subgraph standard["standard packages"]
        physics["physics"]
        firstperson["first-person"]
        animation["animation"]
        rig["rig"]
        flipbook["flipbook"]
        sprite["sprite"]
        audio["audio"]
        procgen["procgen"]
        others["particles, terrain, grass, ocean, panels,<br/>debug-hud, and the nine style families"]
    end
    subgraph feature["feature packages"]
        vehicle["vehicle"]
        rig2d["rig-2d"]
        music["music"]
        rhythm["rhythm"]
        living["living"]
        ai["ai"]
    end
    firstperson --> physics
    vehicle --> physics
    rig --> animation
    flipbook --> animation
    flipbook --> sprite
    rig2d --> rig
    rig2d --> sprite
    rig2d --> animation
    music --> audio
    rhythm --> music
    rhythm --> audio
    living --> procgen
    ai --> procgen
    standard --> kernel
    class package kernel
    class physics,firstperson,animation,rig,flipbook,sprite,audio,procgen,others,vehicle,rig2d,music,rhythm,living,ai pkg
```

A package may also have a part that needs another package only when both are in a game (a manifest's `[with.<other>]` table): grass over a terrain, a package's panel in the debug HUD. Those edges are optional dependencies and are marked so in the table.

## Dependency Details

<!-- crate-table:begin -->
<!-- Written by tools/arch-analyzer from each Cargo.toml; don't edit by hand.
     Rewrite: cargo run -p flint-arch-analyzer -- --book. CI's crate-table job runs --check-book. -->

The workspace has 55 engine crates, 19 under `crates/` and 36 in packages (`packages/ai/crates/`, `packages/animation/crates/`, `packages/ascii/crates/`, `packages/audio/crates/`, `packages/contour/crates/`, `packages/debug-hud/crates/`, `packages/display-bloom/crates/`, `packages/first-person/crates/`, `packages/flipbook/crates/`, `packages/grass/crates/`, `packages/invert/crates/`, `packages/kuwahara/crates/`, `packages/living/crates/`, `packages/music/crates/`, `packages/ocean/crates/`, `packages/palette-style/crates/`, `packages/panels/crates/`, `packages/particles/crates/`, `packages/pencil/crates/`, `packages/physics/crates/`, `packages/procgen/crates/`, `packages/reality/crates/`, `packages/rhythm/crates/`, `packages/rig/crates/`, `packages/rig-2d/crates/`, `packages/sprite/crates/`, `packages/terrain/crates/`, `packages/vehicle/crates/`, `packages/watercolor/crates/`), plus one tool (`tools/arch-analyzer`). Rows run bottom-up: a crate's **tier** is the longest chain of engine crates beneath it, so every crate depends only on crates of a lower tier. Optional and target-only dependencies are marked; dev-dependencies are left out.

| Tier | Crate | Depends On | Depended On By |
|-----:|-------|-----------|----------------|
| 0 | `flint-ai-core` | *(none)* | asset-gen, procgen-ai |
| 0 | `flint-arch-analyzer` (`tools/arch-analyzer`) | *(none)* | *(none)* |
| 0 | `flint-audio-worklet` | *(none)* | *(none)* |
| 0 | `flint-core` | *(none)* | android, animation, ascii, asset, asset-gen, audio, cli, constraint, debug-ui, ecs, first-person, flipbook, geometry, grass, import, input-capture, living, music, ocean, package, panels, particles, pencil, physics, player, procgen, procgen-cli, query, render, rhythm, rhythm-game, rig, rig-2d, runtime, scene, schema, script, sprite, terrain, vehicle, viewer, widgets, wooze |
| 0 | `flint-pixels` | *(none)* | player, render, terrain (optional) |
| 1 | `flint-asset` | core | asset-gen, cli, import, player, procgen (optional), procgen-cli, scene |
| 1 | `flint-schema` | core | android, cli, constraint, debug-ui, ecs, living, package, player, procgen, render, scene, script, terrain (optional), viewer, widgets |
| 2 | `flint-ecs` | core, schema | android, animation, audio, cli, constraint, debug-ui, first-person, flipbook, geometry, grass, living (optional), music (optional), ocean, package, panels, particles, physics, player, procgen (optional), procgen-cli, query, render, rhythm-game (optional), rig, rig-2d, runtime, scene, script, sprite, terrain, vehicle (optional), viewer, wooze |
| 2 | `flint-import` | asset, core | asset-gen, cli, living (optional), physics (optional), player, procgen, procgen-ai, procgen-cli, render, rig, terrain (optional), viewer |
| 3 | `flint-geometry` | core, ecs | cli, ocean, package, physics, player, procgen, render, script, terrain, viewer |
| 3 | `flint-query` | core, ecs | cli, constraint, player |
| 3 | `flint-runtime` | core, ecs | animation, audio, cli, first-person, input-capture, living (optional), package, particles, physics, player, procgen-cli, rhythm-game (optional), rig, script, vehicle (optional), viewer |
| 3 | `flint-scene` | asset, core, ecs, schema | android, asset-gen (optional), cli, debug-ui, grass (optional), living, ocean (optional), package, player, procgen, render, rhythm-game (optional), viewer, widgets |
| 3 | `flint-wooze` | core, ecs | grass (optional), living |
| 4 | `flint-constraint` | core, ecs, query, schema | cli, viewer |
| 4 | `flint-render` | core, ecs, geometry, import, pixels, scene, schema | animation (optional), ascii, asset-gen (optional), cli, contour, debug-ui, display-bloom, grass (optional), invert, kuwahara, living (optional), ocean (optional), package, palette-style, panels, particles (optional), pencil, physics (optional), player, procgen (optional), procgen-cli, reality, rhythm-game (optional), rig (optional), rig-2d (optional), sprite, terrain (optional), viewer, watercolor, widgets |
| 4 | `flint-script` | core, ecs, geometry, runtime, schema | animation (optional), audio (optional), cli, debug-ui (optional), flipbook (optional), living (optional), music (optional), ocean (optional), package, panels (optional), particles (optional), physics (optional), player, rhythm-game (optional), sprite (optional), terrain (optional), vehicle (optional) |
| 5 | `flint-package` | core, ecs, geometry, render, runtime, scene, schema, script | animation (optional), ascii (optional), asset-gen (optional), audio (optional), cli, contour (optional), debug-ui, display-bloom (optional), first-person (optional), flipbook (optional), grass (optional), invert (optional), kuwahara (optional), living (optional), music (optional), ocean (optional), palette-style (optional), panels (optional), particles (optional), pencil (optional), physics (optional), player, procgen (optional), procgen-cli, reality (optional), rhythm-game (optional), rig (optional), rig-2d (optional), sprite (optional), terrain (optional), vehicle (optional), viewer, watercolor (optional), widgets |
| 6 | `flint-animation` | core, ecs, package (optional), render (optional), runtime, script (optional) | flipbook, player (optional), rig, rig-2d |
| 6 | `flint-ascii` | core, package (optional), render | player (optional) |
| 6 | `flint-audio` | core, ecs, package (optional), runtime, script (optional) | cli (optional), music, player (optional), rhythm-game (optional) |
| 6 | `flint-contour` | package (optional), render | player (optional) |
| 6 | `flint-display-bloom` | package (optional), render | player (optional) |
| 6 | `flint-invert` | package (optional), render | player (optional) |
| 6 | `flint-kuwahara` | package (optional), render | player (optional) |
| 6 | `flint-palette-style` | package (optional), render | player (optional) |
| 6 | `flint-panels` | core, ecs, package (optional), render, script (optional) | player (optional) |
| 6 | `flint-pencil` | core, package (optional), render | player (optional) |
| 6 | `flint-physics` | core, ecs, geometry, import (optional), package (optional), render (optional), runtime, script (optional) | first-person, ocean (optional), player (optional), vehicle (optional) |
| 6 | `flint-reality` | package (optional), render | player (optional) |
| 6 | `flint-sprite` | core, ecs, package (optional), render, script (optional) | player (optional), rig-2d (optional) |
| 6 | `flint-watercolor` | package (optional), render | player (optional) |
| 6 | `flint-widgets` | core, package, render, scene, schema | cli, debug-ui, grass (optional), ocean (optional), particles (optional), viewer |
| 7 | `flint-debug-ui` | core, ecs, package, render, scene, schema, script (optional), widgets | living (optional), player (optional), rhythm-game (optional) |
| 7 | `flint-first-person` | core, ecs, package (optional), physics, runtime | player (optional) |
| 7 | `flint-flipbook` | animation, core, ecs, package (optional), script (optional) | player (optional) |
| 7 | `flint-music` | audio, core, ecs (optional), package (optional), script (optional) | cli (optional), input-capture, player (optional), rhythm, rhythm-game |
| 7 | `flint-ocean` | core, ecs, geometry, package (optional), physics (optional), render (optional), scene (optional), script (optional), widgets (optional) | player (optional) |
| 7 | `flint-vehicle` | core, ecs (optional), package (optional), physics (optional), runtime (optional), script (optional) | player (optional) |
| 7 | `flint-viewer` | constraint, core, ecs, geometry, import, package, render, runtime, scene, schema, widgets | cli, living (optional), particles (optional), procgen-cli, rig (optional), terrain (optional) |
| 8 | `flint-particles` | core, ecs, package (optional), render (optional), runtime, script (optional), viewer (optional), widgets (optional) | cli (optional), player (optional) |
| 8 | `flint-rhythm` | core, music | input-capture, rhythm-game |
| 8 | `flint-rig` | animation, core, ecs, import, package (optional), render (optional), runtime, viewer (optional) | cli (optional), living (optional), player (optional), procgen (optional), rig-2d |
| 8 | `flint-terrain` | core, ecs, geometry, import (optional), package (optional), pixels (optional), render (optional), schema (optional), script (optional), viewer (optional) | cli (optional), grass (optional), player (optional), procgen (optional) |
| 9 | `flint-grass` | core, ecs, package (optional), render (optional), scene (optional), terrain (optional), widgets (optional), wooze (optional) | player (optional) |
| 9 | `flint-input-capture` | core, music, rhythm, runtime | rhythm-game |
| 9 | `flint-procgen` | asset (optional), core, ecs (optional), geometry, import, package (optional), render (optional), rig (optional), scene, schema, terrain (optional) | asset-gen, living, player (optional), procgen-ai, procgen-cli |
| 9 | `flint-rig-2d` | animation, core, ecs, package (optional), render (optional), rig, sprite (optional) | player (optional) |
| 10 | `flint-procgen-ai` | ai-core, import, procgen | asset-gen (optional) |
| 10 | `flint-procgen-cli` | asset, core, ecs, import, package, procgen, render, runtime, viewer | asset-gen (optional), cli (optional), living (optional) |
| 10 | `flint-rhythm-game` | audio (optional), core, debug-ui (optional), ecs (optional), input-capture, music, package (optional), render (optional), rhythm, runtime (optional), scene (optional), script (optional) | cli (optional), player (optional) |
| 11 | `flint-asset-gen` | ai-core, asset, core, import, package (optional), procgen, procgen-ai (optional), procgen-cli (optional), render (optional), scene (optional) | cli (optional) |
| 11 | `flint-living` | core, debug-ui (optional), ecs (optional), import (optional), package (optional), procgen, procgen-cli (optional), render (optional), rig (optional), runtime (optional), scene, schema, script (optional), viewer (optional), wooze | cli (optional), player (optional) |
| 12 | `flint-player` | animation (optional), ascii (optional), asset, audio (optional), contour (optional), core, debug-ui (optional), display-bloom (optional), ecs, first-person (optional), flipbook (optional), geometry, grass (optional), import, invert (optional), kuwahara (optional), living (optional), music (optional), ocean (optional), package, palette-style (optional), panels (optional), particles (optional), pencil (optional), physics (optional), pixels, procgen (optional), query, reality (optional), render, rhythm-game (optional), rig (optional), rig-2d (optional), runtime, scene, schema, script, sprite (optional), terrain (optional), vehicle (optional), watercolor (optional) | android, cli |
| 13 | `flint-android` | core, ecs, player, scene, schema | *(none)* |
| 13 | `flint-cli` | asset, asset-gen (optional), audio (optional), constraint, core, ecs, geometry, import, living (optional), music (optional), package, particles (optional), player, procgen-cli (optional), query, render, rhythm-game (optional), rig (optional), runtime, scene, schema, script, terrain (optional), viewer, widgets | *(none)* |

<!-- crate-table:end -->

## Key Properties

**Acyclic.** The dependency graph has no cycles. Cargo enforces it.

**Layered.** A crate's **tier** in the table is the longest chain of engine crates beneath it. The kernel's data crates are tiers 0 to 3 (`flint-core` up to `flint-scene`, `flint-query`, `flint-runtime`), its systems tier 4 (`flint-render`, `flint-script`, `flint-constraint`), and `flint-package` tier 5. Every package crate sits above that, and the binaries at the top.

**The kernel names no package.** `scripts/package-deps-check.py` holds the whole workspace to one rule on every pull request. A kernel crate depends on no package's crate, the one allowance being the optional lines a script writes into the two launchers (`flint-player` and `flint-cli`) from the manifests. A package's crate depends only on the kernel, its own package's crates, a package its `[requires]` names, and, optionally, one its `[with]` names. [Packages](../concepts/packages.md#one-rule-over-the-crate-graph) has the rule in full.

**Scripts and the renderer don't know each other.** `flint-script` and `flint-render` are both tier 4 and neither depends on the other, nor on physics or sound. A script reaches them by queuing a command the host applies ([From Files to a Frame](files-to-frame.md#a-scripts-call-becomes-an-effect)), and `flint-package` is the first crate that sees both.

**Two binaries, one engine.** `flint-cli` embeds `flint-player`, so `flint play` and `flint-player` run the same code. `flint-android` wraps the player too.

## External Dependencies

Key third-party crates used across the workspace:

| Crate | Used By | Purpose |
|-------|---------|---------|
| `toml` | most crates | TOML parsing and serialization |
| `serde` | all crates | Serialization framework |
| `pest` | flint-query | PEG parser generator |
| `wgpu` | flint-render, flint-viewer, flint-player | GPU abstraction layer |
| `winit` | flint-render, flint-viewer, flint-runtime, flint-player | Window and input management |
| `rapier3d` | flint-physics | 3D physics simulation |
| `kira` | flint-audio, flint-music, flint-rhythm | Spatial audio engine; stem playback and the stem mixer |
| `glam` | flint-audio | Vec3/Quat types for Kira spatial positioning (via mint interop) |
| `symphonia` | flint-music | Stem decoding for validation and offline rendering |
| `hound` | flint-music | WAV output for `flint music render` |
| `egui` | flint-viewer, flint-player, flint-cli, flint-debug-ui | Immediate-mode GUI framework (inspector, HUD, debug panels) |
| `egui-snarl` | flint-cli | Node graph widget for the texture pipeline editor |
| `rfd` | flint-cli | Native file dialogs in the editors |
| `clap` | flint-cli, flint-player | Command-line argument parsing |
| `thiserror` | all library crates | Error derive macros |
| `sha2` | flint-core, flint-asset | SHA-256 hashing |
| `gltf` | flint-import | glTF file parsing (meshes, materials, skins, animations) |
| `crossbeam` | flint-physics | Channel-based event collection (Rapier) |
| `rhai` | flint-script | Embedded scripting language |
| `gilrs` | flint-runtime (optional, `gamepad`) | Gamepad input (buttons, axes, multi-controller) and a script's `rumble()`; the player and the rhythm capture read it through `flint_runtime::pad` |
| `gilrs-core` | flint-input-capture | Direct 1 kHz polling and XInput rumble |
| `noise` | flint-procgen, flint-terrain | Perlin / simplex / Worley noise |
| `rand`, `rand_chacha` | flint-procgen, flint-procgen-ai, flint-terrain | Seeded, reproducible randomness |
| `syn` | flint-arch-analyzer | Rust source parsing for the architecture analyzer |
| `ureq` | flint-asset-gen | HTTP client for AI provider APIs |
| `uuid` | flint-asset-gen | Unique job identifiers |
