#!/usr/bin/env python3
"""공개 포트폴리오의 문서 구조, 링크, 공개 범위를 검사한다."""

from __future__ import annotations

import json
import pathlib
import re
import sys
import unicodedata
from collections import Counter
from collections.abc import Iterator
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "portfolio-manifest.json"

REQUIRED_FILES = {
    "README.md",
    "PORTFOLIO.md",
    "PORTFOLIO-AX.md",
    "EVIDENCE.md",
    "portfolio-manifest.json",
    "docs/CASE-CONTRACT.md",
    "docs/PROJECTION-CONTRACT.md",
    "docs/PUBLIC-BOUNDARY.md",
}

REQUIRED_CASE_HEADINGS = [
    "문제",
    "제약",
    "역할",
    "판단",
    "수행",
    "확인",
    "근거",
]

ALLOWED_META_LABELS = {"분류", "범위", "참여", "사용자"}

FORBIDDEN_CASE_SECTIONS = {
    "## 면접 예상 질문",
    "## 인터뷰 예상 질문",
    "## Interview Hooks",
    "## 면접 대응",
    "## 리허설",
}

ALLOWED_CLASSIFICATIONS = {
    "sanitized-actual-work",
    "sanitized-actual-work-with-public-rnd-support",
    "private-personal-product",
    "public-rnd",
}

PRIVATE_NAME = "jsnet" "work" "corp"
FORBIDDEN_LITERALS = {
    f"{PRIVATE_NAME}-portfolio",
    f"{PRIVATE_NAME}.com",
    "tomtomjskim/idea-bank",
    "dna_project",
    "/Users/",
    "/home/",
    "/mnt/data",
    "sandbox:",
}

SECRET_PATTERNS = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"(?i)(?:api[_-]?key|token|password)\s*[:=]\s*['\"]?[A-Za-z0-9_./+=-]{20,}"),
]

MARKDOWN_LINK_RE = re.compile(r"\[[^\]\n]+\]\(([^)\n]+)\)")
ATX_HEADING_RE = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*)|$)")
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
BLANK_LINE_RE = re.compile(r"[ \t]*")
CASE_TITLE_RE = re.compile(r"# ([^ \t](?:.*[^ \t])?)")
CASE_SECTION_RE = re.compile(r"## ([^ \t](?:.*[^ \t])?)")
CLOSING_HEADING_RE = re.compile(r"[ \t]+#+$")
META_RE = re.compile(r"^- ([^: \t](?:[^:]*[^: \t])?): ([^ \t](?:.*[^ \t])?)$")
CASE_INLINE_MARKUP_RE = re.compile(
    r"[*`\[\]<>\\|]|(?<![A-Za-z0-9])_|_(?![A-Za-z0-9])|~~"
    r"|&(?:#[0-9]+|#[xX][0-9A-Fa-f]+|[A-Za-z][A-Za-z0-9]*);"
    r"|[\x00-\x1f\x7f\u0085\u2028\u2029]"
)
CASE_BLOCK_MARKUP_RE = re.compile(
    r"^(?: {4}| {0,3}(?:#{1,6}(?:[ \t]|$)|"
    r"(?:[-+*]|[0-9]{1,9}[.)])(?:[ \t]|$)|[-=]+[ \t]*$))"
)
EVIDENCE_ID_RE = re.compile(r"EV-[A-Z0-9]+(?:-[A-Z0-9]+)*")
EVIDENCE_ANCHOR = r"ev-[a-z0-9]+(?:-[a-z0-9]+)*"
EVIDENCE_ANCHOR_RE = re.compile(
    rf""" {{0,3}}<a[ \t]+id[ \t]*=[ \t]*(["'])({EVIDENCE_ANCHOR})\1[ \t]*>[ \t]*(?:</a>)?[ \t]*"""
)
EVIDENCE_LINK_RE = re.compile(
    rf"- \[([^\]\r\n]+)\]\(\.\./EVIDENCE\.md#({EVIDENCE_ANCHOR})\)"
)
PUBLIC_REPOSITORY_RE = re.compile(
    r"https://github\.com/tomtomjskim/(?!(?:\.{1,2})(?:/|$))[A-Za-z0-9_.-]+/?"
)
ASCII_ARROW_RE = re.compile(r"(?:-+|=+)>|<(?:-+|=+)")
FINAL_PERIODS = (".", "\u3002", "\uff0e", "\uff61")


