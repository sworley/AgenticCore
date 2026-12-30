#!/usr/bin/env python3
"""
Metadata Registry Reconcile / Report.

Scans every `*.meta.yaml` companion under `mddocs/scripts/` and
`mddocs/management/tooling/` (SH executable IDs), every SH `.md` script-doc
sidecar under `mddocs/scripts/`, and the classification IDs (SDX/REF/STD/SEED)
across `mddocs/` (from `.md` frontmatter and `.meta.yaml` reference companions),
and compares them against the registry tables (section 8 for SH, section 8.1 for
classification IDs) in `mddocs/scripts/metadata-standard.md`.

The per-artifact metadata (`.meta.yaml` / frontmatter) is authoritative. This
tool reports any drift between the authoritative metadata and the static registry
tables, so they are kept accurate rather than silently drifting. It also checks
that each SH script-doc's `allowed_in_adopter_repos` matches its authoritative
`.meta.yaml` (AC-0014 W3), so a reclassification cannot leave the shipped doc
sidecar stale in the opposite direction.

Beyond the registry tables, this tool enforces two categories of metadata
conformance:

  * Blocking (a `--check` failure):
    - `document_type` vocabulary conformance: any present `.md` front-matter or
      `.meta.yaml` value must be a member of the governed vocabulary in
      metadata-standard section 5 (catches invalid or typo values, not docs that
      omit the field).
    - Home / category integrity: every doc under a management home whose index
      declares a `category` must declare the same `category` (catches taxonomy
      or directory drift before it reaches a home).
    - Redirect-stub contract: a `primary: true` doc must not also carry a
      `redirect`; this surfaces circular or primary redirects. Home/category and
      redirect-stub checks flip from advisory (non-blocking) to blocking once the
      AC-0013 physical-conformance stages 3-6 and D7/D8 land.
    - Metadata completeness: every `.meta.yaml` companion must carry all
      required fields, reference an existing executable, and have resolvable
      `related.paths` - so artifact metadata is maintained as the artifact
      changes (the durable metadata-discipline gate).

Usage (from the repository root, or anywhere):
    python3 mddocs/scripts/reconcile-metadata-registry.py            # print report
    python3 mddocs/scripts/reconcile-metadata-registry.py --check    # exit 1 on drift

Exit codes:
    0  report printed; on `--check`, no drift
    1  `--check` and drift was detected
"""

import os
import re
import sys
from pathlib import Path

# Repository root = three levels up from this script (<root>/mddocs/scripts/).
REPO = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO / "mddocs" / "scripts"
TOOLING_DIR = REPO / "mddocs" / "management" / "tooling"
MDDOCS = REPO / "mddocs"
STANDARD = REPO / "mddocs" / "scripts" / "metadata-standard.md"
DECISIONS_DIR = REPO / "mddocs" / "management" / "governance" / "decisions"
SUPERSESSION_LEDGER = DECISIONS_DIR / "supersession-ledger.yaml"
# ADR homes: active decisions (from ADR-0029) + historical mddocs/adr/ (ADR-0000..0028).
ADR_DIRS = (DECISIONS_DIR, REPO / "mddocs" / "adr")

# Annotation roots. Each entry is (directory to scan, base for the reported
# artifact path). `mddocs/scripts/` paths are reported relative to that dir
# (historical convention, e.g. `bench-status.sh`); `mddocs/management/tooling/`
# paths are reported relative to `mddocs/` (e.g. `management/tooling/scripts/validate_book.py`)
# so the registry table stays unambiguous across the two homes.
ANNOTATION_ROOTS = (
    (SCRIPTS_DIR, SCRIPTS_DIR),
    (TOOLING_DIR, MDDOCS),
)


def is_project_context_path(path):
    """True for project-plane context content under mddocs/projects/<ctx>/.

    ADR-0049: framework management-plane metadata gates do not govern imported
    project-context content. `mddocs/projects/index.md` remains framework-owned
    and is still scanned.
    """
    try:
        rel = path.relative_to(MDDOCS)
    except ValueError:
        return False
    parts = rel.parts
    return len(parts) >= 2 and parts[0] == "projects" and parts[1] != "index.md"


ROW_RE = re.compile(
    r'^\|\s*(SH-\d+)\s*\|\s*`([^`]+)`\s*\|\s*(\d+)\s*\|\s*([a-zA-Z-]+)\s*\|\s*'
    r'(true|false)\s*\|\s*([^|]+?)\s*\|\s*$'
)

# Classification ID kinds (metadata-standard section 1): index / reference / standard / seed.
CLASS_ID_RE = re.compile(r"^(SDX-\d+|REF-\d+|STD-\d+|SEED-[A-Z0-9-]+)$")
# Section 8.1 classification-ID registry row.
CLASS_ROW_RE = re.compile(
    r'^\|\s*(SDX-\d+|REF-\d+|STD-\d+|SEED-[A-Z0-9-]+)\s*\|\s*(\S+)\s*\|\s*(\S+)\s*\|\s*`([^`]+)`\s*\|$'
)


