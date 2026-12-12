# A Frame, Start to Finish

This page follows one frame of the player, from the window asking for a redraw to the picture on the screen. It is the answer to "when does my script run?", "what has physics done by the time the camera moves?" and "where does a package's code fit?".

A frame has two halves. **`tick`** moves the game on: input, scripts, physics, animation, sound. **`render`** draws it: the renderer encodes every pass into one command buffer, the HUD goes on top, and the frame is submitted once.

```mermaid
flowchart TB
    redraw(["the window asks for a frame"]) --> tick
    subgraph tick["tick: move the game on"]
        direction LR
        t1["input<br/>and the clock"] --> t2["scripts"] --> t3["fixed<br/>physics steps"] --> t4["camera,<br/>commands,<br/>script UI"] --> t5["sound,<br/>animation,<br/>particles"]
    end
    subgraph render["render: draw it"]
        direction LR
        r1["encode the<br/>scene's passes"] --> r2["the HUD<br/>on top"] --> r3["submit once,<br/>present"]
    end
    tick -- "the frame's inputs<br/>go to the renderer" --> render
    class t1,t2,t4,r2 kernel
    class t3,t5 pkg
    class r1,r3 gpu
```

<p class="diagram-key"><span class="kernel">the kernel's own work</span><span class="pkg">mostly packages</span><span class="gpu">GPU work</span></p>

## The stages of `tick`

The player runs a fixed list of **stages** each frame (`flint_package::Stage`). At each stage it first does its own work, then calls every package subsystem that listens there, then every `PlayerExtension`. A package never edits the loop. It picks the stages it needs.

The picture groups the stages by what a frame has done when they are over. The table under it has every stage on its own row.

```mermaid
flowchart TB
    g1["Clock, Input<br/>the pads are read, the clock ticks,<br/>an input script's events are fed"]
    g2["PreScripts<br/>the scene transition moves on, extensions' pre_update runs,<br/>last frame's contacts and this frame's actions become events"]
    g3["Scripts<br/>hot reload, on_init, the event callbacks, on_update"]
    g4[["FixedStep, zero or more times<br/>Control, SyncIn, Forces, Integrate"]]
    g5["View, Physics<br/>bodies are placed between steps, the eye is placed,<br/>the camera and the listener follow it"]
    g6["Tweens, PostPhysics<br/>tweens move on, script commands are applied:<br/>the camera is final"]
    g7["ScriptUi<br/>on_draw_ui"]
    g8["Sound, Animate, Pose, Animation<br/>sounds play, clips run, bones and IK settle,<br/>particles step"]
    g9["MadeAssets, Sync<br/>generated assets arrive, the renderer is synced<br/>with styles, post overrides and quality"]
    g10(["PreRender, then render"])
    g1 --> g2 --> g3 --> g4 --> g5 --> g6 --> g7 --> g8 --> g9 --> g10
    class g1,g2,g3,g6,g7,g9 kernel
    class g4,g5,g8 pkg
    class g10 gpu
```

<p class="diagram-key"><span class="kernel">mostly the kernel's own work</span><span class="pkg">mostly packages' work</span><span class="gpu">GPU work</span></p>

