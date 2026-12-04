# From Files to a Frame

A Flint game is files, and every host turns the same files into the same running world. This page follows that path once: which schemas a project gets, how a scene file becomes entities, what a host does to make the scene drawable and playable, where an asset name is looked up, and how a script's call reaches the world.

[A Frame, Start to Finish](frame.md) picks up where this page stops, with what happens every frame after the scene is in.

```mermaid
flowchart TB
    toml["flint.toml<br/>schemas/"] --> A["1. resolve the schema layers"]
    scn[".scene.toml<br/>and its prefabs"] --> B
    A --> B["2. load the scene into a world"]
    ast["models, textures,<br/>sounds, scripts"] --> C
    B --> C["3. enter the scene:<br/>renderer, assets, physics, scripts"]
    C --> D(["the frame loop"])
    class toml,scn,ast file
    class A,B,C kernel
```

## 1. Which schemas a project gets

A component means nothing until a schema describes it, so the first thing any command does is decide which schema folders to read. One resolver does it for every command, the editor and the player (`flint_core::project::schema_dirs`, [ADR 0114](https://github.com/chrischaps/Flint/blob/main/docs/adr/0114-project-manifest-and-one-resolver.md)).

```mermaid
flowchart TB
    q1{"--schemas flags<br/>on the command line?"}
    q1 -- "yes" --> flags["the flags, in order<br/>they are the whole list"]
    q1 -- "no" --> q2{"[project] schemas<br/>in flint.toml?"}
    q2 -- "yes" --> manifest["that list, in order"]
    q2 -- "no" --> disc["discovery: schemas/ in the working directory,<br/>then beside the scene, then one level up"]
    flags --> pk
    manifest --> pk
    disc --> pk
    pk["after each engine schema folder:<br/>packages/NAME/schemas for every package the game has"]
    pk --> reg["one SchemaRegistry<br/>later folders override earlier ones"]
    class flags,manifest,disc,pk file
    class reg kernel
```

Three rules make the result predictable:

- **Later folders override earlier ones.** A game lists `["engine/schemas", "schemas"]`, so its own definitions win. A later `[component.x]` replaces the earlier one whole, unless it says `extend = true`, which adds its fields.
- **A package's schemas come with the package.** Wherever the list names an engine schema folder, the schemas of each package the game has are added after it. A game whose `[packages]` leaves `living` out never reads `packages/living/schemas`, so a `living_prop` in its scene is an error with a hint, not a silent no-op.
- **A missing folder is an error**, named with the paths tried. Nothing falls back quietly.

[Schemas](../concepts/schemas.md) covers the file formats and `flint schema`, which prints what was resolved.

## 2. A scene file becomes a world

`flint_scene::load_scene` reads one `.scene.toml` into a `FlintWorld`. The whole file is parsed every time. There is no incremental load, which is why hot reload can never drift from the file.

```mermaid
flowchart TB
    f[".scene.toml"] --> p["parse the TOML"]
    p --> x["expand prefabs<br/>into ordinary entities"]
    x --> d["diagnose against the schemas<br/>unknown names, wrong types, dangling references,<br/>packages the game left out"]
    d --> s1["pass 1, in name order:<br/>spawn every entity<br/>ids count up from 1"]
    s1 --> s2["pass 2, per entity:<br/>a. the archetype's default components<br/>b. the scene's own values merged in, field by field<br/>c. schema defaults for fields still missing<br/>d. the parent link, by name"]
    s2 --> st["settle<br/>each package finishes its own scene tables"]
    st --> w(["a FlintWorld"])
    d -. "a summary is logged<br/>the load goes on" .-> log(["diagnostics"])
    class f file
    class p,x,d,s1,s2 kernel
    class st pkg
```

What this order means in practice:

- **Entity ids are the same on every load.** Entities spawn in name order, so an id is the name's rank. Adding or renaming an entity moves the ids after it, so anything that must survive edits (a random seed, a save key) should come from the entity's **name**.
- **A scene's component is merged into its archetype's defaults.** Writing `[entities.door.collider]` with one field changes that field and keeps the archetype's others. It does not replace the component.
- **A schema `default` is written into the component at load.** Systems then read the value from the world, so a default lives in one place, the schema.
- **Diagnostics do not stop a load.** A scene with a mistake still loads, and says what is wrong. `flint check` and `flint validate` run the same diagnosis and exit 1 on an error, which is why they are the pre-flight. See [Scene Diagnostics](../concepts/schemas.md#scene-diagnostics).
- **A scene transition keeps ids apart.** The next world starts counting past the last one's ids, so an id a script kept never names a new entity.

[Scenes](../concepts/scenes.md) has the format.

## 3. A host enters the scene

A world is only data. To draw and play it, a host binds it into the renderer and starts the systems. The player, `flint render`, `flint playtest` and the scene editor all go through the same steps, each skipping what it has no use for (a headless playtest has no GPU, so it reads the ground without drawing it).

```mermaid
flowchart TB
    w(["the FlintWorld"]) --> r0["packages read the scene<br/>physics reads its colliders"]
    r0 --> b1["the renderer binds the scene<br/>meshes, lights, materials, the sky"]
    b1 --> b2["package scene binders<br/>terrain builds its ground"]
    b2 --> m["asset makers run first<br/>procgen makes what a spec names"]
    m --> l["models load from files<br/>whatever a maker did not provide"]
    l --> sp["splines, the skybox, post-processing settings"]
    sp --> ph["subsystems are built for the scene<br/>physics makes its bodies"]
    ph --> sc["scripts load and compile<br/>on_persist_migrate, then on_init"]
    sc --> go(["the first frame"])
    class b1,l,sp,sc kernel
    class r0,b2,m,ph pkg
```

- **A package joins at named points**, not by editing the host. Terrain registers a scene binder, procgen an asset maker, physics a subsystem built for each scene. A game without the package skips that step, and the scene says once what it then lacks.
- **Asset makers run before the model loader.** For each model or texture name the order is: the asset catalog, then a procgen spec, then a file, then a placeholder. So a name can be a file today and a generated asset tomorrow without the scene changing.
- **Scripts start last**, when the world, the bodies and the assets are there. `on_init` can look up any entity and call any module.

## Where an asset name is looked up

A scene names assets by name (`model = "chair"`), and one search finds the file for every host. It starts beside the scene and walks up to the project root, then looks in the engine.

```mermaid
flowchart TB
    n(["a scene says model = chair"]) --> a["1. models/ beside the scene"]
    a -- "not there" --> b["2. models/ beside each folder,<br/>up to the project root"]
    b -- "not there" --> c["3. the engine's models/"]
    c -- "not there" --> e(["an error naming every path tried"])
    a -- "found" --> ok(["chair.glb"])
    b -- "found" --> ok
    c -- "found" --> ok
    class a,b,c file
```

`flint asset where models chair --scene <scene>` prints the path it would load and each path it tried first. The same search finds textures, sounds, scripts, looks and UI documents, each in its own folder name. Every runtime read goes through `flint_core::vfs`, so in the web player the same search runs inside a `.flintpack` bundle instead of a disk. See [Assets](../concepts/assets.md#where-the-engine-looks-for-a-file).

## A script's call becomes an effect

A script changes the game in two ways, and it helps to know which a call is.

- **A write to the world happens at once.** `set_position` and `set_field` change the `FlintWorld` during the call. The next line of the script reads the new value.
- **An effect on the host is queued.** A sound, a style change, a scene change, a rumble: the script module records a command, and the player applies the frame's commands at fixed points. This is what keeps `flint-script` free of the renderer, the mixer and every package.

```mermaid
sequenceDiagram
    participant S as a script
    participant M as a script module
    participant W as the world
    participant P as the player
    participant H as a package
    S->>M: set_position(e, x, y, z)
    M->>W: write transform.position
    Note over S,W: done during the call
    S->>M: play_sound("step")
    M->>P: queue a command
    Note over M,P: later in the same frame
    P->>P: drain the queue
    P->>H: offer the command
    H-->>P: taken, or not mine
    Note over P,H: not taken by any package or extension: the player applies it itself
```

Each queued command is offered to every package subsystem, then to every extension, and the player applies the ones none of them takes. The queue is drained three times a frame: after `on_update` for the commands physics must see before it steps, after the physics steps for the rest, and once more after `on_draw_ui`. So an effect a script asks for happens in the frame it asked.

A package adds script functions by registering a module (`Registry::script_modules`). The module's functions either write the world or queue a command the package's own subsystem takes. That is the whole mechanism: a game's `[packages]` list decides which modules exist, and `flint script api` prints them.

Scripts hot reload on the desktop. Each frame starts by checking the script files and `scripts/lib` for changes, compiles a changed file on a worker thread, and swaps it in. A script that fails to compile keeps its last good version and reports the error. [Scripting](../concepts/scripting.md) has the callbacks and the API.

## The same path in every host

| Host | Schemas | Scene | What differs |
|---|---|---|---|
| `flint play`, `flint-player` | the resolver above | `load_scene`, settle, enter | Nothing: this is the reference path |
| `flint render` | the same | the same | A stepped clock, no physics steps, no sound |
| `flint playtest`, `flint capture` | the same | the same | The player with no window, on a fixed-step clock. A playtest without `--render` has no GPU either: the ground is read, not drawn |
| `flint edit` | the same | the same, again on every file change | An orbit camera and an inspector instead of the game's input |
| The web player | compiled in and packed in the bundle | from a `.flintpack` through the vfs | Options from the page's query string; no hot reload |
| `flint-android` | extracted from the APK | the same | Options from a profile file |

A binary only knows the packages it was built with. `flint check` holds a project to its list before any of this runs, and reports `unlisted-package` (the scene uses a package the list leaves out) or `unbuilt-package` (the list names a package this binary lacks, and the fix is `flint build`). [Packages](../concepts/packages.md) follows that through.

## Where this lives in the code

| What | Where |
|---|---|
| The schema resolver and package layers | `crates/flint-core/src/project.rs`, `schema_dirs`, `with_packages` |
| Loading a scene | `crates/flint-scene/src/loader.rs`, `load_scene`, `populate_world` |
| Prefab expansion | `crates/flint-scene/src/prefab.rs` |
| Entering a scene | `crates/flint-player/src/player_app/scene_entry.rs` |
| The asset search | `crates/flint-core/src/project/assets.rs`, `Project::resolve`, `explain` |
| Script commands | `crates/flint-script/src/host.rs`, `apply`; `crates/flint-player/src/player_app/game_core.rs`, `dispatch_commands` |
| What a package can register | `crates/flint-package/src/registry.rs` |