def parse_meta(path):
    """Parse a flat `key: value` companion; read only top-level scalar keys."""
    meta = {}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                if line[0] in " \t#" or ":" not in line:
                    continue
                k, _, v = line.partition(":")
                meta[k.strip()] = v.strip().strip("'\"")
    except OSError:
        pass
    return meta


def to_bool(value):
    if value is None:
        return None
    v = str(value).strip().lower()
    if v == "true":
        return True
    if v == "false":
        return False
    return None


def norm(value):
    """Normalize an empty/em-dash placeholder to ''."""
    if value is None:
        return ""
    return "" if str(value).strip() in ("", "-", "\u2014", "n/a", "none") else str(value).strip()


def derive_class(meta):
    """Map metadata to the four-class classification (metadata-standard section 3)."""
    if meta.get("enforces") not in (None, "", "-", "\u2014"):
        return 4
    domain = str(meta.get("domain", ""))
    if domain.startswith("Projects/") or meta.get("source_ticket") or meta.get("source_context"):
        return 3
    if to_bool(meta.get("allowed_in_adopter_repos")) is True:
        return 2
    return 1


def scan_canonical():
    """Build the canonical registry from `.meta.yaml` companions, keyed by SH id."""
    canonical = {}
    for base_dir, rel_base in ANNOTATION_ROOTS:
        for meta_path in sorted(base_dir.rglob("*.meta.yaml")):
            meta = parse_meta(meta_path)
            sh_id = str(meta.get("id", "")).strip()
            if not re.fullmatch(r"SH-\d+", sh_id):
                continue
            rel = meta_path.relative_to(rel_base)
            exec_path = str(rel)[: -len(".meta.yaml")]
            canonical[sh_id] = {
                "exec": exec_path,
                "class": derive_class(meta),
                "owner": str(meta.get("owner", "")).strip(),
                "allowed": to_bool(meta.get("allowed_in_adopter_repos")),
                "enforces": norm(meta.get("enforces")),
            }
    return canonical


def parse_registry_table():
    """Parse the section 8 markdown table into a dict keyed by SH id."""
    table = {}
    try:
        lines = STANDARD.read_text(encoding="utf-8").splitlines()
    except OSError:
        return table
    for line in lines:
        m = ROW_RE.match(line)
        if not m:
            continue
        sh_id, exec_path, cls, owner, allowed, enforces = m.groups()
        table[sh_id] = {
            "exec": exec_path,
            "class": int(cls),
            "owner": owner,
            "allowed": to_bool(allowed),
            "enforces": norm(enforces),
        }
    return table


def parse_frontmatter(path):
    """Parse `---`-delimited YAML frontmatter; read only top-level scalar keys."""
    meta = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return meta
    if not lines or lines[0].strip() != "---":
        return meta
    for line in lines[1:]:
        st = line.strip()
        if st == "---":
            break
        if not st or st.startswith("#") or ":" not in line:
            continue
        k, _, v = line.partition(":")
        meta[k.strip()] = v.strip().strip("'\"")
    return meta


def scan_classification_ids():
    """Scan for SDX/REF/STD/SEED classification IDs across mddocs/.

    Reads `.md` frontmatter and `.meta.yaml` companions (reference artefacts such
    as schemas, dependency locks, and rendering assets carry a REF id in their
    companion), so classification IDs are reconciled regardless of artefact type.
    """
    ids = {}
    for f in sorted(MDDOCS.rglob("*.md")):
        if "book" in f.parts or is_project_context_path(f):
            continue
        meta = parse_frontmatter(f)
        cid = str(meta.get("id", "")).strip()
        if not CLASS_ID_RE.fullmatch(cid):
            continue
        rel = f.relative_to(MDDOCS)
        ids[cid] = {
            "doc_type": str(meta.get("document_type", "")).strip(),
            "domain": str(meta.get("domain", "")).strip(),
            "path": rel.as_posix(),
        }
    for f in sorted(MDDOCS.rglob("*.meta.yaml")):
        if is_project_context_path(f):
            continue
        meta = parse_meta(f)
        cid = str(meta.get("id", "")).strip()
        if not CLASS_ID_RE.fullmatch(cid):
            continue
        rel = f.relative_to(MDDOCS)
        # Report the artefact path, not the companion path, so the registry table
        # lists `profile.schema.json` rather than `profile.schema.json.meta.yaml`.
        artefact = rel.as_posix()[: -len(".meta.yaml")]
        ids[cid] = {
            "doc_type": str(meta.get("document_type", "")).strip(),
            "domain": str(meta.get("domain", "")).strip(),
            "path": artefact,
        }
    return ids


