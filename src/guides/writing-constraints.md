# Writing Constraints

This guide walks through authoring constraint rules for your Flint project. Constraints are declarative TOML rules that define what a valid scene looks like, checked by `flint validate`.

## Anatomy of a Constraint File

Constraint files live in `schemas/constraints/` and contain one or more `[[constraint]]` entries:

```toml
[[constraint]]
name = "unique_identifier"
description = "Human-readable explanation"
query = "entities where <condition>"
severity = "error"
message = "Violation message for '{name}'"

[constraint.kind]
type = "<kind>"
# kind-specific fields...
```

- **name** --- unique identifier, used in logs and JSON output
- **description** --- what the rule checks (for documentation)
- **query** --- which entities this constraint applies to: one resource and at most one condition (`entities where archetype == 'door'`). There is no `and` or `or`; a query that does not parse is an error naming the constraint, not a rule that is skipped
- **severity** --- `"error"` fails validation, `"warning"` is advisory
- **message** --- shown when violated. `{name}` is replaced with the entity name

## Choosing the Right Kind

### `required_component` --- "Entity X must have component Y"

The most common kind. Use when an archetype needs a specific component:

```toml
[[constraint]]
name = "doors_have_transform"
description = "Every door must have a transform"
query = "entities where archetype == 'door'"
severity = "error"
message = "Door '{name}' is missing a transform component"

[constraint.kind]
type = "required_component"
archetype = "door"
component = "transform"
```

### `value_range` --- "Field X must be between A and B"

Validates that a numeric field is within bounds:

```toml
[[constraint]]
name = "door_angle_range"
description = "Door open angle must be between 0 and 180"
query = "entities where archetype == 'door'"
severity = "warning"
message = "Door '{name}' has an invalid open_angle"

[constraint.kind]
type = "value_range"
field = "door.open_angle"
min = 0.0
max = 180.0
```

### `required_child` --- "Entity X must have a child of archetype Y"

Enforces parent-child relationships:

```toml
[[constraint]]
name = "rooms_have_door"
description = "Every room needs at least one exit"
query = "entities where archetype == 'room'"
severity = "error"
message = "Room '{name}' has no door"

[constraint.kind]
type = "required_child"
archetype = "room"
child_archetype = "door"
```

### `reference_valid` --- "This reference field must point to an existing entity"

Checks referential integrity:

```toml
[[constraint]]
name = "door_target_exists"
description = "Door target room must exist"
query = "entities where archetype == 'door'"
severity = "error"
message = "Door '{name}' references a non-existent target"

[constraint.kind]
type = "reference_valid"
field = "door.target_room"
```

### `query_rule` --- "A second query must select something for each entity"

The most flexible kind, for arbitrary rules. The constraint's `query` picks the entities it applies to, and `rule` is a second query that must select at least one entity for each of them:

```toml
[[constraint]]
name = "doors_need_a_player"
description = "A scene with a door must have a player"
query = "entities where archetype == 'door'"
severity = "error"
message = "Door '{name}' is in a scene with no player"

[constraint.kind]
type = "query_rule"
rule = "entities where archetype == 'player'"
```

## Auto-Fix Strategies

Add a `[constraint.auto_fix]` section to enable automatic repair:

```toml
[[constraint]]
name = "door_angle_in_range"
query = "entities where archetype == 'door'"
severity = "warning"
message = "Door '{name}' has an invalid open_angle"

[constraint.kind]
type = "value_range"
field = "door.open_angle"
min = 0.0
max = 180.0

[constraint.auto_fix]
enabled = true
strategy = "set_default"
field = "door.open_angle"
value = 90.0
```

Available strategies:
- **set_default** --- set `field` (`component.field`) to `value`
- **add_child** --- create a child entity of `archetype`, with optional `defaults`
- **remove_invalid** --- remove the out-of-range field of a `value_range` violation
- **assign_from_parent** --- copy `source_field` of the parent entity into `field`

## Testing Constraints

Always test with `--dry-run` first to preview changes:

```bash
# See what violations exist
flint validate levels/tavern.scene.toml

# Preview auto-fix changes without applying
flint validate levels/tavern.scene.toml --fix --dry-run

# Apply fixes
flint validate levels/tavern.scene.toml --fix
```

JSON output gives machine-readable results for CI:

```bash
flint validate levels/tavern.scene.toml --format json
```

## Organizing Constraint Files

Group related constraints into files by topic:

```
schemas/constraints/
├── basics.toml          # Fundamental rules (transform required, etc.)
├── physics.toml         # Physics constraints (collider sizes, mass ranges)
├── audio.toml           # Audio constraints (volume ranges, spatial settings)
└── gameplay.toml        # Game-specific rules (one player, door connectivity)
```

All `.toml` files in the `constraints/` folder of every schema directory the project names are loaded automatically. The engine's own `schemas/` has none; the three rules about rooms and doors live with the [examples' layer](../concepts/schemas.md#the-examples-layer), `schemas/examples/constraints/basics.toml`.

## Cascade Detection

When auto-fix modifies one entity, it might cause a different constraint to fail. Flint handles this by running fix-validate cycles. If a cycle is detected (the same violation keeps appearing), the fixer stops and reports the issue.

## Further Reading

- [Constraints](../concepts/constraints.md) --- constraint system reference
- [Queries](../concepts/queries.md) --- query syntax used in constraint selectors
- [File Formats](../formats/overview.md) --- constraint TOML format
