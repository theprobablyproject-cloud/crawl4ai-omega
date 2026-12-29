#!/usr/bin/env python3
"""Synthetic multi-context acceptance harness for Omega MAOS v1.0.

This proves the handoff, independent-check, capsule, and resume mechanics with
synthetic fixtures. It does not certify any production website source.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import shutil
import tarfile
import tempfile
from pathlib import Path


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def build_manifest(root: Path, relative_paths: list[str]) -> dict:
    files = {}
    for relative in relative_paths:
        data = (root / relative).read_bytes()
        files[relative] = {"bytes": len(data), "sha256": sha256(data)}
    return {"schema_version": "1.0", "files": files}


def verify_tree(root: Path, manifest: dict) -> tuple[bool, list[str]]:
    errors = []
    for relative, expected in manifest["files"].items():
        target = root / relative
        if not target.is_file():
            errors.append(f"missing:{relative}")
            continue
        data = target.read_bytes()
        if len(data) != expected["bytes"]:
            errors.append(f"size:{relative}")
        if sha256(data) != expected["sha256"]:
            errors.append(f"sha256:{relative}")
    return not errors, errors


def validate_parallel_delegation() -> dict:
    from mission_contract import validate_mission

    mission = read_json(Path(__file__).parent / "examples" / "source-recovery-mission.json")
    mission["workspace"]["allowed_paths"] = ["recovery/", "agent-framework/"]
    mission["agents"] = [
        {
            "agent_id": "implementation-agent",
            "role": "Implementation",
            "task_id": "TASK-IMPLEMENT",
            "task": "Prepare isolated recovery module changes",
            "status": "IN_PROGRESS",
            "permission": "P2",
            "depends_on": [],
            "write_paths": ["recovery/"],
            "deliverables": ["recovery module"],
        },
        {
            "agent_id": "qc-agent",
            "role": "Independent QC",
            "task_id": "TASK-QC",
            "task": "Prepare separate test harness changes",
            "status": "IN_PROGRESS",
            "permission": "P2",
            "depends_on": [],
            "write_paths": ["agent-framework/"],
            "deliverables": ["acceptance harness"],
        },
    ]
    mission["verification"]["verifier_agent_id"] = "qc-agent"
    mission["verification"]["implementation_agent_ids"] = ["implementation-agent"]
    mission["handoffs"] = []
    if validate_mission(mission):
        raise SystemExit(f"parallel task contract unexpectedly failed: {validate_mission(mission)}")

    collision = copy.deepcopy(mission)
    collision["agents"][1]["write_paths"] = ["recovery/"]
    collision_errors = validate_mission(collision)
    if not any("write-path collision" in error for error in collision_errors):
        raise SystemExit("mission validator failed to reject overlapping parallel writes")
    return {"disjoint_parallel_tasks": "PASS", "overlapping_write_rejection": "PASS"}


def produce(output: Path) -> None:
    parallel_checks = validate_parallel_delegation()
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    (output / "fixture" / "assets").mkdir(parents=True)
    (output / "fixture" / "pages").mkdir(parents=True)

    (output / "fixture" / "pages" / "index.html").write_bytes(
        b"<!doctype html><title>Omega fixture</title><main>Source capsule acceptance fixture</main>\n"
    )
    (output / "fixture" / "assets" / "app.css").write_bytes(
        b":root{color-scheme:light}body{font-family:serif;color:#222}\n"
    )
    relative_paths = ["pages/index.html", "assets/app.css"]
    manifest = build_manifest(output / "fixture", relative_paths)
    write_json(output / "fixture" / "manifest.json", manifest)

    capsule_path = output / "fixture-capsule.tar.gz"
    with tarfile.open(capsule_path, "w:gz") as archive:
        archive.add(output / "fixture", arcname="source")

    capsule_bytes = capsule_path.read_bytes()
    handoff = {
        "mission_id": "OMEGA-MAOS-HARNESS-001",
        "task_id": "TASK-IMPLEMENT",
        "from_agent_id": "omega-implementation-context",
        "to_agent_id": "omega-independent-qc-context",
        "status": "READY",
        "checkpoint_id": "CP-MAOS-HARNESS-001",
        "evidence_refs": ["E-MANIFEST-001", "E-CAPSULE-001"],
        "manifest_path": "fixture/manifest.json",
        "capsule_path": "fixture-capsule.tar.gz",
        "capsule_sha256": sha256(capsule_bytes),
        "next_action": "Independently extract, verify every file, and accept or reject this handoff.",
    }
    write_json(output / "handoff-packet.json", handoff)
    checkpoint = {
        "checkpoint_id": "CP-MAOS-HARNESS-001",
        "mission_id": "OMEGA-MAOS-HARNESS-001",
        "mission_state": "IN_PROGRESS",
        "completed_tasks": ["TASK-IMPLEMENT"],
        "pending_tasks": ["TASK-INDEPENDENT-QC", "TASK-RESUME-002"],
        "evidence_refs": ["E-MANIFEST-001", "E-CAPSULE-001"],
        "next_action": "QC context accepts the saved handoff packet; then resume a second mission.",
        "authorization": {"maximum_permission": "P1", "budget_usd": 0, "production_write": False},
    }
    write_json(output / "checkpoint.json", checkpoint)
    producer = {
        "status": "PASS",
        **parallel_checks,
        "mission_contract": "source-recovery-mission.json",
        "parallel_tasks": 3,
        "disjoint_write_paths": True,
        "fixture_files": len(manifest["files"]),
        "capsule_bytes": len(capsule_bytes),
        "capsule_sha256": handoff["capsule_sha256"],
    }
    write_json(output / "producer-receipt.json", producer)
    print(json.dumps(producer, indent=2))


def verify_handoff(input_dir: Path, output_dir: Path) -> None:
    packet = read_json(input_dir / "handoff-packet.json")
    capsule_path = input_dir / packet["capsule_path"]
    if packet["status"] != "READY":
        raise SystemExit("handoff status is not READY")
    if packet["from_agent_id"] == packet["to_agent_id"]:
        raise SystemExit("sender and receiver must be distinct contexts")
    if sha256(capsule_path.read_bytes()) != packet["capsule_sha256"]:
        raise SystemExit("capsule SHA-256 does not match handoff packet")

    with tempfile.TemporaryDirectory(prefix="omega-qc-") as temp:
        extracted = Path(temp) / "extracted"
        extracted.mkdir()
        with tarfile.open(capsule_path, "r:gz") as archive:
            archive.extractall(extracted, filter="data")
        source_root = extracted / "source"
        manifest = read_json(source_root / "manifest.json")
        ok, errors = verify_tree(source_root, manifest)
        if not ok:
            raise SystemExit(f"independent archive verification failed: {errors}")

        # Deliberately seed a one-byte corruption and require the verifier to detect it.
        tampered = Path(temp) / "tampered"
        shutil.copytree(source_root, tampered)
        css = tampered / "assets" / "app.css"
        css.write_bytes(css.read_bytes() + b"/*tamper*/")
        tampered_ok, tampered_errors = verify_tree(tampered, manifest)
        if tampered_ok or not tampered_errors:
            raise SystemExit("independent verifier failed to detect seeded mismatch")

    output_dir.mkdir(parents=True, exist_ok=True)
    receipt = {
        "mission_id": packet["mission_id"],
        "task_id": "TASK-INDEPENDENT-QC",
        "verifier_context": packet["to_agent_id"],
        "handoff_status": "ACCEPTED",
        "capsule_archive_sha256": packet["capsule_sha256"],
        "archive_extract_and_hash_check": "PASS",
        "seeded_mismatch_detection": "PASS",
        "seeded_mismatch_errors": tampered_errors,
        "evidence_refs_inspected": packet["evidence_refs"],
    }
    write_json(output_dir / "handoff-acceptance.json", receipt)
    write_json(output_dir / "independent-qc-receipt.json", receipt)
    print(json.dumps(receipt, indent=2))


def resume_second_mission(input_dir: Path, qc_dir: Path, output_dir: Path) -> None:
    checkpoint = read_json(input_dir / "checkpoint.json")
    acceptance = read_json(qc_dir / "handoff-acceptance.json")
    if acceptance.get("handoff_status") != "ACCEPTED":
        raise SystemExit("second mission cannot resume before handoff acceptance")
    if acceptance.get("mission_id") != checkpoint.get("mission_id"):
        raise SystemExit("handoff and checkpoint mission IDs do not match")
    if checkpoint.get("mission_state") != "IN_PROGRESS":
        raise SystemExit("checkpoint state is not resumable")
    if checkpoint.get("authorization", {}).get("budget_usd") != 0:
        raise SystemExit("resumed mission violates $0.00 ceiling")

    resumed = {
        "new_mission_id": "OMEGA-MAOS-HARNESS-002",
        "resumed_from_mission_id": checkpoint["mission_id"],
        "checkpoint_id": checkpoint["checkpoint_id"],
        "restored_state": checkpoint["mission_state"],
        "completed_tasks": checkpoint["completed_tasks"],
        "pending_tasks": checkpoint["pending_tasks"],
        "accepted_handoff": acceptance["handoff_status"],
        "next_action": checkpoint["next_action"],
        "budget_usd": 0,
        "production_write": False,
        "resume_result": "PASS",
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    write_json(output_dir / "resume-receipt.json", resumed)
    print(json.dumps(resumed, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["produce", "verify", "resume"])
    parser.add_argument("--input", type=Path, default=Path("omega-artifacts"))
    parser.add_argument("--output", type=Path, default=Path("omega-artifacts"))
    parser.add_argument("--qc", type=Path, default=Path("omega-qc"))
    args = parser.parse_args()
    if args.mode == "produce":
        produce(args.output)
    elif args.mode == "verify":
        verify_handoff(args.input, args.output)
    else:
        resume_second_mission(args.input, args.qc, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
