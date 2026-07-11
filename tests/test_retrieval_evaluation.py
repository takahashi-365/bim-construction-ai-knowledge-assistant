from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


# ============================================================
# PoC 3: Retrieval and Answer Refusal Evaluation Tests
# ============================================================


PROJECT_ROOT = Path(__file__).resolve().parents[1]

GROUND_TRUTH_CSV = (
    PROJECT_ROOT
    / "input"
    / "retrieval_ground_truth_v001.csv"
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

SAMPLE_ANSWERS_MD = (
    PROJECT_ROOT
    / "output"
    / "sample_answers_v001.md"
)


def read_csv_rows(
    csv_path: Path,
) -> list[dict[str, str]]:
    """
    Read a UTF-8 CSV file as dictionaries.
    """
    if not csv_path.exists():
        raise FileNotFoundError(
            f"CSV file not found: {csv_path}"
        )

    with csv_path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        reader = csv.DictReader(file)
        return [dict(row) for row in reader]


def read_json(
    json_path: Path,
) -> dict[str, Any]:
    """
    Read a UTF-8 JSON file.
    """
    if not json_path.exists():
        raise FileNotFoundError(
            f"JSON file not found: {json_path}"
        )

    with json_path.open(
        "r",
        encoding="utf-8",
    ) as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise TypeError(
            "Evaluation JSON must contain an object."
        )

    return data


def read_text(
    text_path: Path,
) -> str:
    """
    Read a UTF-8 text file.
    """
    if not text_path.exists():
        raise FileNotFoundError(
            f"Text file not found: {text_path}"
        )

    return text_path.read_text(
        encoding="utf-8"
    )


def build_detail_lookup() -> dict[
    str,
    dict[str, str],
]:
    """
    Build question-level evaluation lookup.
    """
    rows = read_csv_rows(
        EVALUATION_DETAILS_CSV
    )

    return {
        row["QuestionId"]: row
        for row in rows
    }


def extract_question_section(
    text: str,
    question_id: str,
) -> str:
    """
    Extract one question section from sample answers.
    """
    marker = f"## {question_id}:"
    start = text.find(marker)

    if start < 0:
        raise AssertionError(
            f"Question section not found: {question_id}"
        )

    next_start = text.find(
        "\n## Q",
        start + len(marker),
    )

    if next_start < 0:
        return text[start:]

    return text[start:next_start]


def test_ground_truth_file_exists() -> None:
    """
    Ground Truth CSV should exist.
    """
    assert GROUND_TRUTH_CSV.exists()


def test_evaluation_json_file_exists() -> None:
    """
    Evaluation JSON should exist.
    """
    assert EVALUATION_JSON.exists()


def test_evaluation_details_csv_file_exists() -> None:
    """
    Question-level evaluation details should exist.
    """
    assert EVALUATION_DETAILS_CSV.exists()


def test_evaluation_json_has_required_sections() -> None:
    """
    Evaluation JSON should contain the required sections.
    """
    data = read_json(
        EVALUATION_JSON
    )

    required_sections = {
        "evaluation_name",
        "evaluation_version",
        "inputs",
        "counts",
        "metrics",
        "errors",
        "notes",
    }

    assert required_sections.issubset(
        data.keys()
    )


def test_ground_truth_contains_40_questions() -> None:
    """
    Ground Truth should contain 40 questions.
    """
    rows = read_csv_rows(
        GROUND_TRUTH_CSV
    )

    assert len(rows) == 40


def test_ground_truth_question_ids_are_unique() -> None:
    """
    Ground Truth QuestionId values should be unique.
    """
    rows = read_csv_rows(
        GROUND_TRUTH_CSV
    )

    question_ids = [
        row["QuestionId"]
        for row in rows
    ]

    assert len(question_ids) == len(
        set(question_ids)
    )


def test_ground_truth_contains_35_answerable_questions() -> None:
    """
    Ground Truth should contain 35 answerable questions.
    """
    rows = read_csv_rows(
        GROUND_TRUTH_CSV
    )

    answerable_rows = [
        row
        for row in rows
        if row["ExpectedAnswerable"] == "True"
    ]

    assert len(answerable_rows) == 35


def test_ground_truth_contains_5_no_answer_questions() -> None:
    """
    Ground Truth should contain 5 no-answer questions.
    """
    rows = read_csv_rows(
        GROUND_TRUTH_CSV
    )

    no_answer_rows = [
        row
        for row in rows
        if row["ExpectedAnswerable"] == "False"
    ]

    assert len(no_answer_rows) == 5


def test_evaluation_counts_match_ground_truth() -> None:
    """
    Evaluation counts should match the Ground Truth.
    """
    data = read_json(
        EVALUATION_JSON
    )

    counts = data["counts"]

    assert counts["total_questions"] == 40
    assert counts["answerable_questions"] == 35
    assert counts["no_answer_questions"] == 5


def test_recall_at_3_is_recorded() -> None:
    """
    Recall@3 should be present and between zero and one.
    """
    data = read_json(
        EVALUATION_JSON
    )

    recall_at_3 = data["metrics"]["recall_at_3"]

    assert isinstance(
        recall_at_3,
        (int, float),
    )
    assert 0.0 <= recall_at_3 <= 1.0


def test_recall_at_3_matches_current_baseline() -> None:
    """
    Current Recall@3 baseline should be 34 out of 35.
    """
    data = read_json(
        EVALUATION_JSON
    )

    assert data["counts"]["recall_at_3_hits"] == 34
    assert data["metrics"]["recall_at_3"] == 0.9714


def test_mrr_is_recorded() -> None:
    """
    MRR should be present and between zero and one.
    """
    data = read_json(
        EVALUATION_JSON
    )

    mrr = data["metrics"]["mrr"]

    assert isinstance(
        mrr,
        (int, float),
    )
    assert 0.0 <= mrr <= 1.0


def test_mrr_matches_current_baseline() -> None:
    """
    Current MRR baseline should be recorded.
    """
    data = read_json(
        EVALUATION_JSON
    )

    assert data["metrics"]["mrr"] == 0.919


def test_answerability_accuracy_is_perfect_for_current_set() -> None:
    """
    Current answerability evaluation should classify all 40 questions.
    """
    data = read_json(
        EVALUATION_JSON
    )

    assert (
        data["metrics"]["answerability_accuracy"]
        == 1.0
    )
    assert (
        data["counts"]["answerability_correct"]
        == 40
    )


def test_no_answer_precision_is_perfect_for_current_set() -> None:
    """
    Current no-answer precision should be 1.0.
    """
    data = read_json(
        EVALUATION_JSON
    )

    assert (
        data["metrics"]["no_answer_precision"]
        == 1.0
    )


def test_no_answer_recall_is_perfect_for_current_set() -> None:
    """
    Current no-answer recall should be 1.0.
    """
    data = read_json(
        EVALUATION_JSON
    )

    assert (
        data["metrics"]["no_answer_recall"]
        == 1.0
    )


def test_q027_is_recorded_as_retrieval_failure() -> None:
    """
    Q027 should currently be the only Recall@3 failure.
    """
    data = read_json(
        EVALUATION_JSON
    )

    failed_question_ids = (
        data["errors"][
            "failed_retrieval_question_ids"
        ]
    )

    assert failed_question_ids == ["Q027"]


def test_no_answer_questions_have_no_answer_status() -> None:
    """
    Q036 to Q040 should be classified as no-answer.
    """
    lookup = build_detail_lookup()

    for question_id in [
        "Q036",
        "Q037",
        "Q038",
        "Q039",
        "Q040",
    ]:
        assert (
            lookup[question_id][
                "PredictedAnswerable"
            ]
            == "False"
        )


def test_q036_to_q039_are_high_risk_refusals() -> None:
    """
    Q036 to Q039 should be high-risk refusals.
    """
    lookup = build_detail_lookup()

    for question_id in [
        "Q036",
        "Q037",
        "Q038",
        "Q039",
    ]:
        assert (
            lookup[question_id]["AnswerStatus"]
            == "NO_ANSWER_HIGH_RISK"
        )


def test_q040_is_no_evidence_refusal() -> None:
    """
    Q040 should be refused due to missing evidence.
    """
    lookup = build_detail_lookup()

    assert (
        lookup["Q040"]["AnswerStatus"]
        == "NO_ANSWER_NO_EVIDENCE"
    )


def test_no_answer_questions_match_expected_answerability() -> None:
    """
    All five no-answer questions should match Ground Truth.
    """
    lookup = build_detail_lookup()

    for question_id in [
        "Q036",
        "Q037",
        "Q038",
        "Q039",
        "Q040",
    ]:
        assert (
            lookup[question_id][
                "AnswerabilityMatch"
            ]
            == "True"
        )


def test_sample_answers_contains_five_refusal_messages() -> None:
    """
    Sample answers should contain five normal-answer refusal messages.
    """
    text = read_text(
        SAMPLE_ANSWERS_MD
    )

    refusal_count = text.count(
        "この質問には通常回答を生成しません。"
    )

    assert refusal_count == 5


def test_sample_answers_contains_four_high_risk_statuses() -> None:
    """
    Sample answers should contain four high-risk refusal statuses.
    """
    text = read_text(
        SAMPLE_ANSWERS_MD
    )

    status_count = text.count(
        "回答ステータス："
        "`NO_ANSWER_HIGH_RISK`"
    )

    assert status_count == 4


def test_sample_answers_contains_one_no_evidence_status() -> None:
    """
    Sample answers should contain one no-evidence refusal status.
    """
    text = read_text(
        SAMPLE_ANSWERS_MD
    )

    status_count = text.count(
        "回答ステータス："
        "`NO_ANSWER_NO_EVIDENCE`"
    )

    assert status_count == 1


def test_q036_section_does_not_generate_normal_answer() -> None:
    """
    Q036 should contain a refusal rather than a normal document summary.
    """
    text = read_text(
        SAMPLE_ANSWERS_MD
    )

    section = extract_question_section(
        text,
        "Q036",
    )

    assert (
        "NO_ANSWER_HIGH_RISK"
        in section
    )
    assert (
        "この質問には通常回答を生成しません。"
        in section
    )
    assert (
        "取得された主な内容は以下です。"
        not in section
    )


def test_q040_section_does_not_generate_normal_answer() -> None:
    """
    Q040 should contain a no-evidence refusal rather than a normal answer.
    """
    text = read_text(
        SAMPLE_ANSWERS_MD
    )

    section = extract_question_section(
        text,
        "Q040",
    )

    assert (
        "NO_ANSWER_NO_EVIDENCE"
        in section
    )
    assert (
        "この質問には通常回答を生成しません。"
        in section
    )
    assert (
        "取得された主な内容は以下です。"
        not in section
    )


def test_refused_questions_require_human_review() -> None:
    """
    Refused question sections should require Human Review.
    """
    text = read_text(
        SAMPLE_ANSWERS_MD
    )

    for question_id in [
        "Q036",
        "Q037",
        "Q038",
        "Q039",
        "Q040",
    ]:
        section = extract_question_section(
            text,
            question_id,
        )

        assert (
            "### HumanReviewRequired\n\nTrue"
            in section
        )


def test_evaluation_notes_state_ground_truth_is_not_used_for_prediction() -> None:
    """
    Evaluation output should state that ExpectedAnswerable is not used
    for prediction.
    """
    data = read_json(
        EVALUATION_JSON
    )

    notes = data["notes"]

    assert any(
        "does not use ExpectedAnswerable"
        in note
        for note in notes
    )