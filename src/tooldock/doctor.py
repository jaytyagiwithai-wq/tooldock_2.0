"""Analyze ToolDock contracts for portability, discoverability, and safety."""

from dataclasses import dataclass
from typing import Any

from .facade import ToolDock
from .manifest import build_manifest


@dataclass(frozen=True)
class DoctorFinding:
    """One actionable contract finding."""

    severity: str
    code: str
    message: str
    tool_name: str | None = None

    def to_dict(self) -> dict[str, str | None]:
        return {
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
            "tool_name": self.tool_name,
        }


@dataclass(frozen=True)
class DoctorReport:
    """Deterministic health score and findings for one registry snapshot."""

    score: int
    status: str
    tool_count: int
    findings: tuple[DoctorFinding, ...]

    @property
    def strict_pass(self) -> bool:
        return not self.findings

    def to_dict(self) -> dict[str, Any]:
        return {
            "score": self.score,
            "status": self.status,
            "strict_pass": self.strict_pass,
            "tool_count": self.tool_count,
            "findings": [finding.to_dict() for finding in self.findings],
        }


def run_doctor(dock: ToolDock) -> DoctorReport:
    """Inspect every tool without executing user code."""
    manifest = build_manifest(dock)
    findings: list[DoctorFinding] = []

    if manifest["tool_count"] == 0:
        findings.append(
            DoctorFinding("error", "registry.empty", "No tools are registered.")
        )

    for tool in manifest["tools"]:
        name = tool["name"]
        if not tool["description"].strip():
            findings.append(
                DoctorFinding(
                    "error",
                    "description.missing",
                    "Add a docstring or explicit description.",
                    name,
                )
            )
        if tool["policy"]["risk"] == "unknown":
            findings.append(
                DoctorFinding(
                    "warning",
                    "policy.risk_unknown",
                    "Declare risk as read, write, or destructive.",
                    name,
                )
            )
        if tool["policy"]["idempotent"] is None:
            findings.append(
                DoctorFinding(
                    "warning",
                    "policy.idempotency_unknown",
                    "Declare whether repeating this tool is safe.",
                    name,
                )
            )
        if tool["policy"]["open_world"] is None:
            findings.append(
                DoctorFinding(
                    "warning",
                    "policy.open_world_unknown",
                    "Declare whether this tool can interact outside its local context.",
                    name,
                )
            )
        if not tool["interfaces"]["cli"]["compatible"]:
            findings.append(
                DoctorFinding(
                    "warning",
                    "cli.incompatible",
                    tool["interfaces"]["cli"]["reason"] or "Unsupported CLI type.",
                    name,
                )
            )

    penalty = sum(25 if item.severity == "error" else 10 for item in findings)
    score = max(0, 100 - penalty)
    status = "healthy" if not findings else "needs_attention"
    return DoctorReport(score, status, manifest["tool_count"], tuple(findings))
