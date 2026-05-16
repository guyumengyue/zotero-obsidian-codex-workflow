from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path


AUTO_HEADING = "## 相关文献（自动更新）"
AUTO_NOTE = (
    "_本节由脚本自动刷新：先按研究问题、变量/对象/情境、理论框架、方法设计召回候选，"
    "再结合语义相似度重排；未启用 embedding API 时自动退回本地增强版。_"
)
INSERT_BEFORE_HEADINGS = (
    "## 与我研究的关联",
    "##与我研究的关联",
    "## 下一步实验建议",
    "##下一步实验建议",
)
CANDIDATE_LIMIT = 12
DISPLAY_LIMIT = 5
MIN_DISPLAY_SCORE = 4.5
CACHE_SCHEMA_VERSION = 2
SECTION_ORDER = (
    "核心问题",
    "摘要",
    "创新点",
    "前言与文献综述",
    "实验数据与方法",
    "核心结论",
    "与我研究的关联",
)
SECTION_KEY_MAP = {
    "核心问题": "core_problem",
    "摘要": "abstract",
    "创新点": "innovation",
    "前言与文献综述": "introduction",
    "实验数据与方法": "methods",
    "核心结论": "conclusion",
    "与我研究的关联": "research_relation",
}
SECTION_ALIASES = {
    "核心问题": "核心问题",
    "摘要": "摘要",
    "创新点": "创新点",
    "前言与文献综述": "前言与文献综述",
    "实验数据与方法": "实验数据与方法",
    "核心结论": "核心结论",
    "与我研究的关联": "与我研究的关联",
    "下一步实验建议": "下一步实验建议",
    "方法局限性": "方法局限性",
    "引用的开创性、高被引文献": "引用的开创性、高被引文献",
    "相关文献（自动更新）": "相关文献（自动更新）",
    "我的想法/问题": "我的想法/问题",
}
EN_STOPWORDS = {
    "about",
    "after",
    "among",
    "analysis",
    "baseline",
    "based",
    "between",
    "change",
    "changes",
    "city",
    "data",
    "effect",
    "effects",
    "findings",
    "from",
    "into",
    "journal",
    "model",
    "models",
    "paper",
    "results",
    "sample",
    "study",
    "using",
    "with",
}
METHOD_HINTS = {
    "actigraphy": "actigraphy",
    "ancova": "ANCOVA",
    "anova": "ANOVA",
    "cross sectional": "cross-sectional",
    "cross-sectional": "cross-sectional",
    "daily diary": "daily diary",
    "eeg": "EEG",
    "ema": "EMA",
    "experience sampling": "experience sampling",
    "fmri": "fMRI",
    "follow-up": "follow-up",
    "interview": "interview",
    "lisrel": "LISREL",
    "logistic regression": "logistic regression",
    "longitudinal": "longitudinal",
    "manova": "MANOVA",
    "mancova": "MANCOVA",
    "mediation": "mediation",
    "mixed effects": "mixed-effects",
    "mixed-effects": "mixed-effects",
    "moderation": "moderation",
    "panel": "panel",
    "qualitative": "qualitative",
    "randomised trial": "randomized trial",
    "randomized trial": "randomized trial",
    "rct": "RCT",
    "regression": "regression",
    "sem": "SEM",
    "survey": "survey",
    "trial": "trial",
    "two-wave": "two-wave",
}
ZH_STOPWORDS = {
    "研究",
    "结果",
    "作者",
    "本文",
    "方法",
    "数据",
    "实验",
    "模型",
    "理论",
    "文献",
    "问题",
    "分析",
    "样本",
    "指出",
    "发现",
    "说明",
    "结论",
    "影响",
    "变量",
    "当前",
    "库内",
    "自动",
    "更新",
    "相关",
    "建议",
    "内容",
}
NEGATION_MARKERS = (
    "不",
    "无",
    "未",
    "没有",
    "not",
    "no ",
    "null",
    "nonsignificant",
    "non-significant",
    "ns ",
)
UP_MARKERS = (
    "增加",
    "上升",
    "提高",
    "更高",
    "增强",
    "升高",
    "increase",
    "increased",
    "higher",
    "stronger",
)
DOWN_MARKERS = (
    "下降",
    "降低",
    "减少",
    "更低",
    "减弱",
    "decrease",
    "decreased",
    "lower",
    "weaker",
    "reduced",
)