def scan_sh_script_docs():
    """Scan .md SH script-doc sidecars under mddocs/scripts/ for their
    `allowed_in_adopter_repos` flag, keyed by SH id, so each doc sidecar can be
    checked against the authoritative `.meta.yaml` (AC-0014 W3 - catches
    post-reclassification doc/flag drift that the shipping gate would otherwise
    leave inconsistent)."""
    docs = {}
    for md_path in sorted(SCRIPTS_DIR.rglob("*.md")):
        meta = parse_frontmatter(md_path)
        doc_id = str(meta.get("id", "")).strip()
        m = re.fullmatch(r"(SH-\d+)-doc", doc_id)
        if not m:
            continue
        sh_id = m.group(1)
        docs[sh_id] = {
            "path": md_path.relative_to(SCRIPTS_DIR).as_posix(),
            "allowed": to_bool(meta.get("allowed_in_adopter_repos")),
        }
    return docs


VOCAB_SECTION_RE = re.compile(r"^## 5\.")
VOCAB_ROW_RE = re.compile(r"^\|\s*`([a-z][a-z0-9_-]*)`\s*\|")
HOME_INDEX_NAMES = ("README.md", "index.md")

# Sanctioned `category` values, single source of truth in metadata-standard
# section 2. Taxonomy self-policing: a `category` outside this set is surfaced as
# blocking drift so a new home (or a typo) cannot silently fall outside the
# backbone. Note: `category` is a classification value; it is not required to
# correspond one-to-one to a management home directory (e.g. `Operations` is a
# valid category for script metadata even though there is no management/operations
# home).
CATEGORY_VOCAB = {
    "Adoption", "Agentic", "Architecture", "Assurance", "Audits", "Delivery",
    "Governance", "Operations", "Reference", "Security", "Testing",
    "Tooling", "Work",
}

# First-level `management/` homes sanctioned by ADR-0029 (the backbone). A new
# management home must be added to BOTH ADR-0029 and this set before it may host
# docs; otherwise it is an off-backbone home created off a ticket or idle drift.
# This is the decision-authority gate (authority > ticket): a ticket cannot
# silently create a home the backbone does not sanction.
SANCTIONED_MGMT_HOMES = {
    "agentic", "architecture", "assurance", "audits", "delivery",
    "governance", "reference", "security", "tooling", "work",
}


def parse_vocabulary_table():
    """Parse the governed `document_type` vocabulary from metadata-standard section 5.

    Returns the set of allowed values. The table header cell `` `document_type` ``
    matches the row regex in its first column, so the literal `document_type` is
    filtered out.
    """
    allowed = set()
    try:
        lines = STANDARD.read_text(encoding="utf-8").splitlines()
    except OSError:
        return allowed
    in_section = False
    for line in lines:
        if VOCAB_SECTION_RE.match(line):
            in_section = True
            continue
        if in_section and line.startswith("## "):
            break
        if not in_section:
            continue
        m = VOCAB_ROW_RE.match(line)
        if m and m.group(1) != "document_type":
            allowed.add(m.group(1))
    return allowed


def scan_document_types():
    """Collect (rel path, document_type) for every `.md` front-matter and `.meta.yaml`
    companion under `mddocs/`, excluding the generated `book/` output."""
    recs = []
    for f in sorted(MDDOCS.rglob("*.md")):
        if "book" in f.parts or is_project_context_path(f):
            continue
        meta = parse_frontmatter(f)
        recs.append((f.relative_to(MDDOCS).as_posix(), str(meta.get("document_type", "")).strip()))
    for f in sorted(MDDOCS.rglob("*.meta.yaml")):
        if is_project_context_path(f):
            continue
        meta = parse_meta(f)
        recs.append((f.relative_to(MDDOCS).as_posix(), str(meta.get("document_type", "")).strip()))
    return recs


def scan_categories():
    """Collect (rel path, category) for every `.md` front-matter and `.meta.yaml`
    companion under `mddocs/`, excluding the generated `book/` output."""
    recs = []
    for f in sorted(MDDOCS.rglob("*.md")):
        if "book" in f.parts or is_project_context_path(f):
            continue
        meta = parse_frontmatter(f)
        recs.append((f.relative_to(MDDOCS).as_posix(), str(meta.get("category", "")).strip()))
    for f in sorted(MDDOCS.rglob("*.meta.yaml")):
        if "book" in f.parts or is_project_context_path(f):
            continue
        meta = parse_meta(f)
        recs.append((f.relative_to(MDDOCS).as_posix(), str(meta.get("category", "")).strip()))
    return recs


def check_category_vocab():
    """Blocking: any PRESENT `.md` / `.meta.yaml` `category` must be a member of
    the sanctioned CATEGORY_VOCAB. Docs without a `category` are not flagged
    here; this catches invalid/typo/off-backbone values, not missing ones."""
    drift = []
    for path, cat in scan_categories():
        if cat and cat not in CATEGORY_VOCAB:
            drift.append(
                f"[CATEGORY] {path} uses category '{cat}' which is not in the "
                f"governed category vocabulary ({len(CATEGORY_VOCAB)} allowed)"
            )
    return drift