def fail(errors: list[str]) -> None:
    if not errors:
        return
    print("포트폴리오 검증 실패:", file=sys.stderr)
    for error in errors:
        print(f"- {error}", file=sys.stderr)
    raise SystemExit(1)


def load_manifest(errors: list[str]) -> dict[str, Any] | None:
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except FileNotFoundError:
        errors.append("portfolio-manifest.json 파일이 없음")
        return None
    except json.JSONDecodeError as exc:
        errors.append(f"portfolio-manifest.json JSON 오류: {exc}")
        return None

    if not isinstance(data, dict):
        errors.append("portfolio-manifest.json 최상위 값은 객체여야 함")
        return None
    return data


def validate_required_files(errors: list[str]) -> None:
    for rel in sorted(REQUIRED_FILES):
        if not (ROOT / rel).is_file():
            errors.append(f"필수 파일 없음: {rel}")


def nonempty_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def ends_with_period(value: str) -> bool:
    return value.rstrip().endswith(FINAL_PERIODS)


def validate_text_list(
    value: Any,
    field: str,
    errors: list[str],
    *,
    minimum: int = 1,
    maximum: int | None = None,
) -> None:
    if not isinstance(value, list):
        errors.append(f"{field}는 문자열 목록이어야 함")
        return
    if len(value) < minimum or (maximum is not None and len(value) > maximum):
        count = f"{minimum}~{maximum}개" if maximum is not None else f"{minimum}개 이상"
        errors.append(f"{field}에는 항목이 {count} 필요함")
    for index, item in enumerate(value):
        if not nonempty_text(item):
            errors.append(f"{field}[{index}]는 비어 있지 않은 문자열이어야 함")
        elif ends_with_period(item):
            errors.append(f"{field}[{index}] 끝에 마침표를 사용할 수 없음")


def validate_short_text(value: Any, field: str, errors: list[str]) -> None:
    if not nonempty_text(value):
        errors.append(f"{field}는 비어 있지 않은 문자열이어야 함")
        return

    if ends_with_period(value):
        errors.append(f"{field} 끝에 마침표를 사용할 수 없음")

    arrow_names = {"ARROW", "ARROWS", "ARROWHEAD", "ARROWHEADS"}
    if ASCII_ARROW_RE.search(value) or any(
        arrow_names.intersection(unicodedata.name(char, "").split()) for char in value
    ):
        errors.append(f"{field}에 화살표를 사용할 수 없음")


def markdown_lines(lines: list[str]) -> Iterator[tuple[int, str]]:
    fence = ""
    for index, line in enumerate(lines):
        match = FENCE_RE.match(line)
        if fence:
            if match:
                marker, suffix = match.groups()
                if marker[0] == fence[0] and len(marker) >= len(fence) and not suffix.strip():
                    fence = ""
            continue
        if match:
            fence = match[1]
            continue
        yield index, line


def visible_lines(text: str) -> list[str]:
    text = re.sub(
        r"<!--.*?(?:-->|\Z)",
        lambda match: "\n" * match[0].count("\n"),
        text,
        flags=re.DOTALL,
    )
    return text.split("\n")


def heading(line: str) -> tuple[int, str] | None:
    match = ATX_HEADING_RE.match(line)
    if not match:
        return None
    marker, title = match.groups()
    title = re.sub(r"[ \t]+#+[ \t]*$", "", title or "").strip()
    return len(marker), title


