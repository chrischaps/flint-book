# Quality Settings

> **Package:** `engine`, the kernel: every game has it ([Packages](packages.md)).

A game can change what the renderer spends while it runs: the scene's
render scale, MSAA, the shadow pass and the post-process effects. A
graphics menu offers them as tiers, and an auto-tuner steps them down when
the frame runs long or the device gets hot. One set of settings,
`QualitySettings` in `flint_core::quality`, reaches the renderer from every
source, and the renderer applies it between frames.

| Key | Values | Default | What it costs |
|---|---|---|---|
| `render_scale` | 0.25 to 1 | 1 | The 3D scene is drawn at this fraction of the surface on each side, then upscaled under a full-resolution HUD. A ceiling: the web's pixel-ratio cap can lower it further |
| `render_scale_auto` | bool | false | Step under `render_scale` to hold the frame rate (`--render-scale auto`) |
| `msaa` | 1 or 4 | 1 | Samples per pixel in the scene passes. 2 reads as 1, 8 as 4 |
| `shadows` | bool | true | The shadow pass |
| `shadow_resolution` | 256 to 4096, a power of two | 2048 | Each cascade's map. Other sizes round to the nearest power of two |
| `shadow_cascades` | 1 to 3 | 3 | Cascades drawn. Each one draws every shadow caster, so this is the shadow pass's cost more than its size is |
| `shadow_distance` | 10 to 500 m | 200 | How far shadows reach from the camera. A shorter reach spreads the same texels over less ground |
| `post_process` | bool | true | The whole post chain: bloom, SSAO, fog, vignette, grade |
| `bloom`, `ssao`, `fog`, `volumetric` | bool | true | Caps on the scene's effects (below) |
| `ssao_samples` | 1 to 64 | 64 | The most SSAO samples a pixel takes |
| `ssao_half_res` | bool | false (true on an integrated GPU) | SSAO at half resolution: about a third of the pass's time, for a softer shadow in fine creases ([below](#ssao-at-half-resolution)) |
| `lod_scale` | 0.05 and up | 1 | Multiplies every LOD switch distance: under 1 a model drops to its simpler levels sooner; 1000 holds every model at full detail ([Levels of detail](rendering.md)) |
| `draw_distance_scale` | 0.05 and up | 1 | Multiplies every entity's `draw_distance`: under 1 far things stop drawing sooner |

## Caps, not settings

The post-process keys are caps. `ssao = false` turns the scene's SSAO off;
`ssao = true` leaves it as the scene authored it, so a scene with no SSAO
still has none. A tier can't add an effect the scene's look didn't ask for.
`ssao_samples = 16` lowers a scene asking for 64 and leaves one asking for 8
alone. `fog = false` turns off distance fog, height fog and ground fog.

`ssao_half_res` is not a cap but a choice of how SSAO is drawn, and the
scene has no say in it.

The renderer keeps the scene's look whole (`post_process_config()`) and
draws it under the caps (`effective_post_process_config()`). A scene load
replaces the look and keeps the caps, so a tier holds from track to track,
and lifting a cap brings the scene's effect back.

