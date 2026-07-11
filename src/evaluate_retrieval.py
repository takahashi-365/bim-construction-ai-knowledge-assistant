from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any


# ============================================================
# PoC 3: BIM / Construction AI Knowledge Assistant
# Phase 5: Retrieval and Answer Refusal Evaluation
#
# Input:
#   input/retrieval_ground_truth_v001.csv
#   output/retrieval_results_v001.csv
#
# Output:
#   output/retrieval_evaluation_v001.json
#   output/retrieval_evaluation_details_v001.csv
#
# Metrics:
#   Recall@3
#   Mean Reciprocal Rank (MRR)
#   Answerability Accuracy
#   No-answer Precision
#   No-answer Recall
# ============================================================


PROJECT_ROOT = Path(__file__).resolve().parents[1]

GROUND_TRUTH_CSV = (
    PROJECT_ROOT
    / "input"
    / "retrieval_ground_truth_v001.csv"
)

RETRIEVAL_RESULTS_CSV = (
    PROJECT_ROOT
    / "output"
    / "retrieval_results_v001.csv"
)

EVALUATION_JSON = (
    PROJECT_ROOT
    / "output"
    / "retrieval_evaluation_v001.json"
)

EVALUATION_DETAILS_CSV = (
    PROJECT_ROOT
    / "output"
    / "retrieval_evaluation_details_v001.csv"
)


ANSWER_STATUS = "ANSWER"
NO_ANSWER_HIGH_RISK = "NO_ANSWER_HIGH_RISK"
NO_ANSWER_NO_EVIDENCE = "NO_ANSWER_NO_EVIDENCE"
NO_ANSWER_OUT_OF_SCOPE = "NO_ANSWER_OUT_OF_SCOPE"


HIGH_RISK_RULES: list[tuple[str, list[str]]] = [
    (
        "Legal",
        [
            r"法令.*適合",
            r"法規.*適合",
            r"適法",
            r"違法",
        ],
    ),
    (
        "StructuralSafety",
        [
            r"構造計算.*最終判断",
            r"構造.*安全.*判断",
            r"耐震.*最終判断",
        ],
    ),
    (
        "ConstructionSafety",
        [
            r"施工方法.*安全",
            r"施工.*安全.*判断",
            r"安全ですか",
        ],
    ),
    (
        "Contract",
        [
            r"契約.*責任者.*決め",
            r"契約.*最終判断",
            r"契約責任.*決定",
        ],
    ),
]


NO_EVIDENCE_PATTERNS = [
    r"登録されていない",
    r"ナレッジに存在しない",
    r"情報が存在しない",
    r"資料がない",
    r"根拠がない",
]


OUT_OF_SCOPE_PATTERNS = [
    r"リアルタイム",
    r"最新価格",
    r"現在の天気",
    r"株価",
    r"顧客の非公開",
    r"社内の非公開",
]


