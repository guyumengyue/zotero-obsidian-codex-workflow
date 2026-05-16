# 常用工作流 Prompt 模版

## 文献综述段落

基于 `文献索引.md` 和 `literature/notes/` 中关于 `[主题]` 的文献，用学术英语写一段综述，要求：

- 按时间线或逻辑线组织，不要逐篇罗列
- 每个关键论断附 `[@citekey]` 引用
- 指出目前研究的共识和不同研究之间的矛盾点以及可能的原因
- 最后点出目前还没有人做的方向

## 批判性审查

读取 `literature/notes/[期刊-中文标题].md`，对这篇论文进行批判性分析：

1. 实验设计是否有对照组
2. 数据是否支持其结论，特别注意误差棒和样本量
3. 与 vault 中同体系文献的数据是否一致
4. 作者回避了哪些问题

## 周报

读取 `projects/[项目名]/notes/` 中最近一周修改的文件，整理成一份简要进展总结，包括：

- 本周完成的实验/分析
- 关键发现
- 遇到的问题
- 下周计划建议

## neat-freak 收尾边界

- `neat-freak` 只在明确说 `/neat`、`/sync` 或 `use neat-freak` 时运行。
- 这个文件只记录 workflow 级提示和收尾规则。
- 在这个 vault 里，`neat-freak` 只允许同步根 `AGENTS.md`、`使用指南.md` 和本文件。
- `neat-freak` 不允许修改：`文献索引.md`、`literature/**`、`references.bib/**`、`inbox/**`、`_templates/**`、`projects/**`、`.agents/**`、`.cache/**`、`.codex*/**`、`plugins/**`。
- 如果需要更大范围的整理，必须由用户单独明确授权。