def scan_mgmt_home_names():
    """Collect first-level directory names under `management/` that host docs.

    A home hosts docs if it (recursively) contains at least one `.md` file.
    Excludes the generated `book/` output and Python caches."""
    mgmt = MDDOCS / "management"
    names = set()
    if not mgmt.is_dir():
        return names
    for child in sorted(mgmt.iterdir()):
        if not child.is_dir():
            continue
        if child.name in ("book", "__pycache__"):
            continue
        if any(p.suffix == ".md" for p in child.rglob("*.md")):
            names.add(child.name)
    return names


def check_mgmt_homes_authorized():
    """Blocking: every management home that hosts docs must be ADR-0029-sanctioned.

    This is the decision-authority gate. It catches a new home (for example
    `management/operations/`) created off a ticket or by drift that the backbone
    does not sanction, so a ticket cannot silently override an ADR. To add a new
    sanction, record the home in ADR-0029 AND add it to SANCTIONED_MGMT_HOMES
    before it may host docs."""
    drift = []
    for name in sorted(scan_mgmt_home_names()):
        if name not in SANCTIONED_MGMT_HOMES:
            drift.append(
                f"[HOME-AUTHORITY] management/{name}/ hosts docs but is not a "
                f"sanctioned ADR-0029 home ({len(SANCTIONED_MGMT_HOMES)} sanctioned). "
                f"Add it to ADR-0029 (or fold its content) before it may host docs."
            )
    return drift


def collect_category_homes():
    """Map each management home directory -> its declared category.

    A home is a directory under `management/` that contains an index
    (`README.md` or `index.md`) whose front matter has `document_type: index`
    and a non-empty `category`. The home index is the single source of truth
    for the home's category; nothing is hand-maintained elsewhere.
    """
    homes = {}
    for name in HOME_INDEX_NAMES:
        for idx in sorted(MDDOCS.rglob(name)):
            if "book" in idx.parts or "management" not in idx.parts:
                continue
            fm = parse_frontmatter(idx)
            if fm.get("document_type") == "index" and fm.get("category"):
                homes[idx.parent] = str(fm["category"]).strip()
    return homes


def check_home_category_integrity():
    """Blocking: every doc under a category-declared home must share that category.

    For each `.md` under `management/`, the nearest ancestor directory that is a
    category home defines the expected `category`. A missing or mismatched
    `category` is surfaced (blocking on `--check`) so taxonomy or directory drift
    is caught before it reaches a home.
    """
    homes = collect_category_homes()
    advice = []
    for f in sorted(MDDOCS.rglob("*.md")):
        if "book" in f.parts or "management" not in f.parts:
            continue
        cand = f.parent
        while cand != MDDOCS and cand not in homes and cand.parent != cand:
            cand = cand.parent
        expected = homes.get(cand)
        if expected is None:
            continue
        meta = parse_frontmatter(f)
        got = str(meta.get("category", "")).strip()
        if not got:
            advice.append(
                f"[HOME-CATEGORY] {f.relative_to(MDDOCS)} is under '{cand.name}' "
                f"(category {expected}) but declares no category"
            )
        elif got != expected:
            advice.append(
                f"[HOME-CATEGORY] {f.relative_to(MDDOCS)} category '{got}' does not "
                f"match its home '{cand.name}' (expected {expected})"
            )
    return advice


def check_redirect_contract():
    """Blocking: a `primary: true` doc must not also carry a `redirect`.

    A primary artifact is authoritative and should not defer elsewhere, so a
    `primary: true` + `redirect` pairing is contradictory and typically forms a
    redirect cycle (for example the deferred D7/D8 guardrail runbooks, or the
    circular spec cross-plane pointer). Legitimate `primary: false` pointers are
    allowed regardless of their `document_type` (index, spec, backlog, ...).
    """
    advice = []
    for f in sorted(MDDOCS.rglob("*.md")):
        if "book" in f.parts or is_project_context_path(f):
            continue
        meta = parse_frontmatter(f)
        if not str(meta.get("redirect", "")).strip():
            continue
        primary = str(meta.get("primary", "")).strip().lower()
        dt = str(meta.get("document_type", "")).strip()
        if primary == "true":
            advice.append(
                f"[REDIRECT-CONTRACT] {f.relative_to(MDDOCS)} is primary: true but also "
                f"carries redirect (document_type={dt or '(none)'}); a primary artifact "
                f"should not defer elsewhere"
            )
    return advice


def parse_classification_table():
    """Parse the section 8.1 classification-ID markdown table."""
    table = {}
    try:
        lines = STANDARD.read_text(encoding="utf-8").splitlines()
    except OSError:
        return table
    for line in lines:
        m = CLASS_ROW_RE.match(line)
        if not m:
            continue
        cid, doc_type, domain, path = m.groups()
        table[cid] = {"doc_type": doc_type, "domain": domain, "path": path}
    return table