@dataclass
class Reason:
    label: str
    detail: str
    score: float


@dataclass
class Signals:
    normalized_text: str
    content_hash: str
    problem_terms: set[str]
    context_terms: set[str]
    theory_terms: set[str]
    method_terms: set[str]
    conclusion_terms: set[str]
    theory_items: list[str]
    method_items: list[str]
    field_items: list[str]
    tag_items: list[str]
    problem_text: str
    conclusion_text: str


@dataclass
class Note:
    path: Path
    relative_path: str
    original_text: str
    frontmatter_raw: str
    metadata: dict[str, object]
    body: str
    sections: dict[str, str]
    signals: Signals

    @property
    def stem(self) -> str:
        return self.path.stem

    @property
    def title(self) -> str:
        value = self.metadata.get("title", "")
        return value.strip() if isinstance(value, str) else ""

    @property
    def journal(self) -> str:
        value = self.metadata.get("journal", "")
        return value.strip() if isinstance(value, str) else ""

    def get_list(self, key: str) -> list[str]:
        value = self.metadata.get(key, [])
        if isinstance(value, list):
            return [item.strip() for item in value if isinstance(item, str) and item.strip()]
        if isinstance(value, str) and value.strip():
            return [value.strip()]
        return []

    def render_with_body(self, new_body: str) -> str:
        if self.frontmatter_raw:
            return f"---\n{self.frontmatter_raw}\n---\n\n{new_body.rstrip()}\n"
        return new_body.rstrip() + "\n"


@dataclass
class EmbeddingConfig:
    api_key: str
    base_url: str
    model: str
    timeout: float


@dataclass
class RelationCandidate:
    note: Note
    local_score: float
    final_score: float
    semantic_similarity: float
    reasons: list[Reason]


def parse_scalar(raw: str) -> str:
    value = raw.strip()
    if value.startswith('"') and value.endswith('"') and len(value) >= 2:
        value = value[1:-1]
    elif value.startswith("'") and value.endswith("'") and len(value) >= 2:
        value = value[1:-1]
    return value.strip()


