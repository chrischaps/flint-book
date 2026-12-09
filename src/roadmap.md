# Roadmap

This page says what Flint can do now, what works in part, and what is planned. Work is tracked in [GitHub issues](https://github.com/chrischaps/Flint/issues); an issue number below links to the plan for that item, and the rest are ideas that have no issue yet. A plan is not a promise: a feature is here only when it is under "What's here now" or "Partly there".

## What's here now

| Area | What exists | Read |
|---|---|---|
| The world and tools | Entities and components defined by TOML schemas, TOML scenes, a query language, constraints with auto-fix, a content-addressed asset catalog, prefabs, and `flint check` as the pre-flight for a whole project. `flint edit` opens a scene viewer with transform gizmos, a property inspector, undo and redo and TOML write-back, a model previewer, a procgen previewer and a terrain editor | [Entities and ECS](concepts/entities-and-ecs.md), [Schemas](concepts/schemas.md), [Scenes](concepts/scenes.md), [Queries](concepts/queries.md), [Constraints](concepts/constraints.md), [Assets](concepts/assets.md), [The Scene Viewer](getting-started/viewing.md) |
| Rendering | A wgpu PBR renderer with lights and shadows, a procedural sky, HDR post-processing (bloom, SSAO, fog, grading), quality settings, glTF import, material `opacity` and `blend_mode`, frustum culling and level of detail, heightmap terrain with splat maps, GPU grass, an ocean with refraction, particles and 2D sprites | [Rendering](concepts/rendering.md), [Lighting](concepts/lighting.md), [Sky](concepts/sky.md), [Post-Processing](concepts/post-processing.md), [Quality Settings](concepts/quality-settings.md), [Terrain](concepts/terrain.md), [Ocean](concepts/ocean.md), [Particles](concepts/particles.md), [2D Sprites](concepts/sprites-2d.md) |
| Stylized rendering | Whole-frame and per-entity styles: ASCII, pencil, watercolor, Kuwahara, contour, palette, invert, the reality styles, comic panels and a glyph atlas, with user-authored styles | [Stylize Passes](concepts/stylize-passes.md), [Stylized Rendering](guides/stylized-rendering.md), [Comic Panels](concepts/comic-panels.md), [Glyph Atlas](concepts/glyph-atlas.md) |
| Simulation | Rapier rigid bodies, colliders, joints and a character controller on a fixed step; raycast-wheel vehicles; clips, layers, tweens and sequences; skeletal animation with IK; 2D cutout and mesh-deform rigs; navigation with `find_path` and `move_along_path` | [Physics and Runtime](concepts/physics-and-runtime.md), [Vehicles](concepts/vehicles.md), [Animation](concepts/animation.md), [2D Skeletal Animation](concepts/skeletal-2d.md) |
| Scripting and UI | Rhai scripts with hot reload, shared modules in `scripts/lib/`, saves in named slots, immediate-mode drawing and data-driven `.ui.toml` documents with styles, buttons, lists and sliders, touch input and on-screen controls, input gates | [Scripting](concepts/scripting.md), [Script API Reference](reference/script-api.md), [Touch Input](concepts/touch-input.md), [On-Screen Touch Controls](concepts/touch-controls.md), [Cursor Capture and Input Gates](concepts/input-gates.md) |
| Audio and music | Spatial audio on Kira with buses and low-pass filters; music sessions with a conductor and a beat that scripts read; rhythm charts judged against the music (the `rhythm` package, in [its own repository](https://github.com/chrischaps/flint-rhythm)) | [Audio](concepts/audio.md), [Music Sessions](concepts/music-sessions.md) |
| Content: procgen and AI | Procedural meshes, textures, terrain and living props from specs; AI asset generation with pluggable providers and a cost ledger | [Procedural Generation](concepts/procgen.md), [AI Asset Generation](concepts/ai-generation.md) |
| Platforms | A desktop player; a web player, with `flint export web` writing a folder any static server plays; an Android build; a mobile play guide | [Publishing to the Web](guides/publishing-to-the-web.md), [Deploying to Android](guides/android.md), [Playing on Mobile](guides/playing-on-mobile.md) |
| Testing and tools | `flint render` for headless pictures, `flint playtest` for scripted headless runs that fail on what did not happen, `flint capture` for deterministic frame sequences and video, goldens, a frame debugger, GPU timing and traces, debug panels | [Headless Rendering](guides/headless-rendering.md), [Playtesting](guides/playtesting.md), [Filming a Showcase](guides/filming-a-showcase.md), [Profiling](guides/profiling.md), [The Frame Debugger](guides/frame-debugger.md), [Debug Panels](guides/debug-panels.md) |
| The package model | The engine is a kernel plus packages (animation, audio, physics, terrain, ocean, the styles and more), listed by `flint package list`. A game picks its packages in `flint.toml` and can write its own package against the public Package API ([ADR 0136](https://github.com/chrischaps/Flint/blob/main/docs/adr/0136-the-package-model.md), [ADR 0137](https://github.com/chrischaps/Flint/blob/main/docs/adr/0137-the-public-package-api.md)) | [Packages](concepts/packages.md), [Player Extensions](guides/player-extensions.md), [Building a Game Project](guides/building-a-game-project.md) |

## Partly there

**Frustum culling and level of detail.** Every opaque and transparent mesh draw whose world box misses the camera frustum is skipped, each shadow cascade skips the draws outside its own frustum, and terrain chunks are culled the same way. A multi-LOD model draws one level at a time by distance (authored `flint_lod` bands, or a `LOD_0`, `LOD_1`, ... chain banded at import, #193), an entity's `lod` component sets a draw distance, and two runtime scales serve quality settings (see [Rendering](concepts/rendering.md)). Missing: a BVH (the cull walks every draw), terrain chunk LOD, and texture streaming.

**Navigation.** Tracked in [#969](https://github.com/chrischaps/Flint/issues/969), whose baseline has landed ([ADR 0130](https://github.com/chrischaps/Flint/blob/main/docs/adr/0130-navigation-is-a-lazy-grid-of-floors.md)): a grid of floors baked from the fixed colliders as searches reach it, A\* over it, and `find_path` / `move_along_path` for scripts ([Physics and Runtime: Navigation](concepts/physics-and-runtime.md#navigation)). When a static collider comes, goes, turns sensor (a door opening) or changes shape, the grid bakes again the columns near it, so a path no longer goes through a closed door. Missing: avoidance between agents and crowds, links between floors a step cannot join, and a nav mesh (see Planned).

**Transparent materials.** A material has an `opacity` field (0.0 to 1.0) and a `blend_mode` of alpha, additive or multiply (`flint schema material`). The [ocean](concepts/ocean.md) does a grab pass with screen-space refraction, per-channel absorption and turbidity, and the [`underwater` style](concepts/post-processing.md#the-reality-styles) handles being underwater. Missing: refraction for glass and other ordinary materials, and order-independent transparency for overlapping translucent surfaces.

**glTF material flags on import.** The importer reads `baseColorFactor`, `alphaCutoff`, `doubleSided` (which reaches the draw), `emissiveFactor`, `KHR_materials_emissive_strength` and the emissive texture. Missing: `COLOR_0` vertex colours (`use_vertex_color` is false for glTF), `TANGENT` (normal maps are perturbed from screen-space derivatives), a model's own `alphaCutoff` reaching the shader in every material path (`gpu_mesh.rs` sets 0.5 in the default-material paths), and node `extras` other than `flint_lod`, so an asset cannot carry colliders, joints or gameplay tags. The rule to land: a glb's own flags win, with the scene TOML able to override them, the way `material.color` already overrides `baseColorFactor`.

**Save and load.** `PersistentStore` survives scene transitions and writes to named save slots: `persist_slot`, `persist_slots`, `persist_save`, `persist_load`, with versions and `on_persist_migrate`. `flint playtest` can start from a save. Missing: a snapshot of the whole world (every entity, component and script state) restored mid-scene.

**3D debug drawing.** The skeleton overlay in the model previewer and the wireframe debug modes (which include skinned meshes) exist, and scripts draw world-space lines: `draw_line_3d` on the HUD and `draw_world_line` in the 3D frame, depth-tested ([Lines in the world](concepts/scripting.md#lines-in-the-world)). Missing: the `debug_*` shapes and built-in modes below.

**Performance profiler.** F2 shows frame time, FPS, draw stats, resolution and the GPU time of each phase of the frame, and `flint profile` reads scope traces ([Profiling](guides/profiling.md)). Missing: a per-system CPU breakdown (render, physics, scripts, audio) in the overlay, triangle count and memory beside the draw stats, and a frame time graph with spike detection. The overlay is F2 or an F4 section (F9 is taken by the music-session force-fail).

## Planned

### Scripting

**Coroutines and async scripting.** Rhai scripts are synchronous per frame. There is no clean way to write "wait 2 seconds, then open the door, then play a sound" without tracking elapsed time in component state. (No `yield` or wait function is in `flint script api`.)

- A `yield` or `wait(seconds)` mechanism for time-based sequences
- Coroutine scheduling integrated with the game loop
- Cleaner cutscene, tutorial and event-chain authoring

**Full world save.** The snapshot described under Partly there.

- Full ECS snapshot (all entities, components, script state) to disk
- Restore from snapshot with entity ID remapping
- Checkpoint and quicksave support
- Script API: `save_game(slot)`, `load_game(slot)`

**3D debug drawing.**

- Script API: `debug_line(from, to, color)`, `debug_box(center, size, color)`, `debug_sphere(center, radius, color)`, `debug_ray(origin, dir, length, color)`
- A wireframe overlay rendered after the scene and before the HUD, cleared each frame (immediate mode, like the 2D draw API)
- A toggle in the F4 Rendering & Effects menu (the per-feature F-keys were retired, [ADR 0053](https://github.com/chrischaps/Flint/blob/main/docs/adr/0053-one-rendering-and-effects-menu-on-f4.md))
- Built-in modes that show physics colliders, trigger volumes and nav meshes

### Rendering

**Transparency, the rest.** Refraction for glass (screen-space distortion) and depth peeling or weighted-blended OIT for overlapping transparencies.

**Culling and level of detail.** A BVH spatial acceleration structure, terrain chunk LOD by distance, and optional texture streaming for large worlds.

**glTF import.** The gaps under Partly there: `COLOR_0`, `TANGENT`, a model's `alphaCutoff` in every path and node `extras`.

**Decals.** Bullet holes, scorch marks and footprints need textures projected onto existing geometry at runtime.

- Projected-texture decal rendering
- Configurable lifetime, fade and layering
- Script API: `spawn_decal(position, normal, texture)`

**Reflection probes and environment mapping.** Specular reflections are close to absent, which makes this the largest visual quality step left.

- Pre-baked cubemap reflection probes at authored positions
- Probe blending between adjacent volumes
- Correct specular reflections on metals, water, glass and polished surfaces

**Material instances.** Each entity names its own textures and PBR parameters; there is no way to define "worn stone" once and apply it to fifty objects.

- Named material definitions (textures and PBR parameters)
- Instances that reference and override a base material
- A material library for reuse across scenes

### Simulation

**Navigation.** The rest of [#969](https://github.com/chrischaps/Flint/issues/969).

- Avoidance between agents, and crowd simulation (RVO) for dense NPC scenes
- Links between floors a step cannot join (jumps, ladders, teleports)
- A nav mesh built from the same column data, if a game's open ground outgrows a grid

### Audio

**Environment zones.** Walking from a stone cathedral into an open field should sound different. Spatial audio handles position; it has no environment model. (A master-bus and per-bus low-pass exist, and nothing else of this list.)

- Reverb zones defined as trigger volumes in scenes
- Preset environments (cathedral, cave, forest, small room, underwater)
- Smooth crossfade between zones
- Occlusion: sounds behind walls are muffled (raycast-based)
- Script API: `set_reverb_zone(entity_id, preset)`, `set_reverb_mix(wet, dry)`

### Tools

**Performance overlay.** The per-system breakdown, triangle count, memory and frame time graph listed under Partly there.

## Further horizon

Ideas under consideration, not committed plans:

- **Networking**: multiplayer support with entity replication
- **Plugin system**: third-party engine extensions loaded without rebuilding the engine. A game can already write a package against the public Package API, and compiled-in [player extensions](guides/player-extensions.md) cover native code; both are built with the game
- **Package sharing**: a registry that shares packages, schemas, constraints and assets between projects. Packages exist; there is no way to publish or fetch one
- **Shader graph**: visual shader editing for non-programmers