ADR_ID_RE = re.compile(r"^(ADR|adr)-(\d{4})")
DEF_ADR_RE = re.compile(r"^(ADR-\d{4})$")
SUPERSESSION_LIST_RE = re.compile(r"^\s*-\s+([A-Za-z_]+)\s*:\s*(.*)$")
SUPERSESSION_FIELD_RE = re.compile(r"^\s{2,}([A-Za-z_]+)\s*:\s*(.*)$")


def parse_adr_body_meta(path):
    """Parse an ADR's metadata lines of the form `**Field:** value`."""
    meta = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return meta
    for line in lines[:20]:
        m = re.match(r"^\*\*([A-Za-z /]+):\*\*\s*(.*)$", line.strip())
        if m:
            meta[m.group(1).strip().lower()] = m.group(2).strip()
    return meta


def scan_adr_status():
    """Scan every ADR file (both homes) for its lifecycle status + superseded-by."""
    adrs = {}
    for d in ADR_DIRS:
        if not d.exists():
            continue
        for f in sorted(d.glob("*.md")):
            m = ADR_ID_RE.match(f.name)
            if not m:
                continue
            adr_id = "ADR-" + m.group(2)
            meta = parse_adr_body_meta(f)
            adrs[adr_id] = {
                "status": str(meta.get("status", "")).strip(),
                "supersedes": str(meta.get("supersedes", "")).strip(),
                "superseded_by": str(meta.get("superseded by", "")).strip(),
                "path": f.relative_to(d).as_posix(),
            }
    return adrs


def parse_supersession_ledger():
    """Parse the supersession ledger into a list of entry dicts."""
    entries = []
    try:
        lines = SUPERSESSION_LEDGER.read_text(encoding="utf-8").splitlines()
    except OSError:
        return entries
    cur = None
    for line in lines:
        st = line.strip()
        if not st or st.startswith("#"):
            continue
        m = SUPERSESSION_LIST_RE.match(line)
        if m:
            if cur is not None:
                entries.append(cur)
            cur = {m.group(1): m.group(2).strip().strip("'\"")}
            continue
        m = SUPERSESSION_FIELD_RE.match(line)
        if m and cur is not None:
            cur[m.group(1)] = m.group(2).strip().strip("'\"")
    if cur is not None:
        entries.append(cur)
    return entries


def is_true(value):
    return str(value).strip().lower() in ("true", "yes", "1")


def is_blank(value):
    return str(value).strip().lower() in ("", "-", "null", "none", "n/a")


def fmt_allowed(value):
    return "true" if value is True else "false"


def reconcile_supersession_ledger(adrs):
    """Validate the supersession ledger (ADR-0035) against the ADR files.

    Checks, per entry:
      - `superseded` / `superseding` are well-formed ADR ids (ADR-NNNN).
      - `status`, `disposition`, `date`, `ticket` match the field contract.
      - Bidirectional linkage: the superseding ADR records `Supersedes: <id>` and
        the superseded ADR records `Superseded by: <id>`.
      - Retire consistency: `retired: true` requires a `retired_git_ref` and the
        retired file absent from the tree; `retired: false` requires the file
        present and no `retired_git_ref`.
    Returns a list of drift strings (empty when the ledger is consistent).
    """
    drift = []
    entries = parse_supersession_ledger()
    seen_superseded = set()
    for i, e in enumerate(entries, 1):
        sid = str(e.get("superseded", "")).strip()
        sup = str(e.get("superseding", "")).strip()
        if not DEF_ADR_RE.fullmatch(sid):
            drift.append(f"[LEDGER #{i}] superseded must be ADR-NNNN, got {sid!r}")
            continue
        if not DEF_ADR_RE.fullmatch(sup):
            drift.append(f"[LEDGER #{i}] superseding must be ADR-NNNN, got {sup!r}")
            continue
        if sid in seen_superseded:
            drift.append(f"[LEDGER #{i}] duplicate superseded record for {sid}")
        seen_superseded.add(sid)

        if str(e.get("status", "")).strip().lower() not in ("superseded", "deprecated"):
            drift.append(f"[LEDGER #{i}] {sid} status must be superseded|deprecated (got {e.get('status')!r})")
        if str(e.get("disposition", "")).strip().lower() not in ("superseded", "waived"):
            drift.append(f"[LEDGER #{i}] {sid} disposition must be superseded|waived (got {e.get('disposition')!r})")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(e.get("date", "")).strip()):
            drift.append(f"[LEDGER #{i}] {sid} date must be YYYY-MM-DD (got {e.get('date')!r})")
        if not re.fullmatch(r"AC-\d{4}", str(e.get("ticket", "")).strip()):
            drift.append(f"[LEDGER #{i}] {sid} ticket must be AC-NNNN (got {e.get('ticket')!r})")

        n_meta = adrs.get(sup)
        s_meta = adrs.get(sid)
        if s_meta is None:
            drift.append(f"[LEDGER #{i}] superseded {sid} not found among ADR files")
        if n_meta is None:
            drift.append(f"[LEDGER #{i}] superseding {sup} not found among ADR files")
        if s_meta is None or n_meta is None:
            continue

        # Bidirectional linkage.
        sup_field = str(n_meta.get("supersedes", "")).strip()
        if sid not in sup_field:
            drift.append(f"[LEDGER #{i}] {sup} does not record 'Supersedes: {sid}' (got {sup_field!r})")
        sb_field = str(s_meta.get("superseded_by", "")).strip()
        if sup not in sb_field:
            drift.append(f"[LEDGER #{i}] {sid} does not record 'Superseded by: {sup}' (got {sb_field!r})")

        # Retire consistency (the gate in AGENTICCORE_SPEC.md).
        retired = is_true(e.get("retired"))
        ref = str(e.get("retired_git_ref", "")).strip()
        if retired:
            if is_blank(ref):
                drift.append(f"[LEDGER #{i}] {sid} retired:true but no retired_git_ref")
            if s_meta is not None:
                drift.append(f"[LEDGER #{i}] {sid} retired:true but file still present ({s_meta['path']})")
        else:
            if s_meta is None:
                drift.append(f"[LEDGER #{i}] {sid} retired:false but superseded file not found in tree")
            elif not is_blank(ref):
                drift.append(f"[LEDGER #{i}] {sid} retired:false but retired_git_ref set ({ref!r})")

        # The superseded ADR's own status should reflect the supersession.
        own_status = str(s_meta.get("status", "")).strip().lower()
        if own_status not in ("superseded", "deprecated"):
            drift.append(f"[LEDGER #{i}] {sid} own status should be superseded|deprecated (got {s_meta.get('status')!r})")
    return drift


