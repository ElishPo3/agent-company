#!/usr/bin/env python3
"""Parallel git worktree isolation, file ownership claims with TTL, recovery, and safe merge."""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

from security_utils import check_role_write_permission


def _claims_path(project_dir: Path) -> Path:
    return project_dir / ".company" / "claims.json"


def _load_claims(project_dir: Path) -> dict[str, Any]:
    path = _claims_path(project_dir)
    if not path.exists():
        return {"claims": []}
    return json.loads(path.read_text(encoding="utf-8"))


def _save_claims(project_dir: Path, data: dict[str, Any]) -> None:
    path = _claims_path(project_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _norm_files(files: list[str]) -> list[str]:
    return sorted({f.strip().replace("\\", "/") for f in files if f.strip()})


def _git(cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, check=check)


def create_worktree_claim(
    project_dir: Path,
    role: str,
    files: list[str],
    ttl_seconds: int = 1800,
) -> dict[str, Any]:
    """Claim file ownership and spin up an isolated git worktree for role."""
    allowed, reason = check_role_write_permission(role, "worktree_claim")
    if not allowed:
        raise PermissionError(reason)

    wanted = _norm_files(files)
    if not wanted:
        raise ValueError("Must specify at least one file to claim for worktree isolation.")

    now = int(time.time())
    data = _load_claims(project_dir)
    active_claims = [c for c in data["claims"] if c["status"] == "active" and (now - c["acquired_at"]) <= c["ttl_seconds"]]

    for existing in active_claims:
        if existing["role"] == role:
            raise RuntimeError(f"Role '{role}' already owns an active worktree at {existing['worktree_path']}")
        overlap = sorted(set(wanted) & set(existing["files"]))
        if overlap:
            remaining = max(0, existing["ttl_seconds"] - (now - existing["acquired_at"]))
            raise RuntimeError(
                f"File ownership conflict: {overlap} already claimed by '{existing['role']}' ({remaining}s TTL left)."
            )

    stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime(now))
    branch = f"agent/{role}-{stamp}"
    wt_dir = project_dir / ".company" / "worktrees" / role
    wt_dir.parent.mkdir(parents=True, exist_ok=True)

    _git(project_dir, "worktree", "add", "-b", branch, str(wt_dir))

    claim = {
        "role": role,
        "branch": branch,
        "worktree_path": str(wt_dir),
        "files": wanted,
        "acquired_at": now,
        "ttl_seconds": ttl_seconds,
        "status": "active",
    }
    data["claims"] = [c for c in data["claims"] if c["role"] != role] + [claim]
    _save_claims(project_dir, data)
    return claim


def list_claims(project_dir: Path) -> list[dict[str, Any]]:
    now = int(time.time())
    claims = _load_claims(project_dir)["claims"]
    for c in claims:
        c["expired"] = c["status"] == "active" and (now - c["acquired_at"]) > c["ttl_seconds"]
    return claims


def recover_stale_claims(project_dir: Path, force_role: str = "") -> list[dict[str, Any]]:
    """Mark expired or stopped-agent claims as 'recovered' so another agent can safely take over."""
    now = int(time.time())
    data = _load_claims(project_dir)
    recovered: list[dict[str, Any]] = []
    for c in data["claims"]:
        is_expired = (now - c["acquired_at"]) > c["ttl_seconds"]
        if c["status"] == "active" and (is_expired or (force_role and c["role"] == force_role)):
            c["status"] = "recovered"
            c["recovered_at"] = now
            recovered.append(c)
    _save_claims(project_dir, data)
    return recovered


def merge_worktree(project_dir: Path, role: str, test_cmd: str = "") -> dict[str, Any]:
    """Safely merge role's worktree branch into current HEAD; abort cleanly on conflict or failing test."""
    data = _load_claims(project_dir)
    claim = next((c for c in data["claims"] if c["role"] == role and c["status"] in ("active", "recovered")), None)
    if not claim:
        raise ValueError(f"No active/recovered worktree claim found for role '{role}'.")

    wt_path = Path(claim["worktree_path"])
    branch = claim["branch"]

    # Ensure worktree changes are committed before merging
    status_out = _git(wt_path, "status", "--porcelain").stdout.strip()
    if status_out:
        _git(wt_path, "add", "-A")
        _git(wt_path, "commit", "-m", f"worktree({role}): checkpoint before merge")

    pre_merge_head = _git(project_dir, "rev-parse", "HEAD").stdout.strip()
    merge_proc = _git(project_dir, "merge", "--no-ff", "--no-edit", branch, check=False)

    if merge_proc.returncode != 0:
        conflict_files = [line for line in _git(project_dir, "diff", "--name-only", "--diff-filter=U").stdout.splitlines() if line.strip()]
        _git(project_dir, "merge", "--abort", check=False)
        claim["status"] = "conflict"
        claim["conflict_files"] = conflict_files
        _save_claims(project_dir, data)
        return {
            "merged": False,
            "status": "conflict",
            "branch": branch,
            "conflict_files": conflict_files,
            "message": "Merge conflict detected; merge aborted cleanly and both branches preserved.",
        }

    if test_cmd:
        test_proc = subprocess.run(test_cmd, shell=True, cwd=str(project_dir), capture_output=True, text=True)
        if test_proc.returncode != 0:
            _git(project_dir, "reset", "--hard", pre_merge_head)
            claim["status"] = "test_failed_rolled_back"
            _save_claims(project_dir, data)
            return {
                "merged": False,
                "status": "rolled_back",
                "branch": branch,
                "message": "Post-merge test failed; rolled back main branch cleanly.",
                "test_output": (test_proc.stdout + "\n" + test_proc.stderr).strip()[-500:],
            }

    # Cleanup worktree and release claim
    _git(project_dir, "worktree", "remove", "--force", str(wt_path), check=False)
    if wt_path.exists():
        shutil.rmtree(wt_path, ignore_errors=True)
    _git(project_dir, "branch", "-D", branch, check=False)
    claim["status"] = "merged"
    claim["merged_at"] = int(time.time())
    _save_claims(project_dir, data)
    return {"merged": True, "status": "merged", "branch": branch, "message": "Merged and verified cleanly."}
