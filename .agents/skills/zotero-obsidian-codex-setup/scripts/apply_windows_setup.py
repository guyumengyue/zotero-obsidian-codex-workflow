from __future__ import annotations

import argparse
import json
from pathlib import Path


DEFAULT_BIB_NAME = "library.bib"
DEFAULT_FORMAT_NAME = "论文笔记"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Apply the public Windows setup for this Zotero-Obsidian-Codex workflow template."
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path.cwd(),
        help="Repository root. Defaults to the current working directory.",
    )
    parser.add_argument(
        "--bib-name",
        default=DEFAULT_BIB_NAME,
        help=f"BibTeX filename under Research vault/references.bib/. Defaults to {DEFAULT_BIB_NAME}.",
    )
    parser.add_argument(
        "--format-name",
        default=DEFAULT_FORMAT_NAME,
        help=f"Zotero Integration export format name. Defaults to {DEFAULT_FORMAT_NAME}.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned changes without writing files.",
    )
    return parser.parse_args()


def ensure_template_root(repo_root: Path) -> None:
    required = [
        repo_root / ".obsidian",
        repo_root / "Research vault",
        repo_root / "Research vault" / "_templates" / "论文笔记模版.md",
    ]
    missing = [path for path in required if not path.exists()]
    if missing:
        missing_text = "\n".join(f"- {path}" for path in missing)
        raise SystemExit(f"Missing expected template paths:\n{missing_text}")


def load_template(script_path: Path) -> dict:
    asset_path = script_path.parent.parent / "assets" / "zotero-integration-data.template.json"
    return json.loads(asset_path.read_text(encoding="utf-8"))


def build_paths(repo_root: Path, bib_name: str) -> dict[str, Path]:
    return {
        "pdf_dir": repo_root / "Research vault" / "literature" / "pdf",
        "notes_dir": repo_root / "Research vault" / "literature" / "notes",
        "references_dir": repo_root / "Research vault" / "references.bib",
        "inbox_dir": repo_root / "Research vault" / "inbox",
        "projects_dir": repo_root / "Research vault" / "projects",
        "plugin_dir": repo_root / ".obsidian" / "plugins" / "obsidian-zotero-desktop-connector",
        "plugin_data": repo_root
        / ".obsidian"
        / "plugins"
        / "obsidian-zotero-desktop-connector"
        / "data.json",
        "bib_file": repo_root / "Research vault" / "references.bib" / bib_name,
    }


def bib_placeholder() -> str:
    return "% Better BibTeX export target placeholder for this workflow.\n"


def write_file(path: Path, content: str, dry_run: bool) -> None:
    if dry_run:
        print(f"[dry-run] write file: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    print(f"[write] {path}")


def ensure_dir(path: Path, dry_run: bool) -> None:
    if dry_run:
        print(f"[dry-run] ensure dir: {path}")
        return
    path.mkdir(parents=True, exist_ok=True)
    print(f"[mkdir] {path}")


def main() -> None:
    args = parse_args()
    repo_root = args.repo_root.resolve()
    ensure_template_root(repo_root)
    template = load_template(Path(__file__).resolve())
    export_formats = template.get("exportFormats")
    if not isinstance(export_formats, list) or not export_formats:
        raise SystemExit("Invalid Zotero Integration template: exportFormats[0] is required.")

    first_format = export_formats[0]
    if not isinstance(first_format, dict):
        raise SystemExit("Invalid Zotero Integration template: exportFormats[0] must be an object.")

    first_format["name"] = args.format_name

    paths = build_paths(repo_root, args.bib_name)

    for key in ("pdf_dir", "notes_dir", "references_dir", "inbox_dir", "projects_dir", "plugin_dir"):
        ensure_dir(paths[key], args.dry_run)

    if not paths["bib_file"].exists():
        write_file(paths["bib_file"], bib_placeholder(), args.dry_run)
    else:
        print(f"[keep] {paths['bib_file']}")

    plugin_json = json.dumps(template, ensure_ascii=False, indent=2) + "\n"
    write_file(paths["plugin_data"], plugin_json, args.dry_run)

    print("")
    print("Setup target summary:")
    print(f"- repo root: {repo_root}")
    print("- vault root: repo root")
    print("- daily Codex workspace: Research vault/")
    print(f"- BibTeX target: {paths['bib_file'].relative_to(repo_root)}")
    print(f"- Zotero Integration config: {paths['plugin_data'].relative_to(repo_root)}")


if __name__ == "__main__":
    main()
