"""Decide what KIND of statement one human-written ticket line is.

Who wrote a line and what the line is are separate questions. An Acceptance
Criteria field is written by people with acceptance authority, but teams also
use it for scope notes, design notes, areas to retest and automation work. Only
a statement of product behaviour can become an Acceptance Criterion.

The default is PRODUCT_BEHAVIOR. A line leaves it only when its whole grammar
shows another role, because losing a real requirement is worse than reviewing an
extra one. A line with an obligation ("must", "should") about the product always
stays product behaviour. No product, output, element or ticket name is used.

This file is kept byte-identical in two places, so the skill and the canonical
runtime cannot drift: ``.codex/skills/test-plan-generation/scripts/`` and
``backend/app/services/``. Standard library only.
"""

from __future__ import annotations

import re

PRODUCT_BEHAVIOR = "PRODUCT_BEHAVIOR"
SCOPE_CONSTRAINT = "SCOPE_CONSTRAINT"
IMPLEMENTATION_EXPECTATION = "IMPLEMENTATION_EXPECTATION"
QE_REGRESSION = "QE_REGRESSION"
AUTOMATION_TASK = "AUTOMATION_TASK"

ROLES = (
    PRODUCT_BEHAVIOR,
    SCOPE_CONSTRAINT,
    IMPLEMENTATION_EXPECTATION,
    QE_REGRESSION,
    AUTOMATION_TASK,
)
# Roles that can never be the statement of an Acceptance Criterion.
NON_ACCEPTANCE_ROLES = frozenset(ROLES) - {PRODUCT_BEHAVIOR}

# Where each non-acceptance role belongs in the coverage taxonomy.
DISPOSITION_BY_ROLE = {
    SCOPE_CONSTRAINT: "scope resolution",
    IMPLEMENTATION_EXPECTATION: "IMPLEMENTATION_ORACLE",
    QE_REGRESSION: "QE_REGRESSION_ONLY",
    AUTOMATION_TASK: "AUTOMATION_TASK",
}

_LEADING_MARK_RE = re.compile(r"^\s*(?:(?:[#*\-\u2022]+|\d{1,3}[.)])\s+)+")
_AC_LABEL_RE = re.compile(
    r"^\W*(?:acceptance\s+criteria|ac)[\s-]*\d+[^\w\[]*(?:\[(?:proposed|confirmed)\]\W*)?",
    re.IGNORECASE,
)
# "Add tests and fix the spacing" carries a product change after the "and".
_CLAUSE_SPLIT_RE = re.compile(
    r"(?<=[.!?;])\s+|;\s*|\s+(?:and|but)\s+(?=(?:also\s+)?"
    r"(?:fix|retain|keep|preserve|show|display|make|remove|allow|support|ensure|"
    r"prevent|restore|the|users?|authors?)\b)",
    re.IGNORECASE,
)
_OBLIGATION_RE = re.compile(
    r"\b(?:must|should|shall|needs?\s+to|has\s+to|have\s+to|cannot|can't|"
    r"does\s+not|do\s+not|no\s+longer|remains?)\b",
    re.IGNORECASE,
)

# --- automation work -------------------------------------------------------
_TEST_KIND = (
    r"(?:automated|automation|unit|integration|regression|functional|api|ui|"
    r"e2e|end[- ]to[- ]end|smoke|sanity|it|ut)"
)
_TEST_ASSET = (
    rf"(?:{_TEST_KIND}\s+){{1,3}}(?:tests?|test\s+(?:cases?|suites?|scripts?|coverage)|"
    r"suites?|scripts?|scenarios?|coverage)"
    r"|tests?\s+(?:automation|suites?|scripts?|coverage)|UTs|ITs"
)
_WORK_VERB = (
    r"(?:add|extend|update|create|write|implement|include|enhance|expand|increase|"
    r"cover|modify|adjust|fix|enable|prepare)"
)
_TEST_WORK_RE = re.compile(
    rf"^(?:please\s+|we\s+(?:need|have)\s+to\s+|need\s+to\s+)?{_WORK_VERB}\b"
    rf"[^.;]{{0,120}}?\b(?:{_TEST_ASSET})\b",
    re.IGNORECASE,
)
# "... in the existing <name> automation": the suite is where the work lands.
# Automation as a product noun ("workflow automation", "automation rule") is not.
_AUTOMATION_HOME_RE = re.compile(
    rf"^(?:please\s+)?{_WORK_VERB}\b[^.;]{{0,120}}?\b(?:existing|current|our|nightly)\s+"
    r"(?:(?!workflow|process|business|rule)[\w-]+\s+){0,6}automation\s*[.!]?$",
    re.IGNORECASE,
)
_AUTOMATE_CASE_RE = re.compile(
    r"^(?:please\s+)?automate\s+(?:the\s+|this\s+|these\s+|above\s+|all\s+)*"
    r"(?:tests?|test\s+cases?|scenarios?|cases?|flows?|acs?)\b",
    re.IGNORECASE,
)
_TEST_SUBJECT_RE = re.compile(
    rf"^(?:the\s+|all\s+|new\s+|existing\s+|relevant\s+)*(?:{_TEST_ASSET}|"
    r"automation(?=\s+(?:should|must|to\s+be|needs?|is|will|has|for\s+this)\b))\s+"
    r"(?:for\s+[^.;]{1,60}\s+)?"
    r"(?:(?:should|must|shall|will|needs?\s+to|has\s+to|have\s+to|to)\s+)?"
    r"(?:continue\s+to\s+)?(?:be\s+|are\s+|is\s+)?"
    r"(?:add(?:ed)?|updat(?:e|ed)|extend(?:ed)?|writ(?:e|ten)|creat(?:e|ed)|"
    r"implement(?:ed)?|cover(?:s|ed)?|pass(?:es|ed)?|green|verif(?:y|ies)|"
    r"validat(?:e|es)|requir(?:e|ed)|needed)\b",
    re.IGNORECASE,
)