# Metadata fields every `.meta.yaml` companion must carry (metadata-standard
# sections 3/4). A companion missing any of these is incomplete; the completeness
# check is BLOCKING so a newly-added or lightly-maintained artifact cannot ship
# without a fully-populated authoritative record.
REQUIRED_META_FIELDS = (
    "id", "title", "document_type", "status", "domain", "category",
    "process", "owner",
)


def _meta_related_paths(meta_path):
    """Extract the `related.paths` list from a .meta.yaml.

    parse_meta() only reads top-level `key: value` scalars, so the indented
    `- ` items under `related:` need their own scan. Returns the list of path
    strings (bare, unquoted).
    """
    paths = []
    try:
        lines = meta_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return paths
    in_related = False
    for line in lines:
        st = line.strip()
        if st.startswith("related:"):
            in_related = True
            continue
        if in_related:
            if st.startswith("paths:"):
                continue
            if st.startswith("- "):
                p = st[2:].strip().strip("'\"")
                if p:
                    paths.append(p)
            elif st and not st.startswith(("-", "paths:", "#")):
                # Next top-level key reached - stop collecting.
                in_related = False
    return paths


def check_metadata_completeness():
    """BLOCKING: every `.meta.yaml` companion must be complete and internally
    consistent.

    Enforces three invariants so artifact metadata is maintained as the artifact
    changes (the durable metadata-discipline gate):

      1. all required fields (REQUIRED_META_FIELDS) are present and non-empty;
      2. the referenced executable (path minus `.meta.yaml`) exists; and
      3. every `related.paths` entry resolves to an existing file (external URLs
         are skipped as they are not repo-relative paths).

    Returns a list of drift messages; empty means fully conformant.
    """
    drift = []
    for base_dir, rel_base in ANNOTATION_ROOTS:
        for meta_path in sorted(base_dir.rglob("*.meta.yaml")):
            rel = meta_path.relative_to(rel_base)
            exec_path = str(rel)[: -len(".meta.yaml")]
            meta = parse_meta(meta_path)
            # 1. required fields
            for f in REQUIRED_META_FIELDS:
                if not str(meta.get(f, "")).strip():
                    drift.append(
                        f"[COMPLETENESS] {meta_path.relative_to(REPO)} missing required metadata field '{f}'"
                    )
            # 2. referenced executable exists
            if not (rel_base / exec_path).exists():
                drift.append(
                    f"[COMPLETENESS] {meta_path.relative_to(REPO)} references executable "
                    f"'{exec_path}' which does not exist"
                )
            # 3. related paths resolve
            for p in _meta_related_paths(meta_path):
                if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", p):
                    continue  # external URL - not a repo-relative path
                if not (meta_path.parent / p).resolve().exists():
                    drift.append(
                        f"[COMPLETENESS] {meta_path.relative_to(REPO)} related path '{p}' does not resolve"
                    )
    return drift


