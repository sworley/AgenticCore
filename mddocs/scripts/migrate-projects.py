#!/usr/bin/env python3
"""
Migrate project contexts from a prior harness into the projects plane.

At a fresh adoption (export-framework.sh Flow A), carry the prior harness's
`projects/<context>/` documentation into this harness's `projects/` plane
(ADR-0029 Q5) and rewire the navigation so the taxonomy is followed.

This is a documentation-plane operation (the "Adopt a Project Context" runbook).
The customer-source boundary is repository-level (ADR-0049): a customer Git
repository/checkout is excluded, while project-context documentation and
activity artifacts (scripts, patches, dashboards, snapshots, images, session
DBs) are project knowledge. Preserve import copies those byte-for-byte and
blocks only secrets/credentials/CUI. Boundary/scope approval is a HIL decision;
this script does the deterministic mechanics and is fail-closed on bad input.

Three modes:

* `preserve` - the recommended raw project-import flow (ADR-0049). Copies
  project-context files byte-for-byte, keeps structural CTX/registry/nav
  checks, records migration provenance in `mddocs/projects/migration-manifest.yaml`
  (plus per-context sidecars), reports framework-doc metadata/link/privacy
  findings as advisory, and blocks only secrets/credentials/CUI.
* `adopt` (default) - the original strict fresh-adoption flow. Copies each whole
  `projects/<context>/` into `mddocs/projects/` and rewires the registry + nav,
  blocking on framework metadata/link/privacy findings.
* `recover` - an **additive recovery** flow for an already-populated adopter
  release. It copies missing files **inside** an already-existing project
  context, per file, and records a machine-checked **disposition contract** for
  every source path so genuine policy boundaries escalate to the HIL (ADR-0043
  D5) instead of being guessed and refused at a category level.

Per adopted context the `adopt`/`preserve` flows:
  1. Copy `projects/<context>/` into `mddocs/projects/` (idempotent).
  2. Repair `<context>/index.md` front-matter to the ADR-0031 contract
     (schema_version, id: CTX-<slug>, kind: context, title, purpose, status).
  3. Register the context in `projects/index.md` -> "Current contexts".
  4. Wire it into the Projects Plane node of `nav.yaml` and regenerate
     `SUMMARY.md` (via generate-summary.py, SH-0054).
  5. In `preserve`, record migration provenance and treat non-secret findings
     as advisory.

The `recover` flow:
  1. Pins the source and target revisions.
  2. Inventories the approved scope (all source paths not excluded) **before**
     writing, reporting each source path as already present, missing, or changed
     at the same destination path.
  3. Records a per-path disposition: `verified copy`, `already present`,
     `explicitly excluded`, `pending inspection`, or `HIL decision required`.
     Each held item carries its source path + revision, a concrete reason, the
     applicable rule (if any), a decision owner, and a way forward.
  4. Copies `verified copy` items, verifying the source/destination hashes.
  5. Checks representative downloads and runnable-tool references (not just
     sidebar/Markdown links), and reports any referenced asset that resolves as
     a link but whose target file is absent.
  6. Reports policy intake, scope approval, content coverage, and merge approval
     as distinguishable outcomes, and reserves "complete recovery" for a result
     in which every required path has a verified copy, a verified existing
     equivalent, or an explicit accepted disposition.

Usage (use the target .venv Python; migrate-projects.py imports PyYAML):
  .venv/bin/python mddocs/scripts/migrate-projects.py --source <dir> \
      [--exclude <glob>] [--report <path>] [--yes]
  .venv/bin/python mddocs/scripts/migrate-projects.py --source <dir> --mode preserve \
      [--relink-mddocs] [--record-file-hashes] [--exclude <glob>] \
      [--report <path>] [--yes]
  .venv/bin/python mddocs/scripts/migrate-projects.py --source <dir> --mode recover \
      [--source-rev <rev>] [--target-rev <rev>] \
      [--exclude <glob>] [--hold <glob>] [--approve <path>] [--accept-dest <path>] \
      [--report <path>] [--yes]
  .venv/bin/python mddocs/scripts/migrate-projects.py --source <dir> --mode recover \
      --certify-bundle [--assurance-verification <v>] [--certified-by <who>] \
      [--security-scan <s>] [--review-ref <ref>] [--provenance-ticket <AC-XXXX>] --yes

  --source <dir>   Prior harness root containing `mddocs/projects/` or
                   `projects/`, or directly a `projects/` directory. The source
                   tree is read-only - never written.
  --mode <m>       preserve | adopt (default) | recover.
  --yes            Apply the changes. Without it, this is a dry run.
  --source-rev     Pin the source revision (default: git HEAD in the source, else
                   "unversioned"). In `recover`/`preserve` mode.
  --target-rev     Pin the target revision (default: git HEAD of this repo).
                   In `recover`/`preserve` mode.
  --relink-mddocs  Preserve mode only: opt in to rewriting project-doc links
                   that point at management-plane redirect stubs under
                   `mddocs/` to their canonical targets. Default off; project
                   content is otherwise copied byte-for-byte.
  --record-file-hashes
                   Preserve mode only: opt in to writing per-file source and
                   destination SHA-256 entries in each context's
                   migration.manifest.yaml. Default off: provenance keeps only
                   compact per-context snapshot digests; copy verification
                   still hashes files transiently.
  --exclude <glob> Exclude a source path from scope (may repeat; adopt + recover).
  --hold <glob>    Hold a source path for pending inspection (may repeat).
  --approve <p>    Accept a held / differing path so its source is copied (may repeat).
  --accept-dest <p> Accept a differing destination as authoritative (may repeat).
  --report <path>  Write a migration or recovery report (markdown) to a file.
                   Adopt mode writes the coverage/preflight report in dry-run too.
  --certify-bundle Hybrid backfill (ADR-0044 D4): write the per-path assurance
                   manifest + stamp the assurance block on the destination bundle.
  --assurance-verification / --certified-by / --security-scan / --review-ref /
  --provenance-ticket  The assurance values used by --certify-bundle.

Adopt mode preflights the full coverage inventory and destination gates before
writing: it merges existing destination contexts/nav, reads context metadata
from frontmatter, carries the old project nav/SUMMARY subtree (including
sub-pages) into the new nav, preserves stable CTX IDs, fails closed on
malformed frontmatter, checks privacy/secret patterns, and validates links,
anchors, metadata vocabulary, em-dashes, and nav targets. Blocking findings
leave the target unchanged (transactional preflight; run with --report to see
the full report). The source/destination overlap guard refuses a source inside
the destination projects plane or vice versa.

Exit codes: 0 ok; 1 error / unresolved / preflight blocking findings.

Assurance (ADR-0044): a source path is a **trusted bundle** (moved as-is, no
re-adjudication) only when its context index.md carries an `assurance` block with
`verification: verified|reviewed` and a `reviewed_by` of `docs-reviewer` /
`security-reviewer` / `HIL`, AND the path's sha256 matches the context's
`assurance.manifest.yaml`. Otherwise it is verify-before-trust (surfaced to the
HIL). A content change invalidates the certification.

Preserve mode (ADR-0049) is intentionally different: it is a project-plane
adopter-internal import. Project content is copied byte-for-byte; framework
documentation gates (metadata vocabulary, em-dash, link/anchor, nav, non-secret
privacy) are advisory only, and only secrets/credentials/CUI block. Migration
provenance is recorded in `mddocs/projects/migration-manifest.yaml` and compact
per-context `migration.manifest.yaml` snapshot summaries (per-file hashes are
opt-in via `--record-file-hashes`); it is not certification.
"""

import argparse
import datetime
import fnmatch
import hashlib
import os
import re
import shutil
import subprocess
import sys
import yaml

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))   # mddocs/scripts
MDDOCS = os.path.dirname(SCRIPT_DIR)                      # mddocs
REPO_ROOT = os.path.dirname(MDDOCS)                       # AgenticCore
PROJECTS = os.path.join(MDDOCS, "projects")
PROJECTS_INDEX = os.path.join(PROJECTS, "index.md")
NAV_YAML = os.path.join(MDDOCS, "nav.yaml")
GENERATE_SUMMARY = os.path.join(MDDOCS, "scripts", "generate-summary.py")
CHECK_LINKS = os.path.join(MDDOCS, "scripts", "check-links.sh")

DISPOSITIONS = (
    "verified copy",
    "already present",
    "explicitly excluded",
    "pending inspection",
    "HIL decision required",
)

# Names never considered project content (never copied / inventoried).
IGNORE_NAMES = {".git", "__pycache__", ".DS_Store", ".idea", ".vscode"}
# Migration provenance records (ADR-0049). Destination-owned, never copied as
# project content; the top-level ledger is the "previously migrated" marker.
MIGRATION_MANIFEST = "migration-manifest.yaml"
CONTEXT_MIGRATION_MANIFEST = "migration.manifest.yaml"
RESERVED_PROVENANCE = {MIGRATION_MANIFEST, CONTEXT_MIGRATION_MANIFEST}
BLOCKING_CATEGORIES = {"secret", "credential", "cui"}
# File extensions treated as "asset" references for the download / runnable-tool
# reference check (the recover flow checks these in addition to Markdown links).
ASSET_EXT = (".pdf", ".ppt", ".pptx", ".doc", ".docx", ".xls", ".xlsx",
             ".zip", ".tar", ".gz", ".7z", ".png", ".jpg", ".jpeg", ".gif",
             ".svg", ".bmp", ".bin", ".exe", ".dmg", ".so", ".dylib", ".dll",
             ".mp4", ".mov", ".avi", ".wav", ".mp3", ".iso", ".ttf", ".otf",
             ".sh", ".py", ".ps1", ".bat", ".jar", ".r", ".ipynb")

# Assurance / certification contract (ADR-0044).
ASSURANCE_MANIFEST = "assurance.manifest.yaml"
TRUSTED_VERIFICATION = {"verified", "reviewed"}
TRUSTED_REVIEWERS = {"docs-reviewer", "security-reviewer", "hil"}


def die(msg):
    sys.stderr.write(f"migrate-projects: ERROR - {msg}\n")
    sys.exit(1)


FALLBACK_DOC_TYPES = {
    "script", "script-docs", "index", "reference", "backlog",
    "seed-template", "standard", "spec", "analysis", "runbook", "procedure",
}
FALLBACK_CATEGORIES = {
    "Adoption", "Agentic", "Architecture", "Assurance", "Audits", "Delivery",
    "Governance", "Operations", "Reference", "Security", "Testing",
    "Tooling", "Work",
}
# Keep the operator-specific extra tokens split across literals so the privacy
# scanner (check-privacy.sh) does not flag this scanner file as a false positive.
_PRIVACY_EXTRA = "|".join([
    "harness" + "-" + "cluster",
    "operator" + " " + "workstation",
    "worley" + "infra",
])
PRIVACY_RE = re.compile(
    r"(/home/[a-zA-Z0-9._-]+/|/Users/[a-zA-Z0-9._-]+/|/Volumes/[a-zA-Z0-9._-]+/"
    r"|10\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}|192\.168\.[0-9]{1,3}\."
    r"|172\.(1[6-9]|2[0-9]|3[01])\.[0-9]{1,3}\.[0-9]{1,3}"
    r"|inference-node-[0-9]+|" + _PRIVACY_EXTRA + r")",
    re.IGNORECASE,
)
SECRET_PATTERNS = (
    ("private key block", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
    ("AWS access key id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("CUI/classification marking", re.compile(
        r"(?:\bCONTROLLED UNCLASSIFIED INFORMATION\b|CUI//|"
        r"\b(?:TOP SECRET|SECRET|CONFIDENTIAL|CLASSIFIED)//)")),
)
FRONTMATTER_RE = re.compile(r"\A(?:\ufeff)?---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)(.*)\Z", re.S)
FENCE_RE = re.compile(r"```.*?```|~~~.*?~~~", re.S)
INLINE_CODE_RE = re.compile(r"`[^`]*`")
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
HEADING_RE = re.compile(r"^#{1,6}\s+(.*?)\s*#*\s*$")
SUMMARY_LINK_RE = re.compile(r"^(\s*)- \[([^\]]+)\]\(([^)]+)\)\s*$")
SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def resolve_source_projects(src):
    """Resolve --source to the prior harness's projects directory.

    Accepts a current-layout harness root (`<root>/mddocs/projects/`), a legacy
    harness root (`<root>/projects/`), or a direct `projects/` directory.
    """
    if not os.path.isdir(src):
        die(f"--source directory not found: {src}")
    norm = os.path.normpath(src)
    if os.path.basename(norm) == "projects":
        return norm
    for cand in (os.path.join(norm, "mddocs", "projects"),
                 os.path.join(norm, "projects")):
        if os.path.isdir(cand):
            return cand
    die("--source is not a projects/ dir or a harness root with mddocs/projects/ "
        f"or projects/: {src}")


