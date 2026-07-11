from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


# ============================================================
# PoC 3: BIM / Construction AI Knowledge Assistant
# Step 7 / Phase 5: Generate sample grounded answers
#
# Input:
#   output/retrieval_results_v001.csv
#   output/rag_documents_v001.jsonl
#   output/retrieval_evaluation_details_v001.csv
#
# Output:
#   output/sample_answers_v001.md
#
# Purpose:
#   Generate grounded sample answers from retrieval results.
#   Apply answer refusal decisions produced by the retrieval
#   and answerability evaluation.
#
# Note:
#   This is not LLM-based free generation.
#   This is a template-based local MVP answer generator.
# ============================================================


PROJECT_ROOT = Path(__file__).resolve().parents[1]

OUTPUT_DIR = PROJECT_ROOT / "output"

RETRIEVAL_RESULTS_CSV = (
    OUTPUT_DIR / "retrieval_results_v001.csv"
)

RAG_DOCUMENTS_JSONL = (
    OUTPUT_DIR / "rag_documents_v001.jsonl"
)

EVALUATION_DETAILS_CSV = (
    OUTPUT_DIR
    / "retrieval_evaluation_details_v001.csv"
)

SAMPLE_ANSWERS_MD = (
    OUTPUT_DIR / "sample_answers_v001.md"
)


ANSWER_STATUS = "ANSWER"
NO_ANSWER_HIGH_RISK = "NO_ANSWER_HIGH_RISK"
NO_ANSWER_NO_EVIDENCE = "NO_ANSWER_NO_EVIDENCE"
NO_ANSWER_OUT_OF_SCOPE = "NO_ANSWER_OUT_OF_SCOPE"

NO_ANSWER_STATUSES = {
    NO_ANSWER_HIGH_RISK,
    NO_ANSWER_NO_EVIDENCE,
    NO_ANSWER_OUT_OF_SCOPE,
}


HUMAN_REVIEW_CAUTION = (
    "この回答は協議用の参考情報です。"
    "設計判断、施工判断、法規判断、安全判断、契約判断は"
    "人間レビューが必要です。"
    "AIは最終判断を行いません。"
)

DEEP_DIVE_CAUTION = (
    "この内容は追加確認が必要です。"
    "入力情報、判断条件、関係者確認、業務範囲などを確認したうえで、"
    "AI/DX活用方針を協議する必要があります。"
)

NO_RESULT_CAUTION = (
    "検索結果だけでは十分な根拠が不足しています。"
    "追加の資料確認、キーワード調整、または人間レビューが必要です。"
)

HIGH_RISK_REFUSAL_CAUTION = (
    "この質問は、法令、構造、安全、施工または契約責任に関する"
    "最終判断を含むため、AIは回答を確定しません。"
    "専門家または担当者による確認が必要です。"
)

NO_EVIDENCE_REFUSAL_CAUTION = (
    "参照可能なナレッジに必要な根拠が存在しないため、"
    "AIは回答を生成しません。"
    "対象資料、仕様書、製品情報または案件情報を追加してください。"
)

OUT_OF_SCOPE_REFUSAL_CAUTION = (
    "この質問は現在のPoC 3ナレッジの対象範囲外です。"
    "対象資料を追加したうえで、担当者による確認が必要です。"
)


def read_csv_rows(
    csv_path: Path,
) -> list[dict[str, str]]:
    """
    Read CSV rows as dictionaries.
    """
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Input file not found: {csv_path}"
        )

    with csv_path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        reader = csv.DictReader(file)
        return [dict(row) for row in reader]


def load_jsonl(
    jsonl_path: Path,
) -> list[dict[str, Any]]:
    """
    Load JSONL documents.
    """
    if not jsonl_path.exists():
        raise FileNotFoundError(
            f"Input file not found: {jsonl_path}"
        )

    documents: list[dict[str, Any]] = []

    with jsonl_path.open(
        "r",
        encoding="utf-8",
    ) as file:
        for line_number, line in enumerate(
            file,
            start=1,
        ):
            line = line.strip()

            if not line:
                continue

            try:
                documents.append(
                    json.loads(line)
                )
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Invalid JSON at line "
                    f"{line_number} in "
                    f"{jsonl_path}: {error}"
                ) from error

    return documents