def load_evidence_anchors() -> tuple[set[str], set[str]]:
    """근거 전체와 공개 개발 자료 절에 선언된 앵커를 읽는다."""
    path = ROOT / "EVIDENCE.md"
    if not path.is_file():
        return set(), set()

    anchors: set[str] = set()
    public_work_anchors: set[str] = set()
    section = ""
    for _, line in markdown_lines(visible_lines(path.read_text(encoding="utf-8"))):
        current_heading = heading(line)
        if current_heading and current_heading[0] <= 2:
            section = current_heading[1] if current_heading[0] == 2 else ""

        match = EVIDENCE_ANCHOR_RE.fullmatch(line)
        if match:
            anchor = match[2]
            anchors.add(anchor)
            if section == "공개 개발 자료":
                public_work_anchors.add(anchor)

    return anchors, public_work_anchors


def validate_removed_fields(value: Any, location: str, errors: list[str]) -> None:
    if isinstance(value, dict):
        for field, child in value.items():
            child_location = f"{location}.{field}"
            if field in {"question", "card"}:
                errors.append(f"{child_location}는 v2에서 허용되지 않음")
            validate_removed_fields(child, child_location, errors)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            validate_removed_fields(child, f"{location}[{index}]", errors)


def validate_site(site: Any, public_work_anchors: set[str], errors: list[str]) -> None:
    if not isinstance(site, dict):
        errors.append("site는 객체여야 함")
        return

    for field in ("intro", "about"):
        validate_text_list(site.get(field), f"site.{field}", errors)
    if not nonempty_text(site.get("role")):
        errors.append("site.role은 비어 있지 않은 문자열이어야 함")

    public_work = site.get("public_work")
    if not isinstance(public_work, list):
        errors.append("site.public_work는 목록이어야 함")
        return

    work_refs: set[str] = set()
    for index, work in enumerate(public_work):
        prefix = f"site.public_work[{index}]"
        if not isinstance(work, dict):
            errors.append(f"{prefix}는 객체여야 함")
            continue

        validate_short_text(work.get("title"), f"{prefix}.title", errors)
        if not nonempty_text(work.get("summary")):
            errors.append(f"{prefix}.summary는 비어 있지 않은 문자열이어야 함")
        repository = work.get("repository")
        if not isinstance(repository, str) or not PUBLIC_REPOSITORY_RE.fullmatch(repository):
            errors.append(f"{prefix}.repository는 https://github.com/tomtomjskim/ 아래 저장소 주소여야 함")

        ref = work.get("evidence_ref")
        if not isinstance(ref, str) or not EVIDENCE_ID_RE.fullmatch(ref):
            errors.append(f"{prefix}.evidence_ref는 근거 ID여야 함")
            continue
        if ref in work_refs:
            errors.append(f"{prefix}.evidence_ref 중복: {ref}")
        work_refs.add(ref)
        if ref.lower() not in public_work_anchors:
            errors.append(f"{prefix}.evidence_ref가 EVIDENCE.md의 공개 개발 자료에 없음: {ref}")


