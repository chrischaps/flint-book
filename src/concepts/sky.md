# Sky

> **Package:** `engine`, the kernel: every game has it ([Packages](packages.md)).

The `sky` component replaces the texture skybox with a procedural sky: a
vertical gradient, a sun disc that follows the scene's light, a hashed
starfield, and FBM clouds that drift.

![Dusk over the ocean](../images/sky-dusk.png)

*Every value in this frame is a number on one component. Nothing here is a
texture.*

```toml
[entities.sky_dome]
[entities.sky_dome.sky]
zenith_color = [0.10, 0.32, 0.70, 1.0]
horizon_color = [0.55, 0.75, 0.90, 1.0]
haze_color = [0.80, 0.88, 0.95, 0.55]
cloud_coverage = 0.38
star_opacity = 0.0
```

Add it and the skybox pipeline steps aside. One sky per scene.

## Time of day belongs to your game

**Flint does not have a time-of-day system, and that is deliberate.** The sky
component is a *state*, not a clock. There is no `hour` field, no sun path
built into the engine, no assumption that your world has 24-hour days at all.

A game that wants a day/night cycle writes a script that interpolates its own
keyframes into these fields with `set_field` each frame. That script owns what
"dusk" means for that game — how long it lasts, what color it is, whether the
day is ten minutes or ten hours, whether there are days at all.

The payoff is that the same component serves a game with a wheeling
sunrise-to-starscape cycle, a game permanently frozen at golden hour, and a
game whose sky is driven by something other than time entirely.

