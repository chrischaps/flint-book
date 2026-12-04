# AI Agent Workflow

This guide covers how AI coding agents interact with Flint to build game scenes programmatically. It describes the agent interaction loop, error handling patterns, and best practices. The idea behind it is on the [AI Agent Interface](../philosophy/ai-agent.md) and [CLI-First Workflow](../philosophy/cli-first.md) pages.

Every command below that doesn't open a window takes `--json`: one JSON document on stdout and everything else on stderr, exit 1 on a failure with the report or an `error` document still on stdout ([Machine-readable output](../cli-reference/overview.md#machine-readable-output)). Read an answer from that document rather than from the text, which is written for a person and changes. A few commands also keep an older form (`flint query` already prints JSON, and `validate`, `schema` and `entity list` take `--format json`); `--json` is the one to reach for.

The first command an agent runs is `flint check [dir|scene] --json`, the pre-flight: every problem of a project in one run. `flint validate <scene>` checks one scene against its constraints.

Some examples below use the `room` and `door` archetypes. Those are the examples' schema layer (`schemas/examples/`), not the engine's: a project made by `flint init` doesn't have them, and `flint entity create --archetype room` fails there with `Unknown archetype: room`. In this checkout the root `flint.toml` lists the layer, so no flag is needed; anywhere else add `--schemas schemas --schemas schemas/examples`, or use the archetypes `flint schema --list` shows for your project (`player`, `character`, `sprite`...). Don't pass `--schemas schemas` alone: a `--schemas` flag is the whole list, so it drops the layer.

## The Agent Interaction Loop

An agent building a scene edits files, checks them, looks at a render and plays the result, and goes back to the files whenever one of those says something is wrong:

```mermaid
flowchart TB
    edit["Edit the files<br/>scenes, scripts, schemas"]
    chk["flint check --json<br/>every problem in one run"]
    rnd["flint render<br/>look at the PNG"]
    pt["flint playtest<br/>--input-script FILE"]
    done(["Done, or the next change"])
    edit -- "save" --> chk
    chk -- "problems: fix them" --> edit
    chk -- "clean" --> rnd
    rnd -- "looks wrong" --> edit
    rnd -- "looks right" --> pt
    pt -- "a failure" --> edit
    pt -- "passes" --> done
    class edit file
    class chk,rnd,pt host
    class done you
```

The steps below walk the loop one command at a time.

### Step 1: Discover Available Schemas

Before creating entities, the agent learns what's available:

```bash
# List every component and archetype (--json for data)
flint schema --list

# Inspect a specific archetype
flint schema player

# Inspect a component
flint schema collider
```

This tells the agent what fields exist, their types, and their defaults.

### Step 2: Create Scene and Entities

```bash
# Create the scene file
flint scene create levels/dungeon.scene.toml --name "Dungeon Level 1"

# Create entities
flint entity create --archetype room --name "entrance" \
    --scene levels/dungeon.scene.toml

flint entity create --archetype door --name "iron_gate" \
    --parent "entrance" \
    --scene levels/dungeon.scene.toml
```

Or the agent can write TOML directly --- often faster for complex scenes:

```toml
[scene]
name = "Dungeon Level 1"

[entities.entrance]
archetype = "room"

[entities.entrance.transform]
position = [0.0, 0.0, 0.0]

[entities.entrance.bounds]
size = [10.0, 4.0, 10.0]

[entities.iron_gate]
archetype = "door"
parent = "entrance"

[entities.iron_gate.transform]
position = [0.0, 1.5, -5.0]
```

### Step 3: Validate

Run the pre-flight, then check a scene against its constraints:

```bash
flint check --json
flint validate levels/dungeon.scene.toml --json
```

`flint check` covers the whole project (schemas, entity references, missing assets and files, styles, scripts and constraints) with a diagnostic for each problem. `flint validate` reports one scene's constraint violations. The output of `validate` for the scene above, run in this checkout:

```json
{
  "allowed": 0,
  "diagnostics": [],
  "errors": 2,
  "info": 0,
  "summary": "2 violation(s): 2 error(s), 0 warning(s), 0 info",
  "valid": false,
  "violations": [
    {
      "constraint": "doors_have_transform",
      "entity": "iron_gate",
      "has_auto_fix": false,
      "message": "Door 'iron_gate' is missing a transform component",
      "severity": "error"
    },
    {
      "constraint": "rooms_have_bounds",
      "entity": "entrance",
      "has_auto_fix": false,
      "message": "Room 'entrance' is missing a bounds component",
      "severity": "error"
    }
  ],
  "warnings": 0
}
```

