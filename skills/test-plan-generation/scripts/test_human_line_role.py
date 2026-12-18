"""Role of human-written lines. Examples are varied on purpose: no ticket wording."""

import sys
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import contract_fact_extractor as contract_facts  # noqa: E402
import coverage_forcing  # noqa: E402
import dimension_synthesizer as synthesizer  # noqa: E402
import disposition_classifier as dispositions  # noqa: E402
import enumerated_coverage as enumerated  # noqa: E402
import human_line_role as hlr  # noqa: E402
import miss_probe_library as probes  # noqa: E402

CASES = {
    hlr.AUTOMATION_TASK: (
        "# Add options content in existing DITA to HTML automation.",
        "Extend existing DITA-to-HTML automation",
        "Add unit tests for the date parser",
        "- Update the API integration test suite to cover expired tokens",
        "Automation should be added for this fix",
        "Automated tests must cover the rename flow",
        "Regression tests for login are required",
        "Automate the above scenarios",
        "Add UTs.",
        "3. Include nested tables in the nightly publishing automation",
    ),
    hlr.SCOPE_CONSTRAINT: ("Scope: Native PDF", "* In scope - cloud only"),
    hlr.QE_REGRESSION: (
        "# Impact on Native AEM site generation.",
        "Check the impact on bulk import",
        "Regression testing of the review workflow",
        "Regression: map download",
        "Sanity of the translation screen",
    ),
    hlr.IMPLEMENTATION_EXPECTATION: (
        "# Options tag will be changed to span.",
        "The lookup query will be replaced with an index",
        "Helper method to be moved into the shared module",
    ),
    hlr.PRODUCT_BEHAVIOR: (
        "# Class of options tag should be retained",
        "# Single topic generation via download as PDF.",
        "No impact on bulk import",
        "Impact on load time must stay under 5%",
        "Regression: map download works after upgrade",
        "The automation API must return 404 for an unknown job",
        "Add an Automation tab to the settings page",
        "Create automation rules for new folders",
        "Add a delay to the existing workflow automation",
        "Users can run automated tests from the toolbar",
        "Add regression tests and fix the spacing",
        "Add unit tests. Spaces around the word should be kept.",
        "The tag will be changed to note when the author picks Note",
        "The b tag must be converted to strong in the output",
        "The status label will be changed to Approved",
        "Out of scope: Markdown topics",
        "Add a scope field to the search panel",
        "Test results are shown in the report",
        "Show test coverage in the dashboard",
        "",
    ),
}


class HumanLineRoleTests(unittest.TestCase):
    def test_roles(self):
        for role, lines in CASES.items():
            for line in lines:
                with self.subTest(line=line):
                    self.assertEqual(hlr.classify(line), role)

    def test_label_and_marker_do_not_change_the_role(self):
        for prefix in ("AC-07: ", "- Acceptance Criteria 07: [Proposed] ", "**AC 07** "):
            self.assertEqual(
                hlr.classify(prefix + "Extend existing conversion automation"),
                hlr.AUTOMATION_TASK,
            )

    def test_runtime_copy_is_identical(self):
        here = Path(hlr.__file__).resolve()
        for parent in here.parents:
            copy = parent / "backend" / "app" / "services" / "human_line_role.py"
            if copy.exists():
                self.assertEqual(here.read_bytes(), copy.read_bytes())
                return
        self.skipTest("installed skill copy without the repository runtime")


