"""Human lines that are not product behaviour never become acceptance criteria."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.core.schemas_canonical_test_plan_runtime import (
    GenerationProfile,
    RuntimeEntryPoint,
)
from app.services import human_line_role
from app.services.canonical_test_plan_runtime import CANONICAL_TEST_PLAN_RUNTIME
from app.services.guides_test_plan_generator_service import _build_current_uac_contract

DESCRIPTION = (
    "Actual: the exported file loses the line breaks inside a list item. "
    "Expected: the exported file should keep the line breaks inside a list item."
)
BEHAVIOR = "Line breaks inside a list item should be kept in the exported file"
AUTOMATION = "Add list items in the existing export automation"
RETEST = "Impact on bulk export"
MECHANISM = "The break tag will be changed to span"


def _run(lines: list[str], labels: tuple[str, ...] = ("UAC_Done",)) -> dict:
    issue = {
        "issue_key": "GUIDES-1",
        "source": "jira_api",
        "summary": "Export loses line breaks inside a list item",
        "description": DESCRIPTION,
        "labels": list(labels),
        "components": ["Export"],
        "status": "In UAC",
        "issue_type": "Bug",
    }
    packet = {"jira_key": "GUIDES-1", "issue": issue}
    if lines:
        issue["acceptance_criteria"] = "\n".join(f"# {line}" for line in lines)
        packet["current_uac_contract"] = _build_current_uac_contract(issue)
    request = CANONICAL_TEST_PLAN_RUNTIME.build_request(
        jira_key="GUIDES-1",
        tenant_id="kone",
        entry_point=RuntimeEntryPoint.LEGACY_PACKET,
        generation_profile=GenerationProfile.LEGACY_PACKET_COMPATIBILITY,
        options={},
    )
    envelope = CANONICAL_TEST_PLAN_RUNTIME.adapt_legacy_packet(
        request=request, packet=packet
    )
    return envelope.model_dump(mode="json")["output_payload"]


def _dispositions(payload: dict, line: str) -> set[str]:
    return {
        row["disposition"]
        for row in payload["coverage_dispositions"]
        if line in row["candidate"]
    }


def _promoted(payload: dict) -> list[str]:
    by_id = {row["candidate_id"]: row for row in payload["acceptance_candidates"]}
    return [
        by_id[row["candidate_id"]]["statement"]
        for row in payload["promotion_decisions"]
        if row["status"] == "PROMOTED"
    ]


def test_accepted_uac_keeps_only_behaviour_as_acceptance() -> None:
    payload = _run([BEHAVIOR, AUTOMATION, RETEST, MECHANISM, "Scope: cloud export"])

    promoted = " | ".join(_promoted(payload))
    assert BEHAVIOR in promoted
    for line in (AUTOMATION, RETEST, MECHANISM, "Scope: cloud export"):
        assert line not in promoted
    assert _dispositions(payload, AUTOMATION) == {"AUTOMATION_TASK"}
    assert _dispositions(payload, RETEST) == {"QE_REGRESSION_ONLY"}
    assert _dispositions(payload, MECHANISM) == {"IMPLEMENTATION_ORACLE"}


def test_qe_work_stays_visible_in_its_own_section() -> None:
    markdown = _run([BEHAVIOR, AUTOMATION, RETEST])["plan_markdown"]

    assert AUTOMATION in markdown.split("## Automation coverage", 1)[1].split("\n## ")[0]
    assert (
        RETEST
        in markdown.split("## Requested regression coverage", 1)[1].split("\n## ")[0]
    )


def test_automation_only_field_does_not_replace_the_reported_problem() -> None:
    payload = _run([AUTOMATION])

    promoted = _promoted(payload)
    assert all(AUTOMATION not in row for row in promoted)
    assert any("line breaks" in row for row in promoted)


@pytest.mark.parametrize(
    "line",
    [
        "No impact on bulk export",
        "The automation API must return 404 for an unknown job",
        "Add regression tests and fix the line breaks in the export",
    ],
)
def test_product_results_are_not_demoted(line: str) -> None:
    assert _dispositions(_run([line]), line) & {
        "ACCEPTANCE_CONTRACT",
        "PROPOSED_ACCEPTANCE_CONTRACT",
        "NEGATIVE_BOUNDARY",
    }


def test_skill_and_runtime_share_one_classifier() -> None:
    root = Path(__file__).resolve().parents[2]
    skill_copy = (
        root
        / ".codex/skills/test-plan-generation/scripts/human_line_role.py"
    )
    assert skill_copy.read_bytes() == Path(human_line_role.__file__).read_bytes()
