# CLI-First Workflow

Flint's primary interface is the command line. Every engine operation --- creating entities, querying scenes, validating constraints, importing assets, generating content --- is a composable CLI command. Visual tools exist to *validate* results, not to *create* them.

## Why CLI-First?

Traditional game engines center on visual editors: drag a mesh into a viewport, tweak a slider, click Save. This works well for a single human at a desk, but it creates friction for:

- **Automation** --- you can't script a drag-and-drop operation
- **Reproducibility** --- a sequence of mouse clicks isn't version-controllable
- **AI agents** --- they see text, not pixels
- **CI/CD** --- headless servers have no windows to click in
- **Collaboration** --- binary project files don't merge cleanly in git

Flint inverts the priority: text-first, visual-second. The CLI is the engine's native language.

## Composable Commands

Every command reads structured input and produces structured output. This means standard shell patterns work naturally:

```bash
# Create a scene with several entities (room and door are the examples' schema layer, see below)
flint scene create levels/dungeon.scene.toml --name "Dungeon Level 1"
flint entity create --archetype room --name "entrance" --scene levels/dungeon.scene.toml
flint entity create --archetype door --name "iron_gate" --parent "entrance" --scene levels/dungeon.scene.toml

# Query and filter with standard tools
flint query "entities where archetype == 'door'" --scene levels/dungeon.scene.toml --json

# Validate and capture results
flint validate levels/dungeon.scene.toml --json

# Render a preview image for review
flint render levels/dungeon.scene.toml --output preview.png --width 1920 --height 1080
```

The `room` and `door` archetypes belong to the examples' schema layer (`schemas/examples/`), not to the engine: a project made by `flint init` doesn't have them and `flint entity create --archetype room` fails there with `Unknown archetype: room`. In this checkout the root `flint.toml` lists the layer; elsewhere add `--schemas schemas --schemas schemas/examples`, or use an archetype your project has (`flint schema --list`).

## Structured Output

Every command that opens no window takes the global `--json`: exactly one JSON document on stdout, everything else on stderr, and exit 1 on a failure with the report (or an `{"error": ...}` document) still on stdout. The contract is in [Machine-readable output](../cli-reference/overview.md#machine-readable-output). `flint query` prints JSON by default, so its `--json` and `--format json` are the same. This enables pipelines like:

```bash
# Count entities of each archetype
flint query "entities" --scene levels/tavern.scene.toml --json | jq 'group_by(.archetype) | map({archetype: .[0].archetype, count: length})'

# Check if validation passes (exit code 0 = clean, 1 = violations)
flint validate levels/tavern.scene.toml --json > report.json && echo "Scene is valid"
```

JSON output follows consistent schemas, so tools can parse results reliably across engine versions.

## Batch Operations

Because every operation is a command, building complex scenes is just a script:

```bash
#!/bin/bash
SCENE="levels/tavern.scene.toml"

flint scene create "$SCENE" --name "The Rusty Flagon"

# Build the structure
for room in main_hall kitchen storage; do
    flint entity create --archetype room --name "$room" --scene "$SCENE"
done

# Add doors between rooms
flint entity create --archetype door --name "kitchen_door" --parent "main_hall" --scene "$SCENE"
flint entity create --archetype door --name "storage_door" --parent "kitchen" --scene "$SCENE"

# Check the whole thing
flint check "$SCENE"
```

This script is version-controllable, reproducible, and can run in CI.

## The Loop

The work is a loop around files. You (or an agent) edit text files. `flint check` reads them back and lists every problem in one run. `flint render` draws the result to a PNG you can look at, and `flint play` or `flint playtest` runs it, the first in a window and the second headless on a fixed clock with a JSON report that fails on what didn't happen ([Playtesting](../guides/playtesting.md)).

```mermaid
flowchart TB
    you(["You, or a coding agent"])
    files["scenes, schemas, scripts<br/>TOML and Rhai files"]
    chk["flint check<br/>flint validate<br/>every problem, as JSON"]
    rnd["flint render<br/>a PNG to look at"]
    run["flint play or flint playtest<br/>run it"]
    you -- "edit" --> files
    files -- "read by" --> chk
    chk -- "problems to fix" --> you
    files -- "drawn by" --> rnd
    rnd -- "a picture" --> you
    files -- "run by" --> run
    run -- "a window or a report" --> you
    class you you
    class files file
    class chk,rnd,run host
```

The step-by-step version for an agent is [AI Agent Workflow](../guides/ai-agent-workflow.md).

## The Viewer as Validator

The `flint edit --watch` viewer and `flint play` command are verification tools, not authoring tools. They answer the question: *"Does the scene I built look correct?"*

```bash
# Edit the TOML in your text editor, viewer updates automatically
flint edit levels/tavern.scene.toml --watch

# Walk through the scene to verify physics, audio, and interactions
flint play levels/tavern.scene.toml
```

The viewer hot-reloads when the scene file changes. Edit TOML, save, see the result --- no GUI interaction required.

## Headless Rendering for CI

Scenes can be rendered to PNG without a window, enabling automated visual validation:

```bash
flint render levels/tavern.scene.toml --output screenshots/tavern.png --width 1920 --height 1080
```

This is the foundation for visual regression testing in CI pipelines --- render a baseline, then compare future renders against it.

## Contrast with GUI Engines

| Aspect | GUI Engine | Flint |
|--------|-----------|-------|
| Primary input | Mouse clicks, drag-and-drop | CLI commands, TOML files |
| Automation | Limited (editor scripting plugins) | Native (every operation is a command) |
| Version control | Binary project files | Text TOML files, clean git diffs |
| AI agent support | Screenshot parsing, GUI automation | Structured text I/O, query introspection |
| Headless operation | Usually not supported | First-class (render, validate, query) |
| Reproducibility | Manual steps, screenshots | Scripts, exit codes, structured output |

This doesn't mean Flint is text-only. It means the text interface is *complete* --- anything you can do in the viewer, you can do (and automate) from the command line.

## Further Reading

- [AI Agent Interface](ai-agent.md) --- how this philosophy benefits AI coding agents
- [Design Principles](design-principles.md) --- the broader design philosophy
- [CLI Reference](../cli-reference/overview.md) --- full command documentation
