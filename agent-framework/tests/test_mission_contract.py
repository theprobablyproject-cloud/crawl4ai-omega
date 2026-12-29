import copy
import unittest

from mission_contract import validate_mission, validate_transition


def valid_mission():
    return {
        "schema_version": "1.0",
        "mission_id": "OMEGA-TEST-001",
        "title": "Controlled multi-agent test",
        "owner": "Project owner",
        "objective": "Prove safe task decomposition and handoff",
        "status": "AUTHORIZED",
        "budget_usd": 0,
        "scope": {"included": ["inspect fixture", "prepare report"], "excluded": ["production changes"]},
        "authority": {"maximum_permission": "P2", "owner_approval": {
            "approval_id": "CF-TEST-001", "approved_scope": "Isolated test branch only", "approved_at": "2026-12-29T00:00:00Z"
        }},
        "workspace": {"system": "GitHub", "repository": "example/repo", "branch": "omega/test", "production_write": False, "allowed_paths": ["agent-framework/"]},
        "agents": [
            {"agent_id": "omega-command", "role": "Coordinator", "task_id": "TASK-001", "task": "Coordinate mission", "status": "COMPLETE", "permission": "P1", "depends_on": [], "write_paths": [], "deliverables": ["mission summary"]},
            {"agent_id": "research-agent", "role": "Research", "task_id": "TASK-002", "task": "Inspect evidence", "status": "COMPLETE", "permission": "P0", "depends_on": [], "write_paths": [], "deliverables": ["evidence list"]},
            {"agent_id": "qc-agent", "role": "Quality Control", "task_id": "TASK-003", "task": "Independently verify", "status": "PENDING", "permission": "P1", "depends_on": ["TASK-002"], "write_paths": [], "deliverables": ["verification report"]}
        ],
        "verification": {"required_checks": ["evidence readback"], "independent": True, "verifier_agent_id": "qc-agent", "implementation_agent_ids": ["research-agent"], "passed": False, "archive_readback": False},
        "evidence": [{"evidence_id": "E-001", "type": "fixture", "reference": "tests/fixture.json", "description": "Test fixture"}],
        "handoffs": [{"handoff_id": "H-001", "from_task_id": "TASK-002", "to_agent_id": "qc-agent", "checkpoint_id": "CP-001", "status": "READY", "evidence_refs": ["E-001"], "next_action": "Verify the evidence"}],
        "checkpoint": {"checkpoint_id": "CP-001", "timestamp": "2026-12-29T00:00:00Z", "summary": "Test mission ready", "unresolved": []}
    }


