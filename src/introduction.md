# Flint Engine

**A CLI-first, AI-agent-optimized 3D game engine written in Rust.**

Flint is a general-purpose 3D game engine designed from the ground up to provide an excellent interface for AI coding agents, while maintaining effective workflows for human developers. Unlike existing engines that optimize for GUI-driven workflows, Flint prioritizes programmatic interaction, introspection, and validation.

## The Core Idea

Current game engines are built around visual editors, drag-and-drop workflows, and GUI-heavy tooling. These become friction points when AI agents attempt to make changes programmatically: the agent ends up fighting against abstractions designed for human spatial reasoning and visual feedback loops.

Flint inverts this: **the primary interface is CLI and code**, with visual tools focused on *validating* results rather than *creating* them.

Every scene is a TOML file you can read, diff, and version. Every operation is a composable CLI command. Every piece of engine state is queryable as structured data. The viewer exists to answer one question: *"Did the agent do what I asked?"*

That gives every change the same short loop, and each step of it is one command that needs no window:

```mermaid
flowchart LR
    you(["you, or a<br/>coding agent"]) -- "edit" --> files["the game's files<br/>scenes, scripts,<br/>schemas, assets"]
    files --> check["flint check<br/>is it valid?"]
    check --> render["flint render<br/>does it look right?"]
    render --> playtest["flint playtest<br/>does it play right?"]
    playtest -- "a report, a picture,<br/>a list of problems" --> you
    class you you
    class files file
    class check,render,playtest host
```

`flint check` names every problem in a project with its file, entity and field. `flint render` writes a picture of a scene. `flint playtest` plays it on a fixed clock with scripted input and fails on what didn't happen. `flint play` and `flint edit` open a window when a person wants to look for themselves.

## Built with Flint

![FlintKart, a low-poly kart racer built with Flint](images/flintkart.png)

*FlintKart: a kart racing game built as a standalone project. Its own schemas, scripts and assets sit in its own repository, with the engine carried inside it as a git subtree.*

## Visual Showcase

![The Rusty Flint tavern at night: beamed ceiling, candlelit tables, moonlight in shafts through leaded windows, two figures standing by a table](images/showcase-tavern.png)

*The Rusty Flint tavern, from the examples. Moonlight comes through the west windows as volumetric shafts, every flame is a point light, and the two figures stand in their idle clip. Every model and texture in the room is made from code. The picture is `flint render phase4_runtime.scene.toml --anim-time 2.5 --time 3 --no-grid`: no window was opened to make it.*

![The same tavern frame six times: as a watercolor, in coloured pencil, as an ink wash, in graphite hatching, as a white-on-blue blueprint, and in green characters](images/showcase-looks.jpg)

*The same frame in six of the built-in looks: watercolor and coloured pencil, ink wash and graphite, blueprint and matrix. A look is a `.look.toml` file laid over the scene's post-processing. `--look watercolor` picks one on the command line, and a script switches live with `set_look("watercolor")`. See [Stylize Passes](concepts/stylize-passes.md).*

![An autumn grove: leafy trees over a field of pale grass, a bench and a lamp post on a path between them](images/showcase-grove.png)

*The Woozy Grove grown over with grass. The trees are living props grown from procedural specs, and the grass is scattered on the GPU and combed by the wooze field. See [Procedural Generation](concepts/procgen.md) and [Grass on Any Ground](concepts/grass-ground.md).*

![The tavern drawn as dark wireframe lines on a flat ground: beams, tables, benches and the two figures](images/debug-wireframe.png)

*The tavern in the wireframe debug view. It is one of the built-in debug views (chosen from the F4 Rendering & Effects menu, or `--debug-mode` headlessly) for inspecting geometry, normals, depth, UVs, and material properties.*

## What It Looks Like

Start a project, change it, check it and see it, all from the command line:

```bash
# Start a project: a manifest, a lit scene, a HUD script, ready to play
flint init my-game
cd my-game

# Add an entity, then ask the scene what it holds
flint entity create --archetype character --name guide --scene scenes/main.scene.toml
flint query "entities where archetype == 'character'" --scene scenes/main.scene.toml

# Check the whole project: scenes, schemas, scripts, assets
flint check

# See it without opening a window
flint render scenes/main.scene.toml --output renders/main.png

# Walk around in it, or open it in the scene editor
flint play
flint edit scenes/main.scene.toml
```

