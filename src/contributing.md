# Contributing

This page says where a change goes and what it must pass. The engine, its examples and this book are three repositories, and a change often touches two of them, so the first question is always "which folder?".

## Where a change goes

```mermaid
flowchart TB
    q{"What are you changing?"}
    q -- "kernel code" --> k["Flint: crates/"]
    q -- "a package's code,<br/>schemas or goldens" --> p["Flint: packages/NAME/"]
    q -- "a package's page<br/>in the book" --> pd["Flint: packages/NAME/docs/"]
    q -- "any other page<br/>of the book" --> b["flint-book: src/"]
    q -- "an example scene" --> e["flint-examples"]
    k --> cl{"Can a game<br/>notice it?"}
    p --> cl
    cl -- "yes" --> frag["add a changelog fragment"]
    cl -- "it changes what<br/>the book describes" --> comp["and a companion PR in flint-book"]
    class k kernel
    class p,pd pkg
    class b,e,frag,comp file
```

| Repository | Holds | Cloned at |
|---|---|---|
| [chrischaps/Flint](https://github.com/chrischaps/Flint) | The engine: the kernel in `crates/`, each package in `packages/<name>/` with its own crates, schemas, tests and book pages; the scripts and checks; the ADRs | anywhere |
| [chrischaps/flint-book](https://github.com/chrischaps/flint-book) | This book: the kernel's pages and images, the table of contents, the theme | `docs/book` inside a Flint checkout |
| [chrischaps/flint-examples](https://github.com/chrischaps/flint-examples) | The curated example scenes and their assets | `flint-examples` inside a Flint checkout |

Flint ignores both clone folders, and every tool that reads the book or the examples looks for them at those paths.

## Development Setup

```bash
git clone https://github.com/chrischaps/Flint.git
cd Flint
cargo build
cargo test
cargo clippy
cargo fmt --all
bash scripts/ci.sh        # what a PR must pass, in seconds
bash scripts/ci.sh --full # plus what CI's clippy, wasm and package jobs run
```

`scripts/ci.sh` is the local gate. It checks formatting, that every cited ADR has a record, the generated clippy and Cargo blocks, the package dependency rule, the tree's size budget, the root `CLAUDE.md`'s budget, and the docs checks that need no binary. CI runs the same and adds clippy, the unit tests (`cargo test --lib` over the default members), the wasm and headless builds, the package matrix, and the GPU tests (the render goldens among them).

Release builds are strongly recommended for `render`, `play` and the full test suite. Debug builds of `flint-cli` need the 8 MB main-thread stack that `.cargo/config.toml` links on Windows.

## Landing a change

1. **Find or file the issue.** Agents working this repository claim an issue before starting, with `scripts/issue.sh claim <n>`, because several work it at once. The root `CLAUDE.md` has the rules.
2. **Make the change where it belongs** (the diagram above). A new component, script module or command is listed in a package's manifest, `packages/<name>/package.toml`, and a test holds every one to exactly one manifest.
3. **Check it.** `flint check` for a project, `flint render` after anything that changes a picture, `flint playtest` after anything that changes play, `cargo test -p <crate>` for the crate.
4. **Write the changelog fragment** if a game can notice the change (below).
5. **Update the docs in the same change**: the nearest scoped `CLAUDE.md` for agents, the package's page for a package, a companion flint-book PR for a kernel page.
6. **Run `bash scripts/ci.sh`**, then open the pull request. `scripts/issue.sh land <n>` does both for a claimed issue.

## Code Style

- Run `cargo fmt --all` before committing. CI's `rustfmt` job and `scripts/issue.sh land` both refuse an unformatted file
- Run `cargo clippy`. A read past the file layer (`std::fs` in a runtime crate rather than `flint_core::vfs`) and `toml::Value::as_float` are denied, each with the reason in the root `clippy.toml`
- Each crate has its own error type using `thiserror`
- Tests live alongside the code they test (`#[cfg(test)]` modules)
- Prefer explicit over clever; readability over brevity
- No kernel crate names a package. If the kernel needs something from one, the package registers it on `flint-package` ([Packages](concepts/packages.md#a-package-is-a-folder))

## The Changelog

Games carry the engine as a squashed subtree, so the changelog is how they learn what an update changed. A change a game can notice (a scene or schema key, a script function, a CLI flag, a file format, a Cargo feature, a change in look or behaviour) gets an entry, and each pull request writes its own file:

```bash
bash scripts/changelog.sh new 123 look-takes-a-path                  # the kernel's: changelog.d/123-look-takes-a-path.md
bash scripts/changelog.sh new 123 grove-glide --package living       # only a game that lists `living` can notice it
```

1. **Write the fragment.** A `### <title> (#123)` line naming the key, function or flag as a game author types it, then **What changed.** and **What to do.**, about 150 words in all. The line after the title names the entry's package (`**Package.** engine` for the kernel).
2. **Never edit `CHANGELOG.md` or `changelog/`.** Two pull requests never write the same fragment file, so entries never conflict.
3. **The merge files it.** The `Changelog` workflow moves the entry into `changelog/YYYY-MM.md` under the merge's date and its package, and deletes the fragment.
4. **A game reads it** with `bash scripts/changelog.sh since <YYYY-MM-DD>`, which prints the entries for the packages that game lists.

CI's `changelog` job fails a PR that touches `schemas/`, the script API or the scene format with no fragment. If no game can notice the change, a commit-message line waives it:

```
Changelog: none (reason)
```

## The Book

The book is held to the engine by checks rather than by memory, and some of its pages are generated.

```mermaid
flowchart LR
    subgraph flint["Flint"]
        code["the code:<br/>script API declarations,<br/>FLINT_* switches, Cargo.toml files"]
        pkgdocs["packages/NAME/docs/<br/>a package's pages and images"]
    end
    subgraph book["flint-book (cloned at docs/book)"]
        gen["generated pages:<br/>the script API reference,<br/>environment switches, the crate table"]
        hand["hand-written pages<br/>and SUMMARY.md"]
        copies["copies of the packages' pages<br/>(ignored by git)"]
    end
    code -- "flint script api --book<br/>flint env --book<br/>flint-arch-analyzer --book" --> gen
    pkgdocs -- "scripts/book-collect.py" --> copies
    gen --> build["mdbook build"]
    hand --> build
    copies --> build
    build -- "publish.sh, by hand" --> site(["docs.chaps.dev/flint"])
    check["scripts/docs-check.py<br/>every flag, style, image, crate and package<br/>a page names, against a built flint"] -. "checks" .-> hand
    check -. "checks" .-> pkgdocs
    class code kernel
    class pkgdocs pkg
    class gen,hand,copies file
    class build,check host
```

The working loop, from a Flint checkout with the book cloned at `docs/book`:

```bash
git clone https://github.com/chrischaps/flint-book docs/book   # once
python scripts/book-collect.py            # copy the packages' pages in
mdbook build docs/book                    # must be clean
python scripts/docs-check.py              # flags, styles, images, crates, packages: against target/debug/flint
cargo run --bin flint -- script api --check-book   # the script API tables, and no call to a function that isn't there
```

Rules that keep it true:

- **A page says what the code does**, checked against the code. Nothing checks what the prose claims a flag *does*, so that part is on the writer.
- **Never edit a generated part by hand.** Change the declaration in Flint, then regenerate: `flint script api --book`, `flint env --book`, `flint-arch-analyzer --book`.
- **A package's page is edited in its package's folder**, in the same pull request as its code. A new one also needs its link in `SUMMARY.md` here.
- **Images are renders**, made with `flint render` and saved in kebab-case under `src/images/`, so anyone can make them again.
- **Diagrams are Mermaid**, written in the page as a `mermaid` code block. Each node's role is a class (`kernel`, `pkg`, `host`, `file`, `gpu`, `you`) that the theme colours. A diagram shows an order or a shape the prose around it also states in words, so a reader without the picture loses nothing. The book's `CLAUDE.md` has the conventions.
- **The book's CI runs nightly** against Flint's `main`, so a change the book hasn't followed turns it red by the next morning.

## Running the Examples

The curated scenes are their own repository, [flint-examples](https://github.com/chrischaps/flint-examples), each listed in its [`index.toml`](https://github.com/chrischaps/flint-examples/blob/main/index.toml) with a topic and a one-line purpose. Clone it into the checkout ([Getting the Examples](getting-started/installation.md#getting-the-examples)):

```bash
git clone https://github.com/chrischaps/flint-examples
cargo run --bin flint -- examples --dir flint-examples                  # every example, by topic
cargo run --bin flint -- examples --dir flint-examples --topic stylize   # one topic
cargo run --bin flint -- examples --dir flint-examples --check           # what its CI runs: indexed and valid
```

A new example needs an entry in the index, and is a pull request to flint-examples. An entry whose scene needs a package beyond the kernel says so, `packages = ["living"]`: a `flint` built without it passes over that example in `--check`, by name (`SKIP grove.scene.toml: needs the living package, ...`), rather than failing it. The examples are free to change: the render goldens load frozen copies under `tests/fixtures/scenes/`, never an example, so improving one never means re-blessing a golden. A scene only a test needs goes in `tests/fixtures/scenes/`, with every file it loads.

An engine feature that comes with an example bench is two pull requests: the engine's first, with its tests on fixtures, then flint-examples', which takes the merged engine (`git subtree pull --prefix=engine flint-engine main --squash`) and adds the bench. Until the second lands, the engine PR can name the bench only as a link to its branch.

```bash
# Scene viewer with hot-reload
cargo run --bin flint -- edit flint-examples/phase4_runtime.scene.toml --watch

# First-person walkable scene
cargo run --bin flint -- play flint-examples/phase4_runtime.scene.toml

# Headless snapshot (the primary validation tool for agents)
cargo run --release --bin flint -- render flint-examples/showcase_tavern.scene.toml -o tavern.png
```

## Where Help Is Welcome

- **Bug reports**: file issues on GitHub
- **Documentation**: a page that is wrong, unclear or missing a picture
- **Test coverage**: unit tests beside the code, and playtests for example scenes
- **Schemas and constraint kinds**: new components, archetypes and validation rules
- **Rendering**: post-processing effects, LOD, debug views, new styles as packages
- **Physics, audio, animation**: collider shapes, reverb zones, blend trees and state machines
- **Scripting**: new script functions, script debugging and profiling tools
- **Procedural generators**: new `flint-procgen` generators. The crate's [CONTRIBUTING guide](https://github.com/chrischaps/Flint/blob/main/packages/procgen/crates/flint-procgen/CONTRIBUTING.md) builds one from scratch, schema and tests included
- **AI generation**: new provider integrations, style validation
- **A package of your own**: the Package API is public, and a game can carry packages in its own repository ([A game's own packages](guides/building-a-game-project.md#a-games-own-packages))

## Architecture

The project is a 56-member Cargo workspace: 19 crates under `crates/`, the kernel; 36 in their packages' folders, `packages/<name>/crates/`; and the `tools/arch-analyzer` static analyzer. The [Architecture Overview](architecture/overview.md) is the map, [A Frame, Start to Finish](architecture/frame.md) is the order things run in, and the [Crate Dependency Graph](architecture/crate-graph.md) has every edge. Design decisions are recorded as numbered Architecture Decision Records in [`docs/adr/`](https://github.com/chrischaps/Flint/tree/main/docs/adr). Key principles:

- Dependencies flow in one direction, from the binaries at the top to `flint-core` at the bottom
- Components are dynamic `toml::Value`, not Rust types: schemas are runtime data
- The kernel names no package, and a package joins the engine only through `flint-package`
- Two binaries, one engine: `flint-cli` embeds `flint-player`
- Every runtime read goes through `flint_core::vfs`, so the same code runs from a folder and from a web bundle