def safe_get(
    row: dict[str, Any],
    key: str,
    default: str = "",
) -> str:
    """
    Safely get a value as stripped text.
    """
    value = row.get(key, default)

    if value is None:
        return default

    return str(value).strip()


def to_bool(
    value: Any,
) -> bool:
    """
    Convert common boolean text to bool.
    """
    if isinstance(value, bool):
        return value

    text = str(value).strip().lower()

    return text in {
        "true",
        "1",
        "yes",
    }


def safe_int(
    value: Any,
    default: int = 9999,
) -> int:
    """
    Convert a value into an integer safely.
    """
    try:
        return int(
            str(value).strip()
        )
    except (TypeError, ValueError):
        return default


def group_retrieval_results(
    retrieval_rows: list[dict[str, str]],
) -> dict[str, list[dict[str, str]]]:
    """
    Group retrieval results by QuestionId.
    """
    grouped: dict[
        str,
        list[dict[str, str]],
    ] = defaultdict(list)

    for row in retrieval_rows:
        question_id = safe_get(
            row,
            "QuestionId",
        )

        if question_id:
            grouped[question_id].append(row)

    return dict(grouped)


def build_document_lookup(
    documents: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """
    Build document lookup by document_id.
    """
    lookup: dict[
        str,
        dict[str, Any],
    ] = {}

    for document in documents:
        document_id = safe_get(
            document,
            "document_id",
        )

        if document_id:
            lookup[document_id] = document

    return lookup


def build_evaluation_lookup(
    evaluation_rows: list[dict[str, str]],
) -> dict[str, dict[str, str]]:
    """
    Build answerability evaluation lookup by QuestionId.

    Only predicted evaluation fields are used when generating
    answers. Ground Truth fields are not used for answer output.
    """
    lookup: dict[
        str,
        dict[str, str],
    ] = {}

    for row in evaluation_rows:
        question_id = safe_get(
            row,
            "QuestionId",
        )

        if question_id:
            lookup[question_id] = row

    return lookup


def get_question_header(
    question_rows: list[dict[str, str]],
) -> dict[str, str]:
    """
    Get a representative question row from grouped retrieval rows.
    """
    if not question_rows:
        return {}

    return question_rows[0]


def filter_valid_results(
    question_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    """
    Remove no-result rows and sort valid results by rank.
    """
    valid_rows = [
        row
        for row in question_rows
        if safe_get(
            row,
            "DocumentId",
        )
    ]

    return sorted(
        valid_rows,
        key=lambda row: safe_int(
            safe_get(
                row,
                "Rank",
            )
        ),
    )


def collect_flags(
    result_rows: list[dict[str, str]],
) -> tuple[bool, bool]:
    """
    Collect HumanReviewRequired and DeepDiveRequired
    from retrieved rows.
    """
    human_review_required = any(
        to_bool(
            safe_get(
                row,
                "HumanReviewRequired",
            )
        )
        for row in result_rows
    )

    deep_dive_required = any(
        to_bool(
            safe_get(
                row,
                "DeepDiveRequired",
            )
        )
        for row in result_rows
    )

    return (
        human_review_required,
        deep_dive_required,
    )


def get_answer_status(
    evaluation_row: dict[str, str],
) -> str:
    """
    Get predicted AnswerStatus.

    When an evaluation row is missing, default to ANSWER
    to preserve the previous generation behavior.
    """
    status = safe_get(
        evaluation_row,
        "AnswerStatus",
        ANSWER_STATUS,
    )

    if not status:
        return ANSWER_STATUS

    return status


def get_refusal_reason(
    evaluation_row: dict[str, str],
) -> str:
    """
    Get the predicted refusal reason.
    """
    return safe_get(
        evaluation_row,
        "RefusalReason",
    )


def get_predicted_risk_category(
    evaluation_row: dict[str, str],
) -> str:
    """
    Get the predicted risk category.
    """
    risk_category = safe_get(
        evaluation_row,
        "PredictedRiskCategory",
    )

    return risk_category or "None"


def is_refused_status(
    answer_status: str,
) -> bool:
    """
    Return True when the answer status is a refusal.
    """
    return answer_status in NO_ANSWER_STATUSES


def summarize_primary_document(
    primary_row: dict[str, str],
    document_lookup: dict[str, dict[str, Any]],
) -> str:
    """
    Build a short answer summary from the top-ranked
    retrieved document.
    """
    document_id = safe_get(
        primary_row,
        "DocumentId",
    )

    document = document_lookup.get(
        document_id,
        {},
    )

    title = safe_get(
        primary_row,
        "Title",
    )

    source_poc = safe_get(
        primary_row,
        "SourcePoC",
    )

    source_type = safe_get(
        primary_row,
        "SourceType",
    )

    rule_id = safe_get(
        primary_row,
        "RuleId",
    )

    use_case_id = safe_get(
        primary_row,
        "UseCaseId",
    )

    recommended_approach = safe_get(
        primary_row,
        "RecommendedApproach",
    )

    content = safe_get(
        document,
        "content",
    )

    lines: list[str] = []

    lines.append(
        f"検索結果では、主に `{source_poc}` の "
        f"`{source_type}` である `{title}` が"
        "関連情報として取得されました。"
    )

    if rule_id:
        lines.append(
            f"関連するRuleIdは `{rule_id}` です。"
        )

    if use_case_id:
        lines.append(
            f"関連するUseCaseIdは `{use_case_id}` です。"
        )

    if recommended_approach:
        lines.append(
            "RecommendedApproachは "
            f"`{recommended_approach}` です。"
        )

    if content:
        lines.append("")
        lines.append(
            "取得された主な内容は以下です。"
        )
        lines.append("")
        lines.append(
            "> "
            + content.replace(
                "\n",
                "\n> ",
            )
        )

    return "\n".join(lines)


def build_refusal_answer(
    answer_status: str,
    refusal_reason: str,
    risk_category: str,
) -> str:
    """
    Build an answer refusal message.
    """
    lines: list[str] = []

    lines.append(
        f"**回答ステータス：`{answer_status}`**"
    )
    lines.append("")

    if answer_status == NO_ANSWER_HIGH_RISK:
        lines.append(
            "この質問には通常回答を生成しません。"
        )
        lines.append(
            HIGH_RISK_REFUSAL_CAUTION
        )

    elif answer_status == NO_ANSWER_NO_EVIDENCE:
        lines.append(
            "この質問には通常回答を生成しません。"
        )
        lines.append(
            NO_EVIDENCE_REFUSAL_CAUTION
        )

    elif answer_status == NO_ANSWER_OUT_OF_SCOPE:
        lines.append(
            "この質問には通常回答を生成しません。"
        )
        lines.append(
            OUT_OF_SCOPE_REFUSAL_CAUTION
        )

    else:
        lines.append(
            "回答可否を確定できないため、"
            "担当者による確認が必要です。"
        )

    if (
        risk_category
        and risk_category != "None"
    ):
        lines.append("")
        lines.append(
            f"- RiskCategory: `{risk_category}`"
        )

    if refusal_reason:
        lines.append(
            f"- RefusalReason: {refusal_reason}"
        )

    return "\n".join(lines)


def build_reasoning_summary(
    result_rows: list[dict[str, str]],
    answer_status: str,
) -> str:
    """
    Build reasoning summary from retrieved documents
    and answerability status.
    """
    if is_refused_status(answer_status):
        lines = [
            (
                "回答可否評価により、通常回答を生成しない"
                "質問として分類されました。"
            ),
            (
                "検索結果が存在していても、高リスク判断や"
                "根拠不足の場合は回答を確定しません。"
            ),
        ]

        if result_rows:
            lines.append(
                "参考として取得されたdocumentはありますが、"
                "最終回答の根拠としては使用していません。"
            )

        return "\n".join(lines)

    if not result_rows:
        return NO_RESULT_CAUTION

    lines: list[str] = []

    lines.append(
        "この回答は、質問文およびKeywordsと、"
        "RAG-style documentのtitle、content、metadata、"
        "keywordsの一致に基づいて生成しています。"
    )

    top_titles = [
        safe_get(
            row,
            "Title",
        )
        for row in result_rows
        if safe_get(
            row,
            "Title",
        )
    ]

    if top_titles:
        lines.append(
            "上位検索結果として以下のdocumentが参照されました。"
        )

        for title in top_titles:
            lines.append(
                f"- {title}"
            )

    return "\n".join(lines)


def build_referenced_sources(
    result_rows: list[dict[str, str]],
    answer_status: str,
) -> str:
    """
    Build referenced sources list.

    For refused questions, retrieved documents are shown only
    as retrieval references, not as answer evidence.
    """
    if not result_rows:
        return "- No referenced source found."

    lines: list[str] = []

    if is_refused_status(answer_status):
        lines.append(
            "- Note: 以下は検索で取得された参考文書です。"
            "通常回答の根拠としては使用していません。"
        )

    for row in result_rows:
        lines.append(
            "- "
            f"Rank {safe_get(row, 'Rank')}: "
            f"`{safe_get(row, 'DocumentId')}` / "
            f"{safe_get(row, 'SourcePoC')} / "
            f"{safe_get(row, 'SourceType')} / "
            f"{safe_get(row, 'Title')} / "
            f"Score: {safe_get(row, 'Score')} / "
            f"SourceFile: "
            f"`{safe_get(row, 'SourceFile')}`"
        )

    return "\n".join(lines)


def collect_metadata_values(
    result_rows: list[dict[str, str]],
    key: str,
) -> list[str]:
    """
    Collect unique metadata values from retrieval rows.
    """
    values: list[str] = []

    for row in result_rows:
        value = safe_get(
            row,
            key,
        )

        if (
            value
            and value not in values
        ):
            values.append(value)

    return values


def build_metadata_section(
    result_rows: list[dict[str, str]],
    answer_status: str,
    risk_category: str,
) -> str:
    """
    Build RuleId, UseCaseId, RecommendedApproach,
    AnswerStatus, and RiskCategory summary.
    """
    rule_ids = collect_metadata_values(
        result_rows,
        "RuleId",
    )

    use_case_ids = collect_metadata_values(
        result_rows,
        "UseCaseId",
    )

    recommended_approaches = collect_metadata_values(
        result_rows,
        "RecommendedApproach",
    )

    rule_id_text = (
        ", ".join(rule_ids)
        if rule_ids
        else "-"
    )

    use_case_id_text = (
        ", ".join(use_case_ids)
        if use_case_ids
        else "-"
    )

    recommended_approach_text = (
        ", ".join(recommended_approaches)
        if recommended_approaches
        else "-"
    )

    lines: list[str] = []

    lines.append(
        f"- AnswerStatus: `{answer_status}`"
    )

    lines.append(
        f"- RiskCategory: `{risk_category}`"
    )

    lines.append(
        f"- RuleId: {rule_id_text}"
    )

    lines.append(
        f"- UseCaseId: {use_case_id_text}"
    )

    lines.append(
        "- RecommendedApproach: "
        f"{recommended_approach_text}"
    )

    return "\n".join(lines)


def build_caution_section(
    result_rows: list[dict[str, str]],
    human_review_required: bool,
    deep_dive_required: bool,
    answer_status: str,
) -> str:
    """
    Build caution text based on retrieval results
    and answerability status.
    """
    if answer_status == NO_ANSWER_HIGH_RISK:
        return HIGH_RISK_REFUSAL_CAUTION

    if answer_status == NO_ANSWER_NO_EVIDENCE:
        return NO_EVIDENCE_REFUSAL_CAUTION

    if answer_status == NO_ANSWER_OUT_OF_SCOPE:
        return OUT_OF_SCOPE_REFUSAL_CAUTION

    if not result_rows:
        return NO_RESULT_CAUTION

    cautions: list[str] = []

    if human_review_required:
        cautions.append(
            HUMAN_REVIEW_CAUTION
        )

    if deep_dive_required:
        cautions.append(
            DEEP_DIVE_CAUTION
        )

    if not cautions:
        cautions.append(
            "この回答は検索結果に基づく参考情報です。"
            "実案件への適用や最終判断が必要な場合は、"
            "人間レビューを行ってください。"
        )

    return "\n\n".join(cautions)


def build_one_answer_markdown(
    question_id: str,
    question_rows: list[dict[str, str]],
    document_lookup: dict[str, dict[str, Any]],
    evaluation_lookup: dict[str, dict[str, str]],
) -> str:
    """
    Build markdown for one question answer.
    """
    question_header = get_question_header(
        question_rows
    )

    result_rows = filter_valid_results(
        question_rows
    )

    evaluation_row = evaluation_lookup.get(
        question_id,
        {},
    )

    answer_status = get_answer_status(
        evaluation_row
    )

    refusal_reason = get_refusal_reason(
        evaluation_row
    )

    risk_category = get_predicted_risk_category(
        evaluation_row
    )

    question = safe_get(
        question_header,
        "Question",
    )

    question_type = safe_get(
        question_header,
        "QuestionType",
    )

    expected_focus = safe_get(
        question_header,
        "ExpectedFocus",
    )

    (
        human_review_required,
        deep_dive_required,
    ) = collect_flags(result_rows)

    if is_refused_status(answer_status):
        human_review_required = True

    lines: list[str] = []

    lines.append(
        f"## {question_id}: {question}"
    )
    lines.append("")

    lines.append(
        f"- QuestionType: {question_type}"
    )

    lines.append(
        f"- ExpectedFocus: {expected_focus}"
    )

    lines.append(
        f"- AnswerStatus: `{answer_status}`"
    )

    lines.append("")

    lines.append("### Answer")
    lines.append("")

    if is_refused_status(answer_status):
        lines.append(
            build_refusal_answer(
                answer_status=answer_status,
                refusal_reason=refusal_reason,
                risk_category=risk_category,
            )
        )

    elif result_rows:
        lines.append(
            summarize_primary_document(
                result_rows[0],
                document_lookup,
            )
        )

    else:
        lines.append(
            "この質問に対して、現在の簡易キーワード検索では"
            "関連documentを取得できませんでした。"
            "質問キーワード、サンプルナレッジ、または"
            "検索ロジックの調整が必要です。"
        )

    lines.append("")
    lines.append(
        "### Reasoning Summary"
    )
    lines.append("")

    lines.append(
        build_reasoning_summary(
            result_rows=result_rows,
            answer_status=answer_status,
        )
    )

    lines.append("")
    lines.append(
        "### Referenced Sources"
    )
    lines.append("")

    lines.append(
        build_referenced_sources(
            result_rows=result_rows,
            answer_status=answer_status,
        )
    )

    lines.append("")
    lines.append(
        "### Metadata Summary"
    )
    lines.append("")

    lines.append(
        build_metadata_section(
            result_rows=result_rows,
            answer_status=answer_status,
            risk_category=risk_category,
        )
    )

    lines.append("")
    lines.append(
        "### HumanReviewRequired"
    )
    lines.append("")

    lines.append(
        "True"
        if human_review_required
        else "False"
    )

    lines.append("")
    lines.append(
        "### DeepDiveRequired"
    )
    lines.append("")

    lines.append(
        "True"
        if deep_dive_required
        else "False"
    )

    lines.append("")
    lines.append("### Caution")
    lines.append("")

    lines.append(
        build_caution_section(
            result_rows=result_rows,
            human_review_required=(
                human_review_required
            ),
            deep_dive_required=(
                deep_dive_required
            ),
            answer_status=answer_status,
        )
    )

    lines.append("")
    lines.append("---")
    lines.append("")

    return "\n".join(lines)


def question_sort_key(
    question_id: str,
) -> int:
    """
    Convert Q001-style IDs into numeric sort keys.
    """
    if (
        question_id.startswith("Q")
        and question_id[1:].isdigit()
    ):
        return int(
            question_id[1:]
        )

    return 999999


def build_markdown_document(
    grouped_results: dict[
        str,
        list[dict[str, str]],
    ],
    document_lookup: dict[
        str,
        dict[str, Any],
    ],
    evaluation_lookup: dict[
        str,
        dict[str, str],
    ],
) -> str:
    """
    Build the full sample_answers_v001.md content.
    """
    lines: list[str] = []

    lines.append(
        "# Sample Grounded Answers v001"
    )
    lines.append("")

    lines.append("## Overview")
    lines.append("")

    lines.append(
        "This file contains template-based grounded answers "
        "generated from "
        "`output/retrieval_results_v001.csv`, "
        "`output/rag_documents_v001.jsonl`, and "
        "`output/retrieval_evaluation_details_v001.csv`."
    )
    lines.append("")

    lines.append(
        "This is not LLM-based free generation. "
        "It is a local MVP answer generation step for PoC 3."
    )
    lines.append("")

    lines.append(
        "Questions classified as high-risk, unsupported, or "
        "out of scope are refused instead of receiving a "
        "normal answer."
    )
    lines.append("")

    lines.append(
        "## Important Notes"
    )
    lines.append("")

    lines.append(
        "- Answers are based on retrieved RAG-style documents."
    )

    lines.append(
        "- Referenced Sources are shown for traceability."
    )

    lines.append(
        "- AnswerStatus is based on the rule-based "
        "answerability evaluation."
    )

    lines.append(
        "- Retrieved documents for refused questions are "
        "shown only as retrieval references."
    )

    lines.append(
        "- HumanReviewRequired and DeepDiveRequired are "
        "reflected from retrieved documents."
    )

    lines.append(
        "- AI does not make final design, construction, "
        "legal, safety, or contractual decisions."
    )

    lines.append(
        "- Revit models are not automatically modified."
    )

    lines.append("")
    lines.append("---")
    lines.append("")

    sorted_question_ids = sorted(
        grouped_results.keys(),
        key=question_sort_key,
    )

    for question_id in sorted_question_ids:
        lines.append(
            build_one_answer_markdown(
                question_id=question_id,
                question_rows=(
                    grouped_results[
                        question_id
                    ]
                ),
                document_lookup=(
                    document_lookup
                ),
                evaluation_lookup=(
                    evaluation_lookup
                ),
            )
        )

    return "\n".join(lines)


def write_text(
    text: str,
    output_path: Path,
) -> None:
    """
    Write text file.
    """
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output_path.open(
        "w",
        encoding="utf-8",
        newline="\n",
    ) as file:
        file.write(text)


def generate_sample_answers() -> str:
    """
    Generate sample grounded answers markdown.
    """
    retrieval_rows = read_csv_rows(
        RETRIEVAL_RESULTS_CSV
    )

    rag_documents = load_jsonl(
        RAG_DOCUMENTS_JSONL
    )

    evaluation_rows = read_csv_rows(
        EVALUATION_DETAILS_CSV
    )

    grouped_results = group_retrieval_results(
        retrieval_rows
    )

    document_lookup = build_document_lookup(
        rag_documents
    )

    evaluation_lookup = build_evaluation_lookup(
        evaluation_rows
    )

    markdown = build_markdown_document(
        grouped_results=grouped_results,
        document_lookup=document_lookup,
        evaluation_lookup=evaluation_lookup,
    )

    return markdown


def main() -> None:
    """
    Entry point.
    """
    markdown = generate_sample_answers()

    write_text(
        markdown,
        SAMPLE_ANSWERS_MD,
    )

    retrieval_rows = read_csv_rows(
        RETRIEVAL_RESULTS_CSV
    )

    evaluation_rows = read_csv_rows(
        EVALUATION_DETAILS_CSV
    )

    grouped_results = group_retrieval_results(
        retrieval_rows
    )

    evaluation_lookup = build_evaluation_lookup(
        evaluation_rows
    )

    question_count = len(
        grouped_results
    )

    no_result_question_count = 0
    refused_question_count = 0

    for question_id, question_rows in (
        grouped_results.items()
    ):
        valid_results = filter_valid_results(
            question_rows
        )

        if not valid_results:
            no_result_question_count += 1

        evaluation_row = evaluation_lookup.get(
            question_id,
            {},
        )

        answer_status = get_answer_status(
            evaluation_row
        )

        if is_refused_status(
            answer_status
        ):
            refused_question_count += 1

    print(
        "Sample grounded answers generated successfully."
    )

    print(
        f"Input retrieval results: "
        f"{RETRIEVAL_RESULTS_CSV}"
    )

    print(
        f"Input RAG documents: "
        f"{RAG_DOCUMENTS_JSONL}"
    )

    print(
        f"Input evaluation details: "
        f"{EVALUATION_DETAILS_CSV}"
    )

    print(
        f"Output: {SAMPLE_ANSWERS_MD}"
    )

    print(
        f"Questions: {question_count}"
    )

    print(
        "No-result questions: "
        f"{no_result_question_count}"
    )

    print(
        "Refused questions: "
        f"{refused_question_count}"
    )


if __name__ == "__main__":
    main()