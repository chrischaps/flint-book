#!/usr/bin/env bash
# ============================================================
#  Flint Documentation — Build & Publish
# ============================================================
#
#  Collects the packages' pages from Flint (scripts/book-collect.py,
#  Flint #1563), builds mdBook guide + rustdoc API reference, merges
#  them, copies the result to the docs.chaps.dev repo, and optionally
#  commits and pushes to publish.
#
#  It needs a Flint checkout, for the packages' pages and the rustdoc:
#  by default the one this book is cloned into (<flint>/docs/book, as
#  Flint's docs/CLAUDE.md sets it up), else the one --flint names.
#
#  Usage:
#    ./publish.sh                  # Build and deploy locally
#    ./publish.sh --publish        # Build, deploy, commit, push
#    ./publish.sh --skip-rustdoc   # Skip cargo doc (faster)
#    ./publish.sh --serve          # Build and serve locally
#    ./publish.sh --flint <dir>    # A Flint checkout elsewhere
#
#  The one implementation: build.ps1 and publish.bat call this
#  through Flint's scripts/sh.cmd (Flint #764).
#
# ============================================================

set -euo pipefail

SKIP_RUSTDOC=false
PUBLISH=false
SERVE=false
DOCS_REPO="${HOME}/dev/docs.chaps.dev"
BOOK_DIR="$(cd "$(dirname "$0")" && pwd)"
FLINT_ROOT="$(cd "${BOOK_DIR}/../.." && pwd)"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --skip-rustdoc) SKIP_RUSTDOC=true; shift ;;
        --publish)      PUBLISH=true; shift ;;
        --serve)        SERVE=true; shift ;;
        --docs-repo)    DOCS_REPO="$2"; shift 2 ;;
        --flint)        FLINT_ROOT="$(cd "$2" && pwd)"; shift 2 ;;
        *)              echo "Unknown option: $1"; exit 1 ;;
    esac
done

if [[ ! -f "${FLINT_ROOT}/scripts/book-collect.py" ]]; then
    echo "  No Flint checkout at ${FLINT_ROOT}: clone this book at <flint>/docs/book, or pass --flint <dir>"
    exit 1
fi
if [[ "$(cd "${FLINT_ROOT}/docs/book" 2>/dev/null && pwd)" != "$BOOK_DIR" ]]; then
    echo "  ${FLINT_ROOT}/docs/book is not this book: book-collect.py copies into <flint>/docs/book."
    echo "  Clone the book there (git clone https://github.com/chrischaps/flint-book docs/book)."
    exit 1
fi

BOOK_OUTPUT="${BOOK_DIR}/book"
RUSTDOC_HEADER="${BOOK_DIR}/rustdoc-header.html"
TARGET_DOC="${FLINT_ROOT}/target/doc"
DEPLOY_DIR="${DOCS_REPO}/flint"

echo ""
echo "=== Flint Documentation Build ==="
echo ""

# ----------------------------------------
# Step 1: Build mdBook
# ----------------------------------------
echo "[1/4] Building mdBook..."

if ! command -v mdbook &>/dev/null; then
    echo "  mdbook not found. Install with: cargo install mdbook"
    exit 1
fi

# A package's pages live in its folder in Flint (#1563): copy them into the
# book first, at the paths they have in it. Without this mdBook stops on the
# first page SUMMARY.md links that isn't there (book.toml: create-missing).
PY=python3
"$PY" --version >/dev/null 2>&1 || PY=python
"$PY" "${FLINT_ROOT}/scripts/book-collect.py" | sed 's/^/  /'

mdbook build "$BOOK_DIR"
echo "  mdBook built successfully."

# ----------------------------------------
# Step 2: Build rustdoc (optional)
# ----------------------------------------
if [[ "$SKIP_RUSTDOC" == false ]]; then
    echo "[2/4] Building rustdoc..."

    RUSTDOCFLAGS="--html-in-header ${RUSTDOC_HEADER}" \
        cargo doc --manifest-path "${FLINT_ROOT}/Cargo.toml" \
        --workspace --no-deps --exclude flint-android 2>&1 | sed 's/^/  /'

    echo "  rustdoc built successfully."
else
    echo "[2/4] Skipping rustdoc (--skip-rustdoc)"
fi

# ----------------------------------------
# Step 3: Merge outputs
# ----------------------------------------
echo "[3/4] Merging outputs..."

if [[ "$SKIP_RUSTDOC" == false ]]; then
    API_DIR="${BOOK_OUTPUT}/api"
    rm -rf "$API_DIR"
    cp -r "$TARGET_DOC" "$API_DIR"
    echo "  Copied rustdoc to book/api/"
else
    echo "  Skipped rustdoc merge"
fi

# ----------------------------------------
# Step 4: Deploy or serve
# ----------------------------------------
if [[ "$SERVE" == true ]]; then
    echo "[4/4] Serving locally..."
    echo "  Preview at http://localhost:3000"
    mdbook serve "$BOOK_DIR" --open
else
    echo "[4/4] Deploying to docs repo..."

    if [[ ! -d "$DOCS_REPO" ]]; then
        echo "  Docs repo not found at ${DOCS_REPO}"
        exit 1
    fi

    rm -rf "$DEPLOY_DIR"
    cp -r "$BOOK_OUTPUT" "$DEPLOY_DIR"
    echo "  Deployed to ${DEPLOY_DIR}"
fi

# ----------------------------------------
# Step 5: Publish (commit + push)
# ----------------------------------------
if [[ "$PUBLISH" == true && "$SERVE" == false ]]; then
    echo ""
    echo "=== Publishing to docs.chaps.dev ==="
    echo ""

    if [[ ! -d "${DOCS_REPO}/.git" ]]; then
        echo "  Docs repo not found at ${DOCS_REPO}"
        exit 1
    fi

    cd "$DOCS_REPO"
    git add -A

    if git diff --cached --quiet; then
        echo "  No changes to publish - docs are already up to date."
    else
        git commit -m "Update Flint docs"
        git push
        echo "  Docs published successfully."
    fi
elif [[ "$SERVE" == false ]]; then
    echo ""
    echo "=== Build complete ==="
    echo ""
    echo "  To publish, run again with --publish"
    echo "  Or manually: cd ${DOCS_REPO}, then git add/commit/push"
    echo ""
fi
