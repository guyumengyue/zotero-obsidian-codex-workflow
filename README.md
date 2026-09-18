# Zotero + Obsidian + Codex Literature Workflow

English summary: this repository is a public Windows-first template for a Zotero-Obsidian-Codex literature workflow. Open the repository root as the Obsidian vault root, run setup from the repo root, and do daily literature work inside `Research vault/`.

这是一个可公开分享的 Zotero + Obsidian + Codex 文献工作流模板仓库。

- 仓库根目录：Obsidian vault 根目录
- `Research vault/`：日常文献处理工作区
- 平台：Windows 优先
- 目标：朋友 clone 后，可以让自己的 Codex 按仓库规则完成初始化，并在本地做轻量微调

## Quick Start

1. Clone this repository to any local folder.
2. Open the repository root in Obsidian.
3. Install these Obsidian community plugins manually:
   - `Dataview`
   - `Zotero Integration`
4. Install or confirm these desktop tools:
   - `Obsidian`
   - `Zotero`
   - `Better BibTeX for Zotero`
5. Open Codex at the repository root and ask it to use the repo setup workflow.
6. After setup is complete, switch Codex work to `Research vault/` for daily literature tasks.

## Simplified Bootstrap

The repository now includes a single bootstrap entrypoint that can both install the Codex skill and initialize the current clone:

```text
python .agents/skills/zotero-obsidian-codex-workflow/scripts/bootstrap_windows.py
```

What it does:

- installs a global Codex skill copy to `~/.codex/skills/zotero-obsidian-codex-workflow`
- runs the Windows readiness check
- applies the repo-standard Zotero Integration config
- keeps the default BibTeX target at `Research vault/references.bib/library.bib`

Preview only:

```text
python .agents/skills/zotero-obsidian-codex-workflow/scripts/bootstrap_windows.py --dry-run
```

Install only the global Codex skill:

```text
python .agents/skills/zotero-obsidian-codex-workflow/scripts/bootstrap_windows.py --install-skill-only
```

After that, in Codex you can use the unified skill name:

```text
请使用 $zotero-obsidian-codex-workflow 初始化这个仓库
```

For daily literature work after initialization:

```text
处理 literature/pdf/里的新文献
```

## Local Setup Commands

If you want a reproducible repo-root setup path, use the bundled setup skill resources:

```text
python .agents/skills/zotero-obsidian-codex-setup/scripts/check_windows_setup.py
python .agents/skills/zotero-obsidian-codex-setup/scripts/apply_windows_setup.py
```

What they do:

- `check_windows_setup.py` checks whether Obsidian, Zotero, Better BibTeX, the vault plugin list, and the expected repo structure are ready.
- `apply_windows_setup.py` creates the default folders, creates `Research vault/references.bib/library.bib` if needed, and writes `.obsidian/plugins/obsidian-zotero-desktop-connector/data.json`.
- `apply_windows_setup.py` accepts `--bib-name` if you want a different `references.bib/` filename, for example `my-library.bib`.

If you only want to preview changes:

```text
python .agents/skills/zotero-obsidian-codex-setup/scripts/apply_windows_setup.py --dry-run
```

## Codex Bootstrap Prompt

把下面这段话连同仓库链接一起发给另一台机器上的 Codex：

```text
这是一个 Zotero-Obsidian-Codex 文献工作流模板仓库。请在 Windows 上帮我完成初始化。

要求：
1. 把当前仓库根目录作为 Obsidian vault 根目录处理。
2. 使用 repo-root 的 AGENTS.md 和 $zotero-obsidian-codex-setup skill。
3. 检查 Obsidian、Zotero、Better BibTeX、Dataview、Zotero Integration 是否已安装；缺什么就告诉我下一步。
4. 用仓库里的 setup 资源写入 Zotero Integration 配置，并确保默认 bib 目标是 `Research vault/references.bib/library.bib`。
5. 初始化完成后，再把后续日常文献工作切换到 `Research vault/`，遵守里面的 AGENTS.md。
6. 不要改名 `Research vault` 这个内部目录；如果需要改 vault 显示名，只改外层克隆目录名。
```

## Repo Contract

- 始终把仓库根目录当作 Obsidian vault 根目录。
- 始终把 `Research vault/` 当作 Codex 的日常文献工作区。
- 不要重命名内部目录 `Research vault/`。
- 默认 Better BibTeX 导出目标：`Research vault/references.bib/library.bib`
- 默认 Zotero Integration 模板：`Research vault/_templates/论文笔记模版.md`

## What Is Intentionally Empty

这个仓库故意不包含真实研究资产。下面这些位置在公开模板中只保留结构，不保留你的私有内容：

- `Research vault/literature/pdf/`
- `Research vault/literature/notes/`
- `Research vault/references.bib/`
- `Research vault/projects/`
- `Research vault/inbox/`

## Light Customization Rules

允许轻量微调：

- 外层仓库文件夹名
- `library.bib` 文件名
- 文档语言说明
- 本地路径说明

不建议在初始化阶段改动：

- `Research vault/` 子目录名
- 文献笔记 schema
- 自动关联规则
- 中文成品命名规范

## Files To Read First

- [科研工作流使用指南.md](./科研工作流使用指南.md)
- [使用说明.md](./使用说明.md)
- [AGENTS.md](./AGENTS.md)
- [Research vault/AGENTS.md](./Research%20vault/AGENTS.md)
- [Research vault/文献索引.md](./Research%20vault/文献索引.md)

## License

MIT. See [LICENSE](./LICENSE).
