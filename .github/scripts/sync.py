#!/usr/bin/env python3
"""Land the book's side of merged Flint PRs on main, and keep its generated
parts in step with Flint's main.

Run by .github/workflows/sync.yml from a Flint checkout (the working
directory) with this repository at docs/book, and `flint` built. Every run
does all of it, whatever started it:

1. Regenerate what Flint writes (the script API reference and the chapters'
   script-api tables, the environment page, the crate table, the package
   releases, the book-collect block) and commit it if it changed.
2. Find the book branches to land: a merged Flint PR names its branch on a
   line of its body, `Book-branch: <name>`. A branch that still exists here
   and has no open PR is squashed onto main as one commit, its generated
   parts written again, and the book's checks run. A check it breaks that
   passed before it keeps it out.
3. Push main, then delete each landed branch.

A branch that conflicts outside the generated parts, or breaks a check,
gets a PR opened from it instead, and the run fails so its failure email
says so. The branch then waits for that PR: a later run leaves it alone.

Because each run finds every pending branch itself, a run GitHub drops from
the queue (only one waits per concurrency group) loses nothing.

    python3 docs/book/.github/scripts/sync.py [--dry-run] [--branch NAME ...]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

BOOK = Path("docs/book")
FLINT_REPO = "chrischaps/Flint"
BOOK_REPO = "chrischaps/flint-book"
BOOK_BRANCH_LINE = re.compile(r"^\s*Book-branch:\s*`?([A-Za-z0-9._/-]+)`?\s*$", re.M)

# Pages Flint writes whole: in a conflict, main's side is kept and written again
WHOLE_GENERATED = {
    "src/reference/script-api.md",
    "src/cli-reference/environment.md",
    "src/reference/package-releases.md",
}
# Regions Flint writes inside a page someone also writes by hand
REGIONS = [
    ("<!-- script-api:begin", "<!-- script-api:end"),
    ("<!-- crate-table:begin", "<!-- crate-table:end"),
    ("# book-collect:begin", "# book-collect:end"),
]

FLINT_BIN = os.environ.get("FLINT_BIN", "target/debug/flint")
PYTHON = os.environ.get("PYTHON", "python3")


def run(cmd, cwd=None, check=True, capture=True):
    p = subprocess.run(cmd, cwd=cwd, text=True, encoding="utf-8", errors="replace",
                       capture_output=capture)
    if check and p.returncode != 0:
        sys.exit(f"failed ({p.returncode}): {' '.join(cmd)}\n{p.stdout}\n{p.stderr}")
    return p


def git(*args, check=True):
    return run(["git", *args], cwd=BOOK, check=check)


def log(msg):
    print(msg, flush=True)


def summary(lines):
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    text = "\n".join(lines) + "\n"
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(text)
    log(text)


# --- Flint's generators and the book's checks ------------------------------

def regenerate():
    """Write every generated part from the Flint checkout. The script API
    generator also lists calls no function answers and exits non-zero for
    them, after writing: that is the checks' business, not this step's."""
    run([FLINT_BIN, "script", "api", "--book"], check=False)
    run([FLINT_BIN, "env", "--book"])
    run(["cargo", "run", "-q", "--locked", "-p", "flint-arch-analyzer", "--", "--book"])
    run([PYTHON, "scripts/package-releases.py", "--book"])
    run([PYTHON, "scripts/book-collect.py"])


CHECKS = {
    "book-collect": [PYTHON, "scripts/book-collect.py", "--check"],
    "script api": [FLINT_BIN, "script", "api", "--check-book"],
    "env": [FLINT_BIN, "env", "--check-book"],
    "package releases": [PYTHON, "scripts/package-releases.py", "--check-book"],
    "crate table": ["cargo", "run", "-q", "--locked", "-p", "flint-arch-analyzer", "--", "--check-book"],
    "docs-check": [PYTHON, "scripts/docs-check.py", "--flint", FLINT_BIN],
    "scene tables": ["cargo", "test", "-q", "-p", "flint-schema", "--test", "scene_tables", "--",
                     "--exact", "schemas_components_holds_only_components"],
    "mdbook": [os.environ.get("MDBOOK", "mdbook"), "build", str(BOOK)],
}


def failing_checks():
    """The checks that fail now: for each, the problems it reported, each
    line with its numbers made '#' so a line number or a count that moved
    doesn't read as a new problem."""
    failed = {}
    for name, cmd in CHECKS.items():
        p = run(cmd, check=False)
        if p.returncode != 0:
            lines = (p.stdout + p.stderr).strip().splitlines()
            failed[name] = {re.sub(r"\d+(\.\d+)?", "#", l.strip()): l for l in lines if l.strip()}
    return failed