class LineRoleGateTests(unittest.TestCase):
    """The role decides the destination in every gate that can create an AC."""

    AUTOMATION = "Extend the existing import automation"
    RETEST = "Impact on bulk import"
    BEHAVIOR = "Import keeps the file name"

    @staticmethod
    def fact(literal, destination, **extra):
        refs = {
            "ACCEPTANCE_CRITERION": {"ac_ref": "AC-01"},
            "AUTOMATION_COVERAGE": {"coverage_ref": "Automation Coverage"},
            "QE_REGRESSION": {"coverage_ref": "Regression scenarios"},
        }[destination]
        return {
            "schema_version": contract_facts.SCHEMA_VERSION,
            "contract_state": "HUMAN_ACCEPTED_CONTRACT",
            "source_refs": ["jira:ac"],
            "facts": [{
                "fact_id": "CF-01", "category": "DIRECT_EXPECTED_BEHAVIOR",
                "literal": literal, "normalized": literal, "source_ref": "jira:ac",
                "subject": "PRODUCT_CONTRACT", "authority": "HUMAN_ACCEPTED_AC",
                "material": True, "protected_terms": [literal], "integrity": "PRESERVED",
                "destination": destination, **refs, **extra,
            }],
        }

    def test_accepted_authority_does_not_make_a_task_an_ac(self):
        for line in (self.AUTOMATION, self.RETEST):
            problems = contract_facts.validate_contract_facts(
                self.fact(line, "ACCEPTANCE_CRITERION"))
            self.assertTrue(any("not product behaviour" in p for p in problems), line)
        self.assertEqual(contract_facts.validate_contract_facts(
            self.fact(self.BEHAVIOR, "ACCEPTANCE_CRITERION")), [])

    def test_qe_work_has_a_terminal_home(self):
        for line, home in ((self.AUTOMATION, "AUTOMATION_COVERAGE"),
                           (self.RETEST, "QE_REGRESSION")):
            self.assertEqual(
                contract_facts.validate_contract_facts(self.fact(line, home)), [])

    def test_a_requirement_cannot_be_parked_as_qe_work(self):
        block = self.fact(self.BEHAVIOR, "QE_REGRESSION")
        self.assertTrue(any("role_reason" in p
                            for p in contract_facts.validate_contract_facts(block)))
        block["facts"][0]["role_reason"] = "QE confirmed this is an existing check only"
        self.assertEqual(contract_facts.validate_contract_facts(block), [])

    def test_dispositions(self):
        def problems(disposition, statement, **extra):
            return dispositions.validate_disposition(
                {"finding_id": "F1", "disposition": disposition, "statement": statement, **extra})
        for name in ("AUTOMATION_GAP", "AUTOMATION_TASK", "QE_REGRESSION_ONLY"):
            self.assertEqual(problems(name, self.AUTOMATION), [])
            self.assertTrue(problems(name, self.AUTOMATION, maps_to_ac="AC-01"))
        self.assertTrue(problems("ACCEPTANCE_CONTRACT", self.AUTOMATION))
        self.assertTrue(problems("PROPOSED_ACCEPTANCE_CONTRACT", self.RETEST))
        self.assertEqual(problems("ACCEPTANCE_CONTRACT", self.BEHAVIOR), [])

    def test_enumerated_list(self):
        def block(disposition, text):
            return {
                "schema_version": enumerated.SCHEMA_VERSION, "active": True,
                "source_ref": "jira:description", "source_item_count": 1,
                "source_complete": True,
                "items": [{"id": "REQ-01", "source_index": 1, "text": text,
                           "disposition": disposition, "reason": "Tracked by QE."}],
            }
        check = enumerated.validate_enumerated_requirements
        self.assertEqual(check(block("AUTOMATION_COVERAGE", self.AUTOMATION)), [])
        self.assertEqual(check(block("QE_REGRESSION", self.RETEST)), [])
        self.assertTrue(check(block("AUTOMATION_COVERAGE", self.BEHAVIOR)))

    def test_plan_gate_sees_bullets_and_heading_criteria(self):
        bullet = "**Acceptance Criteria**\n- AC-01: " + self.AUTOMATION + "\n"
        heading = "### AC 07 - " + self.AUTOMATION + "\nBody text.\n"
        for plan in (bullet, heading):
            self.assertTrue(coverage_forcing._validate_no_test_as_ac({}, plan), plan)
        self.assertEqual(coverage_forcing._validate_no_test_as_ac(
            {}, "**Acceptance Criteria**\n- AC-01: " + self.BEHAVIOR + "\n"), [])


class ProbeFamilyTests(unittest.TestCase):
    """Probes that share an axis must not swallow each other."""

    def synthesize(self, first, second):
        def probe(probe_id, family, text):
            return {
                "probe_id": probe_id, "pattern_class": "DISCOVERY_PATTERN",
                "signal_pattern": {"match": ["sample signal"]},
                "implied_dimension": {"axis": "ENTRY_POINT", "candidate_template": text},
                "provenance": {"source": "HUMAN", "promotion_state": "APPROVED",
                               "delta_ids": ["D-1"], "independent_case_count": 2},
                "abstraction_note": "generic", "counterexamples_checked": True,
                "equivalence_key": family, "status": "ACTIVE",
            }
        rows = [probe("MP-901", first, "first question"),
                probe("MP-902", second, "second question")]
        with mock.patch.object(probes, "load_library", return_value=rows):
            pairs = [("E1", "a sample signal here")]
            found = probes.candidates_for(pairs)
        manifest = {"evidence_catalog": [{"id": "E1", "text": "a sample signal here"}]}
        with mock.patch.object(synthesizer, "_load_offline_retrieval", return_value=None), \
             mock.patch.object(synthesizer, "_load_feature_map", return_value=None), \
             mock.patch.object(synthesizer, "_load_sibling_module",
                               side_effect=lambda name, _file: types.SimpleNamespace(
                                   candidates_for=lambda _pairs: found,
                                   discover=lambda *_a: {"candidates": [], "gaps": []})):
            result = synthesizer.synthesize(manifest)
        texts = [c["candidate"] for c in result["candidates"]
                 if c["generator"] == "LEARNED_PROBE"]
        return texts, result["gaps"]

    def test_same_axis_different_family_both_survive(self):
        texts, gaps = self.synthesize("family-a", "family-b")
        self.assertEqual(texts, ["first question", "second question"])
        self.assertFalse([g for g in gaps if g.startswith("MERGED")])

    def test_same_family_still_merges_and_says_so(self):
        texts, gaps = self.synthesize("family-a", "family-a")
        self.assertEqual(texts, ["first question"])
        self.assertTrue([g for g in gaps if g.startswith("MERGED: MP-902 into MP-901")])


def run_self_tests() -> bool:
    load = unittest.defaultTestLoader.loadTestsFromTestCase
    suite = unittest.TestSuite(
        load(case) for case in (HumanLineRoleTests, LineRoleGateTests, ProbeFamilyTests)
    )
    return unittest.TextTestRunner(verbosity=0).run(suite).wasSuccessful()


if __name__ == "__main__":
    unittest.main()