| Stage | It comes after | Who uses it |
|---|---|---|
| `Clock` | Nothing: the frame's start, before the clock ticks | The player polls the pads here. In a game built with `rhythm`, a package from its own repository, rhythm takes the pads and drains its 1 kHz capture into input instead |
| `Input` | The clock tick and an input script's events | The kernel's expression feed queues outside input for scripts |
| `PreScripts` | The scene transition, extensions' `pre_update`, and the frame's events being gathered | `vehicle` writes `vehicle_state` for scripts to read; `music` sets the beat (and `rhythm`, in a game built with it, the `conducted_*` values); `audio`, `grass`, `terrain`, `ocean`, `living` |
| `Scripts` | Every script's `on_update` | `physics` begins its frame; `first-person` takes the look and the jump press |
| `FixedStep` | (inside each fixed step, below) | `vehicle`, and a game's own forces, through `fixed_update` |
| `View` | The fixed steps | `physics` places bodies between steps; `first-person` and `vehicle`'s chase camera place the eye |
| `Physics` | The camera following the eye | `vehicle` poses its wheels; `audio` |
| `Tweens` | The style tweens | `animation` moves `tween`'s field tweens |
| `PostPhysics` | Script commands and camera overrides. The camera is final for the frame | `audio` |
| `ScriptUi` | `on_draw_ui` and the draw commands | |
| `Sound` | Late models | `audio` reloads changed sounds, plays the frame's triggers, updates the scene's sources |
| `Animate` | The frame's sound | `animation` runs clips, layers and sequences, and the clip kinds other packages register (`rig`, `flipbook`, `rig-2d`). `on_animation_end`, `on_animation_event` and `on_sequence_cue` reach scripts from here |
| `Pose` | Bones going to the GPU | `rig`: bone probes, then two-bone IK, the last writers of transforms |
| `Animation` | Sound and animation | `particles` step |
| `MadeAssets` | The asset makers' frame (the procgen queue) | `living` props move on; `music`, `grass`, `terrain`, `ocean`, and `rhythm` in a game built with it |
| `Sync` | The renderer's sync, post overrides and a script's quality settings | `audio`, `grass`, `terrain`, `ocean`, `living` |
| `PreRender` | (not an `update`: the frame's inputs and the encoder, below) | Any render feature |

Which packages listen at a stage depends on which the game built: a game without `vehicle` has no vehicle at `View`. The stage list itself never changes.

### What a script can rely on

The order above gives a script three guarantees:

1. **Events arrive before `on_update`.** In one frame a script hears `on_init` (once), then `on_collision`, `on_trigger_enter` and `on_trigger_exit`, `on_action`, `on_interact` and `on_event`, then `on_update`. The contacts are the ones the previous frame's physics steps found.
2. **A command takes effect the same frame.** Most script calls that change the host (a sound, a style, a scene change) are queued and applied after physics and before `on_draw_ui`. A few, marked before-steps, are applied before the fixed steps so that physics sees them.
3. **`on_draw_ui` sees the final camera.** It runs after commands and camera overrides, so a marker drawn over a world position lands where the frame will show it.

[Scripting](../concepts/scripting.md) has every callback, and [From Files to a Frame](files-to-frame.md#a-scripts-call-becomes-an-effect) follows one call through.

### When the game is paused

The game state machine gives each state a policy by system: run or pause. A state that pauses **scripts** skips `on_update` and every event callback for that frame (the events are dropped, not kept for later) and stops the tweens. A state that pauses **physics** consumes the frame's fixed steps without running them. Animation, particles, sound and living props each check their own policy. `on_draw_ui`, command dispatch and every stage call still run, which is how a pause menu draws and answers.

## A fixed step

Physics runs on a fixed clock, 1/60 s by default, driven by an accumulator: a frame runs as many steps as have come due. At 30 frames a second that is two steps a frame, and at 144 most frames run none. Each step walks four **step stages** in order, every subsystem at one before any at the next.

```mermaid
flowchart LR
    due{"a step<br/>is due?"} -- "yes" --> c
    subgraph step["one fixed step"]
        direction LR
        c["Control<br/>a controller walks<br/>(first-person)"] --> s["SyncIn<br/>new bodies and joints,<br/>kinematic poses"] --> f["Forces<br/>every fixed_update<br/>(vehicle, a game's own)"] --> i["Integrate<br/>Rapier's step,<br/>contacts onto the event bus,<br/>poses back to the world"]
    end
    i --> due
    due -- "no" --> out(["on to View"])
    class c,s,f,i pkg
```

A force applied in `fixed_update` is integrated by the step that follows it. The contacts a step finds go onto the event bus, and scripts hear them at the start of the next frame. A paused state runs no step, and neither does `flint render`.

## The stages of `render`

`render` records the whole frame into one encoder and submits it once. The renderer's part is `SceneRenderer::encode_to`. The names in the diagram are the pass labels `--gpu-time` reports and `--repeat-pass` accepts.

```mermaid
flowchart TB
    subgraph prep["before the scene"]
        direction LR
        g["Grass<br/>compute, if the game has grass"] --> sh["Shadows<br/>three cascades, spot, point"]
    end
    subgraph scenep["Scene: one HDR pass"]
        direction LR
        sky["sky"] --> opq["the ground,<br/>opaque meshes,<br/>billboards"] --> wat["water"] --> bb["2D sprites"] --> bl["blended meshes,<br/>particles"]
    end
    subgraph masks["what the styles read"]
        direction LR
        fv["Fog veil"] --> sm["Style mask"] --> sa["Style albedo"]
    end
    subgraph post["the post chain"]
        direction LR
        se["Style edges"] --> hs["HDR-stage styles"] --> ao["SSAO<br/>Volumetric"] --> ae["Auto exposure"] --> blm["Bloom"] --> comp["Composite<br/>fog, tonemap, grade"] --> ds["display-stage styles"] --> fx["FXAA"]
    end
    subgraph over["over the frame"]
        direction LR
        wl["Selection outline<br/>World lines"] --> ui["UI<br/>script draws, the debug HUD"]
    end
    prep --> scenep --> masks --> post --> over --> submit(["one submit, then present"])
    class g,sh,sky,opq,wat,bb,bl,fv,sm,sa,se,ao,ae,blm,comp,fx,wl gpu
    class hs,ds pkg
    class ui kernel
```

A few things about this order explain most rendering questions:

- **`Composite` is one shader.** Depth of field, chromatic aberration, SSAO's result, god rays, bloom, the fog veil and fog, exposure and tonemapping, the grade, vignette, grain and dither are applied together in it, in that order. They are not separate passes.
- **A style is a value the chain draws.** Each style says whether it works on the HDR picture or the displayed one, and that puts it in one of the two style places. Within a place the order is the scene's `order`, else the style's default. A package registers a style with `Registry::style`. It does not add a pass of its own. See [Stylize Passes](../concepts/stylize-passes.md).
- **Translucent things draw last.** Inside the scene pass the order is the ground (terrain, grass), opaque meshes and billboards, water, 2D sprites, then blended meshes and particles. Water that refracts reads a copy of the opaque scene taken just before it. With post-processing off there is no copy, and water draws right after the ground instead.
- **A render feature fills a slot.** Grass, the ocean, sprites, particles, terrain and skinned meshes are packages. Each joins at named points (before the shadows, inside them, in the scene pass's bands, after the scene, over the frame) through the renderer's feature seam, and a game without the package builds none of its pipelines.
- **Each pass is there only if asked for.** Shadows need a light that casts them. SSAO, volumetrics, bloom, auto exposure, FXAA and depth of field each follow their `[post_process]` key, and [quality settings](../concepts/quality-settings.md) can cap them.
- **Comic panels repeat the frame.** With a `[panels]` table the whole of `encode_to` runs once for each panel's view, and the panels package then lays the page out.

After the renderer's passes, the player draws its `UI` pass (script draw commands and the debug HUD), adds the GPU timer's resolve, submits, and tells the renderer the frame went (`frame_submitted`, where grass and timing read-backs are picked up). Then it presents.

## A capture is the same frame

None of the headless commands has a loop of its own.

- **`flint playtest` and `flint capture` are the player itself** with no window, on a clock that moves a fixed step each frame instead of following the wall clock. Every stage above runs, physics included, which is why a playtest's report is the same bytes on every run.
- **`flint render` runs the same stages** on a clock it steps itself when it plays time forward (`--time`, `--scripts`), with three differences: it runs no physics steps, it keeps its own animation time (`--anim-time`) rather than running `Animate` and `Pose`, and it has no sound to play. A plain `flint render` draws the scene as authored, at rest.

Either way the renderer's half is the one above, so a headless picture of a scene matches what the player draws.

## Where this lives in the code

| What | Where |
|---|---|
| The stage list and the step stages | `crates/flint-package/src/stage.rs` |
| `tick` and `render` | `crates/flint-player/src/player_app/frame.rs` |
| The stages' order within a frame | `crates/flint-player/src/player_app/game_core.rs`, `step` |
| A script frame (reload, init, events, update) | `crates/flint-script/src/lib.rs`, `ScriptSystem::update` |
| A physics step | `packages/physics/crates/flint-physics/src/lib.rs`, `step_and_publish` |
| The rendered frame | `crates/flint-render/src/scene_renderer/frame.rs`, `encode_to`; `post_chain.rs` |

The design is [ADR 0117](https://github.com/chrischaps/Flint/blob/main/docs/adr/0117-player-subsystems-and-one-game-step.md) (subsystems, and one game step for the player and the captures), [ADR 0137](https://github.com/chrischaps/Flint/blob/main/docs/adr/0137-the-public-package-api.md) (the Package API) and [ADR 0138](https://github.com/chrischaps/Flint/blob/main/docs/adr/0138-the-standard-packages.md) (the standard packages and the step stages).