def check_runtime_context():
    """BLOCKING boundary control (ADR-0043): enforce the runtime-context contract
    on every tooling artifact under `mddocs/management/tooling/`.

    An adoption-surface artifact that runs in an adopting project must declare
    `runtime_context: adopter` with a non-empty `adopter_verify` contract, so it
    cannot be judged unverifiable and rejected merely because the packaging-free
    framework repo lacks the consuming project's `pyproject.toml` + generated
    lockfiles. This is the machine check behind the rule that a guardrail may
    never be the basis for removing a legitimate adopter-facing artifact.

    Returns a list of drift messages; empty means fully conformant.
    """
    drift = []
    allowed = {"framework", "adopter"}
    for meta_path in sorted(TOOLING_DIR.rglob("*.meta.yaml")):
        meta = parse_meta(meta_path)
        rc = str(meta.get("runtime_context", "")).strip()
        if not rc:
            drift.append(
                f"[RUNTIME-CONTEXT] {meta_path.relative_to(REPO)} missing required "
                f"'runtime_context' (framework|adopter) - adopters' tooling must be "
                f"classified so it is not rejected for in-repo unverifiability"
            )
            continue
        if rc not in allowed:
            drift.append(
                f"[RUNTIME-CONTEXT] {meta_path.relative_to(REPO)} runtime_context "
                f"'{rc}' is not in the governed set (framework|adopter)"
            )
            continue
        if rc == "adopter":
            if to_bool(meta.get("allowed_in_adopter_repos")) is not True:
                drift.append(
                    f"[RUNTIME-CONTEXT] {meta_path.relative_to(REPO)} runtime_context=adopter "
                    f"but allowed_in_adopter_repos is not true"
                )
            if not str(meta.get("adopter_verify", "")).strip():
                drift.append(
                    f"[RUNTIME-CONTEXT] {meta_path.relative_to(REPO)} runtime_context=adopter "
                    f"but no non-empty 'adopter_verify' contract (how it is validated in "
                    f"the adopting project)"
                )
    return drift