def check_source_target_separation(src_projects):
    """Refuse a source inside the destination projects plane (or vice versa)."""
    src_real = os.path.realpath(src_projects)
    dest_real = os.path.realpath(PROJECTS)
    if (src_real == dest_real
            or src_real.startswith(dest_real + os.sep)
            or dest_real.startswith(src_real + os.sep)):
        die("--source overlaps the destination projects plane; refusing to touch "
            f"the source (source={src_real}, destination={dest_real})")


def humanize_name(name):
    s = re.sub(r"[-_]+", " ", name)
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s.title() if s else name


def parse_frontmatter_strict(text):
    """Return (fm, body, state) with state in {ok, missing, malformed}."""
    raw = text[1:] if text.startswith("\ufeff") else text
    m = FRONTMATTER_RE.match(raw)
    if not m:
        if raw.lstrip().startswith("---"):
            return None, text, "malformed"
        return None, text, "missing"
    try:
        fm = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:
        return None, text, "malformed"
    if not isinstance(fm, dict):
        return None, text, "malformed"
    return fm, m.group(2), "ok"


def parse_frontmatter(text):
    fm, body, state = parse_frontmatter_strict(text)
    if state != "ok":
        return {}, body
    return fm, body


def slug_id(name):
    return "CTX-" + re.sub(r"[^A-Za-z0-9]+", "-", name).strip("-").upper()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def git_rev(path, fallback="unversioned"):
    """Return the git HEAD revision of `path`, or fallback if not a git repo."""
    try:
        out = subprocess.run(["git", "-C", path, "rev-parse", "HEAD"],
                             capture_output=True, text=True)
        if out.returncode == 0:
            return out.stdout.strip()
    except Exception:
        pass
    return fallback


def is_within(path, root):
    """True when `path` resolves inside `root` (both normalized absolute)."""
    p = os.path.abspath(path)
    r = os.path.abspath(root)
    try:
        return os.path.commonpath([p, r]) == r
    except ValueError:
        return False


def finding_counts(findings):
    counts = {}
    for f in findings:
        cat = f.get("category", "finding")
        counts[cat] = counts.get(cat, 0) + 1
    return dict(sorted(counts.items()))


def blocking_findings(findings, preserve):
    if not preserve:
        return list(findings)
    return [f for f in findings if f.get("category") in BLOCKING_CATEGORIES]


def format_counts(counts):
    return ", ".join(f"{k}={v}" for k, v in counts.items()) or "none"


def load_migration_ledger():
    """Load the top-level project-plane migration provenance ledger."""
    path = os.path.join(PROJECTS, MIGRATION_MANIFEST)
    data = {}
    if os.path.isfile(path):
        try:
            with open(path, encoding="utf-8") as f:
                data = yaml.safe_load(f.read()) or {}
        except (OSError, yaml.YAMLError):
            data = {}
    if not isinstance(data, dict):
        data = {}
    data.setdefault("schema_version", "1.0")
    data.setdefault("kind", "project-plane-migrations")
    if not isinstance(data.get("migrations"), list):
        data["migrations"] = []
    return data


def _snapshot_sha256(entries):
    lines = sorted(f"{e['rel']}:{e['src_hash']}" for e in entries)
    return sha256_text("\n".join(lines))


def _redirect_target(target_abs, planned_paths, planned_contents):
    """Resolve a management-plane Markdown redirect stub to its canonical target."""
    if not target_abs.endswith(".md"):
        return None
    if target_abs not in planned_paths and not os.path.isfile(target_abs):
        return None
    text = planned_contents.get(target_abs)
    if text is None:
        text = _decode_text(target_abs) or ""
    fm, _body, state = parse_frontmatter_strict(text)
    if state != "ok":
        return None
    redirect = str((fm or {}).get("redirect", "")).strip()
    if not redirect or redirect.startswith(("http://", "https://")):
        return None
    cand = os.path.normpath(os.path.join(os.path.dirname(target_abs), redirect))
    if os.path.isdir(cand):
        for index_name in ("index.md", "README.md"):
            idx = os.path.join(cand, index_name)
            if idx in planned_paths or os.path.isfile(idx):
                return idx
        return None
    if cand in planned_paths or os.path.isfile(cand):
        return cand
    return None


def _relink_management_links(text, rel, dest_abs, planned_paths, planned_contents,
                             findings):
    """Opt-in rewrite of links into management-plane redirect stubs."""
    out = []
    in_fence = False
    changed = 0
    pattern = re.compile(r"(!?\[[^\]]*\]\()([^)]+)(\))")

    def repl(match):
        nonlocal changed
        opener, raw_target, closer = match.group(1), match.group(2), match.group(3)
        target = raw_target.strip()
        if target.startswith(("#", "http://", "https://")) or SCHEME_RE.match(target):
            return match.group(0)
        path_part, sep, frag = target.partition("#")
        if not path_part:
            return match.group(0)
        if path_part.endswith(".html"):
            path_part = path_part[:-5] + ".md"
        if path_part.startswith("/"):
            target_abs = os.path.normpath(os.path.join(REPO_ROOT, path_part.lstrip("/")))
        else:
            target_abs = os.path.normpath(os.path.join(os.path.dirname(dest_abs), path_part))
        if not is_within(target_abs, MDDOCS) or is_within(target_abs, PROJECTS):
            return match.group(0)
        resolved = _redirect_target(target_abs, planned_paths, planned_contents)
        if not resolved or not is_within(resolved, MDDOCS):
            return match.group(0)
        new_path = os.path.relpath(resolved, os.path.dirname(dest_abs)).replace(os.sep, "/")
        new_target = new_path + (("#" + frag) if sep else "")
        changed += 1
        findings.append({
            "category": "relink", "path": rel,
            "message": f"relinked management target {target} -> {new_target}",
        })
        return f"{opener}{new_target}{closer}"

    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            out.append(line)
            continue
        if in_fence:
            out.append(line)
            continue
        out.append(pattern.sub(repl, line))
    return "".join(out), changed


def _check_preserved_markdown(rel, text, dest_abs, planned_paths, planned_contents,
                              doc_types, categories, findings, relink_mddocs=False):
    """Advisory-only project-plane checks for preserve mode (ADR-0049).

    Only links whose target resolves inside `mddocs/` are inspected. Project
    targets are never rewritten; management targets may be relinked only when
    `relink_mddocs` is explicitly enabled. Targets outside `mddocs/` are opaque
    and not verified.
    """
    fm, _body, state = parse_frontmatter_strict(text)
    if state == "malformed":
        findings.append({"category": "metadata", "path": rel,
                         "message": "malformed YAML frontmatter (advisory; copied as-is)"})
    elif state == "ok":
        dt = str(fm.get("document_type", "")).strip()
        if dt and dt not in doc_types:
            findings.append({"category": "metadata", "path": rel,
                             "message": f"document_type {dt!r} is not in the governed vocabulary (advisory)"})
        cat = str(fm.get("category", "")).strip()
        if cat and cat not in categories:
            findings.append({"category": "metadata", "path": rel,
                             "message": f"category {cat!r} is not in the governed category vocabulary (advisory)"})
        if str(fm.get("primary", "")).strip().lower() == "true" and str(fm.get("redirect", "")).strip():
            findings.append({"category": "metadata", "path": rel,
                             "message": "primary: true with redirect (advisory; project content preserved)"})
    if "\u2014" in text:
        findings.append({"category": "em-dash", "path": rel,
                         "message": f"{text.count(chr(0x2014))} em-dash(es) present (advisory)"})
    for target in extract_markdown_links(text):
        if target.startswith("#"):
            path_part, frag = "", target[1:]
        else:
            path_part, sep, frag = target.partition("#")
            frag = frag if sep else None
        if not path_part and frag is None:
            continue
        if path_part and (SCHEME_RE.match(path_part) or path_part.startswith("//")):
            continue
        if path_part.endswith(".html"):
            path_part = path_part[:-5] + ".md"
        if path_part == "":
            target_abs = os.path.normpath(dest_abs)
        elif path_part.startswith("/"):
            target_abs = os.path.normpath(os.path.join(REPO_ROOT, path_part.lstrip("/")))
        else:
            target_abs = os.path.normpath(os.path.join(os.path.dirname(dest_abs), path_part))
        # ADR-0049: only targets under mddocs/ are in the harness's scope.
        if not is_within(target_abs, MDDOCS):
            continue
        exists = target_abs in planned_paths or os.path.exists(target_abs)
        if not exists:
            category = "project-link" if is_within(target_abs, PROJECTS) else "management-link"
            findings.append({"category": category, "path": rel,
                             "message": f"unresolved {category} target (advisory): {target}"})
            continue
        if (not is_within(target_abs, PROJECTS)
                and _redirect_target(target_abs, planned_paths, planned_contents)
                and not relink_mddocs):
            findings.append({"category": "management-link", "path": rel,
                             "message": f"management target redirects (advisory; use --relink-mddocs to rewrite): {target}"})
        if frag and target_abs.endswith(".md"):
            target_text = planned_contents.get(target_abs)
            if target_text is None:
                target_text = _decode_text(target_abs) or ""
            if frag.lower() not in collect_anchors(target_text):
                findings.append({"category": "link", "path": rel,
                                 "message": f"unresolved anchor (advisory): {target}"})


def plan_context_index(raw, dir_name, rel_label):
    """Plan a minimal, safe ADR-0031 context-index frontmatter repair.

    Preserves existing stable CTX IDs, unknown keys, and the exact source bytes
    when no semantic change is needed. Fails closed on malformed YAML or an
    invalid context contract instead of discarding/overwriting data.
    """
    fm, body, state = parse_frontmatter_strict(raw)
    errors = []
    warnings = []
    changes = []
    if state == "malformed":
        return {
            "new_text": raw, "changed": False, "changes": [],
            "fm": {}, "errors": [f"{rel_label}: malformed YAML frontmatter - refusing to rewrite (field loss risk)"],
            "warnings": [],
        }
    if state == "missing":
        fm = {}
        body = raw
        changes.append("frontmatter added")
    else:
        fm = dict(fm)

    if "schema_version" not in fm or fm.get("schema_version") in (None, ""):
        fm["schema_version"] = "1.0"
        changes.append("schema_version")
    elif str(fm.get("schema_version")) != "1.0":
        warnings.append(f"{rel_label}: schema_version is {fm.get('schema_version')!r} (contract is 1.0)")

    expected_id = slug_id(dir_name)
    existing_id = fm.get("id")
    if existing_id in (None, ""):
        fm["id"] = expected_id
        changes.append("id")
    else:
        sid = str(existing_id).strip()
        if not re.fullmatch(r"CTX-[A-Za-z0-9][A-Za-z0-9-]*", sid):
            errors.append(f"{rel_label}: id {sid!r} is not a CTX-<SLUG> identifier (ADR-0031); refusing to overwrite")
        elif sid != sid.upper():
            warnings.append(f"{rel_label}: id {sid!r} is not uppercase (contract CTX-<SLUG>); stable id preserved")
        elif sid != expected_id:
            warnings.append(f"{rel_label}: id {sid} differs from directory-derived slug {expected_id}; stable id preserved")
        fm["id"] = sid

    if "kind" not in fm or fm.get("kind") in (None, ""):
        fm["kind"] = "context"
        changes.append("kind")
    elif str(fm.get("kind")).strip() != "context":
        errors.append(f"{rel_label}: kind is {fm.get('kind')!r}; a context index requires kind: context (ADR-0031)")

    if not str(fm.get("title", "")).strip():
        fm["title"] = humanize_name(dir_name)
        changes.append("title")
    if not str(fm.get("purpose", "")).strip():
        fm["purpose"] = "project-context"
        changes.append("purpose")
    if not str(fm.get("status", "")).strip():
        fm["status"] = "active"
        changes.append("status")
    elif str(fm.get("status")).strip() not in ("active", "retired"):
        errors.append(f"{rel_label}: status is {fm.get('status')!r}; context status must be active|retired (ADR-0031)")

    if errors:
        return {"new_text": raw, "changed": False, "changes": [], "fm": fm,
                "errors": errors, "warnings": warnings}
    if not changes and state == "ok":
        return {"new_text": raw, "changed": False, "changes": [], "fm": fm,
                "errors": [], "warnings": warnings}

    dumped = yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip()
    if state == "missing":
        new_text = "---\n" + dumped + "\n---\n\n" + raw.lstrip("\n")
    else:
        new_text = "---\n" + dumped + "\n---\n" + body
    return {"new_text": new_text, "changed": new_text != raw, "changes": changes or ["frontmatter normalized"],
            "fm": fm, "errors": [], "warnings": warnings}