The agent parses this JSON, understands what's wrong, and proceeds to fix it. The exit status is 1 while `valid` is false.

### Step 4: Query to Verify

After fixing violations, the agent can query to confirm the scene state:

```bash
# List the doors
flint query "entities where archetype == 'door'" \
    --scene levels/dungeon.scene.toml --json

# Count entities
flint query "entities" \
    --scene levels/dungeon.scene.toml --json | jq length
```

### Step 5: Fix and Iterate

If validation fails, the agent can either:

- **Manual fix** --- edit the TOML to add the missing data. The two violations above report `"has_auto_fix": false`, so this is the way for them.

- **Auto-fix** --- `--fix` applies what a constraint with a `[constraint.auto_fix]` table can fix, and nothing else ([Writing Constraints](writing-constraints.md)). Preview it first:
  ```bash
  flint validate levels/dungeon.scene.toml --fix --dry-run --json
  flint validate levels/dungeon.scene.toml --fix
  ```

### Step 6: Render for Review

Generate a preview image for human (or vision-model) review. The agent opens the PNG and looks at it:

```bash
flint render levels/dungeon.scene.toml --output preview.png \
    --width 1920 --height 1080 --distance 25 --yaw 45
```

### Step 7: Play It Headless

A scene that looks right can still play wrong. `flint playtest` plays it on a fixed clock with no window, feeds it an input script, and fails on what didn't happen: an `expect` or `wait` line of the script, a `test_assert` or `test_fail` call from a game script, or any script error. It prints one JSON report, byte-identical from run to run, and exits 1 on a failure:

```bash
flint playtest levels/dungeon.scene.toml --input-script playtests/walk.playtest.txt --json
```

[Playtesting](playtesting.md) has the script format.

### Step 8: Tune a Look

To give a scene a stylized look, start from a preset and change one setting at a time, judging each change from a contact sheet:

```bash
flint render --look help                        # the presets, what each tunes first, and notes
flint render levels/dungeon.scene.toml --look ascii_noir --no-grid -o noir.png
flint render levels/dungeon.scene.toml --look ascii_noir --no-grid \
    --sweep ascii.brightness=0,0.15,0.3,0.45 -o noir-brightness.png
```

Read the sheet, pick a value, and write it into the scene's `[post_process.styles.<name>]` table, or into a `styles/<name>.look.toml` of the game's own. Then sweep the next key. To compare whole looks, use `--sweep look=a,b,c`. Each look's `tune` list names the sweeps worth running first. [Looks and sweeps](../concepts/stylize-passes.md#looks-and-sweeps) covers the format and how to choose a cell size and ramp.

