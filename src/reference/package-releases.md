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

No package has a release tag yet.
