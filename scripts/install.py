#!/usr/bin/env python3
"""Install or upgrade GADS policy files in a target repository."""
import argparse
import time
from pathlib import Path

from gads_layout import (
    CREATE_ONLY,
    INSTRUCTION_FILES,
    LOCK,
    OPTIONAL_ADAPTERS,
    current_hash,
    lock_adapters,
    plan,
    prune_empty_dirs,
    read_lock,
    seeds,
    sha256,
    version,
    write_lock,
)


def decide(target, lock, force, adapters=()):
    """Return (actions, recorded, conflicts) without touching the target."""
    files, previous = plan(adapters), (lock or {}).get("files", {})
    actions, recorded, conflicts = [], {}, []
    for rel, data in files.items():
        new, cur, old = sha256(data), current_hash(target / rel), previous.get(rel)
        if cur is None:
            actions.append(("write", rel, data))
        elif cur == new:
            actions.append(("unchanged", rel, None))
        elif old is not None and cur == old:
            actions.append(("update", rel, data))
        elif old is not None:
            # Locally modified since the last install: keep it, offer the new version beside it.
            actions.append(("merge", rel, data))
            recorded[rel] = old
            continue
        elif rel in CREATE_ONLY:
            actions.append(("skip", rel, None))
            continue
        elif force:
            actions.append(("backup", rel, data))
        else:
            conflicts.append(rel)
        recorded[rel] = new
    for rel, old in previous.items():
        if rel not in files:
            cur = current_hash(target / rel)
            if cur == old:
                actions.append(("remove", rel, None))
            elif cur is not None:
                actions.append(("orphan", rel, None))
    for rel, data in seeds().items():
        actions.append(("keep" if (target / rel).exists() else "seed", rel, data))
    return actions, recorded, conflicts


MESSAGES = {
    "write": "Installed {rel}", "update": "Updated {rel}", "unchanged": "Unchanged {rel}",
    "backup": "Backed up and replaced {rel}", "seed": "Created project-owned {rel}",
    "keep": "Kept project-owned {rel}", "remove": "Removed {rel} (no longer in the kit)",
    "orphan": "Kept {rel}: modified locally and no longer managed by GADS",
    "merge": "Kept {rel}: modified locally; review {rel}.gads-new and merge by hand",
    "skip": "Skipped {rel}: it already exists; merge {source} by hand",
}


def apply(target, actions, stamp):
    for action, rel, data in actions:
        path = target / rel
        if action == "backup":
            path.rename(path.with_name(f"{path.name}.gads-backup-{stamp}"))
        elif action == "merge":
            path = path.with_name(f"{path.name}.gads-new")
        elif action == "remove":
            path.unlink()
            prune_empty_dirs(target, rel)
        if action in {"write", "update", "backup", "merge", "seed"}:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("target")
    p.add_argument("--upgrade", action="store_true", help="upgrade an existing installation")
    p.add_argument("--force", action="store_true",
                   help="replace existing unmanaged files after backing them up")
    p.add_argument("--dry-run", action="store_true", help="print planned actions only")
    p.add_argument("--gemini", action="store_true",
                   help="also install the Gemini CLI adapter, for API-key users (kept on later upgrades)")
    p.add_argument("--antigravity", action="store_true",
                   help="also install the Antigravity adapter (kept on later upgrades)")
    args = p.parse_args(argv)
    target = Path(args.target).resolve()
    if not target.is_dir():
        p.error(f"target directory does not exist: {target}")
    lock = read_lock(target)
    if lock and not args.upgrade:
        p.error(f"GADS {lock.get('version')} is already installed; use --upgrade")
    if args.upgrade and not lock:
        p.error(f"no {LOCK} found; run a fresh install first")
    adapters = lock_adapters(lock) | ({"gemini-cli"} if args.gemini else set()) \
        | ({"antigravity"} if args.antigravity else set())
    actions, recorded, conflicts = decide(target, lock, args.force, adapters)
    prefix = "Would: " if args.dry_run else ""
    if conflicts and not args.dry_run:
        p.error("destinations exist (use --force after review; originals are backed up): "
                + ", ".join(conflicts))
    for action, rel, _ in actions:
        if action != "unchanged" or args.dry_run:
            print(prefix + MESSAGES[action].format(rel=rel, source=adapter_source(rel)))
    if conflicts:
        # Dry run: show the whole plan first, then refuse as the real run would.
        p.error("destinations exist (use --force after review; originals are backed up): "
                + ", ".join(conflicts))
    stamp = time.strftime("%Y%m%d%H%M%S")
    if not args.dry_run:
        apply(target, actions, stamp)
        write_lock(target, recorded, adapters)
        print(f"GADS {version()} recorded in {LOCK}")
    for note in next_steps(actions, stamp):
        print(prefix + note)
    return 0


def adapter_source(rel):
    """Kit path of the adapter file behind a create-only target, for merge instructions."""
    prefixes = {".gemini/": OPTIONAL_ADAPTERS["gemini-cli"], ".agents/": OPTIONAL_ADAPTERS["antigravity"]}
    adapter = next((a for p, a in prefixes.items() if rel.startswith(p)), "adapters/claude-code")
    return f"{adapter}/{Path(rel).name}"


def next_steps(actions, stamp):
    """Follow-up the project must do by hand, so safety controls and rules are not silently lost."""
    for action, rel, _ in actions:
        if action == "skip" and rel == ".claude/settings.json":
            yield ("WARNING: the GADS guard hook is NOT active. Merge `permissions.deny` and `hooks` from "
                   "adapters/claude-code/settings.json into .claude/settings.json, then run repo_audit.py.")
        elif action == "skip" and rel == ".gemini/settings.json":
            yield ("WARNING: the GADS Gemini CLI guard hook is NOT active. Merge `hooks.BeforeTool` from "
                   "adapters/gemini-cli/settings.json into .gemini/settings.json, then run repo_audit.py.")
        elif action == "skip" and rel == ".agents/hooks.json":
            yield ("WARNING: the GADS Antigravity guard hook is NOT active. Merge the `gads-guard` entry from "
                   "adapters/antigravity/hooks.json into .agents/hooks.json, then run repo_audit.py.")
        elif action == "backup" and rel in INSTRUCTION_FILES:
            yield (f"NEXT STEP: {rel} was replaced. Its previous rules are now only in "
                   f"{rel}.gads-backup-{stamp} and are no longer loaded by agents. Move them into "
                   "gads/PROJECT.md, then delete the backup.")


if __name__ == "__main__":
    raise SystemExit(main())
