# Entities and ECS

> **Package:** `engine`, the kernel: every game has it ([Packages](packages.md)).

Flint uses an Entity-Component-System (ECS) architecture, with a world of its own (`flint-ecs`). This page explains how entities, components, and IDs work in Flint. Every other concept page uses these words, so read it before you write a scene or a script.

## What Is ECS?

In an ECS architecture:
- **Entities** are unique identifiers (not objects with methods)
- **Components** are pure data attached to entities
- **Systems** are logic that operates on entities with specific component combinations

Flint's twist: components are **dynamic**. Instead of being Rust structs compiled into the engine, they're defined at runtime as TOML schema files and stored as `toml::Value`. This means you can define new component types without recompiling the engine.

## Entity IDs

Every entity gets a stable `EntityId` --- a 64-bit integer that:
- Is unique within a world, and never reused by it (each world counts its own ids up from 1)
- Is deterministic: a scene spawns its entities in name order, so the same scene gives the same names the same ids every load, in this process or the next
- Is never reused across a scene transition or an editor's reload either: the next world's ids start past the last one's, so an id a script kept names nothing in the new scene

The world keys everything by `EntityId`: an entity's record (its name and components), its parent and its children. A name finds its id, and an id its name, in one map access.

The picture is a world loaded from a scene of three entities, where `front_door` and `kitchen` name `main_hall` as their parent, each entity writes a `transform` and each room its `bounds`. The ids are the names' ranks: `front_door` is 1, `kitchen` 2 and `main_hall` 3. Beside the records the world keeps a map from each name to its id and an index from each component to the ids that carry it, both kept in step as entities change.

```mermaid
flowchart TB
    subgraph world["one FlintWorld"]
        direction TB
        hall["id 3: main_hall<br/>archetype room<br/>transform, bounds"]
        door["id 1: front_door<br/>archetype door<br/>transform, door, audio_trigger"]
        kit["id 2: kitchen<br/>archetype room<br/>transform, bounds"]
        hall -- "parent of" --> door
        hall -- "parent of" --> kit
        nm["the name map<br/>front_door 1<br/>kitchen 2<br/>main_hall 3"]
        ci["the component index<br/>audio_trigger: 1<br/>bounds: 2, 3<br/>door: 1<br/>transform: 1, 2, 3"]
    end
    class hall,door,kit,nm,ci kernel
```

```rust
// From flint-core
pub struct EntityId(pub u64);
```

Ids are a world's to hand out (`world.spawn(name)`); there is no way to make one on its own. An entity spawned with a given id (`spawn_with_id`) moves the world's counter past it, so the next spawn can't collide.

The ids are the names' ranks, so adding or renaming an entity moves the ids after it. Something that should stay the same while the scene is edited, such as a seed, comes from the entity's name.

### Order

Everything that walks the world does it in a fixed order, the same every run: the entities with a component (`entities_with_component`) by id, which for a loaded scene is name order; all entities, their names and an entity's children by name. Physics creates its bodies in that order, so a pile of dynamic bodies settles the same way every time a scene is loaded ([`flint-examples/physics_pile.scene.toml`](https://github.com/chrischaps/flint-examples/blob/main/physics_pile.scene.toml)).

## Named Entities

While entity IDs are the internal identifier, entities in Flint are also **named**. The name is the key in the scene file:

```toml
[entities.front_door]     # "front_door" is the name
archetype = "door"
```

