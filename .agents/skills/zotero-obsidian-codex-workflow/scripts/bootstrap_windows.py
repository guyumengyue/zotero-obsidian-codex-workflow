from __future__ import annotations

import argparse
import runpy
import shutil
from pathlib import Path


SKILL_NAME = "zotero-obsidian-codex-workflow"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Install the Codex skill bundle and initialize this Zotero-Obsidian-Codex workflow clone."
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path.cwd(),
        help="Repository root. Defaults to the current working directory.",
    )
    parser.add_argument(
        "--codex-home",
        type=Path,
        default=Path.home() / ".codex",
        help="Codex home directory. Defaults to ~/.codex on Windows.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview skill installation and setup actions without writing files.",
    )
    parser.add_argument(
        "--install-skill-only",
        action="store_true",
        help="Install the global Codex skill copy but skip repo setup.",
    )
    return parser.parse_args()


def ensure_repo_root(root: Path) -> Path:
    resolved = root.resolve()
    required = [
        resolved / ".obsidian",
        resolved / "Research vault",
        resolved / ".agents" / "skills" / "zotero-obsidian-codex-workflow" / "SKILL.md",
    ]
    missing = [path for path in required if not path.exists()]
    if missing:
        details = "\n".join(f"- {path}" for path in missing)
        raise SystemExit(f"Not a valid workflow repository root:\n{details}")
    return resolved


def install_skill(repo_root: Path, codex_home: Path, dry_run: bool) -> Path:
    source = repo_root / ".agents" / "skills" / SKILL_NAME
    target = codex_home / "skills" / SKILL_NAME
    if dry_run:
        print(f"[dry-run] install Codex skill: {source} -> {target}")
        return target

    if target.exists():
        shutil.rmtree(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, target)
    print(f"[install] Codex skill -> {target}")
    return target


def run_script(script_path: Path, argv: list[str]) -> None:
    import sys

    previous_argv = sys.argv[:]
    try:
        sys.argv = [str(script_path), *argv]
        runpy.run_path(str(script_path), run_name="__main__")
    finally:
        sys.argv = previous_argv


def run_check_script(script_path: Path) -> int:
    import sys

    previous_argv = sys.argv[:]
    try:
        sys.argv = [str(script_path)]
        runpy.run_path(str(script_path), run_name="__main__")
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else 1
        if code:
            print("")
            print("[warn] Readiness check reported missing prerequisites; continuing with repo configuration.")
        return code
    finally:
        sys.argv = previous_argv
    return 0


def main() -> None:
    args = parse_args()
    repo_root = ensure_repo_root(args.repo_root)
    codex_home = args.codex_home.resolve()

    installed_to = install_skill(repo_root, codex_home, args.dry_run)

    if args.install_skill_only:
        print("")
        print("Bootstrap summary:")
        print(f"- Codex skill installed to: {installed_to}")
        print("- Repo setup: skipped (--install-skill-only)")
        return

    check_script = repo_root / ".agents" / "skills" / "zotero-obsidian-codex-setup" / "scripts" / "check_windows_setup.py"
    apply_script = repo_root / ".agents" / "skills" / "zotero-obsidian-codex-setup" / "scripts" / "apply_windows_setup.py"

    print("")
    print("[step] readiness check")
    check_exit_code = run_check_script(check_script)

    print("")
    print("[step] apply repo setup")
    apply_args = ["--repo-root", str(repo_root)]
    if args.dry_run:
        apply_args.append("--dry-run")
    run_script(apply_script, apply_args)

    print("")
    print("Bootstrap summary:")
    print(f"- Codex skill installed to: {installed_to}")
    print(f"- Repo root initialized: {repo_root}")
    print(f"- Readiness check exit code: {check_exit_code}")
    print("- Next Codex prompt: 请使用 $zotero-obsidian-codex-workflow 初始化或接管这个工作流")


if __name__ == "__main__":
    main()
