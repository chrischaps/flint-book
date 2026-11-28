# The Flint Book

The guide to [Flint](https://github.com/chrischaps/Flint), the CLI-first,
AI-agent-optimized 3D game engine: its concepts, guides, formats, CLI and
script API. Published at **[docs.chaps.dev/flint](https://docs.chaps.dev/flint)**.

It is written in [mdBook](https://rust-lang.github.io/mdBook/), and it was
`docs/book` in the engine's repository until Flint #1753 moved it here, with
its history, so a game's `engine/` stops carrying 65 MB of pages and images.

## Working on it

The book is only half of itself on its own: a package's pages live with the
package's code, in Flint's `packages/<name>/docs/`, and the script API
reference, the environment page and the crate table are generated from
Flint's source. So it is worked on from inside a Flint checkout, cloned at
`docs/book`, where every Flint tool looks for it:

```bash
git clone https://github.com/chrischaps/Flint
cd Flint
git clone https://github.com/chrischaps/flint-book docs/book   # gitignored there

python scripts/book-collect.py               # copy the packages' pages in
mdbook build docs/book                       # the book, in docs/book/book/
bash docs/book/publish.sh --skip-rustdoc --serve   # preview at localhost:3000
```

`CLAUDE.md` has the rest: what is generated, what checks it, how it is
published.

## Checks

CI (`.github/workflows/check.yml`) checks the book out inside Flint's `main`
and runs the engine's own checks over it, on every push, every pull request
and nightly: the script API tables, the environment page, the crate table,
every flag, style and image a page names against the built `flint`, the
packages' pages collected and linked, and a clean `mdbook build`.
