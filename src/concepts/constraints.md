# Constraints

> **Package:** `engine`, the kernel: every game has it ([Packages](packages.md)).

Constraints are declarative validation rules that define what a correct scene looks like. This page is for anyone who writes a game's rules or reads what `flint validate` prints. They live in TOML files in the `constraints/` folder of a schema directory, which for a game is its own `schemas/constraints/` (every schema directory the project lists is read, and the engine's own ships none), and are checked by `flint validate` for one scene (which also checks the scene's [`[wooze]` table](procgen.md#the-wooze-field) against its schema), by [`flint check`](../cli-reference/overview.md#the-check-command) for every scene of a project, and by the viewer as you edit.

## What `flint validate` does

`flint validate` holds one scene to its schemas first, then to the constraints. A scene that does not load stops the run there, so a constraint is only ever evaluated on a loaded world. Each constraint's `query` selects entities, and its `kind` tests each one it selects.

```mermaid
flowchart TB
    scn["the .scene.toml"] --> a["check the scene against its schemas<br/>unknown names, wrong types,<br/>references to nothing"]
    a --> l{"does the<br/>scene load?"}
    l -- "no" --> stop(["exit 1<br/>nothing else is checked"])
    l -- "yes" --> c["evaluate every constraint:<br/>its query selects entities,<br/>its kind tests each of them"]
    rules["constraints/*.toml<br/>of every schema directory"] --> c
    c --> v(["diagnostics and violations<br/>exit 1 if either holds an error"])
    class scn,rules file
    class a,c kernel
```

<p class="diagram-key"><span class="file">a file</span><span class="kernel">the kernel</span></p>

[`flint check`](../cli-reference/overview.md#the-check-command) runs the same two steps for every scene of a project and adds the files the scenes name. [Auto-Fix Strategies](#auto-fix-strategies) below follows what `--fix` adds.

## Constraint File Format

Each constraint file can contain multiple `[[constraint]]` entries:

```toml
[[constraint]]
name = "doors_have_transform"
description = "Every door must have a transform component"
query = "entities where archetype == 'door'"
severity = "error"
message = "Door '{name}' is missing a transform component"

[constraint.kind]
type = "required_component"
archetype = "door"
component = "transform"
```

The `door` and `room` archetypes in this page's examples belong to the [examples' layer](schemas.md#the-examples-layer), not to the engine's own set.

| Field | Description |
|-------|-------------|
| `name` | Unique identifier for the constraint |
| `description` | Human-readable explanation of what the rule checks |
| `query` | Flint [query](queries.md) that selects which entities this constraint applies to: one resource and at most one condition. It must parse and select `entities` |
| `severity` | `"error"` (blocks), `"warning"` (advisory) or `"info"` (a note). Only an error changes the exit code |
| `message` | Violation message. `{name}` is replaced with the entity name and `{archetype}` with its archetype |

A constraint whose `query` does not parse is an **error**, wherever constraints are evaluated. It names the constraint, the file and the parse error:

```
[ERROR] [constraint]: constraint 'lit_props_have_a_place' (schemas/constraints/rules.toml): its query `entities where archetype == 'prop' and lamp.brightness > 0` can't be evaluated: Parse error: ...
```

Such a constraint used to be skipped without a word, so a typo in a query passed every scene. A constraint file that is not valid TOML is an error naming the file too.

## Constraint Kinds

### `required_component`

Ensures that entities matching the query have a specific component:

```toml
[constraint.kind]
type = "required_component"
archetype = "door"
component = "transform"
```

Use case: every door must have a position in the world.

### `required_child`

Ensures that entities have a child entity of a specific archetype:

```toml
[constraint.kind]
type = "required_child"
child_archetype = "door"
```

Use case: every room must have at least one door.

### `value_range`

Checks that a numeric field falls within a valid range:

```toml
[constraint.kind]
type = "value_range"
field = "door.open_angle"
min = 0.0
max = 180.0
```

Use case: door angles must be physically possible.

### `reference_valid`

Checks that an entity reference field points to an existing entity:

```toml
[constraint.kind]
type = "reference_valid"
field = "door.target_room"
```

Use case: a door's target room must actually exist in the scene.

### `query_rule`

A second query, `rule`, run once for each entity the constraint's `query` selects. The entity is in violation when `rule` selects nothing:

```toml
[constraint.kind]
type = "query_rule"
rule = "entities where archetype == 'player'"
```

Use case: a scene with a spawn point must have a player entity. `rule` is a query like any other: it must parse and select entities, or the constraint is an error.

## Auto-Fix Strategies

Some constraint violations can be fixed automatically. A constraint's `[constraint.auto_fix]` table, with `enabled = true` and a `strategy`, defines how:

```toml
[constraint.auto_fix]
enabled = true
strategy = "set_default"
field = "door.open_angle"
value = 90.0
```

- **set_default** --- set `field` (`component.field`) to the table's `value`
- **add_child** --- create a child entity of the table's `archetype`, named `<entity>_<archetype>`, with that archetype's defaults and then the table's own `defaults`
- **remove_invalid** --- remove the out-of-range field of a `value_range` violation (the entity stays)
- **assign_from_parent** --- copy the parent's `source_field` into `field`

Auto-fix runs in rounds, on a copy of the world: evaluate the constraints, apply the strategy of each violation that has one, evaluate again. It stops when a round finds no violation it can fix, when a constraint comes back to an entity it has already fixed (a cycle, reported as `cycle_detected`), or after 10 rounds. `--fix` then writes what changed into the scene file and judges the file as written. `--dry-run` stops before the write.

```mermaid
flowchart TB
    start(["flint validate --fix"]) --> ev["evaluate the constraints<br/>on a copy of the world"]
    ev --> q1{"a violation whose constraint<br/>has auto_fix enabled?"}
    q1 -- "none" --> wr
    q1 -- "yes" --> q2{"has this constraint already<br/>fixed this entity?"}
    q2 -- "yes: a cycle" --> wr
    q2 -- "no" --> ap["apply its strategy"]
    ap -- "next round, 10 at most" --> ev
    wr["write the changed fields and<br/>new children into the scene file"] --> rb["read the file back<br/>and check it again"]
    rb --> done(["exit 0, or 1 if an error remains<br/>or a fix did not reach the file"])
    class start you
    class ev,ap,rb kernel
    class wr file
```

<p class="diagram-key"><span class="you">what you run</span><span class="kernel">the kernel</span><span class="file">the scene file</span></p>

## CLI Usage

```bash
# Check a scene for violations
flint validate levels/tavern.scene.toml

# JSON output for parsing
flint validate levels/tavern.scene.toml --format json

# Preview what auto-fix would change
flint validate levels/tavern.scene.toml --fix --dry-run

# Apply auto-fixes
flint validate levels/tavern.scene.toml --fix

# Specify a schemas directory
flint validate levels/tavern.scene.toml --schemas schemas

# A field no schema declares is an error, not a warning
flint validate levels/tavern.scene.toml --strict
```

`flint validate` checks two things: the scene against its schemas (an unknown archetype, component or field, a value of the wrong type, an entity reference to nothing; see [Scene Diagnostics](schemas.md#scene-diagnostics)), then the constraints. The scene is loaded and checked whether or not any constraint file exists, so a scene that does not load fails in a project with no constraints at all. The exit code is 0 if neither finds an error, 1 if either does. Warnings do not affect the exit code. `--format` is `text` or `json` (anything else is refused). With `--format json` the document has both lists (`diagnostics` and `violations`), and `valid`, `errors` and `warnings` count both.

`--fix` and `--dry-run` follow the same rule: the exit code says whether the scene file, as the command left it, still has an error. `--fix` reads the file back after writing it and judges that, not the world the fixes were made in: its diagnostics, its violations and the count of those that remain are the written file's, so a value a fix put back in range is no longer an `out-of-range` error, and a fix the file couldn't take is still a violation. `--fix` exits 1 if an error-level violation remains that no fix covered, and also if any fix didn't reach the file, whatever its constraint's severity: it ends on a line saying how many and for which entities (`1 of 2 fix(es) not written to porches.scene.toml, which still has what they fixed: porch_back_bulb`). `--dry-run` writes nothing, so it exits as `flint validate` alone would. With `--format json` they print the same document with a `fix` object added (`dry_run`, `iterations`, `actions` with `constraint` / `entity` / `strategy` / `description`, `remaining_violations`, `cycle_detected`, `saved`, `not_written`, `dropped` (the actions the file doesn't hold, in the same shape), `diff`), and `violations` are those of the file as the run left it.

`flint validate` does not look for the files a scene names. [`flint check`](../cli-reference/overview.md#the-check-command) does, for one scene or for the whole project, and runs the constraints as well.

`--fix` writes only what its fixes changed: a field set in place (its comment kept), a field taken out, a new child entity appended at the end of the file. The rest of the file is left as written, its `[scene]` name, `[camera]`, `[environment]`, `[post_process]`, `[living]`, `[wooze]`, prefabs, comments and key order included. A fix to an entity a prefab instance expands into goes into that instance's overrides, `[prefabs.<instance>.overrides.<entity>.<component>]`, as the viewer's save writes it, and the template is left alone. What overrides can't say is printed as `not written`, and fails the run: a changed archetype or parent, a whole component, a field the template sets taken away, a change to an entity no instance makes, and one to an entity two instances' prefixes could both make (`porch_back_bulb` under prefixes `porch` and `porch_back`). `--output-diff` prints the line diff of the file itself.

## Real Example

From `schemas/examples/constraints/basics.toml`, the three rules that come with the [examples' room-builder layer](schemas.md#the-examples-layer). The engine's own set, `schemas/`, ships no constraints: a game writes its own.

```toml
[[constraint]]
name = "doors_have_transform"
description = "Every door must have a transform component"
query = "entities where archetype == 'door'"
severity = "error"
message = "Door '{name}' is missing a transform component"

[constraint.kind]
type = "required_component"
archetype = "door"
component = "transform"

[[constraint]]
name = "rooms_have_bounds"
description = "Every room must have a bounds component"
query = "entities where archetype == 'room'"
severity = "error"
message = "Room '{name}' is missing a bounds component"

[constraint.kind]
type = "required_component"
archetype = "room"
component = "bounds"

[[constraint]]
name = "door_angle_range"
description = "Door open angle must be between 0 and 180 degrees"
query = "entities where archetype == 'door'"
severity = "warning"
message = "Door '{name}' has an open_angle outside the valid range"

[constraint.kind]
type = "value_range"
field = "door.open_angle"
min = 0.0
max = 180.0
```

## Further Reading

- [Writing Constraints](../guides/writing-constraints.md) --- practical guide to authoring rules
- [Queries](queries.md) --- the query language used in constraint selectors
- [File Formats](../formats/overview.md) --- constraint file format reference