So a frame is drawn from two things that never overwrite each other. In
the desktop player the settings in force start from the four environment
aliases ([below](#from-the-command-line-a-page-and-a-phone)), then `--msaa`
and `--render-scale`, then `--quality`, each over the one before; a
script's `set_quality` merges its keys into them later. The look is the
scene's. The post keys of the settings cap the look, and the frame draws
the result.

```mermaid
flowchart TB
    env["Environment aliases<br/>FLINT_SHADOWS, FLINT_SHADOW_RES,<br/>FLINT_LOD_SCALE, FLINT_DRAW_DISTANCE_SCALE"]
    flags["--msaa and --render-scale"]
    quality["--quality key=value,..."]
    script["A script's set_quality"]
    settings["The quality settings in force"]
    look["The scene's look, kept whole"]
    drawn["The look under the caps:<br/>what the frame draws"]
    rest["Render scale, MSAA, shadows,<br/>distance levers, a package's keys"]

    env -- "then" --> flags
    flags -- "then" --> quality
    quality -- "at startup" --> settings
    script -- "merged in, between frames" --> settings
    look --> drawn
    settings -- "post keys cap it" --> drawn
    settings -- "the other keys" --> rest

    class env,flags,quality you
    class script,look file
    class settings,drawn,rest kernel
```
<p class="diagram-key"><span class="you">you, at launch</span><span class="file">the game's files</span><span class="kernel">the kernel</span></p>

## A package's own keys

A package that draws (its render feature) can put its own levers in the
same list. A feature marks a knob of its F4 section as a quality setting,
and the knob answers as `<feature>.<key>` beside the keys above: on the
command line, on the page, in a dev profile, and to `set_quality` and
`get_quality()`. A tier then reaches a feature's cost the way it reaches the
shadow pass's. A setting is a switch, a whole number or a number, clamped to
the knob's own range; a colour is never one.

```bash
flint render scenes/meadow.scene.toml --quality "<feature>.<key>=0.5,ssao=0"
```

Which feature keys there are depends on the packages a build has, so they
are known only once the renderer exists. `get_quality()` lists them after
the engine's keys, by name. A dotted key no feature here has is refused,
and the message lists the keys there are:

```text
Error: --quality: unknown feature quality key `nope.x` (feature keys: swatch.shown)
```

A dev profile's `[quality]` writes a feature key as TOML writes a dotted
key, or as the feature's own table:

```toml
[quality]
shadow_cascades = 2
"<feature>.<key>" = 0.5

[quality.<feature>]
<key> = 0.5
```

A knob turned by hand in F4 stays where it was put: settings applied again
unchanged leave it alone, and only a new value for its key moves it.

## SSAO at half resolution

Full-resolution SSAO reads the depth 64 times a pixel, scattered over a
hemisphere, and on an integrated GPU that is the largest part of an
outdoor frame. With `ssao_half_res` the depth is taken down to a quarter
of the pixels, the occlusion is found there and blurred, and it is
brought back up to every pixel weighed by depth, so a wall's shadow
doesn't bleed onto the ground in front of it. The creases stay; the
finest grain goes, and the whole reads a shade lighter.

The player turns it on at start where `gpu_info().class` is
`"integrated"`. `--quality ssao_half_res=off` (or a tier that sets it
false) keeps the full pass there. Everywhere else, and in `flint render`,
it is off, and the frame is the full pass's byte for byte.

The Range example's flight at 1080p (Flint #1976, release, vsync off):

| GPU | `ssao_half_res` | Frame p50 | SSAO |
|---|---|---:|---:|
| Intel Graphics (integrated) | off (the full pass) | 20.2 ms | 8.0 ms |
| Intel Graphics (integrated) | on, the default there | **16.0 ms** | 2.6 ms |
| RTX 5070 Laptop | off, the default there | 4.5 ms | 1.33 ms |
| RTX 5070 Laptop | on | 4.3 ms | 0.58 ms |

## From a script

```rhai
// A graphics menu's "Low"
set_quality(#{
    render_scale: 0.6,
    ssao: false,
    bloom: false,
    shadow_cascades: 1,
    shadow_distance: 60.0,
});

// One key
set_quality("msaa", 4);

// Read them back: a map of every key
let q = get_quality();
log("scale " + q.render_scale + ", " + q.shadow_cascades + " cascades");
let samples = get_quality("msaa");     // () for a key that doesn't exist
// A package's key is quoted: it has a dot in it
// set_quality(#{ "<feature>.<key>": 0.5 });

// What the GPU is, to pick a starting tier
let gpu = gpu_info();
if gpu.class == "mobile" { set_quality(#{ render_scale: 0.75, ssao_samples: 16 }); }
```

`set_quality` merges the keys it's given into the settings in force and
returns `true` when it took them all. A key it doesn't know or a value of
the wrong type is skipped with a warning in the log, and the rest are still
applied. Numbers are clamped to the ranges above, and an integer is fine
where a float is wanted. The change lands at the end of the frame, after
every script's `on_update` and before the frame is drawn. `get_quality()`
reads the request back at once, clamped.

`gpu_info()` returns a map:

| Key | Example | Notes |
|---|---|---|
| `name` | `"NVIDIA GeForce RTX 4070"`, `"Mali-G715"` | Often empty in a browser, which hides it |
| `vendor` | `"nvidia"`, `"arm"`, `"qualcomm"`, `"intel"`, `"apple"` | From the PCI vendor id; `"unknown"` otherwise |
| `device_type` | `"discrete"`, `"integrated"`, `"virtual"`, `"cpu"`, `"other"` | wgpu's |
| `backend` | `"vulkan"`, `"dx12"`, `"metal"`, `"gl"`, `"webgpu"` | |
| `driver` | `"NVIDIA 566.36"` | Where the driver says |
| `class` | `"desktop"`, `"integrated"`, `"mobile"`, `"software"`, `"unknown"` | What to pick a tier from. Android, iOS and the ARM, Qualcomm and Imagination GPUs are `"mobile"` whatever the driver calls them |
| `platform` | `"windows"`, `"macos"`, `"linux"`, `"android"`, `"ios"`, `"web"` | |

The engine doesn't save a player's choice. A game keeps it with
`persist_set` and calls `set_quality` again on start.

## From the command line, a page and a phone

The same `key=value` list, comma-separated, works everywhere:

```bash
flint-player scenes/track.scene.toml --quality "shadow_cascades=2,ssao_samples=16"
flint render scenes/track.scene.toml --output low.png \
    --quality "render_scale=0.6,ssao=0,bloom=0,shadow_cascades=1,shadow_distance=60"
```

- **flint-player**: `--quality` is applied over `--msaa`, `--render-scale`
  and the four keys' environment aliases, `FLINT_SHADOWS`, `FLINT_SHADOW_RES`,
  `FLINT_LOD_SCALE` and `FLINT_DRAW_DISTANCE_SCALE`, which are read only for
  a key `--quality` doesn't give. A key it doesn't know stops the player at
  start rather than run with the setting dropped. A feature key is judged
  once the renderer is made, and one it doesn't know is a warning.
- **flint render**: `--quality` is applied after every other flag, so a
  headless snapshot can render a tier.
- **The web player**: `?quality=shadow_cascades=1,ssao=0`, over `?msaa=` and
  `?scale=`. A key it doesn't know is a console warning, and the page plays
  on with the settings that did read.
- **Android**: a debug build's `dev_profile.toml` takes a `[quality]` table
  or a `quality = "..."` string (flint-android's `DevProfile`, written over
  `adb shell run-as`).
  A shipped game's choice comes from its scripts.

## HDR output

On a display in HDR, the window can show what the HDR chain holds above
white: bloom, emissives, the sun and firelight brighter than SDR white
allows, up to the display's peak. It is a window setting, chosen when the
window opens, not a quality key:

```bash
flint play scenes/tavern.scene.toml --hdr-output on
FLINT_HDR_OUTPUT=on flint-player scenes/tavern.scene.toml
```

A page takes `?hdr_output=on`.

It needs:

- **HDR on in the system.** On Windows, Settings > Display > Use HDR. With
  it off the window stays SDR and says so.
- **A surface that offers an HDR color space.** Flint takes, in this
  order, scRGB (`Rgba16Float`, linear: DX12, and Vulkan where the driver
  has it), HDR10 (`Rgb10a2Unorm`, PQ over BT.2020: DX12, Vulkan where the
  driver has it), and a browser's extended sRGB canvas (`rgba16float` with
  `toneMapping: extended`: Chrome; Firefox 159 refuses it). GLES and
  Android have none yet.

`--perf` names what it chose and why, as one clause of its line:

```text
output HDR scRGB (ExtendedSrgbLinear, Rgba16Float), headroom 4.0x, SDR white 250 nits: the display reports 4.0x headroom
output SDR sRGB (Bgra8UnormSrgb): the display is in SDR (turn HDR on in the system's display settings)
```

What changes while it's on:

- **The tonemap.** Everything ACES maps below 0.6 is the SDR picture
  unchanged, so a scene keeps its look. Above that, a shoulder rises to
  the display's headroom, its peak over SDR white (from Windows' reported
  nits; 2x where the display doesn't say), instead of stopping at white.
- **The HUD stays at SDR white.** egui and the script HUD are laid over
  the scene as they are over an SDR frame, at the brightness Windows shows
  SDR content, so text isn't blinding beside a highlight.
- **Screenshots and frame captures are off**: they read 8-bit frames, and
  the HDR swapchain is not one. Turn it off for `--screenshot`.

`--hdr-output force` presents HDR whenever the surface offers it, whatever
the display says: for trying the chain on an SDR display, whose compositor
clips it. With the setting off, nothing changes: the swapchain, the
composite and every frame are byte for byte what they were before it.

Not yet: the window chooses once, when it opens, so turning Windows' HDR on
or off mid-run takes a restart. A scene with post-processing off tonemaps
in its lit shaders and stays SDR inside the HDR window.

## What a change rebuilds

`SceneRenderer::set_quality(device, &settings)` applies only what changed,
so calling it every frame with the same settings costs nothing. Call it
between frames, never with a frame's passes half encoded.

- **MSAA** rebuilds every scene pipeline, whose sample count is baked in,
  and drops the MSAA targets; the next frame makes them at the new count.
  Meshes, textures and bind groups are kept: the new pipelines are made
  against bind group layouts equal to the old ones, which wgpu treats as the
  same layout (WebGPU's group-equivalence). That's 33 pipelines, compiled
  again: about 15 ms on an RTX 4070 in a release build (a one-frame hitch),
  0.2 to 1.3 s in a debug build, and not yet measured on a phone, where
  shader compiles are slower. It belongs in a menu or a tier change, not a
  per-frame tuner.
- **Render scale** rebuilds the HDR chain at the new size.
- **Shadow resolution** makes new shadow maps and the light bind group.
- **Cascades and reach** change uniforms only: the shadow texture keeps all
  three layers.
- **Shadows off** writes uniforms that light everything, since the shaders
  sample the maps whatever the pass does.
- **Post caps** recompute the drawn config.
- **LOD and draw-distance scales** change two numbers the next frame's
  culls read: nothing is rebuilt or reloaded. A script's `set_lod_scale` and
  `set_draw_distance_scale` set the same two keys, so `get_quality()` reads
  them back either way.

On Android the renderer outlives a suspend; on resume the player applies the
settings again over the resized chain, so a tier survives the app going to
the background.

## How a tier measures

FlintKart's profile on a Pixel 8 Pro (FlintKart `docs/spikes/pixel-8-pro-load-levers.md`)
found SSAO the heaviest GPU pass, shadows next, with the shadow pass's cost
in its cascades rather than its map size, and MSAA free on the tiled Mali.
Those are the levers here. The CPU side of a frame (scripts, the HUD) isn't
a quality setting.

`tests/quality.rs` in `flint-render` toggles every setting fifty times on a
live renderer, a frame at each, under a validation error scope, and checks
the default settings then draw the same frame, pixel for pixel. It also
checks that each lever changes the frame, and that one cascade still draws
a shadow.
