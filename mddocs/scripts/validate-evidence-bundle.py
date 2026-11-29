#!/usr/bin/env python3
"""
Evidence Bundle Validator (fail-closed).

Validates evidence bundles - and the approval records they embed - against the
contract defined by STD-0002 (Review Evidence and Approval Standard,
`mddocs/management/audits/review-evidence-standard.md`).

An evidence bundle is a YAML manifest keyed to a **repo-local commit/ref** (the
snapshot-free anchor) that asserts what a reviewer approved and which governed
artifacts (metadata-plane IDs) that approval covered. Because commit/refs are
repo-local (ADR-0015 D-1 / D-7.5), this tool resolves `source_ref` against the
current repository's git store. It never assumes a framework commit is portable
to an adopter repo.

Each violation is a defect; the tool exits non-zero when any are found
(fail-closed). When a bundle references a `pending` status (not yet complete) the
`source_ref` must still be a resolvable ref in this repo.

Checks per bundle:
  - required top-level fields + enum values
  - bundle_id / run_id / finding_id / timestamp formats
  - `source_ref` resolves to a commit in this repo
  - per-approval `artifact_ids` are well-formed and (for SH / STD / REF / SDX /
    SEED / ADR) exist in the governed registry (metadata-standard sections 8 and
    8.1, plus the ADR homes)
  - bundle self-consistency: every approval `finding_ids` entry is present in the
    bundle's `findings` section

Usage (from the repository root):
    python3 mddocs/scripts/validate-evidence-bundle.py              # scan evidence dir
    python3 mddocs/scripts/validate-evidence-bundle.py --file path  # single bundle
    python3 mddocs/scripts/validate-evidence-bundle.py --report      # report, exit 0

Exit codes:
    0  no defects (or no bundles present)
    1  one or more defects (fail-closed)
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

import yaml

# Repository root = three levels up from this script (<root>/mddocs/scripts/).
REPO = Path(__file__).resolve().parents[2]
STANDARD = REPO / "mddocs" / "scripts" / "metadata-standard.md"
EVIDENCE_DIR = REPO / "mddocs" / "management" / "audits" / "evidence"

# ADR homes: active decisions (from ADR-0029) + historical mddocs/adr/.
ADR_DIRS = (
    REPO / "mddocs" / "management" / "governance" / "decisions",
    REPO / "mddocs" / "adr",
)

# ---------------------------------------------------------------------------
# Contract values (STD-0002)
# ---------------------------------------------------------------------------

RELEASE_KINDS = {"release", "supersession", "waiver", "activity_close", "review_gate"}
BUNDLE_STATUS = {"pending", "complete", "superseded"}
VERDICTS = {"clean", "approved_with_notes", "blocked"}
SEVERITIES = {"note", "warning", "finding"}
FINDING_STATUS = {"open", "mitigated", "closed"}

BUNDLE_ID_RE = re.compile(r"^EB-\d{4}-\d{2}-\d{2}-\d{2}$")
RUN_ID_RE = re.compile(r"^(SR|RR)-\d{4}-\d{2}-\d{2}-\d{2}$")
FINDING_ID_RE = re.compile(r"^(SF|RF)-\d+$")
TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}Z$")
SH_ID_RE = re.compile(r"^SH-\d+$")
CLASS_ID_RE = re.compile(r"^(STD-\d+|REF-\d+|SDX-\d+|SEED-[A-Z0-9-]+)$")
ADR_ID_RE = re.compile(r"^ADR-\d{4}$")
AC_ID_RE = re.compile(r"^AC-\d{4}$")

ROW_RE = re.compile(
    r'^\|\s*(SH-\d+)\s*\|\s*`([^`]+)`\s*\|\s*(\d+)\s*\|\s*([a-zA-Z-]+)\s*\|\s*'
    r'(true|false)\s*\|\s*([^|]+?)\s*\|\s*$'
)
CLASS_ROW_RE = re.compile(
    r'^\|\s*(SDX-\d+|REF-\d+|STD-\d+|SEED-[A-Z0-9-]+)\s*\|\s*(\S+)\s*\|\s*(\S+)\s*\|\s*`([^`]+)`\s*\|$'
)


def ref_resolves(ref: str) -> bool:
    """Return True if `ref` is a resolvable commit in this repo."""
    if not ref or not str(ref).strip():
        return False
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--verify", f"{ref}^{{commit}}"],
            cwd=str(REPO),
            capture_output=True,
            text=True,
            timeout=10,
        )
        return out.returncode == 0
    except Exception:
        return False


def load_governed_ids():
    """Parse the governed-ID sets from metadata-standard sections 8 / 8.1 + ADR homes.

    Returns a tuple (sh_ids, class_ids, adr_ids, standard_present). If the
    standard is absent, the sets are empty and standard_present is False.
    """
    sh_ids: set[str] = set()
    class_ids: set[str] = set()
    standard_present = False
    try:
        lines = STANDARD.read_text(encoding="utf-8").splitlines()
        standard_present = True
    except OSError:
        lines = []

    for line in lines:
        m = ROW_RE.match(line)
        if m:
            sh_ids.add(m.group(1))
            continue
        m = CLASS_ROW_RE.match(line)
        if m:
            class_ids.add(m.group(1))

    adr_ids: set[str] = set()
    for d in ADR_DIRS:
        if not d.exists():
            continue
        for f in d.glob("*.md"):
            m = re.match(r"^ADR-\d{4}$", f.stem)
            if m:
                adr_ids.add(f.stem)
            else:
                m = re.match(r"^adr-(\d{4})", f.name)
                if m:
                    adr_ids.add("ADR-" + m.group(1))

    return sh_ids, class_ids, adr_ids, standard_present


def is_governed_id(sid: str, sh_ids, class_ids, adr_ids) -> str | None:
    """Return an error message if `sid` is not a governed ID, else None.

    SH / STD / REF / SDX / SEED must exist in the registry tables and ADR must
    exist among the ADR files. AC is format-only (tickets are seeded / adopter
    local, so they may legitimately differ per repo).
    """
    sid = str(sid).strip()
    if SH_ID_RE.match(sid):
        return None if sid in sh_ids else f"artifact_id {sid!r} not in section 8 SH registry"
    if CLASS_ID_RE.match(sid):
        return None if sid in class_ids else f"artifact_id {sid!r} not in section 8.1 classification registry"
    if ADR_ID_RE.match(sid):
        return None if sid in adr_ids else f"artifact_id {sid!r} not found among ADR files"
    if AC_ID_RE.match(sid):
        return None  # format validated by the regex; ids are repo-local
    # Well-formed but not a governed kind.
    return f"artifact_id {sid!r} is not a governed ID kind (SH/STD/REF/SDX/SEED/ADR/AC)"


def _validate_approval(approval: dict, findings_by_id: dict, defects: list[str], sh_ids, class_ids, adr_ids) -> None:
    """Validate one approval record."""
    req = ("run_id", "source_ref", "verdict", "agent", "timestamp")
    for f in req:
        if not str(approval.get(f, "")).strip():
            defects.append(f"approval missing required field '{f}'")
    run_id = str(approval.get("run_id", "")).strip()
    if run_id and not RUN_ID_RE.match(run_id):
        defects.append(f"approval run_id {run_id!r} must be SR-/RR-YYYY-MM-DD-NN")
    src = str(approval.get("source_ref", "")).strip()
    if src and not ref_resolves(src):
        defects.append(f"approval source_ref {src!r} does not resolve to a commit in this repo")
    verdict = str(approval.get("verdict", "")).strip()
    if verdict and verdict not in VERDICTS:
        defects.append(f"approval verdict {verdict!r} not in {sorted(VERDICTS)}")
    ts = str(approval.get("timestamp", "")).strip()
    if ts and not TS_RE.match(ts):
        defects.append(f"approval timestamp {ts!r} must be YYYY-MM-DDTHH:MMZ")

    for f in ("finding_ids", "artifact_ids"):
        items = approval.get(f)
        if items is None:
            continue
        if not isinstance(items, list):
            defects.append(f"approval {f} must be a list")
            continue
        for item in items:
            sid = str(item).strip()
            if f == "finding_ids":
                if not FINDING_ID_RE.match(sid):
                    defects.append(f"approval finding_id {sid!r} must be SF-/RF-NNN")
                elif sid not in findings_by_id:
                    defects.append(f"approval finding_id {sid!r} not present in bundle findings[]")
            else:  # artifact_ids
                err = is_governed_id(sid, sh_ids, class_ids, adr_ids)
                if err:
                    defects.append(f"approval {err}")


def _validate_finding(finding: dict, defects: list[str]) -> str | None:
    """Validate one finding; return its id if valid-enough to key by, else None."""
    fid = str(finding.get("id", "")).strip()
    if not FINDING_ID_RE.match(fid):
        defects.append(f"finding id {fid!r} must be SF-/RF-NNN")
    sev = str(finding.get("severity", "")).strip()
    if sev and sev not in SEVERITIES:
        defects.append(f"finding {fid} severity {sev!r} not in {sorted(SEVERITIES)}")
    sta = str(finding.get("status", "")).strip()
    if sta and sta not in FINDING_STATUS:
        defects.append(f"finding {fid} status {sta!r} not in {sorted(FINDING_STATUS)}")
    for f in ("file", "description"):
        if not str(finding.get(f, "")).strip():
            defects.append(f"finding {fid} missing required field '{f}'")
    return fid if FINDING_ID_RE.match(fid) else None


def validate_bundle(data: dict, path: Path, sh_ids, class_ids, adr_ids) -> list[str]:
    """Validate a single parsed bundle; return a list of defect strings."""
    defects: list[str] = []
    if not isinstance(data, dict):
        return [f"{path.name}: bundle is not a mapping"]

    for f in ("bundle_id", "kind", "source_ref", "created", "agent", "status"):
        if not str(data.get(f, "")).strip():
            defects.append(f"bundle missing required field '{f}'")

    bid = str(data.get("bundle_id", "")).strip()
    if bid and not BUNDLE_ID_RE.match(bid):
        defects.append(f"bundle_id {bid!r} must be EB-YYYY-MM-DD-NN")
    kind = str(data.get("kind", "")).strip()
    if kind and kind not in RELEASE_KINDS:
        defects.append(f"kind {kind!r} not in {sorted(RELEASE_KINDS)}")
    status = str(data.get("status", "")).strip()
    if status and status not in BUNDLE_STATUS:
        defects.append(f"status {status!r} not in {sorted(BUNDLE_STATUS)}")
    src = str(data.get("source_ref", "")).strip()
    if src and not ref_resolves(src):
        defects.append(f"bundle source_ref {src!r} does not resolve to a commit in this repo")
    created = str(data.get("created", "")).strip()
    if created and not TS_RE.match(created):
        defects.append(f"created {created!r} must be YYYY-MM-DDTHH:MMZ")

    # findings[]
    findings_by_id: dict[str, dict] = {}
    raw_findings = data.get("findings") or []
    if not isinstance(raw_findings, list):
        defects.append("findings must be a list")
        raw_findings = []
    for finding in raw_findings:
        if not isinstance(finding, dict):
            defects.append("findings entry is not a mapping")
            continue
        fid = _validate_finding(finding, defects)
        if fid:
            findings_by_id[fid] = finding

    # approvals[]
    raw_approvals = data.get("approvals") or []
    if not isinstance(raw_approvals, list):
        defects.append("approvals must be a list")
        raw_approvals = []
    for approval in raw_approvals:
        if not isinstance(approval, dict):
            defects.append("approvals entry is not a mapping")
            continue
        _validate_approval(approval, findings_by_id, defects, sh_ids, class_ids, adr_ids)

    # gates[] (optional)
    raw_gates = data.get("gates") or []
    if not isinstance(raw_gates, list):
        defects.append("gates must be a list")
        raw_gates = []
    for gate in raw_gates:
        if not isinstance(gate, dict):
            defects.append("gates entry is not a mapping")
            continue
        for f in ("name", "result"):
            if not str(gate.get(f, "")).strip():
                defects.append(f"gate missing required field '{f}'")

    # artifacts[] (optional)
    raw_artifacts = data.get("artifacts") or []
    if not isinstance(raw_artifacts, list):
        defects.append("artifacts must be a list")
        raw_artifacts = []
    for sid in raw_artifacts:
        err = is_governed_id(sid, sh_ids, class_ids, adr_ids)
        if err:
            defects.append(err)

    return defects


def load_yaml(path: Path):
    """Load a bundle YAML file; return (data, error)."""
    try:
        with path.open("r", encoding="utf-8") as fh:
            return yaml.safe_load(fh), None
    except OSError as e:
        return None, f"cannot read {path}: {e}"
    except yaml.YAMLError as e:
        return None, f"invalid YAML in {path}: {e}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate STD-0002 evidence bundles (fail-closed).")
    parser.add_argument("--file", help="Validate a single bundle file")
    parser.add_argument("--dir", default=str(EVIDENCE_DIR), help="Directory to scan (default: evidence dir)")
    parser.add_argument("--report", action="store_true", help="Report defects but exit 0")
    args = parser.parse_args()

    sh_ids, class_ids, adr_ids, std_present = load_governed_ids()
    if not std_present:
        print("warning: metadata-standard.md not found; artifact-id existence checks reduced to format-only")

    targets: list[Path] = []
    if args.file:
        targets = [Path(args.file)]
    else:
        d = Path(args.dir)
        if d.exists():
            targets = sorted(p for p in d.glob("*.yaml") if p.is_file())
        else:
            print(f"no evidence directory at {d}; nothing to validate")

    if not targets:
        print("Verdict: no evidence bundles found - nothing to validate.")
        return 0

    all_defects: list[str] = []
    loaded = 0
    for path in targets:
        data, err = load_yaml(path)
        if err:
            all_defects.append(err)
            continue
        if data is None:
            all_defects.append(f"{path}: bundle is empty")
            continue
        loaded += 1
        defects = validate_bundle(data, path, sh_ids, class_ids, adr_ids)
        for d in defects:
            all_defects.append(f"{path.name}: {d}")

    print(f"Validated {loaded} evidence bundle(s); {len(all_defects)} defect(s).")
    if all_defects:
        for d in all_defects:
            print("  " + d)
        if args.report:
            print("Verdict: defects present (--report, exiting 0).")
            return 0
        print("Verdict: DEFECTS - exiting 1 (fail-closed).")
        return 1

    print("Verdict: CLEAN - all evidence bundles conform to STD-0002.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