class MissionContractTests(unittest.TestCase):
    def test_valid_contract_passes(self):
        self.assertEqual(validate_mission(valid_mission()), [])

    def test_nonzero_budget_fails_closed(self):
        m = valid_mission()
        m["budget_usd"] = 0.01
        self.assertTrue(any("exactly 0" in e for e in validate_mission(m)))

    def test_p3_without_owner_approval_fails(self):
        m = valid_mission()
        m["authority"]["maximum_permission"] = "P3"
        m["authority"]["owner_approval"] = None
        self.assertTrue(any("requires an exact owner_approval" in e for e in validate_mission(m)))

    def test_duplicate_task_id_fails(self):
        m = valid_mission()
        m["agents"][1]["task_id"] = m["agents"][0]["task_id"]
        self.assertTrue(any("task_id values must be unique" in e for e in validate_mission(m)))

    def test_dependency_cycle_fails(self):
        m = valid_mission()
        m["agents"][0]["depends_on"] = ["TASK-003"]
        m["agents"][2]["depends_on"] = ["TASK-001"]
        self.assertTrue(any("cycle detected" in e for e in validate_mission(m)))

    def test_unordered_write_path_collision_fails(self):
        m = valid_mission()
        m["agents"][1]["permission"] = "P2"
        m["agents"][1]["write_paths"] = ["agent-framework/shared.md"]
        m["agents"][2]["permission"] = "P2"
        m["agents"][2]["write_paths"] = ["agent-framework/shared.md"]
        m["agents"][2]["depends_on"] = []
        self.assertTrue(any("write-path collision" in e for e in validate_mission(m)))

    def test_independent_verifier_cannot_be_implementer(self):
        m = valid_mission()
        m["verification"]["verifier_agent_id"] = "research-agent"
        self.assertTrue(any("must differ" in e for e in validate_mission(m)))

    def test_complete_requires_verification_and_archive_readback(self):
        m = valid_mission()
        m["status"] = "COMPLETE"
        self.assertTrue(any("verification.passed" in e for e in validate_mission(m)))
        self.assertTrue(any("archive_readback" in e for e in validate_mission(m)))

    def test_secret_fields_are_rejected(self):
        m = valid_mission()
        m["credentials"] = {"api_key": "do-not-store"}
        self.assertTrue(any("secret-like field" in e for e in validate_mission(m)))

    def test_transition_to_complete_is_gated(self):
        self.assertTrue(validate_transition("VERIFICATION", "COMPLETE"))
        self.assertEqual(validate_transition("VERIFICATION", "COMPLETE", True, True), [])


    def test_invalid_permission_fails_closed(self):
        m = valid_mission()
        m["agents"][1]["permission"] = "P9"
        self.assertTrue(any("permission exceeds mission ceiling or is invalid" in e for e in validate_mission(m)))

    def test_unknown_dependency_fails_closed(self):
        m = valid_mission()
        m["agents"][1]["depends_on"] = ["TASK-MISSING"]
        self.assertTrue(any("unknown dependency" in e for e in validate_mission(m)))

    def test_write_paths_without_isolated_branch_fail_closed(self):
        m = valid_mission()
        m["agents"][1]["permission"] = "P2"
        m["agents"][1]["write_paths"] = ["agent-framework/new.md"]
        m["workspace"]["branch"] = ""
        self.assertTrue(any("requires a named isolated branch" in e for e in validate_mission(m)))

    def test_handoff_unknown_evidence_fails_closed(self):
        m = valid_mission()
        m["handoffs"][0]["evidence_refs"] = ["E-MISSING"]
        self.assertTrue(any("unknown evidence reference" in e for e in validate_mission(m)))

    def test_write_path_outside_workspace_allowlist_fails(self):
        m = valid_mission()
        m["agents"][1]["permission"] = "P2"
        m["agents"][1]["write_paths"] = ["production/secret.txt"]
        self.assertTrue(any("outside workspace.allowed_paths" in e for e in validate_mission(m)))

    def test_path_traversal_write_path_fails(self):
        m = valid_mission()
        m["agents"][1]["permission"] = "P2"
        m["agents"][1]["write_paths"] = ["../escape.txt"]
        self.assertTrue(any("unsafe write path" in e for e in validate_mission(m)))

    def test_read_path_outside_workspace_allowlist_fails(self):
        m = valid_mission()
        m["agents"][1]["read_paths"] = ["private-data/"]
        self.assertTrue(any("read path" in e and "outside workspace.allowed_paths" in e for e in validate_mission(m)))

    def test_path_traversal_read_path_fails(self):
        m = valid_mission()
        m["agents"][1]["read_paths"] = ["../private-data.json"]
        self.assertTrue(any("unsafe read path" in e for e in validate_mission(m)))

    def test_duplicate_evidence_id_fails(self):
        m = valid_mission()
        m["evidence"].append(dict(m["evidence"][0]))
        self.assertTrue(any("evidence_id values must be unique" in e for e in validate_mission(m)))

    def test_duplicate_handoff_id_fails(self):
        m = valid_mission()
        m["handoffs"].append(dict(m["handoffs"][0]))
        self.assertTrue(any("handoff_id values must be unique" in e for e in validate_mission(m)))

    def test_example_mission_contract_is_valid(self):
        import json
        from pathlib import Path
        example = Path(__file__).parents[1] / "examples" / "source-recovery-mission.json"
        mission = json.loads(example.read_text(encoding="utf-8"))
        self.assertEqual(validate_mission(mission), [])


if __name__ == "__main__":
    unittest.main()
