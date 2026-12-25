#!/usr/bin/env python3
"""Verify the official gitlink and explicitly select TinyLID's licensed successor."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

IOS = Path(__file__).resolve().parents[1]
UPSTREAM = next(s for s in json.loads((IOS / "provenance/source-manifest.json").read_text())["sources"] if s["id"] == "telegram-ios")
PIN, = UPSTREAM["downstream_dependency_overrides"]
NOTICE = IOS / "notices/TinyLID-GPL-3.0.txt"

def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args], text=True).strip()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def verify_pair(repo):
    old, new = PIN["upstream_commit"], PIN["commit"]
    for commit, tree in ((old, PIN["upstream_tree"]), (new, PIN["tree"])):
        require(git(repo, "rev-parse", commit + "^{tree}") == tree, "TinyLID commit tree differs")
    changed = git(repo, "diff", "--name-only", old, new).splitlines()
    require(changed == PIN["changed_paths"], "Unexpected source changes")
    for path, key in (("include/tinylid.h", "unchanged_header_blob"), ("tinylid.bin.gz", "unchanged_model_blob")):
        require(git(repo, "rev-parse", old + ":" + path) == git(repo, "rev-parse", new + ":" + path) == PIN[key], "Unexpected C ABI or model change")
    for path, key in (("LICENSE", "notice_blob"), ("Cargo.toml", "manifest_blob")):
        require(git(repo, "rev-parse", new + ":" + path) == PIN[key], "License evidence differs")
    require(git_blob(NOTICE.read_bytes()) == PIN["notice_blob"], "Retained license differs")
    require('license = "GPL-3.0-or-later"' in git(repo, "show", new + ":Cargo.toml"), "Missing license declaration")
    print("PASS: licensed successor tree, exact changes, unchanged C header/model, and retained license")

def checkout_successor(repo):
    require(git(repo, "remote", "get-url", "origin") == PIN["url"], "Unexpected TinyLID source URL")
    require(not git(repo, "status", "--porcelain"), "TinyLID checkout is dirty")
    require(git(repo, "rev-parse", "HEAD") == PIN["upstream_commit"], "Expected original TinyLID gitlink before upgrade")
    git(repo, "fetch", "--no-tags", "--depth=1", "origin", PIN["commit"])
    verify_pair(repo)
    git(repo, "checkout", "--detach", PIN["commit"])
    require(git(repo, "rev-parse", "HEAD") == PIN["commit"] and not git(repo, "status", "--porcelain"), "TinyLID successor checkout failed")

def submodule_status(repo):
    return {line[42:].split(" ", 1)[0]: (line[0], line[1:41])
            for line in subprocess.check_output(["git", "-C", str(repo), "submodule", "status", "--recursive"], text=True).splitlines()}

def upgrade_full(repo):
    require(git(repo, "rev-parse", "HEAD") == UPSTREAM["commit"], "Wrong official Telegram checkout")
    require(git(repo, "ls-tree", "HEAD", "--", PIN["path"]) == f"160000 commit {PIN['upstream_commit']}\t{PIN['path']}", "Official gitlink differs")
    # Verify both direct and recursive materialized entries BEFORE replacing the
    # one dependency. Allow no external dirty or substituted gitlinks.
    before = submodule_status(repo)
    expected = {entry["path"]: (" ", entry["commit"]) for entry in UPSTREAM["direct_gitlinks"]}
    require(before == expected, "Original recursive checkout must exactly match all upstream gitlinks")
    checkout_successor(repo / PIN["path"])
    after = dict(expected)
    after[PIN["path"]] = ("+", PIN["commit"])
    require(submodule_status(repo) == after, "Unexpected recursive gitlink changes")
    print("PASS: only the documented TinyLID dependency changed; official Telegram HEAD unchanged")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["upgrade-full", "test-checkout"])
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    path = args.directory.resolve()
    require( IOS.parent not in (path, *path.parents) and path not in IOS.parent.parents, "Choose disposable checkout outside the port repository")
    if args.command == "upgrade-full":
        upgrade_full(path)
    else:
        require(not path.exists(), "Use a fresh destination")
        path.mkdir()
        git(path, "init", "-q")
        git(path, "remote", "add", "origin", PIN["url"])
        git(path, "fetch", "--no-tags", "--depth=1", "origin", PIN["upstream_commit"])
        git(path, "checkout", "--detach", PIN["upstream_commit"])
        checkout_successor(path)

if __name__ == "__main__":
    main()
