#!/usr/bin/env python3
"""Convert a normal git checkout into the bare layout: project/.bare plus one directory per worktree."""

import argparse
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

IN_PROGRESS = ("rebase-merge", "rebase-apply", "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "BISECT_LOG")
PER_WORKTREE = ("index", "ORIG_HEAD", "FETCH_HEAD", "AUTO_MERGE", "config.worktree", "logs/HEAD", "modules")


class ConversionError(Exception):
    pass


@dataclass
class Worktree:
    path: Path
    branch: str | None
    admin: Path | None = None
    locked: bool = False
    prunable: bool = False
    target: Path | None = None

    @property
    def dir_name(self):
        if self.branch:
            return self.branch.removeprefix("refs/heads/").replace("/", "-").replace("\\", "-")
        return self.path.name


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def git_config(cwd, *args):
    return subprocess.run(["git", "config", "--get-all", *args], cwd=cwd, capture_output=True, text=True).stdout.strip()


def list_worktrees(repo):
    worktrees = []
    for block in git("worktree", "list", "--porcelain", cwd=repo).strip().split("\n\n"):
        fields = dict((line.split(" ", 1) + [""])[:2] for line in block.splitlines())
        worktrees.append(
            Worktree(
                path=Path(fields["worktree"]),
                branch=fields.get("branch"),
                locked="locked" in fields,
                prunable="prunable" in fields,
            )
        )
    admins = {}
    for admin in (repo / ".git" / "worktrees").glob("*"):
        gitdir = admin / "gitdir"
        if gitdir.exists():
            admins[Path(gitdir.read_text().strip()).parent] = admin
    for wt in worktrees[1:]:
        wt.admin = admins.get(wt.path)
    return worktrees[0], worktrees[1:]


def is_within(path, root):
    return path == root or root in path.parents


def busy_processes(roots):
    busy = []
    for proc in Path("/proc").glob("[0-9]*"):
        if proc.name == str(os.getpid()):
            continue
        try:
            cwd = Path(os.readlink(proc / "cwd"))
        except OSError:
            continue
        if any(is_within(cwd, root) for root in roots):
            cmd = (proc / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace").strip()
            busy.append(f"{proc.name} {cmd[:80]} (in {cwd})")
    return busy


def plan(repo, keep=()):
    if (repo / ".git").is_file():
        raise ConversionError(f"{repo}/.git is a file: already bare-layout or a linked worktree")
    if not (repo / ".git").is_dir():
        raise ConversionError(f"{repo} is not a git checkout")
    in_progress = [name for name in IN_PROGRESS if (repo / ".git" / name).exists()]
    if in_progress:
        raise ConversionError(f"{repo} has an operation in progress: {', '.join(in_progress)}")

    main, linked = list_worktrees(repo)
    main.target = repo / main.dir_name

    for wt in linked:
        if wt.prunable or wt.locked or wt.admin is None or wt.path in keep:
            continue
        if wt.path.parent == repo.parent or is_within(wt.path, repo):
            wt.target = repo / wt.dir_name

    names = [main.target.name] + [wt.target.name for wt in linked if wt.target]
    clashes = sorted({n for n in names if names.count(n) > 1 or n in (".bare", ".git")})
    if clashes:
        raise ConversionError(f"worktree directory names clash: {', '.join(clashes)}")
    return main, linked


def write_link(worktree_dir, admin):
    (worktree_dir / ".git").write_text(f"gitdir: {admin}\n")
    (admin / "gitdir").write_text(f"{worktree_dir / '.git'}\n")


def submodule_links(gitdir, worktree_dir):
    links = []
    for config in sorted((gitdir / "modules").rglob("config")):
        module = config.parent
        relative = git_config(None, "--file", str(config), "core.worktree")
        if not relative:
            continue
        checkout = Path(os.path.normpath(module / relative))
        if is_within(checkout, worktree_dir):
            links.append((module.relative_to(gitdir), checkout.relative_to(worktree_dir)))
    return links


def relink_submodules(admin, worktree_dir, links):
    for module_path, checkout_path in links:
        module = admin / module_path
        checkout = worktree_dir / checkout_path
        git("config", "--file", str(module / "config"), "core.worktree", os.path.relpath(checkout, module))
        if (checkout / ".git").is_file():
            (checkout / ".git").write_text(f"gitdir: {os.path.relpath(module, checkout)}\n")


def snapshot(path):
    return git("status", "--porcelain=v1", "--untracked-files=no", "--branch", cwd=path)


def convert(repo, main, linked):
    before = {wt.path: snapshot(wt.path) for wt in [main, *linked] if not wt.prunable}
    main_submodules = submodule_links(repo / ".git", repo)
    linked_submodules = {wt.path: submodule_links(wt.admin, wt.path) for wt in linked if wt.admin and not wt.prunable}
    admin_id = main.target.name
    while (repo / ".git" / "worktrees" / admin_id).exists():
        admin_id += "-checkout"
    hooks_path = git_config(repo, "core.hooksPath")
    old_gitdir = str(repo / ".git")

    staging = repo.parent / f".{repo.name}.converting"
    staging.mkdir()
    (repo / ".git").rename(staging / ".bare")
    repo.rename(staging / main.target.name)
    staging.rename(repo)
    bare = repo / ".bare"
    (repo / ".git").write_text("gitdir: ./.bare\n")

    admin = bare / "worktrees" / admin_id
    admin.mkdir(parents=True)
    shutil.copy2(bare / "HEAD", admin / "HEAD")
    for name in PER_WORKTREE:
        if (bare / name).exists():
            (admin / name).parent.mkdir(parents=True, exist_ok=True)
            (bare / name).rename(admin / name)
    (admin / "commondir").write_text("../..\n")
    write_link(main.target, admin)
    relink_submodules(admin, main.target, main_submodules)

    config = str(bare / "config")
    subprocess.run(["git", "config", "--file", config, "--unset", "core.worktree"], capture_output=True)
    if git_config(None, "--file", config, "--bool", "extensions.worktreeConfig") == "true":
        subprocess.run(["git", "config", "--file", config, "--unset", "core.bare"], capture_output=True)
        git("config", "--file", str(bare / "config.worktree"), "core.bare", "true")
    else:
        git("config", "--file", config, "core.bare", "true")
    if hooks_path == old_gitdir or hooks_path.startswith(old_gitdir + os.sep):
        git("config", "--file", config, "core.hooksPath", str(bare) + hooks_path.removeprefix(old_gitdir))
    if git_config(bare, "remote.origin.url") and not git_config(bare, "remote.origin.fetch"):
        git("config", "--file", config, "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")

    moved = {main.path: main.target}
    for wt in linked:
        if wt.admin is None or wt.prunable:
            continue
        admin = bare / "worktrees" / wt.admin.name
        current = main.target / wt.path.relative_to(repo) if is_within(wt.path, repo) else wt.path
        if wt.target:
            current.rename(wt.target)
            current = wt.target
        moved[wt.path] = current
        write_link(current, admin)
        relink_submodules(admin, current, linked_submodules[wt.path])

    failures = [f"{new}: status changed" for old, new in moved.items() if snapshot(new) != before[old]]
    if failures:
        raise ConversionError("verification failed:\n  " + "\n  ".join(failures))
    return moved


def add_default_branch_worktree(worktree_dir):
    if shutil.which("wt") is None:
        return "wt is not installed: add the default-branch worktree with `wt switch ^`"
    wt = ["wt", "--config", str(Path(__file__).with_name("wt-config.toml")), "-C", str(worktree_dir)]
    remote = "upstream" if git_config(worktree_dir, "remote.upstream.url") else "origin"
    remote_head = subprocess.run(
        ["git", "symbolic-ref", "--short", f"refs/remotes/{remote}/HEAD"],
        cwd=worktree_dir,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if remote_head:
        subprocess.run(
            [*wt, "config", "state", "default-branch", "set", remote_head.split("/", 1)[1]], capture_output=True
        )
    env = {
        **os.environ,
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "checkout.defaultRemote",
        "GIT_CONFIG_VALUE_0": remote,
    }
    result = subprocess.run([*wt, "switch", "^", "--no-cd", "-y"], capture_output=True, text=True, env=env)
    return (result.stdout + result.stderr).strip()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--keep", type=Path, action="append", default=[], help="linked worktree to leave in place")
    parser.add_argument("--force", action="store_true", help="convert even while processes run inside")
    args = parser.parse_args(argv)
    repo = args.repo.resolve()

    if (repo / ".git").is_file() and (repo / ".git").read_text().strip() == "gitdir: ./.bare":
        worktrees = [wt for wt in list_worktrees(repo / ".bare")[1] if not wt.prunable and is_within(wt.path, repo)]
        if not worktrees:
            print(f"error: {repo} has no worktree to run wt from", file=sys.stderr)
            return 1
        print(add_default_branch_worktree(worktrees[0].path))
        return 0

    try:
        main_wt, linked = plan(repo, {path.resolve() for path in args.keep})
        busy = busy_processes([repo, *(wt.path for wt in linked if wt.target)])
        print(f"move  {main_wt.path} -> {main_wt.target}")
        for wt in linked:
            if wt.target:
                print(f"move  {wt.path} -> {wt.target}")
            elif wt.prunable:
                print(f"skip  {wt.path} (prunable)")
            else:
                print(f"keep  {wt.path}")
        if busy and not args.force:
            raise ConversionError("processes are running inside these directories:\n  " + "\n  ".join(busy))
        if args.dry_run:
            return 0
        moved = convert(repo, main_wt, linked)
    except ConversionError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    print(add_default_branch_worktree(main_wt.target))
    venvs = [str(p) for old, p in moved.items() if p != old and (p / ".venv" / "pyvenv.cfg").exists()]
    if venvs:
        print("recreate these virtualenvs (absolute paths moved):\n  " + "\n  ".join(venvs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
