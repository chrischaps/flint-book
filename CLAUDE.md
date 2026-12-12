# CLAUDE.md

Guidance for agents working in this repository.

## What this is

The Flint book (mdBook), published at https://docs.chaps.dev/flint. It was
`docs/book` in Flint until Flint #1753 moved it here with its history. It is
**cloned at `docs/book` inside a Flint checkout** (Flint gitignores the
folder), and worked on from there: every Flint tool that reads or writes the
book looks for it at that path. Flint's `docs/CLAUDE.md` is the full account
of the book's checks; read it with this.

```bash
# from the Flint checkout this is cloned into
python scripts/book-collect.py                    # copy packages/*/docs/ into src/ first (Flint #1563)
mdbook build docs/book                            # must be clean before a commit; output in book/ (gitignored)
bash docs/book/publish.sh --skip-rustdoc --serve  # preview at http://localhost:3000 (drop --skip-rustdoc for the API docs)
bash docs/book/publish.sh --publish               # mdBook + rustdoc into ~/dev/docs.chaps.dev/flint, committed and pushed
cargo run -p flint-arch-analyzer -- --book        # rewrite the crate table in architecture/crate-graph.md
cargo run --bin flint -- script api --book        # rewrite the script API reference and the chapters' script-api tables
cargo run --bin flint -- env --book               # rewrite cli-reference/environment.md
python scripts/docs-check.py                      # flags, styles, images, maps and packages every page names, against target/debug/flint
```

## Rules

- **Two homes, one book.** The kernel's pages and images are here, under
  `src/`. A package's pages are Flint's, in `packages/<name>/docs/<path>`,
  which is the book's `<path>`; `book-collect.py` copies them into `src/`
  and lists the copies in this repository's `.gitignore` between the
  `# book-collect:begin` / `end` lines (commit that block, never a copy).
  Edit a package's page in Flint, in the same PR as its code. `SUMMARY.md`
  here is the one table of contents: a new package page needs its link here
  too, on the Flint PR's book branch (below).
- **Generated parts are written by Flint, never by hand**: the script API
  reference and every `<!-- script-api:begin -->` region (`flint script api
  --book`), `cli-reference/environment.md` (`flint env --book`) and the
  table between the `crate-table` markers in `architecture/crate-graph.md`
  (`flint-arch-analyzer --book`), and `reference/package-releases.md` and
  the `.gitignore` block. Change the declaration in Flint: the sync (below)
  writes them again here when the PR merges. A branch's edits to them are
  thrown away.
- **A page says what the code does**, checked against the code, not memory.
  What isn't drift (a style a page makes up, a name that isn't a script
  call) goes in `docs-check-allow.txt` or `script-api-allow.txt`, by page,
  with a reason.