A game gets an `F3` panel for its own `time_of_day` component (a clock on
the status line, a 0 to 24 h slider with preset hours, the day length) by
writing `panel` lines in that component's schema: see
[A Panel From a Schema](../guides/debug-panels.md#a-panel-from-a-schema).

## Fields

| Field | Effect |
|-------|--------|
| `zenith_color` | Sky color straight up. |
| `horizon_color` | Sky color at the horizon. |
| `haze_color` | Horizon haze band; **alpha is its strength**. |
| `cloud_tint` | Cloud color; **alpha is opacity**. |
| `sun_disc_size` | Sun angular radius, in radians. |
| `sun_glow` | Glow strength around the disc. |
| `star_opacity` | Starfield visibility, 0 by day to 1 at night. |
| `cloud_coverage` | 0 clear to 1 overcast. |
| `cloud_density` | Cloud edge softness and thickness. |
| `cloud_scale` | Cloud noise frequency. |
| `cloud_drift_x` / `cloud_drift_y` | Cloud drift speed. |
| `ambient_sky` / `ambient_ground` | Optional hemisphere ambient override. |

### The sun

The sun disc is drawn where `directional_lights[0]` points — it is not
positioned independently. Move the light and the disc follows, which means the
visible sun and the light actually casting your shadows can never disagree.

Flint's light `direction` points **from surfaces toward the light**.

### Ambient

`ambient_sky` and `ambient_ground` override the hemisphere ambient in the light
uniforms. This is how a night gets genuinely dark: a script drops both along
with the sun's intensity, and unlit surfaces fall away instead of staying
suspiciously legible.

### Stars

Stars are a hash function, not a texture — no seams, no resolution, and free to
fade with `star_opacity`. The hash is deliberately sinless: `fract(sin(x))`
loses precision far from the origin on some GPUs and breaks into a visible
lattice.

## A sky for space

A sky seen from a planet has a horizon, and below it a ground colour. A game
set in space has neither: whichever way the camera turns there are stars.
The same component draws that sky. Make the gradient black, turn the clouds
off, and set `stars_everywhere`; then add what you want behind the scene, a
nebula, a galaxy's band, a planet. Each part stays off until its fields are
set, so a sky that sets none of them draws exactly what it drew before.

![A ringed planet and its moon in a nebula](../images/sky-space.png)

*The planet's day side faces the scene's sun, as the moon's does. The planet
shades its ring on the far side, and the ring lays a band of shadow across
the planet's southern half.*

```toml
[entities.space.sky]
zenith_color = [0.0, 0.0, 0.0, 1.0]
horizon_color = [0.0, 0.0, 0.0, 1.0]
haze_color = [0.0, 0.0, 0.0, 0.0]
cloud_coverage = 0.0
ambient_sky = [0.012, 0.012, 0.022, 1.0]
ambient_ground = [0.012, 0.012, 0.022, 1.0]
star_opacity = 1.0
stars_everywhere = true
star_twinkle = 0.0
star_color = 0.8
nebula_color = [0.30, 0.08, 0.40, 0.9]
nebula_color_b = [0.04, 0.24, 0.34, 1.0]
galaxy_color = [0.42, 0.44, 0.56, 0.35]
galaxy_axis = [0.45, 0.8, 0.4]
planet_size = 0.19
planet_direction = [-0.36, 0.02, -1.0]
planet_axis = [0.25, 1.0, -0.34]
planet_atmosphere = [0.50, 0.66, 1.0, 0.6]
planet_ring_color = [0.82, 0.76, 0.64, 0.85]
```

**Set the ambient on the sky.** The `sky` component's `ambient_sky` and
`ambient_ground` have a daytime default, and a sky's ambient wins over
`[environment]`'s. Left alone, every night side in space reads a soft
grey; set both near black, as above.

### Stars

| Field | Effect |
|-------|--------|
| `stars_everywhere` | Stars over the whole sphere, below the horizon too, with no fade toward it and a second layer of faint ones. Also leaves out the ground colour. |
| `star_density` | How many: 1 as before, 2 twice the share of the sky. |
| `star_size` | 1 as before, 0.5 pinpoints. |
| `star_twinkle` | 1 twinkles as under air; 0 holds steady, as in vacuum. |
| `star_color` | How far each star takes a temperature's colour, blue-white through gold to red. 0 is all white. |

### Nebula and galaxy

| Field | Effect |
|-------|--------|
| `nebula_color` | The wisps' first colour; **alpha is strength**, 0 none. |
| `nebula_color_b` | Their second colour, mixed with the first across the sky. |
| `nebula_scale` | Noise frequency: lower is broader clouds. |
| `nebula_offset` | Where in the noise the sky sits. Another offset is another sky. |
| `galaxy_color` | A band of glow and dense faint stars round the sky; **alpha is strength**. |
| `galaxy_axis` | The band's pole: the band lies at right angles to it. |
| `galaxy_width` | Its half-width, as the sine of the angle from its plane. |

The nebula and galaxy are noise over the view direction in three
dimensions, so they have no seam and no pole to pinch at.

### A planet

| Field | Effect |
|-------|--------|
| `planet_size` | Angular radius in radians; 0 is no planet. |
| `planet_direction` | The world direction toward it. |
| `planet_axis` | Its pole. The bands run round it and the ring lies across it. |
| `planet_bands` | Cloud bands from pole to pole. |
| `planet_color` / `planet_band_color` | Its colour, and its bands' (alpha: how far a band takes it). |
| `planet_atmosphere` | The rim and halo of its air on the lit side; alpha is strength. |
| `planet_ring_color` | The ring's colour; **alpha is opacity**, 0 no ring. |
| `planet_ring_inner` / `planet_ring_outer` | The ring's edges, in planet radii. |

The planet is lit by the scene's first directional light, like the sun disc,
so its phase agrees with every shadow in the scene. A planet in front of the
sun hides it.

### What it costs

The nebula is the expensive part: five octaves of 3D noise, taken six times
a pixel for its warp, density, colour and lanes, on every pixel of sky,
every frame. The scene pass of the frame above, at 1920x1080 (the middle of
a few hundred frames, `flint render --gpu-time`):

| Sky | Laptop RTX 5070 | Its integrated Intel GPU |
|-----|----------------:|-------------------------:|
| Gradient and stars, as on a planet | 0.05 ms | 1.4 ms |
| The nebula alone | 1.1 ms | 12.4 ms |
| Every part on | 1.5 ms | 16.8 ms |

On a discrete GPU that is affordable. On integrated graphics every part on
is a whole 60 fps frame, most of it the nebula: there, drop the nebula
(`nebula_color` alpha 0) and keep the stars, galaxy and planet.

### What it doesn't do

The planet lights nothing: its glow doesn't reach the hemisphere ambient or
reflections. Give a scene near a bright planet a point or directional light
of its colour if surfaces should catch it. Fog doesn't know there is no
horizon either: in space, leave fog off.

## Reflections

An ocean with `sky_reflection_strength > 0` takes a per-frame snapshot of the
sky's gradient and reflects it, Fresnel-weighted. Change the sky and the water
follows with no extra wiring.

The snapshot carries the gradient only, never the sun disc — see
[Ocean: water clarity](ocean.md#water-clarity) for why.

## See also

- [Ocean](ocean.md) — reflects this sky
- [Rendering](rendering.md) — lights, shadows, and the texture skybox
- [Scripting](scripting.md) — `set_field` for per-frame sky drives
