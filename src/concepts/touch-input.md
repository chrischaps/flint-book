# Touch Input

> **Package:** `engine`, the kernel: every game has it ([Packages](packages.md)).

Flint's input system extends seamlessly to touchscreens through **touch zones** --- named screen regions that map to the same action bindings used by keyboard and gamepad. A single input config can drive a game on desktop and mobile without code changes.

## How It Works

Touch input integrates into the existing `InputState` system in `flint-runtime`. A finger that lands is first offered to the [on-screen touch controls](touch-controls.md): one that lands on a stick, a button or the menu button is theirs, and scripts never see it. Any other finger becomes a touch point, tracked until it lifts. While a touch point is inside a zone, a `touch_zone` binding on that zone reads its `scale`, and the action it belongs to takes that value beside its keys and pad buttons. When the finger lifts, the touch is classified as a tap (under 300 ms and under 20 pixels of travel), a swipe (under 500 ms and 40 pixels or more) or neither. Scripts read the touch points, taps and swipes directly.

```mermaid
flowchart TB
    finger["A finger lands, moves or lifts<br/>(or the left mouse button, until a real touch arrives)"]
    controls{"Did it land on an on-screen<br/>stick, button or menu button?"}
    taken["The touch controls keep it<br/>scripts never see it"]
    point["A touch point<br/>position 0 to 1, start position, start time"]
    zone["A touch_zone binding reads its scale<br/>while a touch point is inside its zone"]
    lift{"When it lifts:<br/>how long and how far?"}
    tap["Tap<br/>under 300 ms and under 20 px"]
    swipe["Swipe<br/>under 500 ms and 40 px or more"]
    action["The action's value<br/>beside its keys and pad buttons"]
    script["Scripts read touch points,<br/>taps and swipes"]

    finger --> controls
    controls -- "yes" --> taken
    controls -- "no" --> point
    point --> zone
    zone --> action
    point --> lift
    lift --> tap
    lift --> swipe
    point --> script
    tap --> script
    swipe --> script

    class finger you
    class controls,taken,point,zone,lift,tap,swipe,action kernel
    class script file
```
<p class="diagram-key"><span class="you">the player</span><span class="kernel">the kernel</span><span class="file">your scripts</span></p>

Touch coordinates are normalized to `[0..1]` range (0,0 = top-left, 1,1 = bottom-right), making zone definitions resolution-independent. Tap detection uses physics: a touch qualifies as a tap when elapsed time < 300ms and movement distance < 20 pixels.

## Touch Zones

Touch zones are named rectangular screen regions. Five built-in zones cover the most common layouts:

| Zone | Region | Common Use |
|------|--------|------------|
| `full_screen` | Entire screen | Global taps, swipes |
| `left_half` | Left 50% | Move left, D-pad left |
| `right_half` | Right 50% | Move right, D-pad right |
| `top_half` | Top 50% | Look up, jump |
| `bottom_half` | Bottom 50% | Look down, crouch |

Zones are defined as normalized rectangles `(x, y, width, height)`. For example, `left_half` is `(0.0, 0.0, 0.5, 1.0)`.

## Input Configuration

Touch zones use the same `InputConfig` TOML format as keyboard and gamepad bindings. A single action can have multiple binding types:

```toml
# input.toml
version = 1
game_id = "my_game"

[actions.move_left]
kind = "button"
[[actions.move_left.bindings]]
type = "key"
code = "KeyA"
[[actions.move_left.bindings]]
type = "touch_zone"
zone = "left_half"

[actions.move_right]
kind = "button"
[[actions.move_right.bindings]]
type = "key"
code = "KeyD"
[[actions.move_right.bindings]]
type = "touch_zone"
zone = "right_half"

[actions.jump]
kind = "button"
[[actions.jump.bindings]]
type = "key"
code = "Space"
```

Touch zone bindings support a `scale` field (default 1.0) that multiplies the action value, just like gamepad axis bindings.

### Binding Format

```toml
[[actions.my_action.bindings]]
type = "touch_zone"
zone = "left_half"     # Zone name (one of the 5 built-in zones)
scale = 1.0            # Optional: action value multiplier
```

## Mouse-as-Touch Emulation

By default, Flint emulates touch input from mouse clicks on desktop. Left-click-and-drag produces touch events as finger ID 0, letting you test touch-based games without a touchscreen.

- Enabled by default (`emulate_touch_from_mouse = true`)
- Automatically disabled when a real touch event arrives
- Left mouse button maps to finger 0
- Mouse position maps to touch position