# --- scope, retest areas, design notes -------------------------------------
_SCOPE_RE = re.compile(r"^(?:in[- ])?scope\s*(?::|-|\u2013|\u2014|=)\s*\S", re.IGNORECASE)
_RETEST_AREA_RE = re.compile(
    r"^(?:(?:check|verify|test|validate|assess|review)\s+(?:for\s+)?(?:the\s+|any\s+)?)?"
    r"(?:possible\s+|potential\s+)?"
    r"(?:(?:impact|side[- ]effects?)(?:\s+analysis)?\s+(?:on|to|in|for)\b"
    r"|regression(?:\s+(?:testing|tests?|checks?|coverage|impact|areas?))?\s*"
    r"(?:(?:on|of|for|in)\b|:|-)"
    r"|(?:sanity|smoke)(?:\s+(?:testing|tests?|checks?))?\s+(?:on|of|for)\b"
    r"|retest\b)",
    re.IGNORECASE,
)
# Any of these gives the retest line a result, so it is a real criterion.
_OUTCOME_RE = re.compile(
    r"\b(?:is|are|was|were|will|works?|opens?|shows?|displays?|stays?|keeps?|"
    r"matches|match|unchanged|same|under|within|less\s+than|at\s+most)\b",
    re.IGNORECASE,
)
_MARKUP_OR_CODE = (
    r"(?:tags?|markup|mark-up|methods?|functions?|servlets?|handlers?|"
    r"helpers?|regex(?:es)?|queries|query|node\s+types?|dependency|dependencies)"
)
_MECHANISM_RE = re.compile(
    rf"^(?:the\s+|a\s+|an\s+)?(?:[^\s.;]+\s+){{0,4}}?{_MARKUP_OR_CODE}\s+"
    r"(?:(?:will|to|would)\s+be|is\s+going\s+to\s+be|gets?)\s+"
    r"(?:changed|converted|replaced|renamed|mapped|refactored|moved|migrated|"
    r"transformed|rewritten|wrapped)\s+(?:to|with|by|into|in|as|from)\b",
    re.IGNORECASE,
)
# A user action or condition makes a markup change visible behaviour.
_USER_CONTEXT_RE = re.compile(
    r"\b(?:when|if|after|once|whenever|on\s+(?:click|save|paste)|users?|authors?|"
    r"customers?|reviewers?|admins?|selects?|clicks?|editor|output|pdf|html|page)\b",
    re.IGNORECASE,
)


def strip_markers(text: object) -> str:
    """Drop list markers, an ``AC-01``-style label and bold marks."""
    value = _LEADING_MARK_RE.sub("", str(text or "")).strip()
    value = _AC_LABEL_RE.sub("", value).strip()
    return value.strip("*_ \t").strip()


def _clause_role(clause: str) -> str:
    if (
        _TEST_SUBJECT_RE.search(clause)
        or _AUTOMATE_CASE_RE.search(clause)
        or (
            (_TEST_WORK_RE.search(clause) or _AUTOMATION_HOME_RE.search(clause))
            and not _OBLIGATION_RE.search(clause)
        )
    ):
        return AUTOMATION_TASK
    if _OBLIGATION_RE.search(clause):
        return PRODUCT_BEHAVIOR
    if _SCOPE_RE.search(clause):
        return SCOPE_CONSTRAINT
    if _RETEST_AREA_RE.search(clause) and not _OUTCOME_RE.search(clause):
        return QE_REGRESSION
    if _MECHANISM_RE.search(clause) and not _USER_CONTEXT_RE.search(clause):
        return IMPLEMENTATION_EXPECTATION
    return PRODUCT_BEHAVIOR


def classify(text: object) -> str:
    """Return the one role of a human line. Mixed roles stay product behaviour."""
    line = strip_markers(text)
    roles = {
        _clause_role(clause.strip())
        for clause in _CLAUSE_SPLIT_RE.split(line)
        if clause and clause.strip()
    }
    return roles.pop() if len(roles) == 1 else PRODUCT_BEHAVIOR


def qe_home_problems(destination: object, text: object, reason: object = "") -> list[str]:
    """Stop a product requirement from being parked as QE or automation work.

    A line whose wording does not show the role needs a written reason.
    """
    expected = {
        "AUTOMATION_COVERAGE": AUTOMATION_TASK,
        "QE_REGRESSION": QE_REGRESSION,
    }.get(str(destination or ""))
    if expected is None or classify(text) == expected:
        return []
    if len(str(reason or "").split()) >= 5:
        return []
    return [
        f"{destination} is for {expected} lines, but the source line reads as "
        f"{classify(text)}; map it to an AC or Open Question, or give a role_reason"
    ]
