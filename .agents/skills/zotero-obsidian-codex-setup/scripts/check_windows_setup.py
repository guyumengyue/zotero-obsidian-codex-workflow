from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


REQUIRED_COMMUNITY_PLUGINS = (
    "obsidian-zotero-desktop-connector",
    "dataview",
)
ZOTERO_CONNECTOR_DATA = Path(".obsidian/plugins/obsidian-zotero-desktop-connector/data.json")
BETTER_BIBTEX_MARKERS = (
    "better-bibtex",
    "betterbibtex",
)


@dataclass
class CheckResult:
    label: str
    ok: bool
    detail: str


def repo_root() -> Path:
    return Path.cwd()


def find_first_existing(paths: list[Path]) -> Path | None:
    for path in paths:
        if path.exists():
            return path
    return None


def detect_obsidian() -> Path | None:
    local = Path.home() / "AppData/Local/Obsidian/Obsidian.exe"
    roaming = Path.home() / "AppData/Local/Programs/Obsidian/Obsidian.exe"
    program_files_d = Path("D:/Program Files/Obsidian/Obsidian.exe")
    return find_first_existing([local, roaming, program_files_d])


def detect_zotero() -> Path | None:
    local = Path.home() / "AppData/Local/Zotero/Zotero.exe"
    program_files = Path("C:/Program Files/Zotero/Zotero.exe")
    program_files_x86 = Path("C:/Program Files (x86)/Zotero/Zotero.exe")
    program_files_d = Path("D:/Program Files/Zotero/zotero.exe")
    return find_first_existing([local, program_files, program_files_x86, program_files_d])


def detect_better_bibtex() -> Path | None:
    profiles_root = Path.home() / "Zotero"
    if not profiles_root.exists():
        profiles_root = Path.home() / "AppData/Roaming/Zotero/Zotero/Profiles"
    if not profiles_root.exists():
        return None

    for path in profiles_root.rglob("*"):
        lowered = path.name.casefold()
        if any(marker in lowered for marker in BETTER_BIBTEX_MARKERS):
            return path
    return None


def load_community_plugins(root: Path) -> list[str]:
    path = root / ".obsidian" / "community-plugins.json"
    if not path.exists():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, str)]
    return []


def build_results(root: Path) -> list[CheckResult]:
    expected_paths = [
        root / ".obsidian",
        root / "Research vault",
        root / "Research vault" / "_templates" / "璁烘枃绗旇妯＄増.md",
        root / "Research vault" / "literature" / "pdf",
        root / "Research vault" / "literature" / "notes",
        root / "Research vault" / "references.bib",
    ]
    missing_paths = [path for path in expected_paths if not path.exists()]

    community_plugins = load_community_plugins(root)
    missing_plugins = [name for name in REQUIRED_COMMUNITY_PLUGINS if name not in community_plugins]

    connector_data = root / ZOTERO_CONNECTOR_DATA
    obsidian_path = detect_obsidian()
    zotero_path = detect_zotero()
    better_bibtex_path = detect_better_bibtex()

    return [
        CheckResult(
            label="Repo shape",
            ok=not missing_paths,
            detail="all expected template paths are present"
            if not missing_paths
            else "missing: " + ", ".join(str(path.relative_to(root)).replace("\\", "/") for path in missing_paths),
        ),
        CheckResult(
            label="Obsidian desktop",
            ok=obsidian_path is not None,
            detail=str(obsidian_path) if obsidian_path else "Obsidian.exe not found in common Windows install paths",
        ),
        CheckResult(
            label="Zotero desktop",
            ok=zotero_path is not None,
            detail=str(zotero_path) if zotero_path else "Zotero.exe not found in common Windows install paths",
        ),
        CheckResult(
            label="Better BibTeX",
            ok=better_bibtex_path is not None,
            detail=str(better_bibtex_path) if better_bibtex_path else "no Better BibTeX marker found in Zotero profile/extensions folders",
        ),
        CheckResult(
            label="Vault plugin list",
            ok=not missing_plugins,
            detail="community-plugins.json contains Dataview and Zotero Integration"
            if not missing_plugins
            else "missing from community-plugins.json: " + ", ".join(missing_plugins),
        ),
        CheckResult(
            label="Zotero Integration config",
            ok=connector_data.exists(),
            detail=str(connector_data.relative_to(root)).replace("\\", "/")
            if connector_data.exists()
            else "data.json has not been generated yet",
        ),
    ]


def print_results(results: list[CheckResult]) -> int:
    exit_code = 0
    print("Windows setup readiness")
    print("")
    for result in results:
        status = "OK" if result.ok else "TODO"
        print(f"[{status}] {result.label}: {result.detail}")
        if not result.ok:
            exit_code = 1

    print("")
    if exit_code == 0:
        print("Next step: run apply_windows_setup.py if you still want to refresh the vault config.")
    else:
        print("Next step: install the missing desktop app or plugin, then rerun this check.")
    return exit_code


def main() -> int:
    return print_results(build_results(repo_root()))


if __name__ == "__main__":
    raise SystemExit(main())