def validate_case_fields(
    case: dict[str, Any], prefix: str, evidence_anchors: set[str], errors: list[str]
) -> list[str] | None:
    validate_short_text(case.get("title"), f"{prefix}.title", errors)
    validate_text_list(case.get("summary"), f"{prefix}.summary", errors, minimum=2, maximum=3)

    meta = case.get("meta")
    if not isinstance(meta, list) or not meta:
        errors.append(f"{prefix}.meta는 비어 있지 않은 목록이어야 함")
    else:
        labels: set[str] = set()
        for index, item in enumerate(meta):
            item_prefix = f"{prefix}.meta[{index}]"
            if not isinstance(item, dict) or set(item) != {"label", "value"}:
                errors.append(f"{item_prefix}는 label과 value를 가진 객체여야 함")
                continue
            label = item["label"]
            if not isinstance(label, str) or label not in ALLOWED_META_LABELS:
                errors.append(f"{item_prefix}.label은 분류·범위·참여·사용자 중 하나여야 함")
            else:
                if label in labels:
                    errors.append(f"{item_prefix}.label 중복: {label}")
                labels.add(label)
            validate_short_text(item["value"], f"{item_prefix}.value", errors)
        if "분류" not in labels:
            errors.append(f"{prefix}.meta에 분류 항목이 필요함")

    refs = case.get("evidence_refs")
    if not isinstance(refs, list) or not refs:
        errors.append(f"{prefix}.evidence_refs는 비어 있지 않은 목록이어야 함")
        return None

    anchors = []
    for ref in refs:
        if not isinstance(ref, str) or not EVIDENCE_ID_RE.fullmatch(ref):
            errors.append(f"{prefix}.evidence_refs에 잘못된 근거 ID가 있음: {ref!r}")
            continue
        anchor = ref.lower()
        if anchor not in evidence_anchors:
            errors.append(f"{prefix}.evidence_refs에 EVIDENCE.md 앵커가 없는 근거 ID가 있음: {ref}")
        anchors.append(anchor)
    return anchors


def is_case_plain_text(text: str) -> bool:
    return nonempty_text(text) and not CASE_INLINE_MARKUP_RE.search(text)


def validate_case_document(
    path: pathlib.Path,
    case: dict[str, Any],
    refs: list[str] | None,
    evidence_anchors: set[str],
    errors: list[str],
) -> None:
    case_file = case["file"]
    text = path.read_text(encoding="utf-8")
    for forbidden in sorted(FORBIDDEN_CASE_SECTIONS):
        if forbidden in text:
            errors.append(f"{case_file}: 공개 사례에 내부 면접 자료가 포함됨: {forbidden}")

    lines = [
        (number, line)
        for number, line in enumerate(text.split("\n"), start=1)
        if not BLANK_LINE_RE.fullmatch(line)
    ]
    title_match = CASE_TITLE_RE.fullmatch(lines[0][1]) if lines else None
    title = title_match[1] if title_match else ""
    if not is_case_plain_text(title) or CLOSING_HEADING_RE.search(title):
        errors.append(f"{case_file}: 문서 첫 내용은 '# 제목' 형식의 일반 텍스트여야 함")
        return
    if title != case.get("title"):
        errors.append(f"{case_file}: manifest 제목이 문서 H1과 일치하지 않음")

    meta = []
    sections: list[tuple[str, list[tuple[int, str]]]] = []
    for number, line in lines[1:]:
        section_match = CASE_SECTION_RE.fullmatch(line)
        if section_match:
            section = section_match[1]
            if is_case_plain_text(section) and not CLOSING_HEADING_RE.search(section):
                sections.append((section, []))
                continue

        if sections:
            sections[-1][1].append((number, line))
            continue

        match = META_RE.fullmatch(line)
        if not match or not all(is_case_plain_text(value) for value in match.groups()):
            errors.append(f"{case_file}:{number}: 메타 항목은 일반 텍스트로 '- 라벨: 값' 형식이어야 함")
            continue
        meta.append({"label": match[1], "value": match[2]})

    if not meta:
        errors.append(f"{case_file}: 메타 항목이 하나 이상 있어야 함")
    if meta != case.get("meta"):
        errors.append(f"{case_file}: manifest 메타가 문서의 라벨, 값, 순서와 일치하지 않음")

    section_names = [name for name, _ in sections]
    if section_names != REQUIRED_CASE_HEADINGS:
        expected = ", ".join(REQUIRED_CASE_HEADINGS)
        actual = ", ".join(section_names) or "(없음)"
        errors.append(f"{case_file}: 사례 절 구성 오류. 기대 순서: {expected}. 발견: {actual}")

    for name, body in sections:
        if not body:
            errors.append(f"{case_file}: '{name}' 절에 본문이 필요함")
        if name != "근거":
            for number, line in body:
                item = line[2:]
                if (
                    not line.startswith("- ")
                    or not is_case_plain_text(item)
                    or CASE_BLOCK_MARKUP_RE.match(item)
                    or item.endswith("  ")
                ):
                    errors.append(f"{case_file}:{number}: 사례 본문에는 '- '로 시작하는 일반 텍스트 목록만 허용함")
                elif ends_with_period(item):
                    errors.append(f"{case_file}:{number}: 목록 항목 끝에 마침표를 사용할 수 없음")
            continue

        linked_anchors = []
        for number, line in body:
            match = EVIDENCE_LINK_RE.fullmatch(line)
            if not match or not is_case_plain_text(match[1]):
                errors.append(f"{case_file}:{number}: 근거 절에는 EVIDENCE.md 앵커 링크 목록만 허용함")
                continue
            if ends_with_period(match[1]):
                errors.append(f"{case_file}:{number}: 근거 링크 문구 끝에 마침표를 사용할 수 없음")
            anchor = match[2]
            linked_anchors.append(anchor)
            if anchor not in evidence_anchors:
                errors.append(f"{case_file}:{number}: EVIDENCE.md에 없는 앵커: {anchor}")

        if refs is not None and Counter(linked_anchors) != Counter(refs):
            errors.append(f"{case_file}: 근거 절 링크가 manifest evidence_refs와 일치하지 않음")


