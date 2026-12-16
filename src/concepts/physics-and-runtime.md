# Physics and Runtime

> **Package:** `engine`: every game has it: the game loop, the events and the input. The physics sections say their own package ([Packages](packages.md)).

Flint's runtime layer transforms static scenes into interactive, playable experiences. The `flint-runtime` crate provides the game loop infrastructure, and `flint-physics` (the physics package's crate, `packages/physics/`) integrates the Rapier 3D physics engine for collision detection. The player walks on it through the `first-person` package ([First-person walking](#first-person-walking)).

This page says what runs each frame and in what order, how a scene gives an entity a body and a collider, and how keys, pads and touches become the actions a script reads.

### On this page

| Section | What it answers |
|---|---|
| [The Game Loop](#the-game-loop) | What a frame runs, in order, and how fixed physics steps fit a variable frame rate |
| [Physics with Rapier 3D](#physics-with-rapier-3d) | The `rigidbody`, `collider` and `joint` components, and who moves each kind of body |
| [Joints](#joints), [Scaled colliders](#scaled-colliders), [Mesh and convex colliders](#mesh-and-convex-colliders), [Collision layers](#collision-layers) | The details of each |
| [Raycasting](#raycasting), [Navigation](#navigation) | Asking the physics world a question from a script |
| [First-person walking](#first-person-walking) | The built-in character controller |
| [Input System](#input-system) | Bindings, actions, the config layers, Escape, debug keys, pads and rebinding |
| [Runtime Physics Updates](#runtime-physics-updates) | What physics syncs with the world at each fixed step |

## The Game Loop

The game loop uses a **fixed-timestep accumulator** pattern. Physics simulation steps at a constant rate (1/60s by default) regardless of how fast or slow the rendering runs. This ensures deterministic behavior across different hardware.

The loop structure, in the order a frame runs it ([A Frame, Start to Finish](../architecture/frame.md) has every stage):

1. **Tick the clock** --- the wall time since the last frame, clamped to 0.25 s and multiplied by the time scale, is the frame's `delta_time`, and is added to the accumulator
2. **Input and events** --- the frame's keys, buttons, pads and touches are in `InputState`, and the frame's events are gathered: the contacts the last frame's physics steps found, the events extensions and scripts fired, and one for each action pressed or released
3. **Run scripts** --- `on_init` for new scripts, the event callbacks, then `on_update`
4. **Fixed-step physics** --- while a whole step (1/60 s) is due, run one and take its time off the accumulator: the character controller walks, entity transforms are copied into Rapier, forces are applied, Rapier steps, and dynamic bodies' transforms are written back. A frame runs no step, one, or several
5. **Camera** --- follows the player's eye
6. **Tweens and script commands** --- property tweens advance, then what scripts asked for (a sound, a style, a scene change) is applied
7. **Script UI** --- `on_draw_ui`
8. **Sound, animation, particles** --- the listener follows the camera, skeletal playback writes transforms and bone matrices, particles step
9. **Render** --- draw the frame with the current entity positions and the HUD

```mermaid
flowchart TB
    tick["Tick the clock:<br/>wall time, clamped to 0.25 s,<br/>times the time scale"]
    acc["Added to the accumulator"]
    scripts["Input, events, then scripts:<br/>on_update with this frame's delta_time"]
    due{"Is a whole step<br/>(1/60 s) due?"}
    step["One fixed step:<br/>walk, transforms in, forces,<br/>Rapier, transforms out"]
    take["Take one step's time<br/>off the accumulator"]
    rest["The rest of the frame:<br/>camera, tweens, script commands,<br/>script UI, sound, animation, particles"]
    render["Render"]

    tick --> acc
    acc --> scripts
    scripts --> due
    due -- "yes" --> step
    step --> take
    take --> due
    due -- "no" --> rest
    rest --> render

    class tick,acc,scripts,due,take,rest kernel
    class step pkg
    class render gpu
```
<p class="diagram-key"><span class="kernel">the kernel</span><span class="pkg">the physics package</span><span class="gpu">on the GPU</span></p>

Scripts run **before** the frame's physics steps, so a transform or a joint target a script writes in `on_update` is what this frame's steps read, and the contacts those steps find reach `on_collision` at the start of the next frame. A game state that pauses physics, and a headless capture, still take each due step's time off the accumulator but run nothing in it.

Scripts, audio, animation and particles implement the `RuntimeSystem` trait: `initialize()` when a scene is entered and `update()` once a frame. Nothing holds a list of them: the player calls each by its type, in the order above, and skips one the game state pauses (see [Game states](scripting.md#game-state-machine-api)). Physics is stepped at the fixed rate instead, by `PhysicsSystem::fixed_update(world, dt, events)`; a subsystem that pushes bodies once a step (a raycast vehicle's suspension) runs inside each step, after the sync-in and before Rapier's step, through `PhysicsSystem::fixed_update_in` and `Subsystem::fixed_update`, which finds physics in its context's resources (`flint_physics::of_mut(ctx.resources)`, #1616) ([ADR 0137](https://github.com/chrischaps/Flint/blob/main/docs/adr/0137-the-public-package-api.md), #1551), so it acts the same at 30 frames a second as at 144. Optional parts of the player, such as living props, are its subsystems ([ADR 0117](https://github.com/chrischaps/Flint/blob/main/docs/adr/0117-player-subsystems-and-one-game-step.md)).

The frame's events live in one `EventBus`, which the player owns. Each fixed physics step pushes its collisions and triggers onto it, and player extensions, style changes and scripts' `fire_event` push their own; the frame hands the whole batch to scripts and audio before `on_update`. Clearing physics at a scene transition doesn't touch it: a script's event fired as it leaves reaches the next scene's scripts, and only the old scene's contacts are dropped.

## Physics with Rapier 3D

> **Package:** `physics`: a standard package, in every game unless its `[packages]` says `physics = false` (with `first-person = false` too, which requires it), and then no body falls, collides or is cast against and the player and CLI link no Rapier ([Packages](packages.md)).

The `flint-physics` crate wraps Rapier 3D and bridges it to Flint's TOML-based component system:

- **PhysicsWorld** --- manages Rapier's rigid body set, collider set, and simulation pipeline
- **PhysicsSync** --- reads `rigidbody` and `collider` components from entities and creates corresponding Rapier bodies. Static bodies for world geometry (walls, floors, furniture), kinematic bodies for the player.
- **`move_character`** --- the sweep any controller moves a collider with, sliding along what it meets; the built-in first-person walker is the `first-person` package's ([First-person walking](#first-person-walking))

### Physics Schemas

Three component schemas define physics properties:

**Rigidbody** (`rigidbody.toml`) --- determines how an entity participates in physics:
- `body_type`: `"static"` (immovable world geometry, the default), `"dynamic"` (simulated), or `"kinematic"` (script-controlled; `"kinematic_velocity"` for a velocity-based one). A misspelt value fails `flint validate`
- `mass`: the body's whole mass in kilograms (default 1), whatever the size of its collider. The collider gives the mass its shape, so the body's centre of mass and its inertia are the collider's, but the collider adds no weight of its own: a 0.5 m box and a 2 m box with `mass = 1.5` both weigh 1.5 kg. A body with no collider holds its mass as a small sphere at its origin. A mass of 0 or less weighs 1 kg, with a warning
- `gravity_scale`, `linear_damping`, `angular_damping`
- `mode_2d`: lock to the XY plane (Z = 0, Z rotation only)
- `ccd`, `soft_ccd`: keep a fast body from passing through thin colliders; see [Fast bodies and thin walls](#fast-bodies-and-thin-walls)

The body type says who moves the body. A **static** body stays where it was made. A **kinematic** body follows its entity's transform: whatever a script, a tween or a controller wrote there is copied into Rapier at each fixed step, and the body pushes dynamic bodies out of its way. A **dynamic** body is moved by Rapier (gravity, contacts, joints), and after each fixed step its pose is written back to the entity's `position` and `rotation_quat`. A script can still place a dynamic body: a `set_position` on it is carried over at the next step, and the body keeps its velocity.

```mermaid
flowchart TB
    writer["A script, a tween or a controller<br/>writes the entity's transform"]
    kin["Kinematic body<br/>follows the transform"]
    stat["Static body<br/>stays where it was made"]
    dyn["Dynamic body<br/>moved by gravity, contacts and joints"]
    back["The entity's position<br/>and rotation_quat"]

    writer -- "copied in at each fixed step" --> kin
    writer -- "set_position: moved there at the next step, velocity kept" --> dyn
    kin -- "pushes" --> dyn
    stat -- "blocks" --> dyn
    dyn -- "written back after each fixed step" --> back

    class writer,back file
    class kin,stat,dyn pkg
```
<p class="diagram-key"><span class="file">the world and your scripts</span><span class="pkg">the physics package</span></p>

**Collider** (`collider.toml`) --- defines the collision shape:
- `shape`: `"box"`, `"sphere"`, `"capsule"`, `"cylinder"` (Y axis, `size = [diameter, height]`), `"sprite"` (auto-sized from the `sprite` component), `"mesh"` (the triangles of the entity's model) or `"convex"` (their hull); see [Mesh and convex colliders](#mesh-and-convex-colliders)
- `size`: dimensions of the collision volume, before the entity's scale
- `model`: the model a `mesh` or `convex` takes its triangles from, when not the entity's own `model.asset`
- `points`: a `convex` collider's own corners, `[[x, y, z], ...]` in the entity's metres, for a hull with no model; see [Mesh and convex colliders](#mesh-and-convex-colliders)
- `friction`, `restitution`: surface response (0.5 and 0 unsaid), combined with the other collider's at each contact; see [How two surfaces combine](#how-two-surfaces-combine)
- `friction_combine`, `restitution_combine`: how they combine, `"average"` (the default), `"min"`, `"multiply"` or `"max"`
- `is_sensor`: detect overlaps without producing contacts
- `double_sided`: a `mesh` whose faces meet things from both sides; see [Mesh and convex colliders](#mesh-and-convex-colliders)
- `offset`, `rotation`: collider pose relative to the entity (added to the `bounds` centre; `rotation = [0, 0, 90]` lays a cylinder on its side as a wheel)
- `layer`, `mask`: the collision layer it is on and the layers it meets; see [Collision layers](#collision-layers)

**Joint** (`joint.toml`) --- attaches this entity's body to another with a Rapier impulse joint (see [Joints](#joints)):
- `type`: `"hinge"`, `"prismatic"`, `"spherical"`, or `"fixed"`
- `parent`: entity name to attach to; empty uses the transform parent
- `anchor`, `axis`: pivot and axis in this entity's local frame
- `limits`: `[min, max]` in degrees (hinge/spherical) or metres (prismatic); `min >= max` means free
- `motor_target`, `motor_stiffness`, `motor_damping`, `motor_max_force`, `motor_model`: a position motor that scripts retarget each frame
- `motor_axis`: which angular axis a spherical joint's motor and limits act on
- `contacts_enabled`: let the two jointed bodies collide

#### How two surfaces combine

A contact has one friction and one restitution, made from the two colliders' values. Unless either collider says otherwise they are **averaged**, so a ball with `restitution = 0.9` dropped on a floor that says nothing (0) bounces as 0.45 and comes back to about 20% of its drop, not 81%. Each collider can choose the rule with `restitution_combine` and `friction_combine`, and of the two colliders' rules the later in this list wins: `"average"`, `"min"`, `"multiply"`, `"max"`. So a superball keeps its own bounce on any floor:

```toml
[entities.superball.collider]
shape = "sphere"
size = [0.5, 0.5, 0.5]
restitution = 0.9
restitution_combine = "max"   # the higher of the two: 0.9 on a floor of 0
```

Dropped 2 m on a default floor it comes back 1.62 m, 0.81 of the drop (e² for e = 0.9). In the same way an ice block saying `friction_combine = "min"` slides on anything, at its own friction or the surface's, whichever is lower. The terrain and spline colliders always average.

**A collider needs a rigidbody.** Colliders are given to the physics world as part of their entity's rigidbody, so a `collider` on an entity with no `rigidbody` collides with nothing. For scenery, add `[entities.<name>.rigidbody]` with `body_type = "static"`. The player says so when it finds one:

```
WARN warning[needs-component] entity 'wall' component 'collider': a collider with no rigidbody collides with nothing (add a `rigidbody` to the entity, `body_type = "static"` for scenery, or remove the collider)
```

**A value the physics cannot read is reported, then defaulted.** An unknown `body_type` makes a static body, an unknown `shape` a box and an unknown joint `type` a hinge, each with one warning naming the entity, the allowed values and the nearest one; a value of the wrong type (`friction = "low"`) takes the field's default the same way. Whole numbers are fine wherever a number is read: `move_speed = 8` is 8. See [Diagnostics while the game runs](schemas.md#diagnostics-while-the-game-runs).

### Adding Physics to a Scene

> **Package:** `physics`. The player's `character_controller` and its `player` archetype are the `first-person` package's.

To make a scene playable, add physics components to entities:

```toml
# The player entity
[entities.player]
archetype = "player"

[entities.player.transform]
position = [0, 1, 0]

[entities.player.character_controller]
move_speed = 6.0
jump_force = 7.0

# A wall with a static collider
[entities.north_wall]
archetype = "wall"

[entities.north_wall.transform]
position = [0, 2, -10]

[entities.north_wall.collider]
shape = "box"
size = [20, 4, 0.5]

[entities.north_wall.rigidbody]
body_type = "static"
```

Then play the scene:

```bash
flint play my_scene.scene.toml
```

### Gravity

Bodies fall at 9.81 m/s² straight down unless something says otherwise.
A project sets its own gravity in `flint.toml`, beside its
[collision layers](#collision-layers), and a scene sets its own in a
`[physics]` table, which wins over the project's:

```toml
# flint.toml: every scene of the game, unless it says its own
[project.physics]
gravity = [0.0, -3.71, 0.0]   # Mars
```

```toml
# moon.scene.toml: this scene only
[physics]
gravity = [0, -1.62, 0]
```

On the Moon a body dropped from rest falls 0.81 m in its first second
(0.82 by the physics' 1/60 s steps), and the first-person walker's jump
rises about six times as high: the walker falls by the world's gravity,
times its own `character_controller.gravity_scale`, as a body does by its
`rigidbody.gravity_scale`.

A script changes it while the scene plays, from the next physics step:
a whole hall's "on the Moon" switch, or a pull that turns sideways to tip
everything into a corner. Every body is woken to feel the change, even one
that had come to rest. The next scene starts from its own `[physics]`
again.

```rhai
fn on_interact() {
    let g = get_gravity();
    if g.y < -5.0 {
        set_gravity(0.0, -1.62, 0.0);
    } else {
        set_gravity(0.0, -9.81, 0.0);
    }
}
```

<!-- script-api:begin set_gravity get_gravity -->
<!-- Generated by `flint script api --book` from the engine's declarations (crates/flint-script/src/api/, or the ScriptModule of a feature that owns its module): edit the doc there, not here. CI's headless job runs --check-book. -->

| Function | Returns | Description |
|---|---|---|
| `set_gravity(x: num, y: num, z: num)` | — | Set the world's gravity (metres a second a second, world space) from the next physics step, for the rest of the scene: \``set_gravity(0.0, -1.62, 0.0)`\` is the Moon, a sideways pull tips a hall. Every body is woken to feel it, and a character controller falls by its y. The next scene starts from its own \`\[physics\] gravity\` again. |
| `get_gravity()` | `map`: `#{x, y, z}`: the scene's \`\[physics\] gravity\`, else the project's, else `#{x: 0, y: -9.81, z: 0}`, until a script sets it; () with no physics | The world's gravity in metres a second a second, as the last physics step pulled (a \``set_gravity`\` this frame reads back from the next frame). |

<!-- script-api:end -->

`set_time_scale` is not the same: a slowed fall still lands at the speed
its height gives it, only later. The walker falls by gravity's `y` alone,
so a sideways pull moves bodies and leaves the walker standing.

### Joints

Joints ([ADR 0069](https://github.com/chrischaps/Flint/blob/main/docs/adr/0069-physics-joints-and-world-space-bodies.md)) connect a **dynamic** body to a parent body so that Rapier
supplies the secondary motion --- overshoot, settle, bounce --- while scripts
keep authoring the primary motion. The intended pattern is a hybrid: the root
and most nodes stay kinematic and script-posed, and a few nodes (a folding
rear section, a hydraulic piston, a driver pod on a gimbal) become dynamic
bodies jointed to their kinematic parent. The script writes the joint's
`motor_target` from its own state; physics supplies the rest.

```toml
[entities.rig]
[entities.rig.transform]
position = [0, 3, 0]
[entities.rig.rigidbody]
body_type = "kinematic"          # posed by script with rotate_local()
[entities.rig.collider]
shape = "box"
size = [1.2, 0.3, 1.2]

[entities.piston]
parent = "rig"                   # authored in the rig's local frame
[entities.piston.transform]
position = [0, 1, 0]
[entities.piston.rigidbody]
body_type = "dynamic"
[entities.piston.collider]
shape = "box"
size = [0.6, 0.6, 0.6]
[entities.piston.joint]
type = "prismatic"
axis = [0, 1, 0]
limits = [-0.5, 0.5]
motor_stiffness = 200.0
motor_damping = 10.0
```

```rhai
// each frame: spring the piston toward the script's stroke, in metres
set_joint_target(piston, stroke);
let actual = get_joint_position(piston);   // simulated slide, metres
```

Rules that follow from the implementation:

- **Bodies live in world space.** A rigidbody on a parented entity (including
  the `root__Node__Child` entities a multi-node glTF model expands into) is
  placed from its world matrix, and a dynamic body's simulated pose is written
  back as a local `position` and `rotation_quat` against the parent's world
  matrix. Kinematic bodies follow their world matrix every fixed step, so a
  script posing the root drags jointed children along.
- **Scale is the collider's.** A body is rigid, so an entity's world scale
  (its own and its ancestors') stretches its collider and its collider's
  `offset`, and a dynamic child of a scaled parent is written back in the
  parent's scaled frame. A joint's `anchor` stays metres along the entity's
  axes, its scale not applied; a scaled jointed body is warned about once.
  See [Scaled colliders](#scaled-colliders).
- **A round body needs no model.** Since a jointed body keeps unit scale, give
  it a `bounds` the size of its collider with the same `shape`, and it is drawn
  as its collider ([Shapes drawn from bounds](rendering.md#shapes-drawn-from-bounds)).
  A capsule link of a chain:

  ```toml
  [entities.link_1.bounds]
  min = [-0.08, -0.3, -0.08]
  max = [0.08, 0.3, 0.08]
  shape = "capsule"
  [entities.link_1.collider]
  shape = "capsule"
  size = [0.16, 0.6, 0.16]
  ```

  ![A chain of three capsule links and a sphere bob on spherical joints, let go level and swinging down, at 0, 0.3, 0.6 and 0.9 s, drawn from their bounds with no model](../images/bounds-shapes-pendulum.png)
- **Units are degrees and metres in TOML.** Hinge and spherical targets and
  limits are degrees, prismatic ones metres; the engine converts to Rapier's
  radians internally. `motor_target = 0` is the rest pose the joint was
  created in.
- **The joint is created once**, when both bodies exist (a body added later is
  picked up on the next fixed step), and retargeted in place afterwards: field
  writes to `joint.*` are compared against the last push and only differences
  reach Rapier. Removing either entity removes the joint.
- **Script writes land at the next step.** Scripts run before the frame's
  fixed-physics loop, so a target written in `on_update` is applied by the
  first step of that frame, or of a later frame when this one runs no step.
- `flint render` and the scene viewer do not simulate physics; a `joint`
  component is inert there and the authored rest pose is what renders.

[`flint-examples/joint_test.scene.toml`](https://github.com/chrischaps/flint-examples/blob/main/joint_test.scene.toml) is the reference bench: a hinged pendulum, a
sprung prismatic slider on a yawing kinematic base, a gimballed pod with a
driven spherical motor, and a cylinder wheel.

![Joint test bench at rest: pendulum anchor and bob on the left, slider base and block in the middle, gimbal base and pod on the right, wheel on the floor](../images/joint-test-bench.png)

### Fast bodies and thin walls

Physics steps 60 times a second, and between two steps a body jumps. A ball falling at 33 m/s moves 55 cm a step: if the plate under it is 5 cm thick, one step finds the ball above it and the next below it, and the two never touch. The ball comes to rest on the floor under the plate. This is tunnelling, and by default nothing prevents it.

Two `rigidbody` fields turn on continuous collision detection (CCD) for one body:

```toml
[entities.marble.rigidbody]
body_type = "dynamic"
ccd = true          # sweep the path each step: never through anything
# soft_ccd = 1.0    # or: predict contacts this many metres ahead, cheaper
```

- **`ccd = true`** casts the body's shape along its motion each step and, when it would hit something, substeps it to the moment of impact. Nothing it meets is too thin. Use it for a bullet, a dropped coin, a marble on a glass shelf.
- **`soft_ccd = <metres>`** (0, off, by default) makes contacts that far ahead of the body before it reaches them, with no shape casts or substeps. It holds when the distance is at least what the body travels in one step (speed / 60): 1.0 keeps a 33 m/s ball on the 5 cm plate, 0.05 does not. A large distance makes the body meet more colliders in the broad phase.

**What they cost.** Measured (release, this repository's `ccd_cost` test: 400 balls rained from 30 to 60 m onto a 2 cm pane over a floor, four seconds): with neither, 90 of the 400 stayed on the pane; with `soft_ccd = 1.0` or `ccd = true`, all 400. A step took about the same with `soft_ccd` as with neither, and 20 to 30% longer with `ccd`. The cost is only paid for the bodies that say so, and mostly while they move fast, so turn it on for the few bodies that outrun their thinnest wall, not for every body in the scene. Both are read when the body is made: a script changing them later is not heard.

### Scaled colliders

A collider is the size its entity is drawn: `size` is multiplied by the
entity's world scale, and so are `offset` and the `bounds` centre (points in
the entity's frame). A crate drawn at `scale = [3, 3, 3]` with
`size = [1, 1, 1]` is a 3 m box.

A uniform scale is exact for every shape. A non-uniform one is exact for a
box with no `collider.rotation`, a capsule or cylinder scaled alike in x and
z (and unrotated), and any `mesh` or `convex`. For the rest (a stretched
sphere, a rotated box) the shape takes the nearest it can, the largest axis
for a sphere, and the engine warns once for the entity. A sheared matrix is
still placed by its rotation alone, with a warning.

A scale that changes later is heard at the next physics step (#1221): a
script's `set_scale` on a growing crate, or on a parent of the collider's
entity, remakes the collider at the new size, its `offset` too, and wakes
the body, so a ball resting on a crate that doubles is lifted onto its new
top. A change under a part in a thousand from the size the shape was made
at keeps the shape, and a `mesh` or `convex` remade at a scale another
entity of its model already has takes that entity's shape.

### Mesh and convex colliders

`shape = "mesh"` makes the collider from the triangles of the entity's
model, from TOML alone:

```toml
[entities.ruin.model]
asset = "ruin_wall"

[entities.ruin.rigidbody]
body_type = "static"

[entities.ruin.collider]
shape = "mesh"
```

The player reads the model's file (the same search the renderer uses,
`flint asset where models ruin_wall`) without its textures, places every
mesh node's triangles where they draw, takes only the nearest level of
detail, and hands them to physics before the bodies are made. A model of
several nodes, which the renderer expands into children, gives all of them.
Several entities of one model and one scale share one shape.

- **Edges between triangles are smooth.** A ball rolling over a mesh crosses
  the edges between its triangles as if the surface were one piece, however
  finely it is cut: a marble down an 8 m trough cut every 6 cm takes 5.8 s,
  the same as down the trough built from boxes (it took 10.4 s before
  #1767). Triangles with two corners at one point, such as a lathed bowl's
  pole, are left out.
- **A face meets things from its front only.** The front is the side its
  triangle winds counter-clockwise, the side the renderer draws. A model
  you can see from where things touch it is right as it is. One drawn
  inside out lets things through from behind. So does an open sweep whose
  profile is listed the wrong way round, since it faces the left of the
  way it is listed. Reverse its winding or its profile, or say
  `double_sided = true`: the faces then meet things from both sides, and a
  ball bumps at every edge, as all meshes did before.

- **`convex`** is the triangles' hull: what a dynamic body should use.
  Rapier makes no contacts between two triangle meshes, so a dynamic body's
  `mesh` is made `convex`, with a warning.
- **`collider.model`** names a different model for the triangles, such as a
  low-poly collision model beside a detailed drawn one, or one for an entity
  that draws nothing.
- **`collider.points`** gives a `convex` collider its corners itself, with
  no model at all (Flint#1988): its hull is the collider, moved, turned and
  scaled as a model's triangles are, and it stands in a playtest with no
  renderer as in the window. A terrain's [rock](terrain.md#rock-set-into-it)
  pieces write theirs. Fewer than four points, or points that make no
  hull, are a box of `size`, with a warning.
- **A procgen model** (a `specs/<name>.procgen.toml` names it) gives the
  triangles its spec generated, the ones it draws, ahead of a file of the
  same name. A spec named only by `collider.model` is made too, for its
  triangles alone, and draws nothing; `flint check` finds it there as it
  does for `model.asset`. One the frame-budgeted queue makes later
  (`ProcGenMode::Deferred`) is a box of `size` until it is made, without a
  warning, and its collider is made again from it on the next frame.
- **A runtime mesh** (`model.runtime = true`, from a game binary's
  `upload_mesh_with(.., MeshOptions { ray_target: true })`) gives the
  triangles the renderer keeps for ray targets, so `raycast()`, a body and
  `raycast_meshes` all meet what draws. The game uploads after the scene's
  bodies are made, so the collider is a box of `size` until the upload and
  is made again on the frame after each one. A mesh uploaded without
  `ray_target` keeps no triangles: the collider stays as it was, with a
  warning.
- **No triangles** (no model, a file that isn't found) is a box of `size`,
  with a warning naming the entity.
- `collider.offset` and `rotation` move and turn the triangles, and the
  entity's scale stretches them, exactly.
- `get_collider_extents(id)` gives a mesh's or hull's box:
  `#{shape: "mesh", half_x, half_y, half_z, centre_x, centre_y, centre_z}`.

Terrain and swept splines make their own triangle colliders and need none of
this.

### Collision layers

A game names its layers once, in its `flint.toml`:

```toml
[project.physics]
layers = ["world", "player", "enemy", "pickup", "bullet", "trigger"]
```

`default` is always the first layer, so 31 more fit. A collider is on one
layer (`collider.layer`, `default` when unsaid) and meets the layers in its
`mask` (every layer when unsaid). Two colliders touch, and a sensor fires,
only when **each one's mask holds the other's layer**, so one side's mask is
enough to keep two apart:

```toml
# The player walks through pickups and never fires its own bullets' contacts
[entities.player.collider]
shape = "capsule"
size = [0.6, 1.8, 0.6]
layer = "player"
mask = ["default", "world", "enemy", "trigger"]

# Bullets hit the world and enemies, and pass through triggers and each other
[entities.bullet.collider]
shape = "sphere"
size = [0.1, 0.1, 0.1]
layer = "bullet"
mask = ["world", "enemy"]
```

A collider that names no layer is on `default` and meets everything, as
every collider did before layers. A name that is no layer is read as
`default` in `layer`, or left out of a `mask`, and is `bad-enum-value` with
the nearest layer named. `flint check` and `flint validate` find it before
the game runs, and the player says the same once when the body is made:

```text
error[bad-enum-value] entity 'hero' collider.layer: "playr" is not a collision layer
    hint: did you mean `player`?; it is read as `default`
error[bad-enum-value] entity 'hero' collider.mask[1]: "pikcup" is not a collision layer
    hint: did you mean `pickup`?; it is left out
```

A project with no `[project.physics]` has only `default`, so a collider
naming any other layer is told the line to add to `flint.toml`. Terrain and spline colliders are on `default`, or on the layer their
entity's `collider` table names.

A layer or mask can change while the game runs, from the next physics
step (#1221): a power-up that lets the player walk through walls, a corpse
that stops blocking bullets. `set_collision_layer(id, "ghost")` and
`set_collision_mask(id, ["world"])` write the collider's `layer` and
`mask`, and a name that is no layer is a script error at the call; a
`set_field(id, "collider", "layer", ..)` is heard too, and a bad name in it
is reported once, as in the scene. A body at rest is woken, so it falls
through what it no longer meets.

```rhai
fn on_trigger_enter(other) {
    // The ghost potion: walls stop holding the player
    set_collision_mask(get_entity("player"), ["default", "pickup"]);
}
```

A step where nothing was written costs less than before: each collider's
entity, and its ancestors, carry a write stamp (`FlintWorld::write_stamp`),
and a collider whose stamps haven't moved isn't read at all. A dynamic
body's own pose, written back each step, doesn't count.

[`flint-examples/collision_layers.scene.toml`](https://github.com/chrischaps/flint-examples/blob/main/collision_layers.scene.toml) is the bench: a glass tray on `glass`
whose mask meets only `default` holds the amber balls while the blue ones, on
`ghost`, fall through it; beside it, green balls land on a barrel's
`shape = "mesh"` collider where its staves are drawn and roll off the curve,
and a white ball rests on a crate drawn at 0.45 scale.

![The sieve at 1.6 s: amber balls in the glass tray, blue balls fallen through it into the tray below, green balls rolling off the barrel's curved side, a white ball on the scaled crate](../images/collision-layers-sieve.png)

The first-person package's walker and a script's `move_character` meet what the
character's collider meets: a player whose mask leaves out `pickup` walks
through pickups. `move_character(id, dx, dy, dz, mask)` moves against the
layers of `mask` instead.

### Contacts: where and how hard

When two solid colliders begin touching, each entity's script hears
`on_collision`. A script that takes a second parameter also hears where they
met and how hard:

```rust
// A chime bar: as loud as the marble struck it, rung where it struck
fn on_collision(other, contact) {
    let volume = (0.55 * (contact.impulse / 0.05) ** 0.6).min(1.0);
    play_sound_at("chime", contact.x, contact.y, contact.z, volume);
}
```

`contact` is a map of floats:

| Key | What it is |
|---|---|
| `x`, `y`, `z` | Where they touched, in world space (the contact points weighted by the impulse each took) |
| `nx`, `ny`, `nz` | The unit normal, pointing away from `other` towards this entity: a ball landing on a floor reads `ny = 1`, the floor `ny = -1` |
| `impulse` | How hard, in N·s: the impulse the solver used to stop the two, about the mass times the speed it took away |

The impulse grows with speed and mass. A 1 kg ball dropped 0.5 m onto a
floor reads 3.27 N·s, and from 2 m 6.38 N·s: four times the height is twice
the speed. A bouncy ball reads more, (1 + e) times what a dead one does,
since the floor stops it and throws it back up. A slow roll onto a surface
reads close to nothing. `fn on_collision(other)` is still called as it always
was.

A contact starts when the step that meets the two is over. Rapier sees a pair
one step before they touch, when it predicts they will; Flint waits for the
next step, whose solve stops them, and reads the impulse from that solve.
A pair that was predicted but never met (a ball that grazed past) still
starts, with the predicted point and normal and an impulse of 0.

In Rust, the event is `GameEvent::CollisionStarted { entity_a, entity_b,
contact }`, where `contact` is an `Option<flint_runtime::Contact>` (`point`,
`normal` from `entity_a` towards `entity_b`, `impulse`; its `flipped` method turns it
round). It is `None` for an event no physics step made, such as one a player
extension pushed itself, and a script then reads a contact of zeros.

### Raycasting

The physics system provides raycasting for line-of-sight checks, hitscan weapons, and interaction targeting. `PhysicsSystem::raycast()` casts a ray through the Rapier collision world and returns the first hit, and `raycast_masked()` meets only the colliders on a layer of a `LayerMask` (`PhysicsSystem::layer_mask(&["world", "enemy"])`):

```rust
pub struct EntityRaycastHit {
    pub entity_id: EntityId,
    pub distance: f32,
    pub point: [f32; 3],
    pub normal: [f32; 3],
}
```

The function resolves Rapier collider handles back to Flint `EntityId`s through the collider-to-entity map maintained by `PhysicsSync` (a map each way, so a hit or a contact finds its entity at once). An optional `exclude_entity` parameter lets callers exclude a specific entity (typically the shooter) from the results. A ray is on every layer: a collider's own mask doesn't keep it from a ray, only the ray's mask does.

Raycasting is exposed to scripts via the `raycast()` function, whose eighth argument is a mask: a layer's name or an array of names (`raycast(x, y, z, dx, dy, dz, 50.0, ["world", "enemy"])`; an unknown name is a script error naming the nearest). `collision_layers()` lists the names. See [Scripting: Physics API](scripting.md#physics-api) for the script-level interface and examples.

### Pushing bodies

A script moves a dynamic body by pushing it: it never writes the body's position, since a body the solver moves takes no teleport. Everything is in world space and SI units:

| Function | What it does |
|---|---|
| `apply_impulse(id, x, y, z)` | A kick of newton-seconds through the centre of mass: the velocity changes by the impulse over the body's mass |
| `apply_torque_impulse(id, x, y, z)` | A turning kick of newton-metre-seconds about a world axis |
| `apply_force(id, x, y, z)` / `apply_torque(id, x, y, z)` | A push in newtons (or newton-metres) for this frame: an impulse of the value times `delta_time()`, so a call every frame is a steady push at any frame rate, and nothing carries over |
| `set_velocity(id, vx, vy, vz)` | The body's velocity from now, metres a second |
| `set_angular_velocity(id, x, y, z)` | Its spin from now, degrees a second about each axis |
| `get_velocity(id)` / `get_angular_velocity(id)` | `#{x, y, z}` as of the last physics step (the spin in degrees a second); `()` for an entity with no body |

```rhai
// Roll a ball at the dominoes, and say how fast it hits
fn on_action(action) {
    if action == "launch" {
        let ball = spawn_entity("ball");
        set_position(ball, 0.0, 1.3, 0.0);
        set_field(ball, "rigidbody", "body_type", "dynamic");
        set_field(ball, "collider", "shape", "sphere");
        set_field(ball, "collider", "size", [0.5, 0.5, 0.5]);
        set_velocity(ball, 2.0, 6.0, 0.0);    // a body spawned this frame takes it too
    }
}

fn on_collision(other) {
    let v = get_velocity(self_entity());
    let speed = (v.x * v.x + v.y * v.y + v.z * v.z).sqrt();
    play_sound("chime", #{ volume: (speed / 8.0).min(1.0) });
}
```

**When a push lands.** A push goes into the same frame's physics steps. The script's call is a module command marked to go before the steps (`ModuleCommand::before_steps`), and physics applies it at the next step's sync-in, after that step has made any new bodies. So a ball spawned and thrown in one `on_update` flies from its body's first step. A frame with no step (most frames above 60 Hz) keeps the push for the next one. Pushes asked in one frame apply in the order asked, so `set_velocity` then `apply_impulse` adds the kick to the velocity set. `set_velocity_2d` goes the same way. A push on an entity with no `rigidbody` is warned about once and skipped. A static body takes none.

**What a read sees.** `get_velocity` is the body's velocity after the last step. In `on_update`, that is the last frame's steps: this frame's haven't run yet. A dynamic body reads what the solver gave it, a kinematic one the velocity of its move, and a static one zero.

**How exact it is.** Rapier steps at 1/60 s with a semi-implicit integrator: each step adds g·dt to the velocity, then moves by the new velocity. A body falling from rest reads exactly g·t after each step. A thrown ball follows the parabola of a launch at `vy - g·dt/2`, so it comes down one step early. At 2 m/s across and 6 m/s up it lands 2.413 m away, where the textbook says 2.447. It lands in the same place at 30 and at 144 frames a second (2.4129 and 2.4130 m in the engine's playtest), because the steps don't depend on the frame rate.

A headless capture (`flint render --scripts`) steps no physics and skips every push, saying so once.

### Navigation

A script can ask for the way from one point of a scene to another and walk it (#969, [ADR 0130](https://github.com/chrischaps/Flint/blob/main/docs/adr/0130-navigation-is-a-lazy-grid-of-floors.md)). `find_path` answers with points on the floor, round walls and up ramps and steps; `move_along_path` walks an entity along them:

```rhai
let path = [];

fn on_update() {
    let me = self_entity();
    if path.is_empty() {
        let p = get_position(me);
        let to = get_position(get_entity("lantern"));
        path = find_path(p.x, p.y, p.z, to.x, to.y, to.z);
    }
    let step = move_along_path(me, path, 2.5);   // metres a second
    if step.arrived {
        path = [];
    }
}
```

**What is walkable** is read from the fixed colliders: the tops of static bodies, terrain and spline roads that face up no steeper than the agent's slope, with room above them for the agent. The scene is a grid of columns, 0.25 m square by default, and a column holds every floor an agent fits on there, so a deck and the road under it are both walkable. A floor is joined to its neighbour's when the two are within a step of each other. Anything with no collider, or with a kinematic or dynamic body (a door, a lift, a crate that can be pushed, another agent), is not on the grid: a path goes straight through a closed door, and agents don't avoid each other.

**The agent** is 0.8 m across and 1.8 m tall, climbs 0.35 m steps and stands on slopes up to 45 degrees. An opts map as the seventh argument describes another: `find_path(x, y, z, tx, ty, tz, #{ radius: 0.25, height: 1.0 })` for a small creature. Its keys are `radius`, `height`, `step` (metres), `max_slope` (degrees), `cell` (the grid's, which must be under the agent's diameter; left out, it follows a small radius down) and `max_nodes` (how many columns a search may visit, 40 000 by default). Settings that make no grid (a negative radius, a cell as wide as the agent) are a script error; an unknown key is ignored with a warning, as in every opts map.

**Where a point stands**: on the highest floor no more than a step above it and no more than the agent's height below, so an entity's feet, its middle or its eyes all find the floor under it. A point with no floor under it (inside a wall's margin) takes the nearest within about a metre. The path's first point is where `from` stands and its last where `to` does; between them are only the corners, and the foot and top of each ramp, since a straight leg is kept only while the floor under it stays within 0.1 m of its height. `[]` means no way: either point is on no floor, nothing joins them, or the search visited `max_nodes` columns first.

**Walking**: `move_along_path(entity, path, speed)` moves the entity `speed * delta_time()` metres along the path, keeping the height above it the entity started at (an entity whose middle is 0.75 m up stays 0.75 m above the path, up a ramp too). It sets the position and doesn't collide: the path already keeps it off what is fixed. The walk is in world space, as the path is: a child of a moved or turned entity (an exhibit's part, a carriage's passenger) walks the same way as one with no parent, its position written back in its parent's frame. It returns `#{x, y, z, dir_x, dir_z, next, remaining, arrived}`: where it is in the world, the way it went this frame (for turning a model: `atan2(dir_x, dir_z)` is its yaw), the index of the point it walks to (draw the rest of the way from there), the metres left, and whether it is at the end. Hand it a new path and it starts again from that path's second point.

**What it costs**: the grid is baked a 16 x 16 tile at a time, when a search first reaches it. When a static collider comes, goes, turns sensor or changes shape, only the columns within the agent's reach of it are baked again, so a door that opens by turning sensor costs the next search a millisecond or two, not a new grid. In a release build a room or garden's first search costs a few milliseconds, and later ones well under one; in a debug build the first can take most of a second. A scene that would rather pay at load asks once in `on_init`. A search round a wall hundreds of metres long needs a larger `max_nodes`, or a coarser `cell`.

[`flint-examples/nav_lamplighter.scene.toml`](https://github.com/chrischaps/flint-examples/blob/main/nav_lamplighter.scene.toml) is the whole of it: a lamplighter walks round two hedges and up a terrace's ramp to light four lanterns, drawing the way ahead with `draw_world_line`, and passes `flint playtest` when the last is lit.

<!-- script-api:begin module:nav -->
<!-- Generated by `flint script api --book` from the engine's declarations (crates/flint-script/src/api/, or the ScriptModule of a feature that owns its module): edit the doc there, not here. CI's headless job runs --check-book. -->

| Function | Returns | Description |
|---|---|---|
| `find_path(from_x: num, from_y: num, from_z: num, to_x: num, to_y: num, to_z: num)` | `array`: \[`#{x, y, z}`, ...\] on the floor, the first where \`from\` stands and the last where \`to\` does; \[\] when either is on no floor, no way joins them, or there is no physics | The way from one point to another over the floors the scene's fixed colliders make, for an agent 0.8 m across and 1.8 m tall that climbs 0.35 m steps and 45-degree slopes. |
| `find_path(from_x: num, from_y: num, from_z: num, to_x: num, to_y: num, to_z: num, opts: map)` | `array`: \[`#{x, y, z}`, ...\] on the floor, the first where \`from\` stands and the last where \`to\` does; \[\] when either is on no floor, no way joins them, or there is no physics | \``find_path`\` for the agent \`opts\` describes: \`radius\`, \`height\`, \`step\` (metres), \``max_slope`\` (degrees), \`cell\` (the grid's, metres, under the agent's diameter) and \``max_nodes`\` (the most cells a search visits). |
| `move_along_path(id: entity, path: array, speed: num)` | `map`: `#{x, y, z, dir_x, dir_z, next, remaining, arrived}`: where it is now in the world, the way it went this frame (0, 0 once arrived), the index of the point it walks to, metres of path left, and whether it is at the end | Walk the entity \`speed\` metres a second along a path from \``find_path`\`, keeping the height above it it started at; a new path starts again from its second point. The walk is in world space, so a child of a moved or turned entity follows the path too. |

<!-- script-api:end -->

## First-person walking

> **Package:** `first-person`: a standard package that requires `physics`, in every game unless its `[packages]` says `first-person = false`. Then a scene's `character_controller` is `unlisted-package` in `flint check`, and nobody walks it or looks through its eyes ([Packages](packages.md)).

The `first-person` package's crate, `flint-first-person` (`packages/first-person/`), walks the player on Rapier's kinematic character controller and writes the kernel's player view: who the game is played as, mouse look, the actions the controls line lists, and each frame's eye, which the camera and the listener follow. It was physics' built-in controller until #1618 ([ADR 0138](https://github.com/chrischaps/Flint/blob/main/docs/adr/0138-the-standard-packages.md) decision 4). A game that wants another controller leaves the package out and moves a collider with `move_character` from a script.

**The controller** (`character_controller.toml`) --- first-person movement parameters:
- `move_speed` (5), `jump_force` (6), `sprint_multiplier` (1.6, while `sprint` is held)
- `start_yaw`: the facing the scene starts with, degrees about +Y (0 faces +Z, 90 faces +X)
- `look_sensitivity` (0.172 degrees per unit of raw mouse motion) and `pitch_limit` (80 degrees from level)
- `gravity_scale` (1, times the physics world's gravity), `step_height` (0.5, the tallest ledge walked up; 0 turns it off), `snap_to_ground` (0.2; 0 turns it off)
- `height` (the eye sits at 0.85 of it). The capsule is the entity's `collider`, and the camera is first person: the `radius` and `camera_mode` fields went in #1212, and a scene that still writes one is told so (`unknown-field`, with why)
- `push_force` (400 newtons; 0 pushes nothing): the most the walker leans on a dynamic body it walks into

**One player.** The player is the first entity by name with a `character_controller`; another one's controller is never read. A scene with two says so at load and in `flint check`:

```text
warning[second-player] entity 'zed' component 'character_controller': `hero` is the player (the first entity by name with a `character_controller`), so this one's controller is never read
```

**Pushing.** A dynamic body the walker walks into gives way: each fixed step it is brought up to the walker's speed along the contact, with no more than `push_force` behind it, so a light crate slides ahead at walking pace and the walker follows it. A heavy one is pushed less: a body whose friction on the floor holds more than `push_force` (an 81 kg crate on a default floor, 0.5 x 81 x 9.81 = 397 N) doesn't move, and the walker stops at it as at a wall. Static and kinematic bodies are always walls. A row of bodies is pushed body by body, each one the walker touches (#1766).

A character a script walks needs no controller: `move_character(id, dx, dy, dz)` moves any entity's collider and slides it along what it meets.

**The actions it reads** are `move_forward`, `move_backward`, `move_left`, `move_right`, `sprint` and `jump`. A game binds its own keys and pads to them in its input config ([Input Configuration Files](#input-configuration-files)); the names themselves are fixed ([ADR 0134](https://github.com/chrischaps/Flint/blob/main/docs/adr/0134-the-character-controller-stays-in-physics-with-fixed-action-names.md)).

Mouse look and the jump press are taken once a frame, and the walk once a fixed step. So a turn is the same at 30, 60 or 144 frames a second, and a jump pressed on a frame that runs no physics step still jumps at the next one.

The **player** archetype (`player.toml`, the package's too) bundles a `character_controller` with a `transform`, a capsule `collider` and a kinematic `rigidbody` for a ready-to-use player entity.

## Input System

The `InputState` struct provides a config-driven, device-agnostic input layer. It tracks keyboard, mouse, and gamepad state each frame and evaluates logical **actions** from physical bindings.

### How It Works

All input flows through a unified `Binding` model:

- **Keyboard keys** (`Key { code, scale, vector }`) --- any winit `KeyCode` name (e.g., `"KeyW"`, `"Space"`, `"ShiftLeft"`); on an `axis2d` action each key gives the direction it pushes, `vector = [x, y]` ([Keys and touch sticks on one push](#keys-and-touch-sticks-on-one-push))
- **Mouse buttons** (`MouseButton { button }`) --- `"Left"`, `"Right"`, `"Middle"`, `"Back"`, `"Forward"`
- **Mouse delta** (`MouseDelta { axis, scale }`) --- raw mouse movement for camera look
- **Mouse wheel** (`MouseWheel { axis, scale }`) --- scroll wheel input, in lines (notches) this frame, up and right positive; a touchpad's pixel scroll counts 50 px to a line. Bind it to an `axis1d` action (`type = "mouse_wheel"`, `axis = "y"`) and read it with `action_value`. A wheel turned over egui doesn't reach it
- **Gamepad buttons** (`GamepadButton { button, gamepad, deadzone, curve }`) --- any gilrs button name (e.g., `"South"`, `"RightTrigger"`); an analog one, a trigger, reads its travel past `deadzone` (default 0), shaped by `curve`
- **Gamepad axes** (`GamepadAxis { axis, gamepad, deadzone, scale, invert, threshold, direction, curve }`) --- one axis of a stick or a trigger, with its own dead zone
- **Gamepad sticks** (`GamepadStick { stick, x, y, gamepad, deadzone, outer, scale, invert_x, invert_y, curve }`) --- a whole stick as one push, for an `axis2d` action ([Sticks and response curves](#sticks-and-response-curves))
- **Touch** (`TouchZone { zone }`, `Swipe { direction }`) --- a finger in a screen region, or a swipe ([Touch Input](touch-input.md))

Actions have three kinds:
- **Button** --- discrete on/off (pressed/released). Any binding value >= 0.5 counts as pressed.
- **Axis1d** --- continuous analog value. All binding values are summed.
- **Axis2d** --- a direction and how far: a stick's push, read with `action_vec2`. Its bindings are `gamepad_stick`s, keys with a `vector` and `tilt` with `axis = "both"`, summed, and an on-screen stick can drive one too.

From a device to a script, input takes one path. A device event may be stopped before the game ([Cursor Capture and Input Gates](input-gates.md): egui, an extension, a capture run); what passes updates `InputState`. Each frame the bindings in the layered config ([Config Layering](#config-layering)) turn that state into a value for each action. A script either asks for it during `on_update` (`is_action_pressed`, `action_value`), or hears the press: an action that went down this frame calls `on_action` on every script that defines it, before `on_update`.

```mermaid
flowchart TB
    device["A key, mouse, pad or touch event"]
    gates{"Stopped before the game?<br/>egui, an extension, a capture run"}
    stopped["The game never sees it"]
    state["InputState<br/>what is held down, axes, raw mouse motion, touches"]
    config["The input config's bindings<br/>built-in, game, user, command line"]
    action["Each action's value this frame<br/>button, axis1d or axis2d"]
    poll["A script asks:<br/>is_action_pressed, action_value, action_vec2"]
    event["Just pressed:<br/>on_action, before on_update"]

    device --> gates
    gates -- "yes" --> stopped
    gates -- "no" --> state
    state --> action
    config --> action
    action --> poll
    action --> event

    class device you
    class gates,stopped,state,action kernel
    class config,poll,event file
```
<p class="diagram-key"><span class="you">the player</span><span class="kernel">the kernel</span><span class="file">the game's files</span></p>

### Input Configuration Files

Bindings are defined in TOML files with a layered loading model:

```toml
version = 1
game_id = "doom_fps"

[actions.move_forward]
kind = "button"
[[actions.move_forward.bindings]]
type = "key"
code = "KeyW"
[[actions.move_forward.bindings]]
type = "gamepad_axis"
axis = "LeftStickY"
direction = "negative"
threshold = 0.35
gamepad = "any"

[actions.fire]
kind = "button"
[[actions.fire.bindings]]
type = "mouse_button"
button = "Left"
[[actions.fire.bindings]]
type = "gamepad_button"
button = "RightTrigger"
gamepad = "any"

[actions.look_x]
kind = "axis1d"
[[actions.look_x.bindings]]
type = "mouse_delta"
axis = "x"
scale = 2.0
[[actions.look_x.bindings]]
type = "gamepad_axis"
axis = "RightStickX"
deadzone = 0.15
scale = 1.0
gamepad = "any"
```

### Sticks and response curves

A stick read as two `gamepad_axis` bindings has a square dead zone: each axis drops what is inside its own `deadzone`, so a small push just off the x axis loses its y and reads as straight along x. Near the centre, where steering and edging live, the angle snaps to the nearest axis. An `axis2d` action reads the stick as one push instead (#1820):

```toml
[actions.lean]
kind = "axis2d"
bindings = [{ type = "gamepad_stick", stick = "LeftStick", deadzone = 0.12, outer = 0.95, curve = { expo = 0.3 } }]

[actions.edge]
kind = "axis1d"
bindings = [{ type = "gamepad_button", button = "RightTrigger2", deadzone = 0.05, curve = 1.6 }]
```

The dead zone is round. Inside `deadzone` (default 0.15) of the centre the stick reads still, whatever the angle. Past `outer` (default 0.95, a little in from the rim, which a worn stick or a round gate may never reach) it reads 1. In between, the length past the inner zone is rescaled to 0..1 and shaped by `curve`, and the push keeps the hand's own angle at every distance. A stick halfway between its dead zone and its rim at 30 degrees reads 30 degrees and 0.5. `stick = "LeftStick"` reads `LeftStickX` and `LeftStickY`; `x` and `y` name any two axes instead. Both axes come from one pad: with `gamepad = "any"`, the pad pushed furthest. `invert_x`, `invert_y` and `scale` work as on an axis.

Scripts read the push with `action_vec2(name)`, a map `#{x, y}` of length 0 to 1. `action_value` is its length and `is_action_pressed` is true while it's pushed. Any other action reads `#{x: action_value(name), y: 0}`. A package reads the same through `InputState::action_vec2` on the input its contexts lend. An `axis2d` action takes `gamepad_stick` bindings and keys with a `vector` (next section), and those only go on an `axis2d` action: the config is refused, naming the action, when one is in the other.

#### Keys and touch sticks on one push

One `axis2d` action can carry every scheme a game offers, so a script reads `action_vec2("walk")` and never asks which device moved it (#1828). Each key names the direction it pushes:

```toml
[actions.walk]
kind = "axis2d"
bindings = [
    { type = "key", code = "KeyW", vector = [0, 1] },
    { type = "key", code = "KeyA", vector = [-1, 0] },
    { type = "key", code = "KeyS", vector = [0, -1] },
    { type = "key", code = "KeyD", vector = [1, 0] },
    { type = "gamepad_stick", stick = "LeftStick" },
]

[[touch_controls.sticks]]
action = "walk"                    # the whole stick, both axes, as one push
```

The held keys' vectors are summed and the sum held to length 1, so W and D together read `(0.707, 0.707)`, no faster than W alone, and W with S cancels. A key's `scale` multiplies its vector. A key on an `axis2d` action without a `vector` is refused, and so is a `vector` on any other kind of action. The keys, the stick and an on-screen stick add, as a stick and a second stick always have.

An on-screen stick's `action` reads its deflection as one push, x right and y up, on the unit circle with its own dead zone cut out ([Touch Controls](touch-controls.md#sticks)); `action_value` of the action is its length. It can sit beside the stick's `x`/`y` and direction actions.

**A response curve** shapes any analog binding after its dead zone: `gamepad_stick` (the push's length), `gamepad_axis` (before `invert`, `direction` and `threshold`) and `gamepad_button` (a trigger's travel). It is written one of three ways:

| `curve =` | Shape |
|---|---|
| `2.0` | the power: `out = in^2`. Above 1 is finer near the centre, below 1 quicker off it |
| `{ power = 1.5, expo = 0.3 }` | the power, then an RC transmitter's expo, `(1 - e) x + e x^3`; both keep a full push at 1 |
| `{ points = [[0.3, 0.1], [0.7, 0.5]] }` | a line through the points from (0, 0) to (1, 1); a point at x 0 or 1 replaces that end, so `[[0, 0], [1, 0.8]]` tops out at 0.8 |

Points take the place of power and expo. The config is refused for a power of 0 or less, an expo outside 0..1, or points outside 0..1 or not rising in x. With no `curve` a binding is linear, a trigger's `deadzone` is 0, and the one-axis bindings keep their per-axis dead zone, so nothing an existing config reads has moved.

An [input script](../cli-reference/overview.md) sets a stick's two axes together with `<t> stick LeftStick <x> <y>`, and with a last `<seconds>` glides there in a straight line, a step a frame; `<t> pull RightTrigger2 <v>` sets a trigger's travel. On a playtest's fixed clock a sweep lands the same values on the same frames every run.

### Tilt

A phone leaned in the hands can drive an action as a stick does (#2404). In a browser the player reads the device's orientation from the Begin tap on; on an iPhone that tap is also where Safari asks for motion access, and a refusal leaves the tilt at rest and the game playable. The tilt is two angles, in degrees from a **rest**:

- **roll**, the phone turned like a steering wheel: clockwise, as the player sees the screen, is positive. It reads the turn alone, however far back the phone is reclined.
- **pitch**, the top of the phone tipped away from the player (positive) or toward them.

Both are read from where gravity points in the screen's frame, so a landscape phone leans the same way whichever side its top is on, and neither jumps where the browser's own angles do (near upright, which is how a landscape phone is held). Neither follows the compass: a player who turns in their chair has not leaned. Nobody holds a phone level, so the first reading after Begin is the rest, and `tilt_recenter()` makes the phone as it is held now a new one.

```toml
[actions.lean]
kind = "axis1d"
bindings = [{ type = "tilt", axis = "roll", deadzone = 2, range = 30 }]

[actions.board]
kind = "axis2d"
bindings = [{ type = "tilt", axis = "both", range = 40, curve = 1.5 }]
```

| Key | Default | Meaning |
|---|---|---|
| `axis` | (required) | `roll` or `pitch` for an `axis1d` action; `both` (roll on x, pitch on y) for an `axis2d` one |
| `deadzone` | 2 | degrees from the rest that read 0: a hand's tremble |
| `range` | 30 | degrees that read 1; more reads 1 too |
| `neutral_roll`, `neutral_pitch` | 0 | the angle, from the rest, that reads 0 |
| `invert_roll`, `invert_pitch` | false | flip a half |
| `curve` | linear | a [response curve](#sticks-and-response-curves) after the dead zone; `both`'s dead zone is round, as a stick's |

Scripts read the angles themselves with `tilt_roll()` and `tilt_pitch()` (a chase camera rolling against the phone, say), and `tilt_available()` says whether the device gives any: false on a desktop and after a refused permission, when every `tilt` binding reads 0. A browser gives orientation only over HTTPS, and to an iframe only with `allow="accelerometer; gyroscope"`.

On a desktop, `--tilt <roll>,<pitch>` on `flint play`, `flint-player` and `flint playtest` (`?tilt=` on a web page) leans the device that far from the start, and an input script's `<t> tilt <roll> <pitch> [seconds]` leans it, gliding over the seconds; `<t> tilt recenter` makes the lean as it stands the rest.

### Config Layering

Configs are loaded with deterministic precedence (later layers override earlier):

1. **Engine built-in defaults** --- hardcoded WASD + mouse baseline (always present)
2. **Game default config** --- the first of: the scene's `[scene] input_config`; the file `flint.toml`'s `[project] input` names, from the project root; `config/input.toml`. The first and the last are paths found by the engine's [one search](assets.md#where-the-engine-looks-for-a-file): from the scene's directory, then each directory above it up to the project root. A scene's `input_config` that isn't found is a warning with every path tried
3. **User overrides** --- per-player remapping, written at runtime. The first that exists of:
   - `<project root>/.flint/input.user.toml` (project-local, for development; for one release a `.flint/input.user.toml` beside the scene is still read when the root has none)
   - `<config>/flint/input_{game_id}.toml`, where `<config>` is the OS config directory (`%APPDATA%` on Windows, `~/Library/Application Support` on macOS, `~/.config` on Linux)
   - `<config>/flint/input.user.toml`, shared by games with no `game_id` of their own (or `game_id = "flint"`)
4. **CLI override** --- `--input-config <path>` flag (one-off testing/debugging)

A scene's `input_config` replaces the game default for that scene; it is not a fifth layer.

### Default Action Bindings

When no config files are present, the built-in defaults provide:

| Action | Default Binding | Kind |
|--------|----------------|------|
| `move_forward` | W | Button |
| `move_backward` | S | Button |
| `move_left` | A | Button |
| `move_right` | D | Button |
| `jump` | Space | Button |
| `interact` | E | Button |
| `sprint` | Left Shift | Button |
| `weapon_1` | 1 | Button |
| `weapon_2` | 2 | Button |
| `reload` | R | Button |
| `fire` | Left Mouse Button | Button |

Games can define any number of custom actions in their config files. Scripts access them with `is_action_pressed("custom_action")`.

### Escape

With nothing bound to it, Escape is the player's: it releases a captured cursor, and otherwise closes the window. Bind it to any action and it becomes the game's (#639). The press reaches the game like any other key, so `back` in a menu or `pause` can be Escape, and the window stays open. A captured cursor is still let go, so the menu Escape opens can be clicked. Alt+F4 and the window's close button still quit.

```toml
[actions.pause]
kind = "button"
[[actions.pause.bindings]]
type = "key"
code = "Escape"
```

[`flint-examples/showcase_crucible.scene.toml`](https://github.com/chrischaps/flint-examples/blob/main/showcase_crucible.scene.toml) binds it this way through [`flint-examples/input_showcase.toml`](https://github.com/chrischaps/flint-examples/blob/main/input_showcase.toml), and Escape opens its pause screen. An Escape from `--input-script` never quits the player, bound or not.

A game that takes Escape takes its player's way out with it, so it offers its own: an EXIT row on the title screen and the pause menu that calls `quit_game()` (#659). The run ends as closing the window ends it, with saves flushed and exit code 0. The crucible's pause screen reads Q for it:

```rhai
fn on_draw_ui() {
    // on_draw_ui runs while a "paused" state holds the scripts; on_action doesn't
    if is_action_just_pressed("pause") {
        if paused { pop_state(); paused = false; } else { push_state("paused"); paused = true; }
    } else if paused && is_action_just_pressed("quit") {
        quit_game();
    }
}
```

On the web a page has no window to close: `quit_game()` leaves full screen and the pointer lock and goes back to the list of games where the page has one. A game can hide its EXIT row there with `gpu_info().platform == "web"`.

### Debug Keys

The player's debug keys (F1 to F11, backquote and backslash: the list is on [Debug Panels](../guides/debug-panels.md#keys)) are a table, and any input config layer can change it with a `[debug_keys]` block (#717). Each key has an action name; give it another key, `"none"` to unbind it, or turn the whole table off:

```toml
[debug_keys]
enabled = false            # a release build: every key goes to the game
stats = "F10"              # the stats overlay moves to F10, and F2 is the game's
living_pick_next = "Shift+F7"
music_force_fail = "none"
```

Key names are the ones bindings use (`F5`, `Backquote`, `KeyK`), with `Shift+` the one modifier. Layers merge as the rest of the config does: a later layer's `enabled` and each action it names win. A name no debug key has, or two actions on one key, is said once in the console when the scene comes up.

**A key the game binds is the game's.** When any action binds a debug key's key, the debug action stands aside and the game gets the press, as Escape already worked; nothing needs turning off to bind F5 to a quicksave or backquote to a console. **A debug key is the debug key's alone**: a press the table takes, and its repeats and release, never reach `is_action_pressed` or the game's key state. And a subsystem's keys exist only in a scene that has it: with no living props or charted music session, F5 to F9, backquote and backslash are ordinary keys.

`flint play <scene> --list-keys` prints the table after the scene's input layers (`--json` for agents), and F1 shows it over a running game, dimming the keys whose owner isn't in the scene.

### Gamepad Support

Gamepad input is handled via the [gilrs](https://gitlab.com/gilrs-project/gilrs) crate. The player polls gamepad events each frame and routes them through the same binding system as keyboard/mouse:

- **Buttons** are matched by gilrs `Debug` names: `South`, `East`, `North`, `West`, `LeftTrigger`, `RightTrigger`, `DPadUp`, etc.
- **Axes** support deadzone filtering, scale, invert, a response curve, and optional threshold for button-like behavior; a **stick** as one push has a round dead zone ([above](#sticks-and-response-curves))
- **Multi-gamepad** is supported via `GamepadSelector::Any` (first match) or `GamepadSelector::Index(n)` (specific controller)
- Disconnected gamepads are automatically cleaned up
- **Rumble**: a script's `rumble(pad, strength, seconds)` buzzes both motors of a pad, or every pad with `-1`, and `rumble(pad, low, high, seconds)` gives the heavy low motor and the light high one each its own strength ([Scripting](scripting.md#input-and-cursor-api)). It goes through gilrs's force-feedback server, so lengths are whole 50 ms ticks; a music session's haptics are a separate, clock-stamped path in `flint-input-capture`, and own the motors while a session runs

The backend lives in `flint-runtime` (`flint_runtime::pad`), beside `InputState`: gilrs with the `gamepad` feature, or a stand-in that never finds a backend without it, so a headless build has no gamepad code to cut around. Read pads through it, never `gilrs` directly. The player's ordinary pad polling and rumble don't touch the rhythm crates; the `rhythm` package's `flint-input-capture`, in its own repository, reads pads through the same module for its 1 kHz capture thread.

### Runtime Rebinding

Bindings can be remapped at runtime from Rust (scripts have no rebinding function): `InputState::rebind_action` sets a binding directly, and the player captures one from the next input:

1. Call `PlayerApp::begin_rebind_capture(action, mode)` to enter capture mode
2. The next gamepad button, or an axis pushed past 0.45, becomes the new binding. For an `axis2d` action an axis binds the whole stick it is one of: pushing the right stick, in any direction, writes `{ type = "gamepad_stick", stick = "RightStick" }` with the default dead zones (#1828). A trigger can't steer one, so a capture for an `axis2d` action passes over it and waits for a stick. For any other action an axis binds the side it went (`gamepad_axis` with a `direction` and a `threshold` of 0.35)
3. The mode determines conflict resolution:
   - **Replace** --- clear all existing bindings, set the new one
   - **Add** --- append to the binding list (allows multiple inputs for one action)
   - **Swap** --- remove this binding from any other action, assign to target
4. User overrides are automatically saved to `<config>/flint/input_{game_id}.toml`, or back to the project-local `.flint/input.user.toml` if that's the one that was loaded. The user override is looked up once the game default has set `game_id`, so a game's rebinds are found on the next start

## Seeing the colliders

> **Package:** `physics`.

A collider and the mesh drawn for it can differ: a swept track whose collider fell back to a box, a cylinder drawn from its base and collided round its centre, a wall standing taller than the run that crosses it. The physics view draws what Rapier collides with, where Rapier has it, as lines over the picture:

```bash
# A still: the scene as authored, every collider, joint and contact at rest
flint render levels/machine.scene.toml --debug-mode physics -o colliders.png

# The game, with the view on from the first frame
flint play levels/machine.scene.toml --debug-mode physics
```

| Colour | What |
|---|---|
| sky blue | a static body's collider |
| orange | a kinematic body's |
| mint | a dynamic body's, awake |
| lavender grey, fainter | a dynamic body's, asleep |
| dashed, in its body's colour | a sensor |
| purple | a joint: each body's centre to its anchor, a cross at each anchor, and a hinge's or slider's free axis |
| vermillion | a contact point and its normal, and the gap between two joint anchors that have drifted apart |

The lines are depth-tested, so a collider inside its mesh shows only where it pokes out; `--debug-mode wireframe` together with the view isn't possible, but `--wireframe-overlay --debug-mode physics` is. A still makes its simulation from the scene and steps it once, for a microsecond, so bodies resting on something show their contacts and nothing moves; it has no spline or terrain surfaces, so those colliders are drawn only in the player. `flint render` says what it drew:

```
physics view: 200 colliders on 111 static, 34 kinematic and 55 dynamic bodies (0 asleep), 22 joints, 4 contact points, as 13136 lines
```

In the player, `F3` has a **Physics** panel in any scene with a body or a collider: the bodies by type, how many dynamic bodies are awake and asleep, colliders and sensors, joints, the contact pairs and points of the last step, the step's time and the gravity. Its **Draw the physics view** box turns the view on and off (it starts ticked under `--debug-mode physics`), with a box each for colliders, joints and contacts, and the colours' legend.

A word `--debug-mode` doesn't know lists every shading mode and every view the build's packages registered.

### From a script

A script turns the view on and off itself, so a tour can show what Rapier sees at one stop and the picture at the rest:

```rhai
fn on_update() {
    if arrived && !debug_view_shown("physics") {
        show_debug_view("physics", true);    // drawn this frame
    }
    if leaving { show_debug_view("physics", false); }
}
```

`show_debug_view(name, on)` writes the same switch as `--debug-mode` and the panel's box, so whichever spoke last wins. A call from `on_update` is drawn that frame, one from `on_draw_ui` the next. `debug_view_shown(name)` reads the switch, this frame's calls included; a tour that checks it before turning the view on, and turns off only what it turned on, leaves alone a view the player switched on with F3. A name no package registered is a script error that lists the views the run has (`physics` is the physics package's). Under `flint capture` and `flint playtest --render` the view is drawn as in the player; a still from `flint render --scripts` doesn't apply the call, so give it `--debug-mode physics`. Cascade's "What Rapier sees" station (flint-demos, `demos/cascade/`) is one: its `tour.toml` entry says `view = "physics"`, and the director turns it on as the camera lands and off as it leaves.

## Runtime Physics Updates

> **Package:** `physics`.

The physics system handles several runtime updates beyond the core simulation:

- **Sensor flag updates** --- when game logic marks an entity as dead, its collider can be set to a sensor (non-solid) so other entities pass through it
- **Kinematic body sync** --- script-controlled transforms (world matrix, `rotation_quat` honoured) are pushed to Rapier kinematic bodies each fixed step; dynamic bodies write back both `position` and `rotation_quat`
- **Joint retargeting** --- changed `joint.motor_target` / gains / limits are pushed into the live impulse joint each fixed step and the child body is woken
- **Script pushes** --- the impulses, forces and velocities scripts asked for this frame are applied after the step's new bodies are made (see [Pushing bodies](#pushing-bodies))
- **Collision event drain** --- the step's event handler collects collision events each physics step, and measures each contact that began in the step before from that step's solve (where, which way, how hard); these are dispatched as script callbacks (`on_collision`, `on_trigger_enter`, `on_trigger_exit`), each start one step after Rapier predicted it ([Contacts: where and how hard](#contacts-where-and-how-hard))

## Further Reading

- [Scripting](scripting.md) --- Rhai scripting system for game logic
- [Audio](audio.md) --- spatial audio with Kira
- [Animation](animation.md) --- property tweens and skeletal animation
- [Rendering](rendering.md) --- the PBR rendering pipeline
- [Schemas](schemas.md) --- component and archetype definitions including physics schemas
- [CLI Reference](../cli-reference/overview.md) --- the `play` command and player binary