def broken_by_branch(now, before):
    """What a branch broke: a check that passed before, or a problem that a
    check failing before didn't report (main already failing hides nothing)."""
    broken = {}
    for name, lines in now.items():
        new = [raw for key, raw in lines.items() if key not in before.get(name, {})]
        if name not in before or new:
            broken[name] = "\n".join((new or list(lines.values()))[-8:])
    return broken


# --- Finding the branches ---------------------------------------------------

def merged_flint_prs():
    """Flint's last 100 merged PRs that name a book branch, oldest merge first."""
    p = run(["gh", "pr", "list", "--repo", FLINT_REPO, "--state", "merged", "--limit", "100",
             "--json", "number,title,body,mergedAt"])
    named = []
    for pr in sorted(json.loads(p.stdout), key=lambda x: x["mergedAt"]):
        for branch in BOOK_BRANCH_LINE.findall(pr.get("body") or ""):
            named.append((branch, pr))
    return named


def remote_branches():
    out = git("for-each-ref", "--format=%(refname:strip=3)", "refs/remotes/origin").stdout
    return {b for b in out.split() if b not in ("HEAD", "main")}


def has_open_pr(branch):
    p = run(["gh", "pr", "list", "--repo", BOOK_REPO, "--head", branch, "--state", "open",
             "--json", "number"])
    return bool(json.loads(p.stdout))


# --- Squashing a branch onto main -------------------------------------------

def resolve_in_regions(path: Path) -> bool:
    """Keep main's side of each conflict inside a generated region. False when
    a conflict is anywhere else: that one needs a person."""
    text = path.read_text(encoding="utf-8")
    out, inside, state, ours = [], False, None, []
    for line in text.split("\n"):
        bare = line.rstrip("\r")  # a marker on a Windows checkout ends in \r
        if state is None:
            if bare.startswith("<<<<<<< "):
                if not inside:
                    return False
                state, ours = "ours", []
                continue
            for begin, end in REGIONS:
                if bare.startswith(begin):
                    inside = True
                elif bare.startswith(end):
                    inside = False
            out.append(line)
        elif state == "ours":
            if bare == "=======":
                state = "theirs"
            elif bare.startswith("|||||||"):
                state = "base"
            else:
                ours.append(line)
        elif state in ("base", "theirs"):
            if bare == "=======":
                state = "theirs"
            elif bare.startswith(">>>>>>> "):
                out += ours
                state = None
    if state is not None:
        return False
    path.write_text("\n".join(out), encoding="utf-8")
    return True


def squash(branch) -> str | None:
    """Squash origin/<branch> onto the work tree. None when it went on, else why not."""
    p = git("merge", "--squash", f"origin/{branch}", check=False)
    if p.returncode == 0:
        return None
    conflicted = git("diff", "--name-only", "--diff-filter=U").stdout.split()
    if not conflicted:
        return f"git merge --squash failed:\n{p.stdout}{p.stderr}"
    stuck = []
    for f in conflicted:
        if f in WHOLE_GENERATED:
            git("checkout", "--ours", "--", f)
        elif not resolve_in_regions(BOOK / f):
            stuck.append(f)
            continue
        git("add", "--", f)
    if stuck:
        return "conflicts outside the generated parts: " + ", ".join(stuck)
    return None


def reset_to_head():
    git("reset", "-q", "--hard", "HEAD")
    git("clean", "-q", "-fd")


def commit_message(branch, pr):
    """One commit for the branch: the Flint PR's title, and the branch's own
    subjects and co-authors."""
    tip = f"origin/{branch}"
    subjects = git("log", "--format=- %s", f"HEAD..{tip}").stdout.strip()
    bodies = git("log", "--format=%B", f"HEAD..{tip}").stdout
    trailers = sorted(set(re.findall(r"^Co-Authored-By: .+$", bodies, re.M | re.I)))
    if pr:
        title = f"{pr['title']} (Flint #{pr['number']})"
        why = f"Book branch `{branch}`, landed when {FLINT_REPO}#{pr['number']} merged."
    else:
        title = git("log", "-1", "--format=%s", tip).stdout.strip()
        why = f"Book branch `{branch}`, landed by hand."
    message = f"{title}\n\n{why}\n\n{subjects}\n"
    if trailers:
        message += "\n" + "\n".join(trailers) + "\n"
    return message


def commit_as(branch, message):
    """Commit what is staged, authored as the branch's last commit was."""
    author = git("log", "-1", "--format=%an <%ae>", f"origin/{branch}").stdout.strip()
    p = subprocess.run(["git", "commit", "-q", f"--author={author}", "-F", "-"], cwd=BOOK,
                       input=message, text=True, encoding="utf-8")
    if p.returncode != 0:
        sys.exit(f"git commit failed for {branch}")