def validate_manifest(data: dict[str, Any], errors: list[str]) -> None:
    validate_removed_fields(data, "portfolio-manifest.json", errors)
    if data.get("schema_version") != "2.0":
        errors.append("schema_version은 2.0이어야 함")
    if data.get("content_role") != "canonical-public-portfolio-source":
        errors.append("content_role 값이 올바르지 않음")
    if data.get("source_repository") != "tomtomjskim/portfolio":
        errors.append("source_repository 값이 올바르지 않음")

    policy = data.get("projection_policy")
    if not isinstance(policy, dict):
        errors.append("projection_policy는 객체여야 함")
    else:
        if policy.get("source_branch") != "main":
            errors.append("projection_policy.source_branch는 main이어야 함")
        if policy.get("allows_duplicate_full_case_prose") is not False:
            errors.append("전체 사례 문장 중복 관리는 허용하지 않음")

    evidence_anchors, public_work_anchors = load_evidence_anchors()
    validate_site(data.get("site"), public_work_anchors, errors)

    view_case_refs: list[tuple[str, str, str]] = []
    views = data.get("views")
    if not isinstance(views, list) or not views:
        errors.append("views는 비어 있지 않은 목록이어야 함")
    else:
        view_ids: set[str] = set()
        for index, view in enumerate(views):
            prefix = f"views[{index}]"
            if not isinstance(view, dict):
                errors.append(f"{prefix}는 객체여야 함")
                continue

            view_id = view.get("id")
            if not isinstance(view_id, str) or not view_id:
                errors.append(f"{prefix}.id가 필요함")
                view_id = prefix
            elif view_id in view_ids:
                errors.append(f"중복 view id: {view_id}")
            else:
                view_ids.add(view_id)

            file_name = view.get("file")
            if not isinstance(file_name, str) or not (ROOT / file_name).is_file():
                errors.append(f"view 파일 없음: {file_name!r}")

            for field in ("primary_cases", "supporting_cases"):
                values = view.get(field)
                if not isinstance(values, list):
                    errors.append(f"{prefix}.{field}는 목록이어야 함")
                    continue
                for value in values:
                    if not isinstance(value, str) or not value:
                        errors.append(f"{prefix}.{field}에 잘못된 case id가 있음")
                    else:
                        view_case_refs.append((view_id, field, value))

    cases = data.get("cases")
    if not isinstance(cases, list) or not cases:
        errors.append("cases는 비어 있지 않은 목록이어야 함")
        return

    ids: set[str] = set()
    slugs: set[str] = set()
    orders: set[int] = set()

    for index, case in enumerate(cases):
        prefix = f"cases[{index}]"
        if not isinstance(case, dict):
            errors.append(f"{prefix}는 객체여야 함")
            continue

        case_id = case.get("id")
        slug = case.get("slug")
        order = case.get("order")
        case_file = case.get("file")
        classification = case.get("classification")

        if not isinstance(case_id, str) or not case_id:
            errors.append(f"{prefix}.id가 필요함")
        elif case_id in ids:
            errors.append(f"중복 case id: {case_id}")
        else:
            ids.add(case_id)

        if not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            errors.append(f"{prefix}.slug는 kebab-case여야 함")
        elif slug in slugs:
            errors.append(f"중복 case slug: {slug}")
        else:
            slugs.add(slug)

        if type(order) is not int or order < 1:
            errors.append(f"{prefix}.order는 양의 정수여야 함")
        elif order in orders:
            errors.append(f"중복 case order: {order}")
        else:
            orders.add(order)

        if not isinstance(classification, str) or classification not in ALLOWED_CLASSIFICATIONS:
            errors.append(f"{prefix}.classification 값이 올바르지 않음: {classification!r}")

        refs = validate_case_fields(case, prefix, evidence_anchors, errors)
        if not nonempty_text(case_file):
            errors.append(f"{prefix}.file이 필요함")
            continue

        path = ROOT / case_file
        cases_dir = ROOT / "cases"
        if path.parent != cases_dir or path.resolve().parent != cases_dir:
            errors.append(f"case 파일은 cases/ 바로 아래에 있어야 함: {case_file}")
            continue
        if not path.is_file():
            errors.append(f"case 파일 없음: {case_file}")
            continue

        validate_case_document(path, case, refs, evidence_anchors, errors)

    if orders and orders != set(range(1, len(cases) + 1)):
        errors.append("case order는 1부터 연속이어야 함")

    for view_id, field, case_id in view_case_refs:
        if case_id not in ids:
            errors.append(f"view {view_id}.{field}가 존재하지 않는 case를 참조함: {case_id}")


