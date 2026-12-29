"""Dependency-free fail-closed validator for Omega mission contracts."""
from __future__ import annotations

from collections import defaultdict
from typing import Any

LEVEL = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
STATUSES = {"PLANNED", "AUTHORIZED", "IN_PROGRESS", "VERIFICATION", "BLOCKED", "NEEDS_OWNER_DECISION", "COMPLETE"}
SECRET_KEYS = {"password", "token", "access_token", "api_key", "secret", "client_secret", "private_key"}


def _walk_for_secrets(value: Any, path: str = "$") -> list[str]:
    errors: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            if str(key).lower() in SECRET_KEYS:
                errors.append(f"{path}.{key}: secret-like field is forbidden in mission records")
            errors.extend(_walk_for_secrets(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            errors.extend(_walk_for_secrets(child, f"{path}[{index}]"))
    return errors


def _overlap(left: str, right: str) -> bool:
    a, b = left.rstrip("/"), right.rstrip("/")
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


def _safe_repo_path(value: str) -> bool:
    from pathlib import PurePosixPath
    if not isinstance(value, str) or not value or "\\" in value:
        return False
    path = PurePosixPath(value)
    return not path.is_absolute() and ".." not in path.parts and bool(path.parts)


def _within_allowed_path(path: str, allowed: str) -> bool:
    candidate, root = path.rstrip("/"), allowed.rstrip("/")
    return candidate == root or candidate.startswith(root + "/")


def _depends_transitively(task_id: str, target: str, dependencies: dict[str, list[str]], seen: set[str] | None = None) -> bool:
    seen = seen or set()
    if task_id in seen:
        return False
    seen.add(task_id)
    for parent in dependencies.get(task_id, []):
        if parent == target or _depends_transitively(parent, target, dependencies, seen):
            return True
    return False


def validate_mission(mission: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    required = ["schema_version", "mission_id", "title", "owner", "objective", "status", "budget_usd", "scope", "authority", "workspace", "agents", "verification", "evidence", "handoffs", "checkpoint"]
    for key in required:
        if key not in mission:
            errors.append(f"missing required field: {key}")
    if errors:
        return errors
    if mission["schema_version"] != "1.0":
        errors.append("unsupported schema_version")
    if mission["status"] not in STATUSES:
        errors.append("invalid mission status")
    if mission["budget_usd"] != 0:
        errors.append("budget_usd must be exactly 0")
    errors.extend(_walk_for_secrets(mission))

    authority = mission["authority"]
    max_permission = authority.get("maximum_permission")
    if max_permission not in LEVEL:
        errors.append("invalid maximum_permission")
    approval = authority.get("owner_approval")
    if max_permission in ("P2", "P3"):
        if not isinstance(approval, dict) or not all(approval.get(k) for k in ("approval_id", "approved_scope", "approved_at")):
            errors.append(f"{max_permission} requires an exact owner_approval receipt")
    if mission["workspace"].get("production_write") and max_permission != "P3":
        errors.append("production_write requires P3 authorization")
    if mission["workspace"].get("production_write") and not isinstance(approval, dict):
        errors.append("production_write requires explicit owner approval")
    if not mission["scope"].get("included"):
        errors.append("scope.included must not be empty")

    allowed_paths = mission["workspace"].get("allowed_paths", [])
    if not isinstance(allowed_paths, list):
        errors.append("workspace.allowed_paths must be an array")
        allowed_paths = []
    for allowed in allowed_paths:
        if not _safe_repo_path(allowed):
            errors.append(f"workspace.allowed_paths contains an unsafe repository path: {allowed!r}")

    agents = mission["agents"]
    agent_ids = [a.get("agent_id") for a in agents]
    task_ids = [a.get("task_id") for a in agents]
    if len(agent_ids) != len(set(agent_ids)):
        errors.append("agent_id values must be unique")
    if len(task_ids) != len(set(task_ids)):
        errors.append("task_id values must be unique")
    known_tasks = set(task_ids)
    known_agents = set(agent_ids)
    dependencies: dict[str, list[str]] = {}
    write_paths: dict[str, list[str]] = {}
    for agent in agents:
        aid, tid = agent.get("agent_id"), agent.get("task_id")
        level = agent.get("permission")
        if level not in LEVEL or max_permission in LEVEL and LEVEL[level] > LEVEL[max_permission]:
            errors.append(f"{aid}: permission exceeds mission ceiling or is invalid")
        deps = agent.get("depends_on", [])
        dependencies[tid] = deps
        write_paths[tid] = agent.get("write_paths", [])
        for read_path in agent.get("read_paths", []):
            if not _safe_repo_path(read_path):
                errors.append(f"{tid}: unsafe read path {read_path!r}")
            elif not allowed_paths or not any(_within_allowed_path(read_path, allowed) for allowed in allowed_paths):
                errors.append(f"{tid}: read path {read_path!r} is outside workspace.allowed_paths")
        for dep in deps:
            if dep not in known_tasks:
                errors.append(f"{tid}: unknown dependency {dep}")
            if dep == tid:
                errors.append(f"{tid}: task cannot depend on itself")
        if write_paths[tid] and not mission["workspace"].get("branch"):
            errors.append(f"{tid}: write task requires a named isolated branch")
        if write_paths[tid] and LEVEL.get(level, 99) < LEVEL["P2"]:
            errors.append(f"{tid}: write_paths require P2 or higher")
        for write_path in write_paths[tid]:
            if not _safe_repo_path(write_path):
                errors.append(f"{tid}: unsafe write path {write_path!r}")
            elif not allowed_paths or not any(_within_allowed_path(write_path, allowed) for allowed in allowed_paths):
                errors.append(f"{tid}: write path {write_path!r} is outside workspace.allowed_paths")
    for task_id in task_ids:
        if task_id in dependencies and _depends_transitively(task_id, task_id, dependencies):
            errors.append(f"{task_id}: dependency cycle detected")
    for i, left in enumerate(agents):
        for right in agents[i + 1:]:
            lt, rt = left.get("task_id"), right.get("task_id")
            collision = any(_overlap(a, b) for a in write_paths.get(lt, []) for b in write_paths.get(rt, []))
            ordered = _depends_transitively(lt, rt, dependencies) or _depends_transitively(rt, lt, dependencies)
            if collision and not ordered:
                errors.append(f"write-path collision between {lt} and {rt}; serialize or assign one writer")

    verification = mission["verification"]
    if verification.get("independent"):
        verifier = verification.get("verifier_agent_id")
        implementers = set(verification.get("implementation_agent_ids", []))
        if verifier not in known_agents:
            errors.append("independent verifier must be a named mission agent")
        if verifier in implementers:
            errors.append("independent verifier must differ from every implementation agent")
    if mission["status"] == "COMPLETE":
        if not verification.get("passed"):
            errors.append("COMPLETE requires verification.passed=true")
        if not verification.get("archive_readback"):
            errors.append("COMPLETE requires archive_readback=true")
        if any(a.get("status") != "COMPLETE" for a in agents):
            errors.append("COMPLETE requires every assigned task to be COMPLETE")

    evidence_id_list = [e.get("evidence_id") for e in mission["evidence"]]
    if len(evidence_id_list) != len(set(evidence_id_list)):
        errors.append("evidence_id values must be unique")
    evidence_ids = set(evidence_id_list)
    handoff_ids = [h.get("handoff_id") for h in mission["handoffs"]]
    if len(handoff_ids) != len(set(handoff_ids)):
        errors.append("handoff_id values must be unique")
    for handoff in mission["handoffs"]:
        if handoff.get("from_task_id") not in known_tasks:
            errors.append(f"{handoff.get('handoff_id')}: unknown from_task_id")
        if handoff.get("to_agent_id") not in known_agents:
            errors.append(f"{handoff.get('handoff_id')}: unknown to_agent_id")
        for ref in handoff.get("evidence_refs", []):
            if ref not in evidence_ids:
                errors.append(f"{handoff.get('handoff_id')}: unknown evidence reference {ref}")
    return errors


TRANSITIONS = {
    "PLANNED": {"AUTHORIZED", "BLOCKED", "NEEDS_OWNER_DECISION"},
    "AUTHORIZED": {"IN_PROGRESS", "BLOCKED", "NEEDS_OWNER_DECISION"},
    "IN_PROGRESS": {"VERIFICATION", "BLOCKED", "NEEDS_OWNER_DECISION"},
    "VERIFICATION": {"COMPLETE", "IN_PROGRESS", "BLOCKED", "NEEDS_OWNER_DECISION"},
    "BLOCKED": {"IN_PROGRESS", "NEEDS_OWNER_DECISION"},
    "NEEDS_OWNER_DECISION": {"AUTHORIZED", "IN_PROGRESS", "BLOCKED"},
    "COMPLETE": set(),
}


def validate_transition(current: str, target: str, verification_passed: bool = False, archive_readback: bool = False) -> list[str]:
    if current not in TRANSITIONS or target not in TRANSITIONS[current]:
        return [f"transition {current} -> {target} is not permitted"]
    if target == "COMPLETE" and not (verification_passed and archive_readback):
        return ["COMPLETE requires passed verification and archive readback"]
    return []