Read numbers rather than guess. `--report sheet.json` gives each column's luminance, near-black and near-white shares, edge density and ASCII ramp histogram. With a target picture, `--reference ref.png` scores each column's distance to it. `--ai-refine` then runs the loop for you: it proposes edits, renders them, keeps whatever lowers the distance, and writes a refined `.look.toml` with a log. Every call is metered, and `--ai-provider mock` costs nothing. See [Measuring and refining a look](../concepts/stylize-passes.md#measuring-and-refining-a-look).

## Other Tools an Agent Has

Each of these takes `--json`:

| Command | What it answers |
|---|---|
| `flint render <scene> -o out.png` | What the scene looks like, headless ([Headless Rendering](headless-rendering.md)) |
| `flint playtest <scene> --input-script <file>` | Did the game do what the script said it would ([Playtesting](playtesting.md)) |
| `flint capture <shots.toml> --verify` | A shot list as deterministic frame sequences; `--verify` names the frames that differ between two runs ([The `capture` command](../cli-reference/overview.md#the-capture-command)) |
| `flint script check` | Does every script compile, and does each call match the script API, as `file:line:col` ([Checking your scripts](../concepts/scripting.md#checking-your-scripts)) |
| `flint asset where <kind> <name>` | Which file the engine would load for a name, and every path it tried first ([Assets](../concepts/assets.md#where-the-engine-looks-for-a-file)) |
| `flint package used` | Which packages the scenes, prefabs and scripts use, to list in `flint.toml` ([Packages a game uses](building-a-game-project.md#packages-a-game-uses)) |

## AI Asset Generation

Agents can generate assets alongside scene construction:

```bash
# Generate textures for the scene
flint asset generate texture \
    -d "rough dungeon stone wall, torch-lit" \
    --style medieval_tavern \
    --name dungeon_wall_texture

# Generate a 3D model
flint asset generate model \
    -d "iron-bound wooden door, medieval dungeon" \
    --provider meshy \
    --name iron_door_model

# Batch-generate all missing assets for the entire scene
flint asset resolve levels/dungeon.scene.toml \
    --strategy ai_generate \
    --style medieval_tavern
```

Semantic asset definitions in the scene file guide batch generation:

```toml
[entities.wall_section.asset_def]
name = "dungeon_wall_texture"
description = "Rough stone dungeon wall with moss and cracks"
type = "texture"
material_intent = "rough stone"
wear_level = 0.8
```

## Error Handling Patterns

### Exit Codes

All Flint commands use standard exit codes:
- **0** --- success
- **1** --- error (validation failure, missing file, etc.)

```bash
flint validate levels/dungeon.scene.toml --json > report.json
if [ $? -ne 0 ]; then
    echo "Validation failed, reading report.json..."
    # fix what the report names; --fix repairs only constraints with an auto_fix table
    flint validate levels/dungeon.scene.toml --fix
fi
```

### JSON Error Output

With `--json`, stdout holds one document whether the command succeeded or not: the report, or an error document when there is no report. Everything else is on stderr, so it can be dropped:

```bash
flint validate levels/dungeon.scene.toml --json 2>/dev/null
```

```json
{ "error": { "message": "no component, scene table or archetype named `nope`", "causes": [] } }
```

### Idempotent Operations

Most Flint operations are idempotent --- running them twice produces the same result. This is important for agents that may retry failed operations.

## Example: Agent Building a Complete Scene

Here's a complete agent workflow script:

```bash
#!/bin/bash
set -e
SCENE="levels/generated.scene.toml"

# 1. Create scene
flint scene create "$SCENE" --name "Agent-Generated Level"

# 2. Build structure
flint entity create --archetype room --name "main_room" --scene "$SCENE"
flint entity create --archetype room --name "side_room" --scene "$SCENE"
flint entity create --archetype door --name "connecting_door" \
    --parent "main_room" --scene "$SCENE"

# 3. Add player
flint entity create --archetype player --name "player" --scene "$SCENE"

# 4. Check (will likely fail --- no bounds or transforms yet)
flint check "$SCENE" --json || true

# 5. Fix what it names: write the missing components into the TOML here,
#    or run `flint validate "$SCENE" --fix` if a constraint has an auto_fix table

# 6. Verify
ENTITY_COUNT=$(flint query "entities" --scene "$SCENE" --json | jq length)
echo "Scene has $ENTITY_COUNT entities"

# 7. Render preview
flint render "$SCENE" --output preview.png \
    --width 1920 --height 1080

echo "Scene built successfully. Preview: preview.png"
```

## Best Practices

- **Run `flint check` first, before playing or rendering** --- it lists every problem of the project in one run, with the file, entity and field of each, as JSON with `--json`: schemas, entity references, missing assets and files (with the paths tried), styles, constraints
- **Always validate after creating entities** --- catch problems early
- **Use `--json`** --- easier to parse than text, and the text changes
- **Use `--dry-run` before `--fix`** --- preview changes before applying
- **Write TOML directly for complex scenes** --- faster than many CLI commands
- **Use semantic asset definitions** --- let batch resolution handle asset generation
- **Render previews** --- visual verification catches issues that validation can't
- **Playtest gameplay changes** --- `flint playtest` fails on what didn't happen, which a render can't show

## Further Reading

- [AI Agent Interface](../philosophy/ai-agent.md) --- the design philosophy
- [Playtesting](playtesting.md) --- run a game headless and fail on what didn't happen
- [CLI-First Workflow](../philosophy/cli-first.md) --- composable commands
- [AI Asset Generation](../concepts/ai-generation.md) --- the AI asset pipeline
- [CLI Reference](../cli-reference/overview.md) --- full command documentation