- **Renders** are made with `flint render` and saved in kebab-case under
  `src/images/` (a package's own under its `docs/images/` in Flint), as
  palette PNGs with no alpha channel (Flint's
  `tools/assets/pack_book_images.py`).
- **Diagrams are Mermaid**, a `mermaid` code block in the page (see
  "Diagrams" below). No preprocessor: `theme/js/flint-diagrams.js` draws
  them with the Mermaid build vendored beside it.
- **A link to Flint's tree** (an ADR, a script) is a GitHub URL,
  `https://github.com/chrischaps/Flint/blob/main/<path>`; a relative path
  out of the book resolves only in a checkout.
- **Publishing** pushes to the separate `docs.chaps.dev` repository. It is
  outward-facing: only on request. `publish.sh` is the one implementation;
  `build.ps1` and `publish.bat` hand their switches to it through Flint's
  `scripts/sh.cmd`.

## How a change lands

No PRs here. A change goes straight to `main`, one of two ways:

- **Following a Flint change** (most of them): write the prose on a branch
  of this repository, push it, and name it in the Flint PR's body on a line
  of its own, `Book-branch: <name>`. Open no PR for it. When the Flint PR
  merges, Flint's `book-sync.yml` dispatches `sync.yml` here, which runs
  `.github/scripts/sync.py`: it squashes the branch onto `main` as one
  commit titled after the Flint PR (authored as the branch's last commit),
  writes the generated parts again from Flint's `main`, runs every check
  `check.yml` runs, pushes, and deletes the branch. A Flint change that only
  moves the generated parts needs no branch: every sync writes them.
- **The book's own** (a typo, a new diagram, a render): commit to `main`
  and push, with `mdbook build` clean first.

A branch the sync can't land gets a PR opened from it and a failed run (the
failure email): a conflict outside the generated parts, or a check the
branch breaks. A check `main` already fails doesn't hold a branch back,
only a problem the branch adds. Resolve it in that PR and merge it; the
next sync writes the generated parts again. A branch with an open PR is
left to it.

The sync runs on each dispatch, nightly before `check.yml`, and by hand
(`gh workflow run sync.yml`, with `-f branch=<name>` to land a branch no
merged Flint PR names). It finds the branches itself, from Flint's last 100
merged PRs, so a dropped or missed run loses nothing. To try it locally,
from a Flint checkout with this clone at `docs/book` and `flint` built:
`python docs/book/.github/scripts/sync.py --dry-run` (`FLINT_BIN`, `PYTHON`
and `MDBOOK` name the tools, for Windows), which commits locally and pushes,
opens and deletes nothing. The sync's own pushes don't start `check.yml`
(GitHub starts no workflow from its token's push); it has run the same
checks first, and the nightly run holds `main` too.

## Diagrams

A diagram shows an order or a shape: what runs before what, what depends on
what, where a file goes. The three architecture pages (`overview.md`,
`frame.md`, `files-to-frame.md`) are the models to copy.

- **Check it against the code**, as any other claim. A diagram that is
  wrong is worse than none, and nothing in CI reads one.
- **The prose says it too.** Someone reading the Markdown (an agent, GitHub,
  a browser with scripts off) sees the diagram's source, so the sentences or
  the table beside it must carry the same facts, and node text is plain
  words a reader can follow in the source.
- **One idea a diagram**, about 5 to 15 nodes. Past that, split it or use a
  table. Lay it out `TB` unless it is a short chain: the page is narrow, and
  a wide diagram is shrunk to fit (a reader can click one that was shrunk to
  open it at full size, but most won't).
- **Roles are classes, never colours.** End the diagram with `class a,b
  kernel` lines. `theme/css/custom.css` colours them in every theme:
  `kernel` (the engine's own crates and work), `pkg` (a package's), `host`
  (a program that runs the engine), `file` (a file on disk or data from
  one), `gpu` (work on the GPU), `you` (the person or agent). No `style`,
  `classDef`, `fill:` or hex colour in a page.
- **Label text**: quote every label (`a["text"]`), break lines with
  `<br/>`, and use no other HTML, no backticks and no Markdown in a label
  (Mermaid runs at `securityLevel: strict`). Write `NAME` for a placeholder,
  since `<name>` reads as a tag. Don't make a label bold or larger with CSS:
  Mermaid sizes each box from the text as it measured it.
- **A key**, where a diagram uses more than one role:
  `<p class="diagram-key"><span class="kernel">the kernel</span><span
  class="pkg">a package</span></p>` on the line after the block.
- **Look at it.** `mdbook build docs/book`, serve `docs/book/book/` and open
  the page: a diagram that doesn't parse is shown as its source and named in
  the browser's console.
- A package's page (in Flint's `packages/<name>/docs/`) takes diagrams the
  same way. Flint's `scripts/docs-check.py` reads no command line out of a
  `mermaid` block.

## CI

`.github/workflows/check.yml` checks out Flint (`main`, or the `flint-ref`
a manual run names), puts this repository at `docs/book` in it, builds the
headless `flint` with every package and runs `book-collect.py --check`,
`flint script api --check-book`, `flint env --check-book`,
`flint-arch-analyzer --check-book`, `docs-check.py`, Flint's `scene_tables`
test and `mdbook build`. On every push and pull request, and nightly: a
change on Flint's `main` that a page no longer matches turns it red the next
morning, and the fix is a commit here (most such drift, the generated
parts, the sync fixes by itself). A book branch for a Flint PR that hasn't
merged is checked by running `check.yml` by hand on the branch, with
`flint-ref` set to the Flint PR's branch.