def split_frontmatter(text: str) -> tuple[str, dict[str, object], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return "", {}, text

    end_index = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end_index = index
            break

    if end_index is None:
        return "", {}, text

    frontmatter_raw = "\n".join(lines[1:end_index]).strip("\n")
    metadata = parse_simple_yaml(lines[1:end_index])
    body = "\n".join(lines[end_index + 1 :]).lstrip("\n")
    return frontmatter_raw, metadata, body


def parse_simple_yaml(lines: list[str]) -> dict[str, object]:
    data: dict[str, object] = {}
    current_key: str | None = None

    for raw_line in lines:
        line = raw_line.rstrip()
        if not line.strip():
            continue

        key_match = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", line)
        if key_match:
            key, value = key_match.groups()
            if value == "":
                data[key] = []
                current_key = key
            else:
                data[key] = parse_scalar(value)
                current_key = None
            continue

        list_match = re.match(r"^\s*-\s*(.*)$", line)
        if list_match and current_key:
            value = parse_scalar(list_match.group(1))
            if value:
                cast_list = data.setdefault(current_key, [])
                if isinstance(cast_list, list):
                    cast_list.append(value)
            continue

        current_key = None

    return data


def normalize_heading(text: str) -> str:
    return re.sub(r"\s+", "", text.strip())


def parse_sections(body: str) -> dict[str, str]:
    pattern = re.compile(r"^##\s*(.+?)\s*$", flags=re.MULTILINE)
    matches = list(pattern.finditer(body))
    sections: dict[str, str] = {}

    for index, match in enumerate(matches):
        raw_heading = match.group(1).strip()
        canonical = None
        normalized_raw = normalize_heading(raw_heading)
        for alias, resolved in SECTION_ALIASES.items():
            if normalize_heading(alias) == normalized_raw:
                canonical = resolved
                break
        if canonical is None:
            canonical = raw_heading

        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        sections[canonical] = body[start:end].strip()

    return sections


def strip_citations(text: str) -> str:
    no_citations = re.sub(r"\[@[^\]]+\]", "", text)
    no_callouts = re.sub(r"\[\[[^\]]+\]\]", "", no_citations)
    no_markdown = re.sub(r"`([^`]+)`", r"\1", no_callouts)
    no_bullets = re.sub(r"^\s*[-*]\s*", "", no_markdown, flags=re.MULTILINE)
    return collapse_whitespace(no_bullets)


def collapse_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def normalize_term(term: str) -> str:
    cleaned = term.strip().strip(".,;:!?()[]{}<>\"'`")
    if re.fullmatch(r"[A-Z0-9-]{2,}", cleaned):
        return cleaned
    return cleaned.casefold()


def is_cjk_term(term: str) -> bool:
    return bool(term) and all("\u4e00" <= char <= "\u9fff" for char in term)


def is_display_term(term: str) -> bool:
    if not term:
        return False
    if re.fullmatch(r"[A-Z0-9-]{2,}", term):
        return True
    if is_cjk_term(term):
        return len(term) >= 3
    return len(term) >= 5


def term_sort_key(term: str) -> tuple[int, int, str]:
    return (
        1 if re.fullmatch(r"[A-Z0-9-]{2,}", term) else 0,
        len(term),
        term.casefold(),
    )


def unique_preserve(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        key = normalize_term(value)
        if not key or key in seen:
            continue
        seen.add(key)
        result.append(value)
    return result


def compact_display_terms(values: list[str]) -> list[str]:
    ordered = sorted(unique_preserve(values), key=term_sort_key, reverse=True)
    result: list[str] = []
    result_keys: list[str] = []

    for value in ordered:
        key = normalize_term(value)
        if any(key == existing or key in existing or existing in key for existing in result_keys):
            continue
        result.append(value)
        result_keys.append(key)

    return result


def extract_terms(text: str) -> set[str]:
    cleaned = strip_citations(text)
    if not cleaned:
        return set()

    terms: set[str] = set()

    for token in re.findall(r"\b[A-Z][A-Z0-9-]{1,}\b", cleaned):
        normalized = normalize_term(token)
        if normalized:
            terms.add(normalized)

    lowered = cleaned.lower()
    for token in re.findall(r"[a-z][a-z-]{3,}", lowered):
        if token in EN_STOPWORDS:
            continue
        terms.add(token)

    for phrase in re.findall(r"\b([A-Za-z][A-Za-z-]{2,}(?:\s+[A-Za-z][A-Za-z-]{2,}){1,2})\b", cleaned):
        collapsed = collapse_whitespace(phrase).lower()
        words = collapsed.split(" ")
        if any(word in EN_STOPWORDS for word in words):
            continue
        terms.add(collapsed)

    for segment in re.findall(r"[\u4e00-\u9fff]{2,}", cleaned):
        if len(segment) <= 8 and segment not in ZH_STOPWORDS:
            terms.add(segment)
        upper = min(4, len(segment))
        for width in range(2, upper + 1):
            for index in range(0, len(segment) - width + 1):
                piece = segment[index : index + width]
                if piece in ZH_STOPWORDS:
                    continue
                terms.add(piece)

    return {term for term in terms if term}


def extract_acronyms(text: str) -> set[str]:
    cleaned = strip_citations(text)
    return set(re.findall(r"\b[A-Z][A-Z0-9-]{1,}\b", cleaned))


def extract_theory_terms(text: str) -> set[str]:
    cleaned = strip_citations(text)
    if not cleaned:
        return set()

    theory_terms = extract_acronyms(cleaned)

    for match in re.findall(r"[A-Za-z][A-Za-z -]{0,40}(?:theory|framework|model)\b", cleaned, flags=re.IGNORECASE):
        phrase = collapse_whitespace(match).strip(" -")
        if len(phrase) >= 6:
            theory_terms.add(phrase.lower())

    for match in re.findall(r"[\u4e00-\u9fff]{2,10}(?:理论|模型|框架)", cleaned):
        if match not in ZH_STOPWORDS:
            theory_terms.add(match)

    return theory_terms


def extract_method_terms(text: str) -> set[str]:
    cleaned = strip_citations(text)
    if not cleaned:
        return set()

    lowered = cleaned.lower()
    method_terms = extract_acronyms(cleaned)

    for needle, display in METHOD_HINTS.items():
        if needle in lowered:
            method_terms.add(display)

    for match in re.findall(r"[\u4e00-\u9fff]{2,10}(?:追踪|纵向|横断|实验|问卷|访谈|回归|中介|调节|结构方程)", cleaned):
        if match not in ZH_STOPWORDS:
            method_terms.add(match)

    return method_terms


def joined_section(note: Note, names: list[str]) -> str:
    values = [strip_citations(note.sections.get(name, "")) for name in names]
    return "\n".join(value for value in values if value)


def build_normalized_text(note: Note) -> str:
    parts: list[str] = []
    if note.title:
        parts.append(f"标题: {note.title}")
    if note.journal:
        parts.append(f"期刊: {note.journal}")

    for key, label in (
        ("research_field", "研究领域"),
        ("theory_model", "理论框架"),
        ("methodology", "方法设计"),
        ("tags", "标签"),
    ):
        items = note.get_list(key)
        if items:
            parts.append(f"{label}: {'; '.join(items)}")

    for heading in SECTION_ORDER:
        section_text = strip_citations(note.sections.get(heading, ""))
        if section_text:
            parts.append(f"{heading}: {section_text[:1800]}")

    normalized = "\n".join(parts)
    return normalized[:12000]


def build_signals(note: Note) -> Signals:
    theory_items = unique_preserve(note.get_list("theory_model"))
    method_items = unique_preserve(note.get_list("methodology"))
    field_items = unique_preserve(note.get_list("research_field"))
    tag_items = [item for item in unique_preserve(note.get_list("tags")) if normalize_term(item) != "literature"]

    problem_text = joined_section(note, ["核心问题", "摘要"])
    context_text = joined_section(note, ["摘要", "与我研究的关联"])
    theory_text = joined_section(note, ["前言与文献综述", "核心问题", "摘要"])
    method_text = joined_section(note, ["实验数据与方法", "摘要"])
    conclusion_text = joined_section(note, ["核心结论"])

    theory_terms = extract_theory_terms(theory_text) | set(theory_items)
    method_terms = extract_method_terms(method_text) | set(method_items)
    problem_terms = extract_terms(problem_text) - theory_terms - method_terms
    context_terms = extract_terms(context_text) - theory_terms - method_terms
    conclusion_terms = extract_terms(conclusion_text) - theory_terms - method_terms

    for item in field_items + tag_items:
        normalized = normalize_term(item)
        if normalized:
            context_terms.add(normalized)

    normalized_text = build_normalized_text(note)
    content_hash = hashlib.sha256(normalized_text.encode("utf-8")).hexdigest()
    return Signals(
        normalized_text=normalized_text,
        content_hash=content_hash,
        problem_terms=problem_terms,
        context_terms=context_terms,
        theory_terms=theory_terms,
        method_terms=method_terms,
        conclusion_terms=conclusion_terms,
        theory_items=theory_items,
        method_items=method_items,
        field_items=field_items,
        tag_items=tag_items,
        problem_text=problem_text,
        conclusion_text=conclusion_text,
    )


def load_notes(root: Path, notes_dir: Path) -> list[Note]:
    notes: list[Note] = []
    for path in sorted(notes_dir.glob("*.md")):
        original_text = path.read_text(encoding="utf-8")
        frontmatter_raw, metadata, body = split_frontmatter(original_text)
        sections = parse_sections(body)
        relative_path = path.relative_to(root).as_posix()
        skeleton = Note(
            path=path,
            relative_path=relative_path,
            original_text=original_text,
            frontmatter_raw=frontmatter_raw,
            metadata=metadata,
            body=body,
            sections=sections,
            signals=Signals(
                normalized_text="",
                content_hash="",
                problem_terms=set(),
                context_terms=set(),
                theory_terms=set(),
                method_terms=set(),
                conclusion_terms=set(),
                theory_items=[],
                method_items=[],
                field_items=[],
                tag_items=[],
                problem_text="",
                conclusion_text="",
            ),
        )
        skeleton.signals = build_signals(skeleton)
        notes.append(skeleton)
    return notes


def load_embedding_config() -> EmbeddingConfig | None:
    api_key = os.getenv("RELATED_NOTES_OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None

    base_url = os.getenv("RELATED_NOTES_OPENAI_BASE_URL") or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1"
    model = os.getenv("RELATED_NOTES_EMBEDDING_MODEL") or os.getenv("OPENAI_EMBEDDING_MODEL") or "text-embedding-3-small"
    timeout_raw = os.getenv("RELATED_NOTES_EMBEDDING_TIMEOUT", "30")
    try:
        timeout = float(timeout_raw)
    except ValueError:
        timeout = 30.0

    return EmbeddingConfig(
        api_key=api_key,
        base_url=base_url.rstrip("/"),
        model=model,
        timeout=timeout,
    )


def load_cache(cache_path: Path) -> dict[str, object]:
    if not cache_path.exists():
        return {"version": CACHE_SCHEMA_VERSION, "notes": {}}

    try:
        payload = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"version": CACHE_SCHEMA_VERSION, "notes": {}}

    if payload.get("version") != CACHE_SCHEMA_VERSION or not isinstance(payload.get("notes"), dict):
        return {"version": CACHE_SCHEMA_VERSION, "notes": {}}
    return payload


def save_cache(cache_path: Path, cache_payload: dict[str, object]) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(cache_payload, ensure_ascii=False, indent=2), encoding="utf-8")


def prepare_cache_entries(
    notes: list[Note],
    cache_payload: dict[str, object],
    config: EmbeddingConfig | None,
) -> tuple[list[Note], dict[str, object]]:
    existing_notes = cache_payload.setdefault("notes", {})
    if not isinstance(existing_notes, dict):
        existing_notes = {}
        cache_payload["notes"] = existing_notes

    current_keys = {note.relative_path for note in notes}
    for stale_key in list(existing_notes.keys()):
        if stale_key not in current_keys:
            existing_notes.pop(stale_key, None)

    pending: list[Note] = []
    target_model = config.model if config else None

    for note in notes:
        cached = existing_notes.get(note.relative_path)
        if not isinstance(cached, dict):
            cached = {}

        cached_hash = cached.get("content_hash")
        cached_model = cached.get("embedding_model")
        cached_embedding = cached.get("embedding")

        if cached_hash != note.signals.content_hash or cached_model != target_model or not isinstance(cached_embedding, list):
            cached_embedding = None

        existing_notes[note.relative_path] = {
            "content_hash": note.signals.content_hash,
            "normalized_text": note.signals.normalized_text,
            "embedding_model": target_model,
            "embedding": cached_embedding,
        }

        if config and cached_embedding is None:
            pending.append(note)

    return pending, existing_notes


def fetch_embeddings_batch(config: EmbeddingConfig, texts: list[str]) -> list[list[float]]:
    url = f"{config.base_url}/embeddings"
    payload = json.dumps({"model": config.model, "input": texts}).encode("utf-8")
    request = urllib.request.Request(
        url=url,
        data=payload,
        headers={
            "Authorization": f"Bearer {config.api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=config.timeout) as response:
        body = response.read().decode("utf-8")

    data = json.loads(body)
    items = data.get("data")
    if not isinstance(items, list):
        raise RuntimeError("embedding response missing data array")

    indexed = sorted(items, key=lambda item: item.get("index", 0))
    embeddings: list[list[float]] = []
    for item in indexed:
        embedding = item.get("embedding")
        if not isinstance(embedding, list):
            raise RuntimeError("embedding response missing embedding vector")
        embeddings.append([float(value) for value in embedding])

    if len(embeddings) != len(texts):
        raise RuntimeError("embedding response count mismatch")
    return embeddings


def ensure_embeddings(
    notes: list[Note],
    cache_payload: dict[str, object],
    config: EmbeddingConfig | None,
) -> tuple[dict[str, list[float]], str]:
    pending, cache_notes = prepare_cache_entries(notes, cache_payload, config)
    if not config:
        embeddings = extract_cached_embeddings(notes, cache_notes)
        return embeddings, "disabled:no-api-key"

    if pending:
        try:
            batch_size = 32
            for start in range(0, len(pending), batch_size):
                batch = pending[start : start + batch_size]
                vectors = fetch_embeddings_batch(config, [note.signals.normalized_text for note in batch])
                for note, vector in zip(batch, vectors):
                    entry = cache_notes.setdefault(note.relative_path, {})
                    entry["embedding"] = vector
                    entry["embedding_model"] = config.model
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError, RuntimeError, json.JSONDecodeError) as exc:
            for note in pending:
                entry = cache_notes.setdefault(note.relative_path, {})
                entry["embedding"] = None
            print(f"[related-notes] embedding disabled, fallback to local scoring: {exc}", file=sys.stderr)
            return {}, f"disabled:api-error:{type(exc).__name__}"

    embeddings = extract_cached_embeddings(notes, cache_notes)
    if not embeddings:
        return {}, "disabled:no-valid-embedding"
    return embeddings, f"enabled:{config.model}"


def extract_cached_embeddings(notes: list[Note], cache_notes: dict[str, object]) -> dict[str, list[float]]:
    embeddings: dict[str, list[float]] = {}
    for note in notes:
        entry = cache_notes.get(note.relative_path)
        if not isinstance(entry, dict):
            continue
        vector = entry.get("embedding")
        if isinstance(vector, list) and vector:
            embeddings[note.relative_path] = [float(value) for value in vector]
    return embeddings


def compare_key(value: str) -> str:
    return normalize_term(value)


def shared_items(left: list[str], right: list[str], ignore: set[str] | None = None) -> list[str]:
    ignore_keys = {compare_key(item) for item in (ignore or set())}
    left_map = {compare_key(item): item.strip() for item in left if item.strip()}
    right_keys = {compare_key(item) for item in right if item.strip()}
    shared_keys = (set(left_map.keys()) & right_keys) - ignore_keys
    return sorted((left_map[key] for key in shared_keys), key=term_sort_key, reverse=True)


def shared_terms(left: set[str], right: set[str]) -> list[str]:
    raw = left & right
    display = [term for term in raw if is_display_term(term)]
    return compact_display_terms(display)


def has_strong_term(terms: list[str]) -> bool:
    for term in terms:
        if re.fullmatch(r"[A-Z0-9-]{2,}", term):
            return True
        if is_cjk_term(term) and len(term) >= 4:
            return True
        if len(term) >= 7:
            return True
    return False


def build_reason(label: str, values: list[str], score: float, suffix: str | None = None) -> Reason:
    detail = "、".join(compact_display_terms(values)[:4])
    if suffix:
        detail = f"{detail}；{suffix}" if detail else suffix
    return Reason(label=label, detail=detail, score=score)


def blocked_by_reason(term: str, blocked_terms: list[str]) -> bool:
    key = normalize_term(term)
    for blocked in blocked_terms:
        blocked_key = normalize_term(blocked)
        if key == blocked_key or key in blocked_key or blocked_key in key:
            return True
    return False


def direction_profile(text: str) -> tuple[bool, bool, bool]:
    lowered = strip_citations(text).lower()
    has_negation = any(marker in lowered for marker in NEGATION_MARKERS)
    has_up = any(marker in lowered for marker in UP_MARKERS)
    has_down = any(marker in lowered for marker in DOWN_MARKERS)
    return has_negation, has_up, has_down


def build_local_reasons(note: Note, other: Note) -> list[Reason]:
    reasons: list[Reason] = []

    shared_theory = unique_preserve(
        shared_items(note.signals.theory_items, other.signals.theory_items) +
        shared_terms(note.signals.theory_terms, other.signals.theory_terms)
    )
    if shared_theory:
        score = 5.5 + min(2.5, len(shared_theory) * 1.0)
        reasons.append(build_reason("同理论框架", shared_theory, score))

    shared_method = unique_preserve(
        shared_items(note.signals.method_items, other.signals.method_items) +
        shared_terms(note.signals.method_terms, other.signals.method_terms)
    )
    if shared_method:
        score = 4.5 + min(2.0, len(shared_method) * 0.8)
        reasons.append(build_reason("同方法设计", shared_method, score))

    theory_method_terms = compact_display_terms(shared_theory + shared_method)

    shared_problem = [
        term for term in shared_terms(note.signals.problem_terms, other.signals.problem_terms)
        if not blocked_by_reason(term, theory_method_terms)
    ]
    problem_anchor = len(shared_problem) >= 2 or has_strong_term(shared_problem)
    if problem_anchor:
        score = 5.0 + min(3.0, len(shared_problem) * 0.9)
        reasons.append(build_reason("同研究问题", shared_problem, score))

    shared_fields = shared_items(note.signals.field_items, other.signals.field_items)
    shared_tags = shared_items(note.signals.tag_items, other.signals.tag_items)
    shared_context = [
        term for term in shared_terms(note.signals.context_terms, other.signals.context_terms)
        if not blocked_by_reason(term, theory_method_terms)
    ]
    context_evidence = unique_preserve(shared_fields + shared_tags + shared_context)
    context_strength = len(shared_fields) * 1.8 + len(shared_tags) * 0.8 + min(2.5, len(shared_context) * 0.7)
    if context_strength >= 2.8 and context_evidence:
        score = 3.0 + min(3.5, context_strength)
        reasons.append(build_reason("同变量/对象/情境", context_evidence, score))

    shared_conclusion = [
        term for term in shared_terms(note.signals.conclusion_terms, other.signals.conclusion_terms)
        if not blocked_by_reason(term, theory_method_terms)
    ]
    if shared_conclusion and (problem_anchor or shared_theory or shared_method):
        note_profile = direction_profile(note.signals.conclusion_text)
        other_profile = direction_profile(other.signals.conclusion_text)
        direction_shift = note_profile != other_profile and (note_profile[1:] != other_profile[1:] or note_profile[0] != other_profile[0])
        suffix = "结论方向可能不同，可作对照" if direction_shift else "都落在相近结果链条上，可作对照"
        score = 3.2 + min(2.0, len(shared_conclusion) * 0.7) + (0.8 if direction_shift else 0.4)
        reasons.append(build_reason("结论互补/冲突", shared_conclusion, score, suffix=suffix))

    reasons.sort(key=lambda item: (-item.score, reason_order(item.label), item.label))
    return reasons


def reason_order(label: str) -> int:
    order = {
        "同研究问题": 0,
        "同变量/对象/情境": 1,
        "同理论框架": 2,
        "同方法设计": 3,
        "结论互补/冲突": 4,
    }
    return order.get(label, 99)


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right) or not left or not right:
        return 0.0

    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


def build_candidates(
    note: Note,
    notes: list[Note],
    embeddings: dict[str, list[float]],
) -> list[RelationCandidate]:
    staged: list[RelationCandidate] = []
    note_embedding = embeddings.get(note.relative_path)

    for other in notes:
        if other.path == note.path:
            continue

        reasons = build_local_reasons(note, other)
        if not reasons:
            continue

        local_score = sum(reason.score for reason in reasons)
        strong_reason = any(reason.label in {"同研究问题", "同理论框架", "同方法设计"} for reason in reasons)
        if local_score < 4.0 and not strong_reason:
            continue

        staged.append(
            RelationCandidate(
                note=other,
                local_score=local_score,
                final_score=local_score,
                semantic_similarity=0.0,
                reasons=reasons,
            )
        )

    staged.sort(key=lambda item: (-item.local_score, item.note.stem.casefold()))
    rerank_pool = staged[:CANDIDATE_LIMIT]

    for candidate in rerank_pool:
        other_embedding = embeddings.get(candidate.note.relative_path)
        if not note_embedding or not other_embedding:
            continue
        similarity = cosine_similarity(note_embedding, other_embedding)
        candidate.semantic_similarity = similarity
        candidate.final_score = candidate.local_score + max(0.0, similarity) * 4.0

    rerank_pool.sort(
        key=lambda item: (
            -item.final_score,
            -item.local_score,
            -item.semantic_similarity,
            item.note.stem.casefold(),
        )
    )
    return rerank_pool


def render_related_section(
    note: Note,
    notes: list[Note],
    embeddings: dict[str, list[float]],
) -> str:
    lines = [AUTO_HEADING, "", AUTO_NOTE, ""]

    candidates = build_candidates(note, notes, embeddings)
    visible = [candidate for candidate in candidates if candidate.final_score >= MIN_DISPLAY_SCORE][:DISPLAY_LIMIT]

    if not visible:
        if len(notes) <= 1:
            lines.append("- 当前库内只有这一篇文献，暂无可关联对象。")
        else:
            lines.append("- 当前库内暂无足够接近的文献；新增文献或补充笔记内容后会自动重算。")
        return "\n".join(lines).rstrip()

    for candidate in visible:
        reason_text = "；".join(
            f"{reason.label}：{reason.detail}"
            for reason in candidate.reasons[:2]
        )
        lines.append(f"- [[{candidate.note.stem}]]：{reason_text}。")

    return "\n".join(lines).rstrip()


def replace_or_insert_section(body: str, rendered_section: str) -> str:
    section_pattern = re.compile(
        r"^##\s*相关文献（自动更新）\s*$",
        flags=re.MULTILINE,
    )
    next_heading_pattern = re.compile(r"^##\s*", flags=re.MULTILINE)

    match = section_pattern.search(body)
    if match:
        next_match = next_heading_pattern.search(body, match.end())
        end = next_match.start() if next_match else len(body)
        prefix = body[: match.start()].rstrip()
        suffix = body[end:].lstrip()
        parts = [prefix, rendered_section]
        if suffix:
            parts.append(suffix)
        return "\n\n".join(part for part in parts if part)

    insert_at = None
    for heading in INSERT_BEFORE_HEADINGS:
        idx = body.find(heading)
        if idx != -1:
            insert_at = idx
            break

    if insert_at is None:
        return body.rstrip() + "\n\n" + rendered_section + "\n"

    prefix = body[:insert_at].rstrip()
    suffix = body[insert_at:].lstrip()
    return "\n\n".join(part for part in [prefix, rendered_section, suffix] if part)


def write_notes(notes: list[Note], embeddings: dict[str, list[float]]) -> int:
    updated = 0
    for note in notes:
        rendered = render_related_section(note, notes, embeddings)
        new_body = replace_or_insert_section(note.body, rendered)
        new_text = note.render_with_body(new_body)
        if new_text != note.original_text:
            note.path.write_text(new_text, encoding="utf-8")
            updated += 1
    return updated


def main() -> int:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
    notes_dir = root / "literature" / "notes"
    if not notes_dir.exists():
        print(f"notes directory not found: {notes_dir}")
        return 1

    notes = load_notes(root, notes_dir)
    cache_path = root / ".cache" / "related-notes" / "cache.json"
    cache_payload = load_cache(cache_path)
    config = load_embedding_config()
    embeddings, embedding_status = ensure_embeddings(notes, cache_payload, config)
    updated = write_notes(notes, embeddings)
    save_cache(cache_path, cache_payload)

    print(
        "refreshed related sections for "
        f"{len(notes)} notes; updated {updated} files; embedding_status={embedding_status}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
