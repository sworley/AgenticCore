"""Structured Prompt IR.

Replaces raw string/XML prompt concatenation with structured semantic blocks
(role_goal, hard_constraints, workspace_context, verification_criteria,
active_state). Independent of provider markup; compiled by PromptRenderer.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Optional

import yaml
from jsonschema import Draft202012Validator, FormatChecker

_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schemas" / "prompt-ir.schema.json"
_REPO_ROOT = Path(__file__).resolve().parent.parent

_SCHEMA: Optional[dict[str, Any]] = None


def _load_schema() -> dict[str, Any]:
    global _SCHEMA
    if _SCHEMA is None:
        _SCHEMA = json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))
    return _SCHEMA


@dataclass(frozen=True)
class VerificationCriterion:
    criterion: str
    verdict_on_failure: Optional[str] = None  # "block" | "note" | None

    def as_dict(self) -> dict[str, Any]:
        return {"criterion": self.criterion, "verdict_on_failure": self.verdict_on_failure}


@dataclass
class PromptIR:
    role: str
    role_goal: str
    hard_constraints: list[str]
    maturity_level: str  # L0..L4 (ADR-0037 capability technique)
    scope: str  # program | project | routing-planning | worker (ADR-0037)
    workspace_context: list[str] = field(default_factory=list)
    verification_criteria: list[VerificationCriterion] = field(default_factory=list)
    active_state: dict[str, Any] = field(default_factory=dict)
    procedural_steps: list[str] = field(default_factory=list)
    reflection_cues: list[str] = field(default_factory=list)
    human_readable: Optional[str] = None
    schema_version: int = 1

    def as_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "schema_version": self.schema_version,
            "role": self.role,
            "role_goal": self.role_goal,
            "maturity_level": self.maturity_level,
            "scope": self.scope,
            "hard_constraints": self.hard_constraints,
            "workspace_context": self.workspace_context,
            "verification_criteria": [c.as_dict() for c in self.verification_criteria],
            "active_state": self.active_state,
            "procedural_steps": self.procedural_steps,
            "reflection_cues": self.reflection_cues,
        }
        if self.human_readable is not None:
            d["human_readable"] = self.human_readable
        return d


def validate_ir(doc: Mapping[str, Any]) -> list[str]:
    validator = Draft202012Validator(_load_schema(), format_checker=FormatChecker())
    return [f"{'.'.join(str(p) for p in err.path)}: {err.message}" for err in validator.iter_errors(doc)]


def from_dict(doc: Mapping[str, Any]) -> PromptIR:
    errors = validate_ir(doc)
    if errors:
        raise ValueError("Prompt IR validation failed:\n  " + "\n  ".join(errors))
    criteria = [
        VerificationCriterion(
            criterion=item["criterion"], verdict_on_failure=item.get("verdict_on_failure")
        )
        for item in doc.get("verification_criteria", [])
    ]
    return PromptIR(
        role=doc["role"],
        role_goal=doc["role_goal"],
        hard_constraints=list(doc["hard_constraints"]),
        maturity_level=doc["maturity_level"],
        scope=doc["scope"],
        workspace_context=list(doc.get("workspace_context", [])),
        verification_criteria=criteria,
        active_state=dict(doc.get("active_state", {})),
        procedural_steps=list(doc.get("procedural_steps", [])),
        reflection_cues=list(doc.get("reflection_cues", [])),
        human_readable=doc.get("human_readable"),
        schema_version=doc.get("schema_version", 1),
    )


def load_ir(path: Path) -> PromptIR:
    """Load a Prompt IR from YAML. Raises ValueError on schema failure."""
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return from_dict(doc)


def ir_path_for_role(role: str, repo_root: Optional[Path] = None) -> Path:
    root = repo_root or _REPO_ROOT
    return root / ".agents" / "ir" / f"{role}.yaml"