def open_fallback_pr(branch, pr, reason, dry_run):
    ref = f"{FLINT_REPO}#{pr['number']}" if pr else "no Flint PR"
    body = (f"The sync couldn't land this book branch on main by itself ({ref}).\n\n"
            f"**Why:** {reason}\n\n"
            "Resolve it here and merge this PR: the generated parts are written again "
            "by the next sync run, so only the prose needs a hand.\n")
    title = f"Book branch {branch}" + (f" (Flint #{pr['number']})" if pr else "") + ": needs a hand"
    if dry_run:
        log(f"[dry run] would open a PR from {branch}: {title}")
        return
    run(["gh", "pr", "create", "--repo", BOOK_REPO, "--base", "main", "--head", branch,
         "--title", title, "--body", body])


# --- The run ----------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="do it all locally: no push, no PR, no delete")
    ap.add_argument("--branch", action="append", default=[],
                    help="also land this branch, named by no merged Flint PR (repeatable)")
    args = ap.parse_args()

    flint_sha = run(["git", "rev-parse", "--short=12", "HEAD"]).stdout.strip()
    git("config", "user.name", "github-actions[bot]")
    git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
    git("checkout", "-q", "main")
    git("reset", "-q", "--hard", "origin/main")

    report = [f"## Book sync against Flint `{flint_sha}`", ""]

    # 1. The generated parts, against Flint's main
    regenerate()
    git("add", "-A")
    if git("diff", "--cached", "--quiet", check=False).returncode != 0:
        git("commit", "-q", "-m", f"Generated parts: Flint {flint_sha}\n\n"
            "Written by the sync workflow from Flint's main: the script API reference and "
            "the chapters' script-api tables, the environment page, the crate table, the "
            "package releases and the book-collect block.")
        report.append(f"- Generated parts rewritten from Flint `{flint_sha}`")
    else:
        report.append("- Generated parts already match Flint's main")
    baseline = failing_checks()
    for name, tail in baseline.items():
        report.append(f"- Already failing on main, before any branch: **{name}**")

    # 2. The branches
    existing = remote_branches()
    todo, seen = [], set()
    for branch, pr in merged_flint_prs():
        if branch in existing and branch not in seen:
            todo.append((branch, pr))
            seen.add(branch)
    for branch in filter(None, args.branch):
        if branch in seen:
            continue
        if branch not in existing:
            sys.exit(f"no branch {branch} on origin")
        todo.append((branch, None))
        seen.add(branch)

    landed, stuck = [], []
    for branch, pr in todo:
        if has_open_pr(branch):
            report.append(f"- `{branch}`: has an open PR, left to it")
            continue
        why = squash(branch)
        if why is None:
            regenerate()
            git("add", "-A")
            if git("diff", "--cached", "--quiet", check=False).returncode == 0:
                report.append(f"- `{branch}`: already on main, nothing to add")
                landed.append(branch)
                continue
            broken = broken_by_branch(failing_checks(), baseline)
            if broken:
                why = "it breaks " + ", ".join(broken) + "\n\n" + "\n\n".join(
                    f"**{k}**\n```\n{v}\n```" for k, v in broken.items())
        if why is not None:
            reset_to_head()
            stuck.append(branch)
            open_fallback_pr(branch, pr, why, args.dry_run)
            report.append(f"- `{branch}`: **not landed**, a PR opened from it: {why.splitlines()[0]}")
            continue
        commit_as(branch, commit_message(branch, pr))
        landed.append(branch)
        report.append(f"- `{branch}`: landed" + (f" for Flint #{pr['number']}" if pr else ""))

    # 3. Push, then tidy
    ahead = git("rev-list", "--count", "origin/main..HEAD").stdout.strip()
    if ahead != "0":
        if args.dry_run:
            report.append(f"- [dry run] would push {ahead} commit(s) to main")
        else:
            if git("push", "origin", "HEAD:main", check=False).returncode != 0:
                summary(report + ["", "**main moved during the run; nothing was pushed. "
                                  "The next run (or a re-run) does it all again.**"])
                sys.exit(1)
            report.append(f"- Pushed {ahead} commit(s) to main")
    if landed:
        if args.dry_run:
            report.append("- [dry run] would delete " + ", ".join(landed))
        else:
            git("push", "-q", "origin", "--delete", *landed)
            report.append("- Deleted " + ", ".join(f"`{b}`" for b in landed))

    summary(report)
    if stuck:
        sys.exit(f"{len(stuck)} branch(es) need a hand: " + ", ".join(stuck))


if __name__ == "__main__":
    main()