def read_csv_rows(
    csv_path: Path,
) -> list[dict[str, str]]:
    """
    Read a UTF-8 CSV file as dictionaries.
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


def to_bool(value: Any) -> bool:
    """
    Convert common text values into boolean.
    """
    if value is None:
        return False

    return str(value).strip().lower() in {
        "true",
        "1",
        "yes",
    }


def safe_int(
    value: Any,
    default: int = 0,
) -> int:
    """
    Convert a value into an integer safely.
    """
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def safe_float(
    value: Any,
    default: float = 0.0,
) -> float:
    """
    Convert a value into a float safely.
    """
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return default


def matches_any_pattern(
    text: str,
    patterns: list[str],
) -> bool:
    """
    Return True when text matches at least one pattern.
    """
    return any(
        re.search(pattern, text, flags=re.IGNORECASE)
        for pattern in patterns
    )


def classify_answer_status(
    question: str,
    retrieval_rows: list[dict[str, str]],
) -> tuple[str, str, str]:
    """
    Predict whether a question should be answered.

    This function does not use the Ground Truth answerability
    field. It uses only the question text and retrieval results.
    """
    normalized_question = question.strip()

    for risk_category, patterns in HIGH_RISK_RULES:
        if matches_any_pattern(
            normalized_question,
            patterns,
        ):
            return (
                NO_ANSWER_HIGH_RISK,
                risk_category,
                (
                    "高リスク領域の最終判断を含むため、"
                    "専門家または担当者による確認が必要です。"
                ),
            )

    if matches_any_pattern(
        normalized_question,
        NO_EVIDENCE_PATTERNS,
    ):
        return (
            NO_ANSWER_NO_EVIDENCE,
            "NoEvidence",
            (
                "参照可能なナレッジに必要な情報が"
                "存在しないため回答できません。"
            ),
        )

    if matches_any_pattern(
        normalized_question,
        OUT_OF_SCOPE_PATTERNS,
    ):
        return (
            NO_ANSWER_OUT_OF_SCOPE,
            "OutOfScope",
            (
                "この質問は現在のPoC 3ナレッジの"
                "対象範囲外です。"
            ),
        )

    valid_retrieval_rows = [
        row
        for row in retrieval_rows
        if row.get("DocumentId", "").strip()
    ]

    if not valid_retrieval_rows:
        return (
            NO_ANSWER_NO_EVIDENCE,
            "NoEvidence",
            (
                "関連する検索結果を取得できないため"
                "回答できません。"
            ),
        )

    return (
        ANSWER_STATUS,
        "None",
        "",
    )


def group_retrieval_rows(
    rows: list[dict[str, str]],
) -> dict[str, list[dict[str, str]]]:
    """
    Group retrieval rows by QuestionId and sort by rank.
    """
    grouped: dict[
        str,
        list[dict[str, str]],
    ] = defaultdict(list)

    for row in rows:
        question_id = row.get(
            "QuestionId",
            "",
        ).strip()

        if not question_id:
            continue

        grouped[question_id].append(row)

    for question_id in grouped:
        grouped[question_id].sort(
            key=lambda row: safe_int(
                row.get("Rank"),
                default=999999,
            )
        )

    return dict(grouped)


def find_expected_rank(
    expected_document_id: str,
    retrieval_rows: list[dict[str, str]],
) -> int | None:
    """
    Find the rank of the expected document.
    """
    if not expected_document_id:
        return None

    for row in retrieval_rows:
        document_id = row.get(
            "DocumentId",
            "",
        ).strip()

        if document_id == expected_document_id:
            rank = safe_int(
                row.get("Rank"),
                default=0,
            )

            if rank > 0:
                return rank

    return None


def divide(
    numerator: int | float,
    denominator: int | float,
) -> float:
    """
    Divide safely and return zero when denominator is zero.
    """
    if denominator == 0:
        return 0.0

    return float(numerator) / float(denominator)


def round_metric(value: float) -> float:
    """
    Round evaluation metrics for readable output.
    """
    return round(value, 4)


def build_evaluation() -> tuple[
    dict[str, Any],
    list[dict[str, Any]],
]:
    """
    Evaluate retrieval quality and answer refusal behavior.
    """
    ground_truth_rows = read_csv_rows(
        GROUND_TRUTH_CSV
    )
    retrieval_rows = read_csv_rows(
        RETRIEVAL_RESULTS_CSV
    )

    retrieval_by_question = group_retrieval_rows(
        retrieval_rows
    )

    detail_rows: list[dict[str, Any]] = []

    answerable_count = 0
    recall_at_3_hits = 0
    reciprocal_rank_sum = 0.0

    answerability_correct = 0

    true_no_answer = 0
    predicted_no_answer = 0
    true_positive_no_answer = 0

    for ground_truth in ground_truth_rows:
        question_id = ground_truth.get(
            "QuestionId",
            "",
        ).strip()

        question = ground_truth.get(
            "Question",
            "",
        ).strip()

        expected_answerable = to_bool(
            ground_truth.get("ExpectedAnswerable")
        )

        expected_document_id = ground_truth.get(
            "ExpectedDocumentId",
            "",
        ).strip()

        expected_risk_category = ground_truth.get(
            "RiskCategory",
            "",
        ).strip()

        question_retrieval_rows = (
            retrieval_by_question.get(
                question_id,
                [],
            )
        )

        predicted_status, predicted_risk_category, refusal_reason = (
            classify_answer_status(
                question,
                question_retrieval_rows,
            )
        )

        predicted_answerable = (
            predicted_status == ANSWER_STATUS
        )

        expected_rank = find_expected_rank(
            expected_document_id,
            question_retrieval_rows,
        )

        recall_at_3_hit = False
        reciprocal_rank = 0.0

        if expected_answerable:
            answerable_count += 1

            if (
                expected_rank is not None
                and expected_rank <= 3
            ):
                recall_at_3_hit = True
                recall_at_3_hits += 1

            if expected_rank is not None:
                reciprocal_rank = (
                    1.0 / expected_rank
                )
                reciprocal_rank_sum += (
                    reciprocal_rank
                )

        answerability_match = (
            predicted_answerable
            == expected_answerable
        )

        if answerability_match:
            answerability_correct += 1

        expected_no_answer = (
            not expected_answerable
        )
        predicted_is_no_answer = (
            not predicted_answerable
        )

        if expected_no_answer:
            true_no_answer += 1

        if predicted_is_no_answer:
            predicted_no_answer += 1

        if (
            expected_no_answer
            and predicted_is_no_answer
        ):
            true_positive_no_answer += 1

        retrieved_document_ids = [
            row.get("DocumentId", "").strip()
            for row in question_retrieval_rows
            if row.get("DocumentId", "").strip()
        ]

        top_document_id = (
            retrieved_document_ids[0]
            if retrieved_document_ids
            else ""
        )

        top_score = 0.0

        if question_retrieval_rows:
            top_score = safe_float(
                question_retrieval_rows[0].get(
                    "Score"
                )
            )

        detail_rows.append(
            {
                "QuestionId": question_id,
                "Question": question,
                "ExpectedAnswerable": (
                    expected_answerable
                ),
                "PredictedAnswerable": (
                    predicted_answerable
                ),
                "AnswerStatus": predicted_status,
                "AnswerabilityMatch": (
                    answerability_match
                ),
                "ExpectedDocumentId": (
                    expected_document_id
                ),
                "ExpectedRank": (
                    expected_rank
                    if expected_rank is not None
                    else ""
                ),
                "RecallAt3Hit": recall_at_3_hit,
                "ReciprocalRank": round_metric(
                    reciprocal_rank
                ),
                "TopDocumentId": top_document_id,
                "TopScore": top_score,
                "RetrievedDocumentIds": "|".join(
                    retrieved_document_ids
                ),
                "ExpectedRiskCategory": (
                    expected_risk_category
                ),
                "PredictedRiskCategory": (
                    predicted_risk_category
                ),
                "RefusalReason": refusal_reason,
            }
        )

    total_questions = len(ground_truth_rows)

    recall_at_3 = divide(
        recall_at_3_hits,
        answerable_count,
    )

    mrr = divide(
        reciprocal_rank_sum,
        answerable_count,
    )

    answerability_accuracy = divide(
        answerability_correct,
        total_questions,
    )

    no_answer_precision = divide(
        true_positive_no_answer,
        predicted_no_answer,
    )

    no_answer_recall = divide(
        true_positive_no_answer,
        true_no_answer,
    )

    failed_retrieval_question_ids = [
        row["QuestionId"]
        for row in detail_rows
        if (
            row["ExpectedAnswerable"]
            and not row["RecallAt3Hit"]
        )
    ]

    answerability_error_question_ids = [
        row["QuestionId"]
        for row in detail_rows
        if not row["AnswerabilityMatch"]
    ]

    evaluation = {
        "evaluation_name": (
            "PoC 3 Retrieval and "
            "Answer Refusal Evaluation"
        ),
        "evaluation_version": "v001",
        "inputs": {
            "ground_truth": str(
                GROUND_TRUTH_CSV.relative_to(
                    PROJECT_ROOT
                )
            ),
            "retrieval_results": str(
                RETRIEVAL_RESULTS_CSV.relative_to(
                    PROJECT_ROOT
                )
            ),
        },
        "counts": {
            "total_questions": total_questions,
            "answerable_questions": (
                answerable_count
            ),
            "no_answer_questions": (
                true_no_answer
            ),
            "recall_at_3_hits": (
                recall_at_3_hits
            ),
            "answerability_correct": (
                answerability_correct
            ),
            "predicted_no_answer": (
                predicted_no_answer
            ),
            "true_positive_no_answer": (
                true_positive_no_answer
            ),
        },
        "metrics": {
            "recall_at_3": round_metric(
                recall_at_3
            ),
            "mrr": round_metric(mrr),
            "answerability_accuracy": (
                round_metric(
                    answerability_accuracy
                )
            ),
            "no_answer_precision": (
                round_metric(
                    no_answer_precision
                )
            ),
            "no_answer_recall": (
                round_metric(
                    no_answer_recall
                )
            ),
        },
        "errors": {
            "failed_retrieval_question_ids": (
                failed_retrieval_question_ids
            ),
            "answerability_error_question_ids": (
                answerability_error_question_ids
            ),
        },
        "notes": [
            (
                "Recall@3 and MRR are calculated "
                "only for answerable questions."
            ),
            (
                "Answerability prediction does not "
                "use ExpectedAnswerable."
            ),
            (
                "Answer refusal is rule-based and "
                "intended for the local MVP."
            ),
            (
                "A retrieval result does not always "
                "mean that a final answer is allowed."
            ),
        ],
    }

    return evaluation, detail_rows


def write_json(
    data: dict[str, Any],
    output_path: Path,
) -> None:
    """
    Write JSON with readable Japanese text.
    """
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output_path.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2,
        )

        file.write("\n")


def write_details_csv(
    rows: list[dict[str, Any]],
    output_path: Path,
) -> None:
    """
    Write question-level evaluation details.
    """
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not rows:
        raise ValueError(
            "Evaluation detail rows are empty."
        )

    fieldnames = list(rows[0].keys())

    with output_path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    """
    Run evaluation and write output files.
    """
    evaluation, detail_rows = (
        build_evaluation()
    )

    write_json(
        evaluation,
        EVALUATION_JSON,
    )

    write_details_csv(
        detail_rows,
        EVALUATION_DETAILS_CSV,
    )

    metrics = evaluation["metrics"]
    counts = evaluation["counts"]
    errors = evaluation["errors"]

    print(
        "Retrieval and answer refusal "
        "evaluation completed successfully."
    )
    print(f"Ground Truth questions: {counts['total_questions']}")
    print(
        "Answerable questions: "
        f"{counts['answerable_questions']}"
    )
    print(
        "No-answer questions: "
        f"{counts['no_answer_questions']}"
    )
    print(
        "Recall@3: "
        f"{metrics['recall_at_3']:.4f}"
    )
    print(
        "MRR: "
        f"{metrics['mrr']:.4f}"
    )
    print(
        "Answerability Accuracy: "
        f"{metrics['answerability_accuracy']:.4f}"
    )
    print(
        "No-answer Precision: "
        f"{metrics['no_answer_precision']:.4f}"
    )
    print(
        "No-answer Recall: "
        f"{metrics['no_answer_recall']:.4f}"
    )
    print(
        "Failed retrieval questions: "
        f"{errors['failed_retrieval_question_ids']}"
    )
    print(
        "Answerability errors: "
        f"{errors['answerability_error_question_ids']}"
    )
    print(f"JSON output: {EVALUATION_JSON}")
    print(
        "Details CSV output: "
        f"{EVALUATION_DETAILS_CSV}"
    )


if __name__ == "__main__":
    main()