def context_meta_from_fm(name, fm):
    fm = fm or {}
    return {
        "name": name,
        "id": str(fm.get("id") or slug_id(name)),
        "title": str(fm.get("title") or humanize_name(name)),
        "purpose": str(fm.get("purpose") or "project-context"),
        "status": str(fm.get("status") or "active"),
    }


def read_context_meta(index_path, name):
    try:
        raw = open(index_path, encoding="utf-8").read()
    except OSError:
        return context_meta_from_fm(name, {})
    fm, _body, state = parse_frontmatter_strict(raw)
    return context_meta_from_fm(name, fm if state == "ok" else {})


def load_metadata_vocab():
    doc_types = set(FALLBACK_DOC_TYPES)
    categories = set(FALLBACK_CATEGORIES)
    path = os.path.join(MDDOCS, "scripts", "metadata-standard.md")
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except OSError:
        return doc_types, categories
    in_sec5 = False
    for line in lines:
        if re.match(r"^## 5\.", line):
            in_sec5 = True
            continue
        if in_sec5 and line.startswith("## "):
            in_sec5 = False
        if in_sec5:
            m = re.match(r"^\|\s*`([a-z][a-z0-9_-]*)`\s*\|", line)
            if m and m.group(1) != "document_type":
                doc_types.add(m.group(1))
        if re.match(r"^\|\s*`category`\s*\|", line):
            found = set(re.findall(r"`([^`]+)`", line))
            found.discard("category")
            if found:
                categories = found
    return doc_types, categories


def strip_code(text):
    text = FENCE_RE.sub("", text)
    return INLINE_CODE_RE.sub("", text)


def extract_markdown_links(text):
    links = []
    for m in LINK_RE.finditer(strip_code(text)):
        raw = m.group(1).strip()
        if raw.startswith("<") and ">" in raw:
            target = raw[1:raw.find(">")].strip()
        else:
            title_match = re.search(r'\s+(?:"[^"]*"|\'[^\']*\')\s*$', raw)
            if title_match:
                raw = raw[:title_match.start()].strip()
            target = raw.strip().strip('"\'')
        if target:
            links.append(target)
    return links