def normalize_link_target(raw: str) -> str:
    target = raw.strip().strip("'\"")
    if " " in target:
        target = target.split(" ", 1)[0]
    return target.split("#", 1)[0]


def validate_markdown_links(errors: list[str]) -> None:
    for path in sorted(ROOT.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(ROOT)
        for match in MARKDOWN_LINK_RE.finditer(text):
            target = normalize_link_target(match.group(1))
            if not target or target.startswith(("#", "mailto:")) or "://" in target:
                continue
            candidate = (path.parent / target).resolve()
            try:
                candidate.relative_to(ROOT)
            except ValueError:
                errors.append(f"{rel}: 저장소 밖으로 나가는 링크: {target}")
                continue
            if not candidate.exists():
                errors.append(f"{rel}: 깨진 상대 링크: {target}")


def validate_public_boundary(errors: list[str]) -> None:
    files = [
        path
        for path in ROOT.rglob("*")
        if path.is_file() and path.suffix.lower() in {".md", ".json", ".py", ".yml", ".yaml"}
    ]
    for path in files:
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(ROOT)
        if rel == pathlib.Path("scripts/validate_portfolio.py"):
            continue
        for literal in FORBIDDEN_LITERALS:
            if literal in text:
                errors.append(f"{rel}: 공개 금지 문자열 발견: {literal}")
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                errors.append(f"{rel}: credential 의심 패턴 발견: {pattern.pattern}")


def main() -> None:
    errors: list[str] = []
    validate_required_files(errors)
    data = load_manifest(errors)
    if data is not None:
        validate_manifest(data, errors)
    validate_markdown_links(errors)
    validate_public_boundary(errors)
    fail(errors)

    print(f"확인 완료: 포트폴리오 문서 구조와 공개 범위 통과 ({len(data['cases'])}개 사례)")


if __name__ == "__main__":
    main()
