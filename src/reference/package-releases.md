# Package releases

<!-- Written by `python3 scripts/package-releases.py --book` in a Flint checkout, from its
     release tags; the book's CI runs its --check-book. Edit the script, not this page. -->

Every release of a package is an annotated tag on Flint's `main`, `<package>-v<version>`
(the kernel's is `engine-v<api>`), made by `package-release.yml` after the merge that moved
its version ([ADR 0145](https://github.com/chrischaps/Flint/blob/main/docs/adr/0145-independent-versions-sources-the-lock-and-the-subtree.md),
section 13). This table is read from them, newest first. **Engine** is the range of the
kernel's API version the release admits, and for the kernel its API version. A release's
notes, its `[requires]` and its `[recommends]` are in its tag's message:

```bash
git tag -l --format='%(contents)' sprite-v0.1.0
python3 scripts/package-releases.py list --package sprite
```

A package that isn't listed has never been released past the version it began at, 0.1.0.
How to release one: [scripts/CLAUDE.md](https://github.com/chrischaps/Flint/blob/main/scripts/CLAUDE.md),
"Releasing a package".

| Package | Version | Engine | Date | Tag |
|---|---|---|---|---|
| `terrain` | 0.6.0 | `>=0.1, <0.3` | 2026-12-12 | `terrain-v0.6.0` |
| `terrain` | 0.5.0 | `>=0.1, <0.3` | 2026-12-12 | `terrain-v0.5.0` |
| `terrain` | 0.4.0 | `>=0.1, <0.3` | 2026-12-11 | `terrain-v0.4.0` |
| `terrain` | 0.3.0 | `>=0.1, <0.3` | 2026-12-11 | `terrain-v0.3.0` |
| `watercolor` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `watercolor-v0.1.1` |
| `vehicle` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `vehicle-v0.1.1` |
| `user-styles` | 0.2.0 | `^0.2` | 2026-12-10 | `user-styles-v0.2.0` |
| `terrain` | 0.2.1 | `>=0.1, <0.3` | 2026-12-10 | `terrain-v0.2.1` |
| `sprite` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `sprite-v0.1.1` |
| `rig-2d` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `rig-2d-v0.1.1` |
| `rig` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `rig-v0.1.1` |
| `reality` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `reality-v0.1.1` |
| `procgen` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `procgen-v0.1.1` |
| `physics` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `physics-v0.1.1` |
| `pencil` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `pencil-v0.1.1` |
| `particles` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `particles-v0.1.1` |
| `panels` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `panels-v0.1.1` |
| `palette-style` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `palette-style-v0.1.1` |
| `ocean` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `ocean-v0.1.1` |
| `living` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `living-v0.1.1` |
| `kuwahara` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `kuwahara-v0.1.1` |
| `invert` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `invert-v0.1.1` |
| `grass` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `grass-v0.1.1` |
| `flipbook` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `flipbook-v0.1.1` |
| `first-person` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `first-person-v0.1.1` |
| `engine` | 0.2.0 | `0.2.0` | 2026-12-10 | `engine-v0.2.0` |
| `display-bloom` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `display-bloom-v0.1.1` |
| `debug-hud` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `debug-hud-v0.1.1` |
| `contour` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `contour-v0.1.1` |
| `audio` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `audio-v0.1.1` |
| `ascii` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `ascii-v0.1.1` |
| `animation` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `animation-v0.1.1` |
| `ai` | 0.1.1 | `>=0.1, <0.3` | 2026-12-10 | `ai-v0.1.1` |
| `user-styles` | 0.1.0 | `^0.1` | 2026-12-09 | `user-styles-v0.1.0` |
| `terrain` | 0.2.0 | `^0.1` | 2026-12-09 | `terrain-v0.2.0` |
| `music` | 0.1.1 | `^0.1` | 2026-12-09 | `music-v0.1.1` |