The `door` and `room` archetypes on this page come from the [examples' layer](schemas.md#the-examples-layer), `schemas/examples/`, not from the engine's own set. A game has them only if its `flint.toml` lists that folder.

Names must be unique within a scene. They're used in:
- CLI commands: `--name "front_door"`
- Parent references: `parent = "main_hall"`
- Query results
- Constraint violation messages

## Components as Dynamic Data

In most ECS implementations, components are Rust structs:

```rust
// NOT how Flint works
struct Transform { position: Vec3, rotation: Vec3 }
```

In Flint, components are `toml::Value` maps, defined by schema files:

```toml
# schemas/components/transform.toml (rotation_quat and shear left out)
[component.transform]
description = "Spatial transform for positioning entities"

[component.transform.fields]
position = { type = "vec3", default = [0, 0, 0] }
rotation = { type = "vec3", default = [0, 0, 0], description = "Euler angles in degrees" }
scale = { type = "vec3", default = [1, 1, 1] }
```

This design trades some type safety and performance for flexibility --- archetypes and components can be defined, modified, and extended without touching Rust code.

## Parent-Child Relationships

Entities can form hierarchies. A child entity references its parent by name:

```toml
[entities.kitchen]
archetype = "room"
parent = "main_hall"
```

The ECS layer tracks these relationships, enabling:
- Hierarchical transforms (child positions are relative to parent). A parent with no `transform` is a bare group: it moves nothing, and its children are placed relative to the nearest ancestors above it that have one
- Tree queries ("find all children of main_hall")
- Cascading operations: despawning an entity removes all its descendants with it (a child's position is relative to its parent, so left behind it would jump). To keep a child, give it another parent first. `flint entity delete` refuses an entity with children unless given `--recursive`

## Archetypes

An archetype is a named bundle of components that defines an entity "type":

```toml
# schemas/examples/archetypes/door.toml (the examples' layer)
[archetype.door]
description = "A door entity"
components = ["transform", "door", "audio_trigger"]

[archetype.door.defaults.door]
style = "hinged"
locked = false

[archetype.door.defaults.audio_trigger]
on_interact = "door_open.ogg"
```

An entity's components are filled in when its scene loads, from three places in a fixed order: the archetype's defaults go in first, then the authored fields are merged over them field by field, then any component-schema `default` fills a field the author left out (see [Scenes](scenes.md#loading-and-saving)). `flint entity create --archetype door` writes only the archetype and the `--props` you give, so the entity it makes is filled in the same way.

The picture follows `vault_door`, created by the command in the next section with a `transform` position and `door.locked = true`:

```mermaid
flowchart TB
    a["first, the door archetype's defaults<br/>door: style hinged, locked false<br/>audio_trigger: on_interact door_open.ogg"] --> m["merged field by field<br/>the scene's value wins"]
    b["second, the scene's own tables<br/>door: locked true<br/>transform: position 0, 0, 0"] --> m
    m --> m2["fields still missing<br/>take the schema's default"]
    c["third, the component schemas' defaults<br/>door: open_angle 90<br/>transform: rotation 0, 0, 0 and scale 1, 1, 1"] --> m2
    m2 --> e(["vault_door in the world<br/>door: style hinged, locked true, open_angle 90<br/>audio_trigger: on_interact door_open.ogg<br/>transform: position, rotation, scale"])
    class a,b,c file
    class m,m2 kernel
```

<p class="diagram-key"><span class="file">from a file</span><span class="kernel">the scene loader</span></p>

An archetype adds only the components it has `defaults` for. Its `components` list names what an entity of that kind is meant to carry, and nothing adds a listed component with no defaults: a door written without a `transform` has none. A [constraint](constraints.md) such as the examples' `doors_have_transform` is what holds a scene to the list.

Archetypes are not rigid types --- an entity can have components beyond what its archetype specifies.

## Working with Entities via CLI

```bash
# Create an entity
flint entity create --archetype door --name "vault_door" \
    --scene levels/dungeon.scene.toml \
    --props '{"transform":{"position":[0,0,0]},"door":{"locked":true}}'

# Delete an entity (refused while it has children)
flint entity delete vault_door --scene levels/dungeon.scene.toml

# Delete an entity and everything under it
flint entity delete vault_room --recursive --scene levels/dungeon.scene.toml

# List entities in a scene
flint query "entities" --scene levels/dungeon.scene.toml

# Filter by archetype
flint query "entities where archetype == 'door'" --scene levels/dungeon.scene.toml
```

`create` and `delete` change one table in the file and leave every other line as it was, comments, order and `[prefabs]` included, so `git diff` shows only the entity added or removed. `create` writes the archetype, the parent and the `--props` you gave; the archetype's defaults are filled in when the scene loads, as for an entity written by hand. Both commands load the edited text before writing it, so an edit that would break the scene (a parent that isn't there, a field of the wrong type for its schema) is refused and the file is left alone. An entity made by a prefab instance has no table of its own: delete the `[prefabs.<instance>]` entry instead.

## Further Reading

- [Schemas](schemas.md) --- how components and archetypes are defined
- [Scenes](scenes.md) --- how entities are serialized to TOML
- [Queries](queries.md) --- how to filter and inspect entities