def slugify_heading(text):
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[`*_~]", "", text)
    text = text.strip().lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"\s+", "-", text)
    return text.strip("-")


def collect_anchors(text):
    anchors = set()
    counts = {}
    for line in strip_code(text).splitlines():
        m = HEADING_RE.match(line.strip())
        if m:
            base = slugify_heading(m.group(1))
            if base:
                n = counts.get(base, 0)
                counts[base] = n + 1
                anchors.add(base if n == 0 else f"{base}-{n}")
                anchors.add(base)
        for attr in re.finditer(r'(?:id|name)\s*=\s*["\']([^"\']+)["\']', line):
            anchors.add(attr.group(1).lower())
            anchors.add(attr.group(1))
    return anchors


def scan_privacy_secrets(text):
    findings = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if PRIVACY_RE.search(line):
            findings.append({
                "category": "privacy", "line": lineno,
                "message": "operator-specific/private value pattern (check-privacy.sh class)",
            })
        for label, pat in SECRET_PATTERNS:
            if pat.search(line):
                findings.append({
                    "category": "secret", "line": lineno,
                    "message": f"possible secret content: {label}",
                })
    return findings


def _decode_text(path, override=None):
    try:
        data = override.encode("utf-8") if override is not None else open(path, "rb").read()
        return data.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _check_planned_markdown(rel, text, dest_abs, planned_paths, planned_contents,
                            doc_types, categories, findings):
    fm, _body, state = parse_frontmatter_strict(text)
    if state == "malformed":
        findings.append({"category": "metadata", "path": rel,
                         "message": "malformed YAML frontmatter (cannot validate metadata)"})
    elif state == "ok":
        dt = str(fm.get("document_type", "")).strip()
        if dt and dt not in doc_types:
            findings.append({"category": "metadata", "path": rel,
                             "message": f"document_type {dt!r} is not in the governed vocabulary (metadata-standard section 5)"})
        cat = str(fm.get("category", "")).strip()
        if cat and cat not in categories:
            findings.append({"category": "metadata", "path": rel,
                             "message": f"category {cat!r} is not in the governed category vocabulary"})
        if str(fm.get("primary", "")).strip().lower() == "true" and str(fm.get("redirect", "")).strip():
            findings.append({"category": "metadata", "path": rel,
                             "message": "primary: true must not carry redirect (redirect-stub contract)"})
    if "\u2014" in text:
        findings.append({"category": "em-dash", "path": rel,
                         "message": f"{text.count(chr(0x2014))} em-dash(es) present (no-em-dash rule)"})
    for target in extract_markdown_links(text):
        if target.startswith("#"):
            path_part, frag = "", target[1:]
        else:
            path_part, sep, frag = target.partition("#")
            frag = frag if sep else None
        if not path_part and frag is None:
            continue
        if path_part and (SCHEME_RE.match(path_part) or path_part.startswith("//")):
            continue
        if path_part.endswith(".html"):
            path_part = path_part[:-5] + ".md"
        if path_part == "":
            target_abs = os.path.normpath(dest_abs)
        elif path_part.startswith("/"):
            target_abs = os.path.normpath(os.path.join(REPO_ROOT, path_part.lstrip("/")))
        else:
            target_abs = os.path.normpath(os.path.join(os.path.dirname(dest_abs), path_part))
        target_abs = os.path.normpath(target_abs)
        exists = target_abs in planned_paths or os.path.exists(target_abs)
        if not exists:
            findings.append({"category": "link", "path": rel,
                             "message": f"broken link target: {target}"})
            continue
        if frag:
            if target_abs.endswith(".md"):
                target_text = planned_contents.get(target_abs)
                if target_text is None:
                    target_text = _decode_text(target_abs) or ""
                if frag.lower() not in collect_anchors(target_text):
                    findings.append({"category": "link", "path": rel,
                                     "message": f"broken anchor: {target}"})


def find_source_mdocs(src_projects):
    parent = os.path.dirname(os.path.abspath(src_projects))
    if os.path.basename(parent) == "mddocs":
        return parent
    cand = os.path.join(parent, "mddocs")
    return cand if os.path.isdir(cand) else parent


def _clone_nav(node):
    out = {"path": node.get("path"), "title": node.get("title")}
    if node.get("children"):
        out["children"] = [_clone_nav(c) for c in node["children"] if c.get("path")]
    return out


def merge_nav_lists(base, extra):
    out = []
    by_path = {}
    for n in base or []:
        if not n.get("path"):
            continue
        node = _clone_nav(n)
        out.append(node)
        by_path[node["path"]] = node
    for n in extra or []:
        if not n.get("path"):
            continue
        if n["path"] in by_path:
            existing = by_path[n["path"]]
            if n.get("children"):
                existing["children"] = merge_nav_lists(existing.get("children"), n["children"])
                if not existing["children"]:
                    existing.pop("children", None)
        else:
            node = _clone_nav(n)
            out.append(node)
            by_path[node["path"]] = node
    return out


def parse_summary_project_children(text):
    lines = text.splitlines()
    root_idx = None
    root_indent = 0
    for i, line in enumerate(lines):
        m = SUMMARY_LINK_RE.match(line)
        if m and m.group(3).strip() == "projects/index.md":
            root_idx = i
            root_indent = len(m.group(1))
            break
    if root_idx is None:
        return []
    roots = []
    stack = []
    for line in lines[root_idx + 1:]:
        m = SUMMARY_LINK_RE.match(line)
        if not m:
            continue
        indent = len(m.group(1))
        if indent <= root_indent:
            break
        path = m.group(3).strip()
        if not path.startswith("projects/") or path == "projects/index.md":
            continue
        node = {"path": path, "title": m.group(2).strip()}
        while stack and stack[-1][0] >= indent:
            stack.pop()
        if stack:
            stack[-1][1].setdefault("children", []).append(node)
        else:
            roots.append(node)
        stack.append((indent, node))
    return roots


def read_source_project_nav(mddocs_dir):
    if not mddocs_dir or not os.path.isdir(mddocs_dir):
        return []
    nav_path = os.path.join(mddocs_dir, "nav.yaml")
    if os.path.isfile(nav_path):
        try:
            data = yaml.safe_load(open(nav_path, encoding="utf-8").read()) or {}
        except (OSError, yaml.YAMLError):
            data = {}
        for node in data.get("nav", []) or []:
            if node.get("path") == "projects/index.md":
                children = [c for c in (node.get("children") or [])
                            if c.get("path", "").startswith("projects/")]
                return [_clone_nav(c) for c in children]
    summary = os.path.join(mddocs_dir, "SUMMARY.md")
    if os.path.isfile(summary):
        try:
            return parse_summary_project_children(open(summary, encoding="utf-8").read())
        except OSError:
            return []
    return []


def _yaml_scalar(value):
    s = str(value)
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._()/&+,-]*", s) and not s.endswith(" "):
        return s
    dumped = yaml.safe_dump(s, allow_unicode=True).strip()
    if dumped.endswith("\n..."):
        dumped = dumped[:-4].rstrip("\n")
    elif dumped.endswith("..."):
        dumped = dumped[:-3].rstrip()
    return dumped


def _emit_nav_node(node, indent, out):
    pad = " " * indent
    out.append(f"{pad}- path: {node['path']}")
    out.append(f"{pad}  title: {_yaml_scalar(node.get('title') or node['path'])}")
    if node.get("children"):
        out.append(f"{pad}  children:")
        for child in node["children"]:
            if child.get("path"):
                _emit_nav_node(child, indent + 2, out)


def plan_nav_update(all_contexts, source_children=None):
    """Merge source project nav (including sub-pages) with existing destination
    projects nav, and update Projects Plane labels from context frontmatter."""
    errors = []
    try:
        raw = open(NAV_YAML, encoding="utf-8").read()
        data = yaml.safe_load(raw) or {}
    except (OSError, yaml.YAMLError) as exc:
        return {"new_text": None, "changed": False, "children": [], "errors": [f"nav.yaml unreadable: {exc}"]}
    nav_node = None
    for node in data.get("nav", []) or []:
        if node.get("path") == "projects/index.md":
            nav_node = node
            break
    if nav_node is None:
        return {"new_text": None, "changed": False, "children": [], "errors": ["nav.yaml has no Projects Plane node (projects/index.md)"]}

    existing_children = [_clone_nav(c) for c in (nav_node.get("children") or []) if c.get("path")]
    merged = merge_nav_lists(existing_children, source_children or [])
    by_path = {}
    def index_nodes(nodes):
        for n in nodes:
            if n.get("path"):
                by_path[n["path"]] = n
            index_nodes(n.get("children") or [])
    index_nodes(merged)
    for c in sorted(all_contexts, key=lambda x: x["id"]):
        path = f"projects/{c['name']}/index.md"
        if path in by_path:
            by_path[path]["title"] = c["title"]
        else:
            node = {"path": path, "title": c["title"]}
            merged.append(node)
            by_path[path] = node

    lines = raw.splitlines()
    start = None
    node_indent = 0
    for i, line in enumerate(lines):
        m = re.match(r"^(\s*)-\s*path:\s*projects/index\.md\s*$", line)
        if m:
            start = i
            node_indent = len(m.group(1))
            break
    if start is None:
        return {"new_text": None, "changed": False, "children": merged,
                "errors": ["nav.yaml has no Projects Plane path line"]}
    end = len(lines)
    for j in range(start + 1, len(lines)):
        line = lines[j]
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if len(line) - len(line.lstrip()) <= node_indent:
            end = j
            break
    block = []
    _emit_nav_node({"path": "projects/index.md", "title": nav_node.get("title") or "Projects Plane",
                    "children": merged}, node_indent, block)
    new_lines = lines[:start] + block + lines[end:]
    new_text = "\n".join(new_lines) + "\n"
    try:
        parsed = yaml.safe_load(new_text)
        if not any(n.get("path") == "projects/index.md" for n in (parsed or {}).get("nav", []) or []):
            errors.append("nav.yaml update did not preserve Projects Plane node")
    except yaml.YAMLError as exc:
        errors.append(f"nav.yaml update produced invalid YAML: {exc}")
    return {"new_text": new_text, "changed": new_text != raw, "children": merged, "errors": errors}


def plan_projects_index_update(all_contexts):
    try:
        text = open(PROJECTS_INDEX, encoding="utf-8").read()
    except OSError as exc:
        return {"new_text": None, "changed": False, "errors": [f"projects/index.md unreadable: {exc}"]}
    rows = [f"| {c['id']} | {c['title']} | {c['purpose']} | {c['status']} |"
            for c in sorted(all_contexts, key=lambda c: c["id"])]
    table = ("## Current contexts\n\n| CTX | Context | Purpose | Status |\n|---|---|---|---|\n"
             + "\n".join(rows) + "\n" if rows else
             "## Current contexts\n\n_None yet._ The first `projects/<slug>/` directory is created when the first\nadopted context is live (ADR-0029 Q5).\n")
    start = text.find("## Current contexts")
    if start == -1:
        return {"new_text": None, "changed": False,
                "errors": ["projects/index.md has no '## Current contexts' section"]}
    end = text.find("\n## ", start + 2)
    end = len(text) if end == -1 else end + 1
    new_text = text[:start] + table + text[end:]
    return {"new_text": new_text, "changed": new_text != text, "errors": []}


def update_projects_index(contexts, apply):
    plan = plan_projects_index_update(contexts)
    if plan["errors"]:
        die("; ".join(plan["errors"]))
    if plan["changed"]:
        if apply:
            open(PROJECTS_INDEX, "w", encoding="utf-8").write(plan["new_text"])
        return f"[registry] 'Current contexts' -> {len(contexts)} context(s)"
    return "[registry] no change"


def update_nav(contexts, apply, source_children=None):
    plan = plan_nav_update(contexts, source_children)
    if plan["errors"]:
        die("; ".join(plan["errors"]))
    if plan["changed"]:
        if apply:
            open(NAV_YAML, "w", encoding="utf-8").write(plan["new_text"])
        return f"[nav] wired {len(contexts)} context(s) into Projects Plane"
    return "[nav] no change"


def regenerate(apply):
    if apply:
        subprocess.run([sys.executable, GENERATE_SUMMARY], check=True)
        return "[nav] SUMMARY.md regenerated via generate-summary.py"
    return "[dry-run] would regenerate SUMMARY.md via generate-summary.py"


def _assurance_manifest_findings(ctx_name, base_src, entries, index_new_text,
                                 index_changed, planned_hashes):
    manifest_path = os.path.join(base_src, ASSURANCE_MANIFEST)
    digests = load_manifest(manifest_path)
    findings = []
    if not digests:
        return findings
    hashes = dict(planned_hashes)
    if index_changed:
        hashes["index.md"] = sha256_text(index_new_text)
    for rel_ctx, expected in sorted(digests.items()):
        actual = hashes.get(rel_ctx)
        if actual is None:
            findings.append({
                "category": "assurance", "path": f"{ctx_name}/{rel_ctx}",
                "message": "assurance manifest references a missing path",
            })
        elif actual != expected:
            findings.append({
                "category": "assurance", "path": f"{ctx_name}/{rel_ctx}",
                "message": "assurance manifest sha256 mismatch - certification invalidated; re-verify per ADR-0044 D3",
            })
    return findings


def _collect_unscoped_entries(src_projects, abs_p, rel, exclude, tracked,
                              excluded):
    """Collect a top-level file/dir that is not a context (preserve mode).

    The path is preserved under mddocs/projects/ at the same relative location;
    uncovered entries are advisory in preserve mode, never blocking.
    """
    entries = []
    dirs_planned = []

    def add_file(f_abs, rel_proj):
        if os.path.islink(f_abs):
            excluded.append({"rel": rel_proj, "reason": "symlink not followed"})
            return
        if _matches(rel_proj, exclude):
            excluded.append({"rel": rel_proj, "reason": "--exclude"})
            return
        if os.path.basename(f_abs) in RESERVED_PROVENANCE:
            excluded.append({"rel": rel_proj, "reason": "migration provenance (destination-owned)"})
            return
        is_tracked = None
        if tracked is not None:
            is_tracked = rel_proj.replace(os.sep, "/") in tracked
        entries.append({
            "ctx": None, "rel": rel_proj, "rel_ctx": None,
            "src_abs": f_abs,
            "dest_abs": os.path.normpath(os.path.join(PROJECTS, rel_proj)),
            "src_hash": sha256_file(f_abs),
            "tracked": is_tracked, "is_index": False,
        })

    if os.path.isfile(abs_p):
        add_file(abs_p, rel)
        return entries, dirs_planned

    for root_dir, dirs, files in os.walk(abs_p, topdown=True, followlinks=False):
        kept = []
        for d in sorted(dirs):
            d_abs = os.path.join(root_dir, d)
            rel_proj = os.path.relpath(d_abs, src_projects).replace(os.sep, "/")
            if d in IGNORE_NAMES:
                excluded.append({"rel": rel_proj, "reason": "ignored name"})
                continue
            if os.path.islink(d_abs):
                excluded.append({"rel": rel_proj, "reason": "symlink not followed"})
                continue
            if os.path.exists(os.path.join(d_abs, ".git")):
                excluded.append({"rel": rel_proj, "reason": "nested Git repository (ADR-0006/ADR-0042)"})
                continue
            if _matches(rel_proj, exclude):
                excluded.append({"rel": rel_proj, "reason": "--exclude"})
                continue
            kept.append(d)
            dirs_planned.append(rel_proj)
        dirs[:] = kept
        for fn in sorted(files):
            f_abs = os.path.join(root_dir, fn)
            rel_proj = os.path.relpath(f_abs, src_projects).replace(os.sep, "/")
            add_file(f_abs, rel_proj)
    return entries, dirs_planned


def _prune_nav_children(children, planned_paths):
    """Drop project-nav nodes whose targets do not exist/are not planned."""
    kept_nodes = []
    dropped = []
    for node in children or []:
        path = node.get("path")
        if not path:
            continue
        target = os.path.normpath(os.path.join(MDDOCS, path))
        if target not in planned_paths and not os.path.exists(target):
            dropped.append(path)
            continue
        clone = _clone_nav(node)
        if clone.get("children"):
            child_kept, child_dropped = _prune_nav_children(clone["children"], planned_paths)
            dropped.extend(child_dropped)
            if child_kept:
                clone["children"] = child_kept
            else:
                clone.pop("children", None)
        kept_nodes.append(clone)
    return kept_nodes, dropped


def build_adopt_plan(src_projects, args):
    """Inventory and preflight the adopt/preserve flow without writing anything."""
    preserve = getattr(args, "mode", "adopt") == "preserve"
    relink_mddocs = bool(getattr(args, "relink_mddocs", False))
    exclude = getattr(args, "exclude", None) or []
    errors = []
    excluded = []
    uncovered = []
    contexts = []
    findings = []
    warnings = []
    unscoped_entries = []
    unscoped_dirs = []

    root, prefix = source_git_prefix(src_projects)
    tracked = tracked_paths(src_projects, root, prefix)
    ledger = load_migration_ledger() if preserve else {"migrations": []}

    existing_meta = {}
    if os.path.isdir(PROJECTS):
        for name in sorted(os.listdir(PROJECTS)):
            d = os.path.join(PROJECTS, name)
            idx = os.path.join(d, "index.md")
            if (os.path.isdir(d) and not os.path.islink(d) and name not in IGNORE_NAMES
                    and os.path.isfile(idx)):
                existing_meta[name] = read_context_meta(idx, name)

    source_index_present = False
    for name in sorted(os.listdir(src_projects)):
        abs_p = os.path.join(src_projects, name)
        rel = name.replace(os.sep, "/")
        if name in IGNORE_NAMES:
            excluded.append({"rel": rel, "reason": "ignored name"})
            continue
        if name in RESERVED_PROVENANCE:
            excluded.append({"rel": rel, "reason": "migration provenance (destination-owned)"})
            continue
        if os.path.islink(abs_p):
            excluded.append({"rel": rel, "reason": "symlink not followed"})
            continue
        if _matches(rel, exclude):
            excluded.append({"rel": rel, "reason": "--exclude"})
            continue
        if os.path.isfile(abs_p):
            if name == "index.md":
                source_index_present = True
            else:
                uncovered.append({"rel": rel, "kind": "top-level file (not a context)"})
                if preserve:
                    entries, dirs = _collect_unscoped_entries(
                        src_projects, abs_p, rel, exclude, tracked, excluded)
                    unscoped_entries.extend(entries)
                    unscoped_dirs.extend(dirs)
            continue
        if not os.path.isdir(abs_p):
            continue
        if os.path.exists(os.path.join(abs_p, ".git")):
            excluded.append({"rel": rel, "reason": "nested Git repository (ADR-0006/ADR-0042)"})
            continue
        idx_path = os.path.join(abs_p, "index.md")
        if not os.path.isfile(idx_path):
            uncovered.append({"rel": rel + "/", "kind": "directory without index.md"})
            if preserve:
                entries, dirs = _collect_unscoped_entries(
                    src_projects, abs_p, rel, exclude, tracked, excluded)
                unscoped_entries.extend(entries)
                unscoped_dirs.extend(dirs)
            continue

        dest_dir = os.path.join(PROJECTS, name)
        existing = os.path.isdir(dest_dir)
        entries = []
        dirs_planned = []
        ctx_errors = []
        ctx_warnings = []
        idx_plan = None
        if existing:
            dest_idx = os.path.join(dest_dir, "index.md")
            if not os.path.isfile(dest_idx):
                ctx_errors.append(f"{name}: destination context exists but index.md is missing: {dest_idx}")
                idx_plan = {"new_text": "", "changed": False, "changes": [], "fm": {}, "errors": [], "warnings": []}
            else:
                raw = open(dest_idx, encoding="utf-8").read()
                idx_plan = plan_context_index(raw, name, f"{name}/index.md")
        else:
            raw = open(idx_path, encoding="utf-8").read()
            idx_plan = plan_context_index(raw, name, f"{name}/index.md")
            base = abs_p
            for root_dir, dirs, files in os.walk(base, topdown=True, followlinks=False):
                kept = []
                for d in sorted(dirs):
                    d_abs = os.path.join(root_dir, d)
                    rel_ctx = os.path.relpath(d_abs, base).replace(os.sep, "/")
                    rel_proj = f"{name}/{rel_ctx}"
                    if d in IGNORE_NAMES:
                        excluded.append({"rel": rel_proj, "reason": "ignored name"})
                        continue
                    if os.path.islink(d_abs):
                        excluded.append({"rel": rel_proj, "reason": "symlink not followed"})
                        continue
                    if os.path.exists(os.path.join(d_abs, ".git")):
                        excluded.append({"rel": rel_proj, "reason": "nested Git repository (ADR-0006/ADR-0042)"})
                        continue
                    if _matches(rel_proj, exclude):
                        excluded.append({"rel": rel_proj, "reason": "--exclude"})
                        continue
                    kept.append(d)
                    dirs_planned.append(rel_proj)
                dirs[:] = kept
                for fn in sorted(files):
                    f_abs = os.path.join(root_dir, fn)
                    rel_ctx = os.path.relpath(f_abs, base).replace(os.sep, "/")
                    rel_proj = f"{name}/{rel_ctx}"
                    if fn in IGNORE_NAMES:
                        excluded.append({"rel": rel_proj, "reason": "ignored name"})
                        continue
                    if fn in RESERVED_PROVENANCE:
                        excluded.append({"rel": rel_proj, "reason": "migration provenance (destination-owned)"})
                        continue
                    if os.path.islink(f_abs):
                        excluded.append({"rel": rel_proj, "reason": "symlink not followed"})
                        continue
                    if _matches(rel_proj, exclude):
                        excluded.append({"rel": rel_proj, "reason": "--exclude"})
                        continue
                    is_tracked = None
                    if tracked is not None:
                        is_tracked = rel_proj.replace(os.sep, "/") in tracked
                    entry = {
                        "ctx": name, "rel": rel_proj, "rel_ctx": rel_ctx,
                        "src_abs": f_abs,
                        "dest_abs": os.path.normpath(os.path.join(PROJECTS, rel_proj)),
                        "src_hash": sha256_file(f_abs),
                        "tracked": is_tracked, "is_index": rel_ctx == "index.md",
                    }
                    entries.append(entry)

        ctx_errors.extend(idx_plan["errors"])
        ctx_warnings.extend(idx_plan["warnings"])
        warnings.extend(ctx_warnings)
        errors.extend(ctx_errors)
        fm = idx_plan["fm"]
        meta = context_meta_from_fm(name, fm)
        previous_migrations = []
        if preserve:
            for record in ledger.get("migrations", []):
                for rec_ctx in record.get("contexts", []) or []:
                    if rec_ctx.get("name") == name or rec_ctx.get("id") == meta["id"]:
                        previous_migrations.append(record.get("id"))
                        break
        # Stable existing id preserved; if missing/invalid use directory fallback for display.
        ctx = dict(meta)
        ctx.update({
            "existing": existing,
            "src_dir": abs_p,
            "entries": entries,
            "dirs": dirs_planned,
            "index_new_text": idx_plan["new_text"],
            "index_changed": idx_plan["changed"],
            "index_changes": idx_plan["changes"],
            "index_errors": idx_plan["errors"],
            "index_warnings": idx_plan["warnings"],
            "source_index_present": source_index_present,
            "previous_migrations": previous_migrations,
        })
        contexts.append(ctx)

        if not existing:
            planned_hashes = {e["rel_ctx"]: e["src_hash"] for e in entries}
            findings.extend(_assurance_manifest_findings(
                name, abs_p, entries, idx_plan["new_text"], idx_plan["changed"], planned_hashes))

    if not contexts:
        errors.append(f"no project contexts found under {src_projects} (directories with index.md)")

    for rel, desc in ((u["rel"], u["kind"]) for u in uncovered):
        findings.append({
            "category": "coverage", "path": rel,
            "message": (f"uncovered {desc}: preserved as unscoped project content (advisory)"
                        if preserve else
                        f"uncovered {desc}: not a context; decide with HIL (add index.md or --exclude)"),
        })

    # Build the merged destination context set (existing + source).
    all_contexts = dict(existing_meta)
    for c in contexts:
        all_contexts[c["name"]] = {k: c[k] for k in ("name", "id", "title", "purpose", "status")}

    # Planned destination mapping for preflight link/nav checks.
    planned_paths = set()
    planned_contents = {}
    source_files_to_copy = []
    for ctx in contexts:
        if ctx["existing"]:
            continue
        for e in ctx["entries"]:
            dest_abs = os.path.normpath(e["dest_abs"])
            planned_paths.add(dest_abs)
            source_files_to_copy.append(e)
            if e["is_index"]:
                content = ctx["index_new_text"] if ctx["index_changed"] else _decode_text(e["src_abs"])
            else:
                content = _decode_text(e["src_abs"])
            if content is not None:
                planned_contents[dest_abs] = content
    for e in unscoped_entries:
        dest_abs = os.path.normpath(e["dest_abs"])
        planned_paths.add(dest_abs)
        source_files_to_copy.append(e)
        content = _decode_text(e["src_abs"])
        if content is not None:
            planned_contents[dest_abs] = content

    doc_types, categories = load_metadata_vocab()
    for ctx in contexts:
        if ctx["existing"]:
            continue
        for e in ctx["entries"]:
            dest_abs = os.path.normpath(e["dest_abs"])
            text = planned_contents.get(dest_abs)
            if text is None:
                continue
            if preserve and relink_mddocs and (e["rel"].endswith(".md") or e["is_index"]):
                new_text, relinked = _relink_management_links(
                    text, e["rel"], dest_abs, planned_paths, planned_contents,
                    findings)
                if relinked:
                    text = new_text
                    planned_contents[dest_abs] = text
                    if e["is_index"]:
                        ctx["index_new_text"] = text
                        ctx["index_changed"] = True
                        ctx["index_changes"].append("relinked management links")
                    else:
                        e["dest_text"] = text
            for f in scan_privacy_secrets(text):
                findings.append({
                    "category": f["category"], "path": e["rel"],
                    "message": f"line {f['line']}: {f['message']}",
                })
            if e["rel"].endswith(".md") or e["is_index"]:
                if preserve:
                    _check_preserved_markdown(
                        e["rel"], text, dest_abs, planned_paths, planned_contents,
                        doc_types, categories, findings, relink_mddocs=relink_mddocs)
                else:
                    _check_planned_markdown(
                        e["rel"], text, dest_abs, planned_paths, planned_contents,
                        doc_types, categories, findings)
    for e in unscoped_entries:
        dest_abs = os.path.normpath(e["dest_abs"])
        text = planned_contents.get(dest_abs)
        if text is None:
            continue
        if relink_mddocs and e["rel"].endswith(".md"):
            new_text, relinked = _relink_management_links(
                text, e["rel"], dest_abs, planned_paths, planned_contents, findings)
            if relinked:
                text = new_text
                planned_contents[dest_abs] = text
                e["dest_text"] = text
        for f in scan_privacy_secrets(text):
            findings.append({
                "category": f["category"], "path": e["rel"],
                "message": f"line {f['line']}: {f['message']}",
            })
        if e["rel"].endswith(".md"):
            _check_preserved_markdown(
                e["rel"], text, dest_abs, planned_paths, planned_contents,
                doc_types, categories, findings, relink_mddocs=relink_mddocs)

    source_mdocs = find_source_mdocs(src_projects)
    source_nav_children = read_source_project_nav(source_mdocs)
    if preserve:
        source_nav_children, dropped_nav = _prune_nav_children(source_nav_children, planned_paths)
        for path in dropped_nav:
            findings.append({"category": "nav", "path": path,
                             "message": "dropped stale project nav target (advisory)"})
    nav_plan = plan_nav_update(list(all_contexts.values()), source_nav_children)
    errors.extend(nav_plan["errors"])
    for path in _nav_paths(nav_plan.get("children") or []):
        target = os.path.normpath(os.path.join(MDDOCS, path))
        if target not in planned_paths and not os.path.exists(target):
            if preserve:
                findings.append({"category": "nav", "path": path,
                                 "message": "nav target is missing (advisory)"})
            else:
                findings.append({"category": "nav", "path": path,
                                 "message": "nav target is missing at the destination"})

    index_plan = plan_projects_index_update(list(all_contexts.values()))
    errors.extend(index_plan["errors"])

    return {
        "src_projects": src_projects,
        "contexts": contexts,
        "all_contexts": sorted(all_contexts.values(), key=lambda c: c["id"]),
        "excluded": sorted(excluded, key=lambda x: x["rel"]),
        "uncovered": sorted(uncovered, key=lambda x: x["rel"]),
        "unscoped_entries": unscoped_entries,
        "unscoped_dirs": unscoped_dirs,
        "findings": findings,
        "errors": errors,
        "warnings": warnings,
        "source_index_present": source_index_present,
        "planned_paths": planned_paths,
        "source_files_to_copy": source_files_to_copy,
        "nav_plan": nav_plan,
        "index_plan": index_plan,
        "source_mdocs": source_mdocs,
        "source_nav_children": source_nav_children,
        "preserve": preserve,
    }


def _nav_paths(children):
    for node in children:
        if node.get("path"):
            yield node["path"]
        for child in node.get("children") or []:
            yield from _nav_paths([child])


def _adopt_report(plan, args, applied, copied):
    preserve = bool(plan.get("preserve"))
    findings = plan["findings"]
    blocking = blocking_findings(findings, preserve)
    lines = ["# Project Context Adoption Report", ""]
    lines.append("- **Mode:** " + ("preserve (raw project import)" if preserve else "adopt (fresh adoption)")
                 + ("" if applied else " - DRY-RUN / not applied"))
    lines.append(f"- **Source (read-only):** `{os.path.abspath(plan['src_projects'])}`")
    lines.append(f"- **Target:** `{os.path.abspath(REPO_ROOT)}`")
    lines.append(f"- **Status:** {'applied' if applied else 'preflight only / not applied'}")
    lines.append(f"- **Source projects/index.md:** {'present (harness-owned; not copied)' if plan['source_index_present'] else 'absent'}")
    if preserve:
        lines.append(f"- **Migration provenance ledger:** `mddocs/projects/{MIGRATION_MANIFEST}`")
    lines.append("")
    lines.append("## Coverage inventory")
    lines.append("")
    lines.append(f"- **Contexts:** {len(plan['contexts'])} ({sum(1 for c in plan['contexts'] if c['existing'])} existing at destination)")
    total_files = len(plan["source_files_to_copy"])
    tracked = sum(1 for e in plan["source_files_to_copy"] if e.get("tracked") is True)
    local_only = sum(1 for e in plan["source_files_to_copy"] if e.get("tracked") is False)
    lines.append(f"- **Files planned for copy:** {total_files} (tracked={tracked}, local-only={local_only}, unknown={total_files - tracked - local_only})")
    lines.append(f"- **Copied (hash verified):** {copied}")
    lines.append(f"- **Excluded/ignored paths:** {len(plan['excluded'])}")
    lines.append(f"- **Uncovered:** {len(plan['uncovered'])}"
                 + (" (preserved as unscoped content; advisory)" if preserve else " (need HIL decision)"))
    lines.append("")
    for c in plan["contexts"]:
        lines.append(f"### Context `{c['name']}`")
        lines.append("")
        lines.append(f"- **ID:** `{c['id']}` | **Title:** {c['title']} | **Purpose:** {c['purpose']} | **Status:** {c['status']}")
        lines.append(f"- **Destination:** {'existing (left intact; use --mode recover for missing files)' if c['existing'] else 'new copy'}")
        lines.append(f"- **Files:** {len(c['entries'])} | **Index repair:** {'yes (' + ', '.join(c['index_changes']) + ')' if c['index_changed'] else 'none'}")
        if c.get("previous_migrations"):
            lines.append(f"- **Previously migrated:** {', '.join(str(x) for x in c['previous_migrations'])}")
        for w in c["index_warnings"]:
            lines.append(f"- **Warning:** {w}")
        for e in c["index_errors"]:
            lines.append(f"- **Error:** {e}")
        lines.append("")
    if plan["excluded"]:
        lines.append("### Excluded / ignored paths")
        lines.append("")
        for e in plan["excluded"]:
            lines.append(f"- `{e['rel']}` - {e['reason']}")
        lines.append("")
    if plan["uncovered"]:
        lines.append("### Uncovered paths" + (" (preserved; advisory)" if preserve else " (blocking until HIL decides)"))
        lines.append("")
        for u in plan["uncovered"]:
            lines.append(f"- `{u['rel']}` - {u['kind']}")
        lines.append("")
    lines.append("## Frontmatter and metadata")
    lines.append("")
    lines.append("- Only context `index.md` files are repaired (ADR-0031 contract); stable existing CTX IDs are preserved.")
    lines.append("- All other documents are copied byte-for-byte with frontmatter untouched.")
    if preserve:
        lines.append("- Project-plane checks are advisory: metadata vocabulary, redirect contract, em-dash, project/management links, non-secret privacy, nav, assurance. Only secrets/credentials/CUI block.")
        lines.append("- References resolving outside `mddocs/` are opaque and are not verified or rewritten; management links may be relinked only with `--relink-mddocs`.")
    else:
        lines.append("- Destination gates checked below: document_type/category vocabulary, redirect contract, em-dash, links and anchors, privacy/secret patterns, nav targets, assurance manifest hashes.")
    lines.append("")
    if plan["warnings"]:
        lines.append("### Warnings")
        lines.append("")
        for w in plan["warnings"]:
            lines.append(f"- {w}")
        lines.append("")
    lines.append("## Findings")
    lines.append("")
    if not findings and not plan["errors"]:
        lines.append("None - preflight clean.")
    else:
        for err in plan["errors"]:
            lines.append(f"- **Error:** {err}")
        if preserve:
            counts = finding_counts(findings)
            if counts:
                lines.append(f"- **Advisory counts (non-blocking):** {format_counts(counts)}")
            if not blocking:
                lines.append("- **Blocking findings:** none")
            for f in blocking:
                path = f.get("path")
                prefix = f"`{path}`: " if path else ""
                lines.append(f"- **BLOCKING {f.get('category', 'finding')}:** {prefix}{f.get('message', '')}")
        else:
            for f in findings:
                path = f.get("path")
                prefix = f"`{path}`: " if path else ""
                lines.append(f"- **{f.get('category', 'finding')}:** {prefix}{f.get('message', '')}")
    lines.append("")
    lines.append("## Navigation and SUMMARY merge")
    lines.append("")
    lines.append(f"- **Destination contexts preserved:** {len(plan['all_contexts'])}")
    lines.append(f"- **Source project nav entries merged:** {len(plan['source_nav_children'])} top-level")
    lines.append(f"- **Nav changes:** {'yes' if plan['nav_plan'].get('changed') else 'no'}")
    lines.append("- **SUMMARY.md:** regenerated from nav.yaml via generate-summary.py after apply (project context/sub-page links merged; management nav preserved).")
    lines.append("")
    lines.append("## Result")
    lines.append("")
    passed = not plan["errors"] and not blocking
    lines.append(f"- **Preflight:** {'FAILED / blocked (target unchanged)' if not passed else 'PASS'}")
    if preserve:
        lines.append(f"- **Advisory findings:** {format_counts(finding_counts(findings))}")
    lines.append(f"- **Read-only source guard:** source/destination disjoint; source was never written.")
    lines.append("- **Next gate:** run `mddocs/scripts/validate-docs.sh` after apply (management-plane gates are scoped away from project-context content per ADR-0049).")
    lines.append("")
    return "\n".join(lines)


def _write_yaml(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True)


def write_preserve_provenance(plan, args, copied):
    """Write the top-level migration ledger + per-context manifests (ADR-0049)."""
    if not plan["source_files_to_copy"] and not any(c["index_changed"] for c in plan["contexts"]):
        print("[migration] no new project files; provenance unchanged")
        return None
    record_file_hashes = bool(getattr(args, "record_file_hashes", False))
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    source_rev = getattr(args, "source_rev", None) or git_rev(plan["src_projects"])
    target_rev = getattr(args, "target_rev", None) or git_rev(REPO_ROOT)
    all_entries = list(plan.get("source_files_to_copy") or [])
    snapshot = _snapshot_sha256(all_entries)
    migration_id = "MIG-" + datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + snapshot[:8]
    ledger = load_migration_ledger()
    context_records = []
    for ctx in plan["contexts"]:
        prior = ctx.get("previous_migrations") or []
        ctx_snapshot = _snapshot_sha256(ctx["entries"]) if not ctx["existing"] else None
        rec = {
            "name": ctx["name"],
            "id": ctx["id"],
            "status": "existing" if ctx["existing"] else "imported",
            "files": 0 if ctx["existing"] else len(ctx["entries"]),
            "index_repair": ctx["index_changes"] if ctx["index_changed"] else [],
        }
        if ctx_snapshot is not None:
            rec["snapshot_sha256"] = ctx_snapshot
        if prior:
            rec["previous_migrations"] = prior
        if not ctx["existing"]:
            sidecar = {
                "schema_version": "1.0",
                "kind": "project-migration-manifest",
                "migration_id": migration_id,
                "mode": "preserve",
                "context": ctx["id"],
                "imported_at": now,
                "source_rev": source_rev,
                "file_count": len(ctx["entries"]),
                "source_snapshot_sha256": ctx_snapshot,
                "index_repair": ctx["index_changes"] if ctx["index_changed"] else [],
            }
            if record_file_hashes:
                files = {}
                for e in ctx["entries"]:
                    dest = e["dest_abs"]
                    files[e["rel_ctx"]] = {
                        "source_sha256": e["src_hash"],
                        "destination_sha256": sha256_file(dest) if os.path.isfile(dest) else None,
                    }
                sidecar["files"] = files
            sidecar_path = os.path.join(PROJECTS, ctx["name"], CONTEXT_MIGRATION_MANIFEST)
            _write_yaml(sidecar_path, sidecar)
            rec["manifest"] = f"{ctx['name']}/{CONTEXT_MIGRATION_MANIFEST}"
        context_records.append(rec)
    unscoped_records = []
    for e in plan.get("unscoped_entries") or []:
        entry = {"path": e["rel"]}
        if record_file_hashes:
            entry["sha256"] = e["src_hash"]
        unscoped_records.append(entry)
    record = {
        "id": migration_id,
        "mode": "preserve",
        "tool": "migrate-projects.py",
        "imported_at": now,
        "source_root": os.path.abspath(plan["src_projects"]),
        "source_rev": source_rev,
        "target_rev": target_rev,
        "source_snapshot_sha256": snapshot,
        "copied_files": copied,
        "contexts": context_records,
        "unscoped": unscoped_records,
        "excluded": plan.get("excluded") or [],
        "advisory": finding_counts(plan.get("findings") or []),
        "blocking": [],
        "file_hashes_recorded": record_file_hashes,
    }
    if getattr(args, "report", None):
        record["report"] = os.path.abspath(args.report)
    ledger["migrations"].append(record)
    _write_yaml(os.path.join(PROJECTS, MIGRATION_MANIFEST), ledger)
    return migration_id


def apply_adopt(plan):
    copied = 0
    for ctx in plan["contexts"]:
        if ctx["existing"]:
            if ctx["index_changed"] and ctx["index_new_text"]:
                open(os.path.join(PROJECTS, ctx["name"], "index.md"), "w", encoding="utf-8").write(ctx["index_new_text"])
            continue
        dest_dir = os.path.join(PROJECTS, ctx["name"])
        os.makedirs(dest_dir, exist_ok=True)
        for rel_dir in ctx["dirs"]:
            os.makedirs(os.path.join(PROJECTS, rel_dir), exist_ok=True)
        for e in ctx["entries"]:
            dest = e["dest_abs"]
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            if e["is_index"] and ctx["index_changed"]:
                with open(dest, "w", encoding="utf-8") as f:
                    f.write(ctx["index_new_text"])
                if os.path.exists(e["src_abs"]):
                    shutil.copystat(e["src_abs"], dest)
                expected = sha256_text(ctx["index_new_text"])
            elif e.get("dest_text") is not None:
                with open(dest, "w", encoding="utf-8") as f:
                    f.write(e["dest_text"])
                if os.path.exists(e["src_abs"]):
                    shutil.copystat(e["src_abs"], dest)
                expected = sha256_text(e["dest_text"])
            else:
                shutil.copy2(e["src_abs"], dest)
                expected = e["src_hash"]
            if sha256_file(dest) != expected:
                die(f"copy hash mismatch for {e['rel']}: expected={expected} dest={sha256_file(dest)}")
            copied += 1
    for rel_dir in plan.get("unscoped_dirs") or []:
        os.makedirs(os.path.join(PROJECTS, rel_dir), exist_ok=True)
    for e in plan.get("unscoped_entries") or []:
        dest = e["dest_abs"]
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        if e.get("dest_text") is not None:
            with open(dest, "w", encoding="utf-8") as f:
                f.write(e["dest_text"])
            if os.path.exists(e["src_abs"]):
                shutil.copystat(e["src_abs"], dest)
            expected = sha256_text(e["dest_text"])
        else:
            shutil.copy2(e["src_abs"], dest)
            expected = e["src_hash"]
        if sha256_file(dest) != expected:
            die(f"copy hash mismatch for {e['rel']}: expected={expected} dest={sha256_file(dest)}")
        copied += 1
    return copied


def run_adopt(args):
    """Fresh-adoption (strict) / preserve (raw project-plane import) flow."""
    apply = args.yes
    preserve = getattr(args, "mode", "adopt") == "preserve"
    src_projects = resolve_source_projects(args.source)
    check_source_target_separation(src_projects)
    plan = build_adopt_plan(src_projects, args)
    mode_label = "preserve mode (raw project import)" if preserve else "adopt mode"

    print(f"migrate-projects: {mode_label}{' (DRY-RUN - pass --yes to apply)' if not apply else ''}")
    print(f"[source] {os.path.abspath(src_projects)} (read-only)")
    print(f"[coverage] {len(plan['contexts'])} context(s), {len(plan['source_files_to_copy'])} file(s) planned, "
          f"{len(plan['excluded'])} excluded, {len(plan['uncovered'])} uncovered")
    for e in plan["excluded"]:
        print(f"[excluded] {e['rel']} ({e['reason']})")
    for u in plan["uncovered"]:
        suffix = " (advisory; preserved as unscoped)" if preserve else " - HIL decision required"
        print(f"[uncovered] {u['rel']} ({u['kind']}){suffix}")
    for c in plan["contexts"]:
        if c.get("previous_migrations"):
            print(f"[migration] {c['id']} previously migrated: {', '.join(str(x) for x in c['previous_migrations'])}")
        if c["existing"]:
            print(f"[existing] {c['id']} already present; left intact (use --mode recover for missing files)")
        else:
            print(f"[copy] {c['id']} ({c['name']}) -> mddocs/projects/{c['name']}")
        if c["index_changed"]:
            print(f"[repair] {c['id']} index.md ({', '.join(c['index_changes'])})")
        for w in c["index_warnings"]:
            print(f"[warn] {w}")
        for err in c["index_errors"]:
            print(f"[error] {err}")

    blocking_list = blocking_findings(plan["findings"], preserve)
    blocking = bool(plan["errors"] or blocking_list)
    if preserve:
        counts = finding_counts(plan["findings"])
        if counts:
            print(f"[advisory] {sum(counts.values())} finding(s) (non-blocking): {format_counts(counts)}")
        for f in blocking_list:
            path = f" ({f.get('path')})" if f.get("path") else ""
            print(f"[blocking:{f.get('category', 'finding')}] {f.get('message', '')}{path}")
    else:
        for f in plan["findings"]:
            path = f" ({f.get('path')})" if f.get("path") else ""
            print(f"[preflight:{f.get('category', 'finding')}] {f.get('message', '')}{path}")
    for err in plan["errors"]:
        print(f"[preflight:error] {err}")

    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(_adopt_report(plan, args, applied=False, copied=0))
        print(f"[report] written: {args.report}")

    if blocking:
        die(f"preflight failed with {len(plan['errors'])} error(s) and {len(blocking_list)} blocking finding(s); "
            "target unchanged (re-run with --report for details)")

    print("[registry] " + ("would update" if not apply else "updating") + f" Current contexts -> {len(plan['all_contexts'])} context(s)")
    print("[nav] " + ("would wire" if not apply else "wiring") + f" {len(plan['all_contexts'])} context(s) + project sub-pages into Projects Plane")
    if not apply:
        print("[dry-run] no writes; no file(s) copied")
        print("[dry-run] SUMMARY.md would be regenerated via generate-summary.py")
        if preserve:
            print(f"[dry-run] migration provenance would be recorded in mddocs/projects/{MIGRATION_MANIFEST}")
        print("migrate-projects: DRY-RUN complete")
        return {"plan": plan, "copied": 0, "applied": False}

    try:
        copied = apply_adopt(plan)
        if plan["index_plan"]["changed"]:
            open(PROJECTS_INDEX, "w", encoding="utf-8").write(plan["index_plan"]["new_text"])
            print(f"[registry] 'Current contexts' -> {len(plan['all_contexts'])} context(s)")
        else:
            print("[registry] no change")
        if plan["nav_plan"]["changed"]:
            open(NAV_YAML, "w", encoding="utf-8").write(plan["nav_plan"]["new_text"])
            print(f"[nav] wired {len(plan['all_contexts'])} context(s) into Projects Plane")
        else:
            print("[nav] no change")
        print(regenerate(True))
        if preserve:
            migration_id = write_preserve_provenance(plan, args, copied)
            if migration_id:
                print(f"[provenance] recorded {migration_id} in mddocs/projects/{MIGRATION_MANIFEST}")
        if args.report:
            with open(args.report, "w", encoding="utf-8") as f:
                f.write(_adopt_report(plan, args, applied=True, copied=copied))
    except SystemExit:
        raise
    except Exception as exc:
        die(f"apply failed after starting writes; target may be partially migrated: {exc}")
    print(f"[copy] {copied} file(s) copied, hashes verified")
    print("migrate-projects: OK")
    return {"plan": plan, "copied": copied, "applied": True}


# ---------------------------------------------------------------------------
# recover (additive) flow
# ---------------------------------------------------------------------------

MATCHING = fnmatch.fnmatch if os.name == "nt" else fnmatch.fnmatchcase


def _matches(rel, patterns):
    if not patterns:
        return False
    norm = rel.replace(os.sep, "/")
    for p in patterns:
        if MATCHING(norm, p) or MATCHING(norm, p.rstrip("/") + "/*"):
            return True
        if p.endswith("/*") and MATCHING(norm, p[:-2]):
            return True
    return False


def source_git_prefix(src_projects):
    """Return (git_root, prefix) where prefix is src_projects' path relative to
    git_root ("" when equal), or (None, None) when the source is not in a git repo."""
    try:
        out = subprocess.run(["git", "-C", src_projects, "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True)
        if out.returncode != 0:
            return None, None
        root = out.stdout.strip()
        prefix = os.path.relpath(src_projects, root)
        if prefix == ".":
            prefix = ""
        return root, prefix
    except Exception:
        return None, None


def tracked_paths(src_projects, root, prefix):
    """Return the set of source paths (relative to src_projects) that are
    tracked in the source git repo, or None when the source is not versioned."""
    if root is None:
        return None
    out = subprocess.run(["git", "-C", root, "ls-files"], capture_output=True, text=True)
    if out.returncode != 0:
        return None
    paths = out.stdout.splitlines()
    if prefix:
        p = prefix + "/"
        return {x[len(p):] for x in paths if x.startswith(p)}
    return set(paths)


def discover_contexts(src_projects):
    contexts = []
    for name in sorted(os.listdir(src_projects)):
        d = os.path.join(src_projects, name)
        if os.path.isdir(d) and os.path.isfile(os.path.join(d, "index.md")):
            contexts.append({"name": name, "dir": d, "id": slug_id(name)})
    return contexts


def load_assurance(index_path):
    """Return the `assurance` dict from a context index.md frontmatter, or {}."""
    if not os.path.isfile(index_path):
        return {}
    with open(index_path, encoding="utf-8") as f:
        fm, _ = parse_frontmatter(f.read())
    ass = fm.get("assurance")
    return ass if isinstance(ass, dict) else {}


def load_manifest(manifest_path):
    """Return the per-path sha256 map from an assurance manifest, or {}."""
    if not os.path.isfile(manifest_path):
        return {}
    try:
        with open(manifest_path, encoding="utf-8") as f:
            data = yaml.safe_load(f.read()) or {}
    except yaml.YAMLError:
        return {}
    digests = data.get("sha256")
    return digests if isinstance(digests, dict) else {}


def is_framework_trusted(assurance):
    """True only when a framework trust anchor issued the verdict (ADR-0044 D5)."""
    return (str(assurance.get("verification", "")).lower() in TRUSTED_VERIFICATION
            and str(assurance.get("reviewed_by", "")).lower() in TRUSTED_REVIEWERS)


def _classify_file(entry, args, src_rev):
    """Assign the disposition (and per-hold evidence) to a source-path entry.

    Precedence (highest first): nested-repo boundary > --exclude > --approve >
    --hold > destination comparison. `--approve` therefore overrides a `--hold`
    (a held item can pass targeted review) and a differing destination, while an
    explicit `--exclude` (rejecting the path from scope) still wins.
    """
    rel = entry["rel"]
    entry["source_rev"] = src_rev

    if _matches(rel, args.exclude):
        entry["disposition"] = "explicitly excluded"
        entry["reason"] = "path excluded from the approved scope"
        entry["rule"] = None
        entry["owner"] = "operator"
        entry["way_forward"] = "exclude retained; not copied"
        return

    # Certified + unchanged (ADR-0044 D3): trusted bundle, no re-adjudication.
    # An explicit --exclude still wins (scope beats trust).
    if entry.get("certified"):
        dest = entry["dest_abs"]
        entry["hash"] = entry.get("src_hash")
        if os.path.isfile(dest) and sha256_file(dest) == entry.get("src_hash"):
            entry["disposition"] = "already present"
            entry["reason"] = "certified + unchanged; trusted bundle (control inherited)"
        else:
            entry["disposition"] = "verified copy"
            entry["reason"] = "certified + unchanged; trusted bundle (control inherited)"
        return

    if rel in args.approve:
        entry["disposition"] = "verified copy"
        entry["reason"] = "source accepted after targeted review (--approve)"
        return

    if _matches(rel, args.hold):
        entry["disposition"] = "pending inspection"
        entry["reason"] = "path held pending format/content inspection"
        entry["rule"] = None
        entry["owner"] = "HIL"
        entry["way_forward"] = "after targeted review, re-run with --approve <path>"
        return

    src_hash = sha256_file(entry["src_abs"])
    entry["hash"] = src_hash
    dest = entry["dest_abs"]

    if os.path.isfile(dest):
        dest_hash = sha256_file(dest)
        if src_hash == dest_hash:
            entry["disposition"] = "already present"
            entry["reason"] = "identical content already at the destination"
        elif rel in args.accept_dest:
            entry["disposition"] = "already present"
            entry["reason"] = "destination accepted as authoritative (--accept-dest); source differs"
            entry["rule"] = "keep the current destination authoritative for newer work"
            entry["owner"] = "HIL"
            entry["way_forward"] = "destination retained; source not copied"
        else:
            entry["disposition"] = "HIL decision required"
            entry["reason"] = "destination content differs from source at the same path"
            entry["rule"] = "keep the current destination authoritative for newer work"
            entry["owner"] = "HIL"
            entry["way_forward"] = "choose --approve <path> (take source) or --accept-dest <path> (keep destination)"
    else:
        entry["disposition"] = "verified copy"
        entry["reason"] = "missing at the destination; copied within the approved scope"


def inventory_scope(src_projects, contexts, args, src_rev):
    """Build the per-source-path entry list for the approved scope (no writes)."""
    root, prefix = source_git_prefix(src_projects)
    tracked = tracked_paths(src_projects, root, prefix)
    entries = []
    for ctx in contexts:
        base = ctx["dir"]
        assurance = load_assurance(os.path.join(base, "index.md"))
        trust = is_framework_trusted(assurance)
        manifest = load_manifest(os.path.join(base, ASSURANCE_MANIFEST))
        for root_dir, dirs, files in os.walk(base):
            kept = []
            for d in sorted(dirs):
                if d in IGNORE_NAMES:
                    continue
                sub = os.path.join(root_dir, d)
                if os.path.exists(os.path.join(sub, ".git")):
                    rel_proj = os.path.normpath(os.path.join(ctx["name"],
                                                             os.path.relpath(sub, base)))
                    entries.append({
                        "ctx": ctx["name"], "rel": rel_proj, "is_dir": True,
                        "src_abs": sub, "dest_abs": os.path.join(PROJECTS, rel_proj),
                        "disposition": "explicitly excluded",
                        "reason": "nested Git repository (separate/customer repo)",
                        "rule": "ADR-0006 / ADR-0042 - customer source stays in its own repo",
                        "owner": "HIL",
                        "way_forward": "recover the nested repo in its own repository",
                        "source_rev": src_rev, "hash": None, "tracked": None,
                        "rel_ctx": None, "src_hash": None, "certified": False,
                    })
                    continue
                kept.append(d)
            dirs[:] = kept
            for fn in sorted(files):
                if fn in IGNORE_NAMES or fn in RESERVED_PROVENANCE:
                    continue
                abs_path = os.path.join(root_dir, fn)
                rel_ctx = os.path.relpath(abs_path, base).replace(os.sep, "/")
                rel_proj = os.path.normpath(os.path.join(ctx["name"], rel_ctx))
                is_tracked = None
                if tracked is not None:
                    is_tracked = rel_proj.replace(os.sep, "/") in tracked
                src_hash = sha256_file(abs_path)
                entry = {
                    "ctx": ctx["name"], "rel": rel_proj, "is_dir": False,
                    "src_abs": abs_path, "dest_abs": os.path.join(PROJECTS, rel_proj),
                    "disposition": None, "reason": None, "rule": None,
                    "owner": None, "way_forward": None, "source_rev": src_rev,
                    "hash": None, "tracked": is_tracked,
                    "rel_ctx": rel_ctx, "src_hash": src_hash,
                    "certified": trust and manifest.get(rel_ctx) == src_hash,
                }
                _classify_file(entry, args, src_rev)
                entries.append(entry)
    return entries


def should_copy(entry):
    return entry["disposition"] == "verified copy" and not entry["is_dir"]


def apply_recovery(entries):
    copied = 0
    for e in sorted(entries, key=lambda x: x["rel"]):
        if not should_copy(e):
            continue
        dest = e["dest_abs"]
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(e["src_abs"], dest)
        src_hash = sha256_file(e["src_abs"])
        dest_hash = sha256_file(dest)
        if src_hash != dest_hash:
            die(f"copy hash mismatch for {e['rel']}: source={src_hash} dest={dest_hash}")
        e["hash"] = dest_hash
        copied += 1
    return copied


def stamp_assurance(index_path, args):
    """Write the `assurance` block into a context index.md frontmatter (ADR-0044 D1)."""
    if not os.path.isfile(index_path):
        die(f"context index missing: {index_path}")
    with open(index_path, encoding="utf-8") as f:
        raw = f.read()
    fm, body = parse_frontmatter(raw)
    fm["assurance"] = {
        "verification": args.assurance_verification,
        "reviewed_by": args.certified_by,
        "review_ref": args.review_ref,
        "security_scan": args.security_scan,
    }
    if args.provenance_ticket:
        fm["assurance"]["provenance_ticket"] = args.provenance_ticket
    new = "---\n" + yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip() + "\n---\n\n" + body.lstrip("\n")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(new)


def certify_bundle(contexts, args):
    """Hybrid backfill (ADR-0044 D4): write the per-path manifest and stamp the
    assurance block onto the destination bundle, marking it as a trusted bundle."""
    certified = []
    for ctx in contexts:
        ctx_dest = os.path.join(PROJECTS, ctx["name"])
        if not os.path.isdir(ctx_dest):
            continue
        # Stamp the assurance block first so the manifest records the digest of
        # the final index.md (which now carries the certification).
        stamp_assurance(os.path.join(ctx_dest, "index.md"), args)
        digests = {}
        for root, dirs, files in os.walk(ctx_dest):
            dirs[:] = [d for d in dirs if d not in IGNORE_NAMES]
            for fn in files:
                if fn in IGNORE_NAMES or fn == ASSURANCE_MANIFEST or fn in RESERVED_PROVENANCE:
                    continue
                p = os.path.join(root, fn)
                rel = os.path.relpath(p, ctx_dest).replace(os.sep, "/")
                digests[rel] = sha256_file(p)
        manifest = {
            "context": ctx["id"],
            "generated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "verification": args.assurance_verification,
            "reviewed_by": args.certified_by,
            "review_ref": args.review_ref,
            "security_scan": args.security_scan,
            "sha256": digests,
        }
        manifest_path = os.path.join(ctx_dest, ASSURANCE_MANIFEST)
        with open(manifest_path, "w", encoding="utf-8") as f:
            yaml.safe_dump(manifest, f, sort_keys=False)
        certified.append(ctx["name"])
    return certified


def check_referenced_assets(entries, src_projects):
    """Check representative downloads and runnable-tool references.

    Unlike a Markdown link check, this scans the destination docs for the
    in-scope contexts, resolves each link target that points at an asset
    (download / binary / preview / runnable tool), and flags any whose target
    file is absent at the destination even though the link itself resolves.
    Returns a list of report dicts.
    """
    contexts_in_scope = sorted({e["ctx"] for e in entries})
    found = {}
    for ctx in contexts_in_scope:
        ctx_dest = os.path.join(PROJECTS, ctx)
        if not os.path.isdir(ctx_dest):
            continue
        for root, _dirs, files in os.walk(ctx_dest):
            for fn in files:
                if not fn.endswith(".md"):
                    continue
                md_path = os.path.join(root, fn)
                base_dir = os.path.dirname(md_path)
                with open(md_path, encoding="utf-8", errors="replace") as f:
                    text = f.read()
                for linked in extract_markdown_links(text):
                    target = linked.split("#", 1)[0].strip()
                    if not target or SCHEME_RE.match(target) or target.startswith("//"):
                        continue
                    ext = os.path.splitext(target)[1].lower()
                    if ext not in ASSET_EXT:
                        continue
                    candidate = os.path.normpath(os.path.join(base_dir, target))
                    if os.path.exists(candidate):
                        continue
                    candidate_rel = os.path.relpath(candidate, PROJECTS).replace(os.sep, "/")
                    src_candidate = os.path.join(src_projects, candidate_rel)
                    src_ok = os.path.exists(src_candidate)
                    key = (candidate_rel, src_ok, ext)
                    if key not in found:
                        found[key] = {
                            "rel": candidate_rel,
                            "at_source": src_ok,
                            "ext": ext,
                            "referenced_by": [],
                        }
                    found[key]["referenced_by"].append(os.path.relpath(md_path, PROJECTS).replace(os.sep, "/"))
    return sorted(found.values(), key=lambda x: x["rel"])


def _group(entries):
    """Group entries only when the same evidence supports the same decision.
    Returns a list of groups, each with the shared evidence + the member paths."""
    groups = {}
    for e in entries:
        key = (e["disposition"], e["reason"] or "", e["rule"] or "",
               e["owner"] or "", e["way_forward"] or "")
        groups.setdefault(key, []).append(e)
    out = []
    for (disp, reason, rule, owner, way), members in groups.items():
        out.append({
            "disposition": disp, "reason": reason, "rule": rule,
            "owner": owner, "way_forward": way,
            "paths": sorted(m["rel"] for m in members),
            "count": len(members),
        })
    return sorted(out, key=lambda g: (g["disposition"], g["paths"]))


def _report_md(entries, src_projects, args, src_rev, target_rev, copied, assets, complete):
    groups = _group(entries)
    files = [e for e in entries if not e["is_dir"]]
    excluded_dirs = [e for e in entries if e["is_dir"]]
    unresolved = [e for e in entries if e["disposition"] in ("pending inspection", "HIL decision required")]

    lines = []
    lines.append("# Project Context Recovery Report")
    lines.append("")
    lines.append(f"- **Mode:** recover (additive)")
    lines.append(f"- **Source:** `{os.path.abspath(src_projects)}` @ `{src_rev}`")
    lines.append(f"- **Target:** `{os.path.abspath(REPO_ROOT)}` @ `{target_rev}`")
    lines.append(f"- **Scope paths:** {len(files)} file(s) + {len(excluded_dirs)} excluded directory(ies)")
    lines.append(f"- **Copied (hashes verified):** {copied}")
    lines.append(f"- **Unresolved:** {len(unresolved)} path(s) held for HIL")
    lines.append("")

    lines.append("## Policy intake")
    lines.append("")
    lines.append("- ADR-0043 D5: a guardrail may never be the basis for removing a legitimate artifact;")
    lines.append("  when a check cannot be satisfied it escalates to the HIL rather than rejecting.")
    lines.append("- ADR-0006 / ADR-0042: customer work product (including nested repositories) stays in the")
    lines.append("  customer's own repo; the harness versions knowledge about a context, not its code.")
    lines.append("- ADR-0016: secrets, credentials, tokens, CUI and classified data are prohibited in every plane.")
    lines.append("")

    lines.append("## Scope approval")
    lines.append("")
    lines.append(f"- Approved scope: {len(files)} source file(s) across {len(set(e['ctx'] for e in entries))} context(s).")
    lines.append(f"- Excluded by --exclude: {sum(1 for e in files if e['disposition'] == 'explicitly excluded')}; "
                 f"nested repositories: {len(excluded_dirs)} directory(ies).")
    lines.append(f"- Held pending inspection: {sum(1 for e in files if e['disposition'] == 'pending inspection')}; "
                 f"HIL-decision-required: {sum(1 for e in files if e['disposition'] == 'HIL decision required')}.")
    if args.hold:
        lines.append(f"- --hold patterns: " + ", ".join(f"`{p}`" for p in args.hold))
    if args.approve:
        lines.append(f"- --approve paths: " + ", ".join(f"`{p}`" for p in args.approve))
    if args.accept_dest:
        lines.append(f"- --accept-dest paths: " + ", ".join(f"`{p}`" for p in args.accept_dest))
    lines.append("")

    lines.append("## Content coverage")
    lines.append("")
    lines.append("| Disposition | Count | Tracked | Local-only |")
    lines.append("|---|---|---|---|")
    for disp in DISPOSITIONS:
        sub = [e for e in files if e["disposition"] == disp]
        if not sub:
            continue
        t = sum(1 for e in sub if e["tracked"] is True)
        l = sum(1 for e in sub if e["tracked"] is False)
        lines.append(f"| {disp} | {len(sub)} | {t} | {l} |")
    lines.append("")

    lines.append("### Disposition detail (grouped only when identical evidence supports the same decision)")
    lines.append("")
    for g in groups:
        disp = g["disposition"]
        lines.append(f"**{disp}** ({g['count']})")
        if g["reason"]:
            lines.append(f"- Reason: {g['reason']}")
        if g["rule"]:
            lines.append(f"- Rule: {g['rule']}")
        if g["owner"]:
            lines.append(f"- Decision owner: {g['owner']}")
        if g["way_forward"]:
            lines.append(f"- Way forward: {g['way_forward']}")
        lines.append("- Paths:")
        for p in g["paths"]:
            lines.append(f"  - `{p}`")
        lines.append("")

    if assets:
        lines.append("### Referenced assets absent at the destination")
        lines.append("")
        lines.append("| Reference | Asset | At source? | Referenced by |")
        lines.append("|---|---|---|---|")
        for a in assets:
            rb = ", ".join(f"`{x}`" for x in a["referenced_by"])
            lines.append(f"| `{a['rel']}` | `{a['ext']}` | {'yes' if a['at_source'] else 'no'} | {rb} |")
        lines.append("")
        lines.append("These links resolve to a well-formed target whose asset file is absent at the "
                     "destination. If the asset is in the approved source scope it is recovered as a "
                     "`verified copy`; if it is outside the scope, surface it to the HIL for a decision.")
        lines.append("")

    lines.append("## Merge approval")
    lines.append("")
    lines.append(f"- **Complete recovery:** {'yes' if complete else 'no'} "
                 f"({'no unresolved path' if complete else f'{len(unresolved)} path(s) held for HIL'}).")
    lines.append("- **Status:** recovery report generated; merge is NOT performed by this tool. The HIL")
    lines.append("  must review the dispositioned paths and give LGTM before the branch is merged.")
    lines.append("")

    return "\n".join(lines)


def run_recover(args):
    """The additive per-file recovery flow."""
    apply = args.yes
    src_projects = resolve_source_projects(args.source)
    check_source_target_separation(src_projects)

    contexts = discover_contexts(src_projects)
    if not contexts:
        die(f"no project contexts found under {src_projects}")

    src_rev = args.source_rev or git_rev(src_projects)
    target_rev = args.target_rev or git_rev(REPO_ROOT)

    # Hybrid backfill (ADR-0044 D4): certify a known-good destination bundle.
    if args.certify_bundle:
        if not apply:
            print("migrate-projects: certify-bundle (DRY-RUN - pass --yes to certify)")
            print("[certify] no bundle written")
            return {"certified": [], "dry_run": True}
        certified = certify_bundle(contexts, args)
        print(f"migrate-projects: certify-bundle")
        print(f"[certify] certified {len(certified)} bundle(s): " + ", ".join(sorted(certified)))
        return {"certified": certified, "dry_run": False}

    # Pin source + target revisions and inventory the approved scope before writing.
    entries = inventory_scope(src_projects, contexts, args, src_rev)

    absent_contexts = [c["name"] for c in contexts if not os.path.isdir(os.path.join(PROJECTS, c["name"]))]
    if absent_contexts:
        print(f"[note] context(s) absent at destination (adopt first, not recovered): "
              + ", ".join(sorted(absent_contexts)))

    unresolved = [e for e in entries if e["disposition"] in ("pending inspection", "HIL decision required")]
    complete = not unresolved

    if apply:
        copied = apply_recovery(entries)
    else:
        copied = 0

    assets = check_referenced_assets(entries, src_projects)

    report = _report_md(entries, src_projects, args, src_rev, target_rev, copied, assets, complete)

    # Console summary
    print(f"migrate-projects: recover mode"
          f"{' (DRY-RUN - pass --yes to apply)' if not apply else ''}")
    print(f"[rev] source={src_rev} target={target_rev}")
    counts = {}
    for disp in DISPOSITIONS:
        counts[disp] = sum(1 for e in entries if e["disposition"] == disp)
    print(f"[scope] {len(entries)} path(s): "
          + ", ".join(f"{d}={counts[d]}" for d in DISPOSITIONS if counts[d]))
    if apply:
        print(f"[copy] {copied} file(s) copied, hashes verified")
    else:
        print(f"[dry-run] no writes; {copied} file(s) would be copied")
    for disp in ("pending inspection", "HIL decision required"):
        if counts[disp]:
            print(f"[hold] {disp}: {counts[disp]} path(s) - surface to HIL")
    if assets:
        print(f"[assets] {len(assets)} referenced asset(s) absent at destination")
    if complete:
        print("[recovery] complete=yes (no unresolved paths)")
    else:
        print(f"[recovery] complete=no ({len(unresolved)} unresolved path(s))")

    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"[report] written: {args.report}")

    if apply:
        print("migrate-projects: OK")
    else:
        print("migrate-projects: DRY-RUN complete")

    return {
        "entries": entries,
        "counts": counts,
        "copied": copied,
        "assets": assets,
        "complete": complete,
        "unresolved": unresolved,
        "report": report,
        "src_rev": src_rev,
        "target_rev": target_rev,
        "absent_contexts": absent_contexts,
    }


def main():
    ap = argparse.ArgumentParser(description="Migrate project contexts into the projects plane")
    ap.add_argument("--source", required=True,
                    help="prior harness root containing mddocs/projects/ or projects/, or a projects/ dir")
    ap.add_argument("--mode", choices=("preserve", "adopt", "recover"), default="adopt",
                    help="preserve (raw project import, ADR-0049) | adopt (strict, default) | recover (additive)")
    ap.add_argument("--relink-mddocs", action="store_true",
                    help="preserve mode: opt in to rewriting links to management-plane redirect stubs")
    ap.add_argument("--record-file-hashes", action="store_true",
                    help="preserve mode: opt in to per-file source/destination SHA-256 entries in migration sidecars")
    ap.add_argument("--yes", action="store_true", help="apply changes (default is dry run)")
    ap.add_argument("--source-rev", default=None, help="pin the source revision (recover mode)")
    ap.add_argument("--target-rev", default=None, help="pin the target revision (recover mode)")
    ap.add_argument("--exclude", action="append", default=[], help="exclude a source path glob (adopt + recover)")
    ap.add_argument("--hold", action="append", default=[], help="hold a source path glob for inspection (recover mode)")
    ap.add_argument("--approve", action="append", default=[], help="accept a held/differing source path (recover mode)")
    ap.add_argument("--accept-dest", action="append", default=[], help="accept a differing destination (recover mode)")
    ap.add_argument("--report", default=None, help="write the migration/recovery report to a file (adopt + recover)")
    ap.add_argument("--certify-bundle", action="store_true", help="certify the destination bundle(s) (ADR-0044 D4; recover mode)")
    ap.add_argument("--assurance-verification", default="verified", help="certification verification value (default verified)")
    ap.add_argument("--certified-by", default="HIL", help="certifier (docs-reviewer|security-reviewer|HIL; default HIL)")
    ap.add_argument("--security-scan", default="clean", help="security_scan value (clean|scoped|not-scanned; default clean)")
    ap.add_argument("--review-ref", default="manual-certify", help="review_ref for the certification (default manual-certify)")
    ap.add_argument("--provenance-ticket", default="", help="provenance_ticket (AC-XXXX) for the certification")
    args = ap.parse_args()

    if args.mode == "recover":
        result = run_recover(args)
        if result and result.get("unresolved"):
            sys.exit(1)
    else:
        run_adopt(args)


if __name__ == "__main__":
    main()