def main():
    check_only = "--check" in sys.argv[1:]
    sh_canonical = scan_canonical()
    sh_table = parse_registry_table()
    sh_docs = scan_sh_script_docs()
    cls_canonical = scan_classification_ids()
    cls_table = parse_classification_table()
    adrs = scan_adr_status()
    ledger_entries = parse_supersession_ledger()
    vocab = parse_vocabulary_table()
    doc_types = scan_document_types()

    drift = []
    advice = []

    # --- SH (executable) reconciliation ---
    for sh_id in sorted(sh_canonical):
        row = sh_canonical[sh_id]
        if sh_id not in sh_table:
            drift.append(
                f"[MISSING IN SECTION 8] {sh_id} `{row['exec']}` annotated but absent from the registry"
            )
            continue
        t = sh_table[sh_id]
        for field, disp in [
            ("exec", "Executable"),
            ("class", "Class"),
            ("owner", "Owner"),
            ("allowed", "allowed_in_adopter_repos"),
            ("enforces", "enforces"),
        ]:
            if row[field] != t[field]:
                drift.append(
                    f"[MISMATCH] {sh_id} {disp}: canonical={row[field]!r} vs registry={t[field]!r}"
                )
    for sh_id in sorted(sh_table):
        if sh_id not in sh_canonical:
            drift.append(
                f"[ORPHAN IN SECTION 8] {sh_id} `{sh_table[sh_id]['exec']}` in the table but no .meta.yaml"
            )

    # --- SH script-doc sidecar reconciliation (AC-0014 W3) ---
    # Each SH script-doc's `allowed_in_adopter_repos` must match the
    # authoritative `.meta.yaml` for the same SH id, so a reclassification
    # cannot leave the shipped doc sidecar stale in the opposite direction.
    for sh_id in sorted(sh_docs):
        d = sh_docs[sh_id]
        if sh_id not in sh_canonical:
            drift.append(
                f"[ORPHAN DOC] {sh_id} script-doc `{d['path']}` but no matching .meta.yaml"
            )
            continue
        canon = sh_canonical[sh_id]["allowed"]
        if canon != d["allowed"]:
            drift.append(
                f"[MISMATCH] {sh_id} script-doc allowed_in_adopter_repos: doc={d['allowed']!r} "
                f"vs .meta.yaml={canon!r} (`{d['path']}`)"
            )

    # --- Classification ID (SDX/REF/STD/SEED) reconciliation ---
    for cid in sorted(cls_canonical):
        row = cls_canonical[cid]
        if cid not in cls_table:
            drift.append(
                f"[MISSING IN SECTION 8.1] {cid} `{row['path']}` annotated but absent from the classification registry"
            )
            continue
        t = cls_table[cid]
        for field, disp in [
            ("doc_type", "document_type"),
            ("domain", "domain"),
            ("path", "Path"),
        ]:
            if row[field] != t[field]:
                drift.append(
                    f"[MISMATCH] {cid} {disp}: canonical={row[field]!r} vs registry={t[field]!r}"
                )
    for cid in sorted(cls_table):
        if cid not in cls_canonical:
            drift.append(
                f"[ORPHAN IN SECTION 8.1] {cid} `{cls_table[cid]['path']}` in the registry but no matching frontmatter"
            )

    # --- document_type vocabulary conformance (blocking) ---
    # Any PRESENT `.md` / `.meta.yaml` document_type must be a member of the
    # governed vocabulary in metadata-standard section 5 (single source of truth).
    # Docs without a document_type (legacy ADRs, reference.architecture, ...) are
    # not flagged here; this guard catches invalid/typo values, not missing ones.
    for path, dt in doc_types:
        if dt and dt not in vocab:
            drift.append(
                f"[DOCUMENT_TYPE] {path} uses document_type '{dt}' which is not in the "
                f"section 5 governed vocabulary (+{len(vocab)} allowed)"
            )

    # --- category vocabulary conformance (blocking) ---
    # Any PRESENT `.md` / `.meta.yaml` `category` must be a member of the
    # sanctioned CATEGORY_VOCAB (metadata-standard section 2). This is the
    # taxonomy self-policing gate: a new home or a typo'd category cannot fall
    # outside the backbone without a blocking drift.
    drift.extend(check_category_vocab())

    # --- Home / category integrity (blocking) ---
    drift.extend(check_home_category_integrity())
    drift.extend(check_mgmt_homes_authorized())

    # --- Redirect-stub contract (blocking) ---
    drift.extend(check_redirect_contract())

    # --- Supersession ledger reconciliation (ADR-0035) ---
    drift.extend(reconcile_supersession_ledger(adrs))

    # --- Metadata completeness (blocking) ---
    # Every .meta.yaml companion must carry all required fields, reference an
    # existing executable, and have resolvable `related.paths`. This is the
    # durable gate that keeps artifact metadata maintained as artifacts change.
    drift.extend(check_metadata_completeness())

    # --- Runtime-context boundary control (blocking, ADR-0043) ---
    # Every tooling artifact must declare `runtime_context`; an adopter-facing
    # artifact must carry an `adopter_verify` contract so it cannot be rejected
    # for being unverifiable in the packaging-free framework repo (the guardrail
    # must never be the basis for removing a legitimate adopter-facing artifact).
    drift.extend(check_runtime_context())

    # ---- report ----
    print("== Metadata Registry Reconcile ==")
    print(f"Scanned {len(sh_canonical)} .meta.yaml SH companion(s) under mddocs/scripts/ + mddocs/management/tooling/")
    print(f"Scanned {len(sh_docs)} SH script-doc sidecar(s) under mddocs/scripts/")
    print(f"Scanned {len(cls_canonical)} classification ID(s) (SDX/REF/STD/SEED) in mddocs/ frontmatter")
    print(f"Scanned {len(adrs)} ADR(s); supersession ledger: {len(ledger_entries)} entry/entries")
    print(f"Registry rows: SH section 8 = {len(sh_table)}; classification section 8.1 = {len(cls_table)}")
    print()
    print("Canonical SH registry (from .meta.yaml, authoritative):")
    print("| ID | Executable | Class | Owner | allowed_in_adopter_repos | enforces |")
    print("|---|---|---|---|---|---|")
    for sh_id in sorted(sh_canonical):
        r = sh_canonical[sh_id]
        print(
            f"| {sh_id} | `{r['exec']}` | {r['class']} | {r['owner']} | "
            f"{fmt_allowed(r['allowed'])} | {r['enforces'] or '-'} |"
        )
    print()
    print("Canonical classification-ID registry (from frontmatter, authoritative):")
    print("| Classification ID | document_type | domain | Path |")
    print("|---|---|---|---|")
    for cid in sorted(cls_canonical):
        r = cls_canonical[cid]
        print(f"| {cid} | {r['doc_type']} | {r['domain']} | `{r['path']}` |")
    print(f"Document_type vocabulary: {len(vocab)} governed value(s); scanned {len(doc_types)} artifact(s)")
    print()

    if advice:
        print(f"Advisory notes ({len(advice)} non-blocking item(s)):")
        for item in sorted(advice):
            print("  " + item)
        print()

    if drift:
        print(f"Drift detected ({len(drift)} item(s)):")
        for item in sorted(drift):
            print("  " + item)
        if check_only:
            print("\nVerdict: DRIFT - exiting 1")
            return 1
        print("\nVerdict: DRIFT - update the registry table or the artifact metadata to reconcile.")
        return 0

    if advice:
        print(f"Verdict: CLEAN - registry tables (sections 8 + 8.1) match the artifact metadata. "
              f"{len(advice)} advisory note(s) surfaced (non-blocking).")
    else:
        print("Verdict: CLEAN - registry tables (sections 8 + 8.1) match the artifact metadata.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