Every command that opens no window also takes `--json`, and then prints exactly one JSON document, so an agent reads answers as data rather than as text. [Your First Project](getting-started/first-project.md) walks through these steps one at a time.

## What's in the Engine

Flint is a small **kernel** that every game has, and **packages** a game lists in its `flint.toml`. Leaving a package out leaves out its components, its script functions and its code. [Packages](concepts/packages.md) has the list, and the [Architecture Overview](architecture/overview.md) draws how the parts fit.

| Area | What you get | Read |
|---|---|---|
| **The world** | Entities with stable ids, components as TOML data, schemas and archetypes defined in files, scenes in readable TOML, a query language, constraints with auto-fix | [Entities](concepts/entities-and-ecs.md), [Schemas](concepts/schemas.md), [Scenes](concepts/scenes.md), [Queries](concepts/queries.md), [Constraints](concepts/constraints.md) |
| **Rendering** | A wgpu PBR renderer: cascaded shadows, glTF models, GPU skinning, HDR post-processing, a sky, terrain, grass, an ocean, particles, 2D sprites | [Rendering](concepts/rendering.md), [Lighting](concepts/lighting.md), [Post-Processing](concepts/post-processing.md) |
| **Stylized rendering** | ASCII, pencil, watercolor and more as styles a scene, an entity or a script can turn on and blend, plus comic panels | [Stylize Passes](concepts/stylize-passes.md), [Comic Panels](concepts/comic-panels.md) |
| **Play** | Rapier physics on a fixed step, a first-person controller, vehicles, property and skeletal animation, spatial audio, music sessions, keyboard, mouse, gamepad and touch input | [Physics and Runtime](concepts/physics-and-runtime.md), [Animation](concepts/animation.md), [Audio](concepts/audio.md) |
| **Scripting and UI** | Rhai scripts with hot reload, event callbacks, and a script-driven UI: draw calls for a HUD, UI documents for menus | [Scripting](concepts/scripting.md), [Script API Reference](reference/script-api.md) |
| **Making content** | Procedural meshes and textures from spec files, and AI asset generation with pluggable providers and a cost ledger | [Procedural Generation](concepts/procgen.md), [AI Asset Generation](concepts/ai-generation.md) |
| **Seeing and testing** | Headless renders, deterministic playtests, frame captures, a profiler, a scene editor with hot reload | [Headless Rendering](guides/headless-rendering.md), [Playtesting](guides/playtesting.md), [Profiling](guides/profiling.md) |
| **Shipping** | Games in their own repositories with the engine as a git subtree, `flint build` for the game's binaries, the web player, Android | [Building a Game Project](guides/building-a-game-project.md), [Publishing to the Web](guides/publishing-to-the-web.md), [Deploying to Android](guides/android.md) |

The [Roadmap](roadmap.md) says what is finished, what is partly there and what is planned.

## Who Is This For?

- **AI agent developers** building game content programmatically
- **Technical game developers** who prefer code over visual editors
- **Tooling enthusiasts** who want to compose game development operations
- **Rust game developers** looking for a deterministic, introspectable engine

## Reading This Guide

| If you want to | Start at |
|---|---|
| Understand the motivation | [Why Flint?](philosophy/why-flint.md) |
| Build the engine and make a first project | [Installation](getting-started/installation.md), then [Your First Project](getting-started/first-project.md) |
| Learn one of the engine's systems | The Concepts chapters, beginning with [Entities and ECS](concepts/entities-and-ecs.md) |
| Make a whole game | [Building a Game Project](guides/building-a-game-project.md) |
| Drive Flint from an agent | [AI Agent Interface](philosophy/ai-agent.md) and the [AI Agent Workflow](guides/ai-agent-workflow.md) |
| Look something up | The [Quick Reference](quick-reference.md), the [CLI Reference](cli-reference/overview.md), the [Script API Reference](reference/script-api.md) |
| Understand the codebase | The [Architecture Overview](architecture/overview.md), then [A Frame, Start to Finish](architecture/frame.md) |
| Change the engine | [Contributing](contributing.md) |
| Read a crate's Rust API | The [API Reference](https://docs.chaps.dev/flint/api/flint_core/) |