This means touch-zone bindings work immediately on desktop during development.

## Tap Detection

Taps are detected automatically when a touch ends:

- **Duration** < 300ms (from touch start to touch end)
- **Distance** < 20 pixels (from start position to end position)

Taps are available for one frame after detection and are consumed on read.

## Scripting API

Touch state is accessible from [Rhai scripts](scripting.md) via these functions:

### Touch Tracking

| Function | Returns | Description |
|----------|---------|-------------|
| `touch_count()` | `i64` | Number of currently active touches |
| `touch_id(index)` | `i64` | The ID of the touch at `index`, `0` to `touch_count() - 1`, lowest ID first (`-1` past the last) |
| `touch_x(id)` | `f64` | Normalized X position (0--1) of the touch with that ID (`-1.0` if none) |
| `touch_y(id)` | `f64` | Normalized Y position (0--1) of the touch with that ID (`-1.0` if none) |
| `is_touching(id)` | `bool` | Whether the given touch ID is currently active |
| `touch_just_started(id)` | `bool` | Whether the touch ID just became active this frame |
| `touch_just_ended(id)` | `bool` | Whether the touch ID just ended this frame |

### Tap Detection

| Function | Returns | Description |
|----------|---------|-------------|
| `tap_count()` | `i64` | Number of taps detected this frame |
| `tap_x(index)` | `f64` | Normalized X position of tap at index (`-1.0` if out of range) |
| `tap_y(index)` | `f64` | Normalized Y position of tap at index (`-1.0` if out of range) |

### Swipe Detection

A swipe is a touch that travelled far enough, fast enough, before lifting. The engine classifies it into one of four directions; the position reported is where the swipe started.

| Function | Returns | Description |
|----------|---------|-------------|
| `swipe_count()` | `i64` | Number of swipes detected this frame |
| `swipe_direction(index)` | `String` | `"up"`, `"down"`, `"left"` or `"right"` (empty if out of range) |
| `swipe_x(index)` / `swipe_y(index)` | `f64` | Normalized start position of the swipe (`-1.0` if out of range) |
| `is_swipe(direction)` | `bool` | Whether any swipe in that direction happened this frame |

### Example: Touch-Driven Movement

```rust
// scripts/touch_controller.rhai
fn on_update() {
    let me = self_entity();
    let speed = 5.0;
    let dt = delta_time();

    // Action-based movement works with both keyboard and touch
    if is_action_pressed("move_left") {
        let pos = get_position(me);
        set_position(me, pos.x - speed * dt, pos.y, pos.z);
    }
    if is_action_pressed("move_right") {
        let pos = get_position(me);
        set_position(me, pos.x + speed * dt, pos.y, pos.z);
    }

    // Direct tap handling for jumping
    if tap_count() > 0 {
        // Jump on any tap
        fire_event("jump");
    }
}

fn on_draw_ui() {
    // Visualize active touches (useful for debugging)
    let w = screen_width();
    let h = screen_height();

    for i in 0..touch_count() {
        // touch_x takes a touch's ID, which isn't its index: the platform
        // names fingers (a browser's pointer IDs start well above 0)
        let id = touch_id(i);
        let tx = touch_x(id) * w;
        let ty = touch_y(id) * h;
        draw_circle(tx, ty, 20.0, 1.0, 1.0, 1.0, 0.4);
    }
}
```

## Design Philosophy

The touch system gives you:

1. **Zone-based action bindings** --- works with the existing input config system
2. **Raw touch state** --- positions, phases, and tap detection exposed to scripts
3. **Mouse emulation** --- desktop testing without hardware
4. **On-screen controls** --- a virtual stick, buttons, a menu button and look drag, declared in the input config and drawn by the engine ([On-Screen Touch Controls](touch-controls.md))

The on-screen controls are the one piece of touch UI the engine draws, because they are input devices: they must take a finger before egui does and drive key-bound actions within the frame. Anything game-specific beyond them (gesture menus, drag-to-aim, a custom D-pad) still belongs in scripts, built from the primitives above.

## Further Reading

- [On-Screen Touch Controls](touch-controls.md) --- virtual sticks and buttons for key-bound actions
- [2D Sprites](sprites-2d.md) --- the rendering system for 2D games
- [Scripting](scripting.md) --- full scripting API reference
- [Physics and Runtime](physics-and-runtime.md) --- the input system and game loop
- [Deploying to Android](../guides/android.md) --- building and running on mobile devices
