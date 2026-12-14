#!/usr/bin/env python3
"""
Migrate project contexts from a prior harness into the projects plane.

At a fresh adoption (export-framework.sh Flow A), carry the prior harness's
`projects/<context>/` documentation into this harness's `projects/` plane
(ADR-0029 Q5) and rewire the navigation so the taxonomy is followed.

This is a documentation-plane operation (the "Adopt a Project Context" runbook):
it moves **harness-owned documentation about** a context. It never copies
customer work product (ADR-0006 / ADR-0042), which stays in the customer's own
repo. Boundary classification is a HIL decision; this script does the
deterministic mechanics and is fail-closed on bad input.

Two modes:

* `adopt` (default) - the fresh-adoption flow. Copies each whole
  `projects/<context>/` into `mddocs/projects/` and rewires the registry + nav.
* `recover` - an **additive recovery** flow for an already-populated adopter
  release. It copies missing files **inside** an already-existing project
  context, per file, and records a machine-checked **disposition contract** for
  every source path so genuine policy boundaries escalate to the HIL (ADR-0043
  D5) instead of being guessed and refused at a category level.

Per adopted context the `adopt` flow:
  1. Copies `projects/<context>/` into `mddocs/projects/` (idempotent).
  2. Repairs `<context>/index.md` front-matter to the ADR-0031 contract
     (schema_version, id: CTX-<slug>, kind: context, title, purpose, status).
  3. Registers the context in `projects/index.md` -> "Current contexts".
  4. Wires it into the Projects Plane node of `nav.yaml` and regenerates
     `SUMMARY.md` (via generate-summary.py, SH-0054).
  5. Verifies links across the migrated set.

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

Usage:
  python3 mddocs/scripts/migrate-projects.py --source <dir> [--yes]
  python3 mddocs/scripts/migrate-projects.py --source <dir> --mode recover \
      [--source-rev <rev>] [--target-rev <rev>] \
      [--exclude <glob>] [--hold <glob>] [--approve <path>] [--accept-dest <path>] \
      [--report <path>] [--yes]
  python3 mddocs/scripts/migrate-projects.py --source <dir> --mode recover \
      --certify-bundle [--assurance-verification <v>] [--certified-by <who>] \
      [--security-scan <s>] [--review-ref <ref>] [--provenance-ticket <AC-XXXX>] --yes

  --source <dir>   Prior harness root or its `projects/` directory.
  --mode <m>       adopt (default) | recover.
  --yes            Apply the changes. Without it, this is a dry run.
  --source-rev     Pin the source revision (default: git HEAD in the source, else
                   "unversioned"). In `recover` mode.
  --target-rev     Pin the target revision (default: git HEAD of this repo).
                   In `recover` mode.
  --exclude <glob> Exclude a source path from the approved scope (may repeat).
  --hold <glob>    Hold a source path for pending inspection (may repeat).
  --approve <p>    Accept a held / differing path so its source is copied (may repeat).
  --accept-dest <p> Accept a differing destination as authoritative (may repeat).
  --report <path>  Write a recovery report (markdown) to a file.
  --certify-bundle Hybrid backfill (ADR-0044 D4): write the per-path assurance
                   manifest + stamp the assurance block on the destination bundle.
  --assurance-verification / --certified-by / --security-scan / --review-ref /
  --provenance-ticket  The assurance values used by --certify-bundle.

Exit codes: 0 ok; 1 error / unresolved.

Assurance (ADR-0044): a source path is a **trusted bundle** (moved as-is, no
re-adjudication) only when its context index.md carries an `assurance` block with
`verification: verified|reviewed` and a `reviewed_by` of `docs-reviewer` /
`security-reviewer` / `HIL`, AND the path's sha256 matches the context's
`assurance.manifest.yaml`. Otherwise it is verify-before-trust (surfaced to the
HIL). A content change invalidates the certification.
"""

import argparse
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


def parse_frontmatter(text):
    m = re.match(r"\A---\n(.*?)\n---\n?(.*)\Z", text, re.S)
    if not m:
        return {}, text
    try:
        return yaml.safe_load(m.group(1)) or {}, m.group(2)
    except yaml.YAMLError:
        return {}, m.group(2)


def slug_id(name):
    return "CTX-" + re.sub(r"[^A-Za-z0-9]+", "-", name).strip("-").upper()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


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


# ---------------------------------------------------------------------------
# adopt (fresh-adoption) flow - unchanged behaviour
# ---------------------------------------------------------------------------

def ensure_context_index(path, id_ctx):
    """Repair a context index.md to the ADR-0031 contract. Returns (changed, notes)."""
    if not os.path.isfile(path):
        die(f"context index missing: {path}")
    raw = open(path, encoding="utf-8").read()
    fm, body = parse_frontmatter(raw)
    notes = []
    fm.setdefault("schema_version", "1.0")
    if str(fm.get("id", "")).upper() != id_ctx:
        fm["id"] = id_ctx
        notes.append("id")
    fm.setdefault("kind", "context")
    fm.setdefault("title", re.sub(r"[-_]+", " ", id_ctx[4:]).title())
    fm.setdefault("purpose", "project-context")
    fm.setdefault("status", "active")
    if fm["status"] not in ("active", "retired"):
        notes.append("status")
    new = "---\n" + yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip() + "\n---\n\n" + body.lstrip("\n")
    return (new != raw), notes, new


def update_projects_index(contexts, apply):
    text = open(PROJECTS_INDEX, encoding="utf-8").read()
    rows = [f"| {c['id']} | {c['title']} | {c['purpose']} | {c['status']} |" for c in sorted(contexts, key=lambda c: c["id"])]
    table = "## Current contexts\n\n| CTX | Context | Purpose | Status |\n|---|---|---|---|\n" + "\n".join(rows) + "\n" if rows \
        else "## Current contexts\n\n_None yet._ The first `projects/<slug>/` directory is created when the first\nadopted context is live (ADR-0029 Q5).\n"
    start = text.find("## Current contexts")
    if start == -1:
        die("projects/index.md has no '## Current contexts' section")
    end = text.find("\n## ", start + 2)
    end = len(text) if end == -1 else end + 1
    new_text = text[:start] + table + text[end:]
    if new_text != text:
        if apply:
            open(PROJECTS_INDEX, "w", encoding="utf-8").write(new_text)
        return f"[registry] 'Current contexts' -> {len(rows)} context(s)"
    return "[registry] no change"


def update_nav(contexts, apply):
    lines = open(NAV_YAML, encoding="utf-8").read().splitlines()
    idx = next((i for i, ln in enumerate(lines) if ln.strip() == "- path: projects/index.md"), None)
    if idx is None:
        die("nav.yaml has no Projects Plane node")
    title_idx = next((i for i in range(idx, idx + 5) if lines[i].strip() == "title: Projects Plane"), None)
    if title_idx is None:
        die("nav.yaml Projects Plane node has no title line")
    # find + remove an existing children block
    j = title_idx + 1
    while j < len(lines) and lines[j].strip() == "":
        j += 1
    if j < len(lines) and lines[j].strip() == "children:":
        k = j + 1
        while k < len(lines) and lines[k].startswith("  - path:"):
            k += 1
        removed = [lines[j:k]]
        lines = lines[:title_idx + 1] + lines[k:]
    block = ["  children:"]
    for c in sorted(contexts, key=lambda c: c["id"]):
        block += [f"  - path: projects/{c['name']}/index.md", f"    title: {c['title']}"]
    new_lines = lines[:title_idx + 1] + block + lines[title_idx + 1:]
    new_text = "\n".join(new_lines) + "\n"
    if new_text != "\n".join(lines) + "\n":
        if apply:
            open(NAV_YAML, "w", encoding="utf-8").write(new_text)
        return f"[nav] wired {len(contexts)} context(s) into Projects Plane"
    return "[nav] no change"


def verify_links(contexts):
    """Fail-closed relative-link check across the migrated source contexts."""
    bad = []
    for c in contexts:
        base = c["dir"]
        if not os.path.isdir(base):
            continue
        for root, _dirs, files in os.walk(base):
            for fn in files:
                if not fn.endswith(".md"):
                    continue
                p = os.path.join(root, fn)
                for m in re.finditer(r"\]\(([^)#]+)(?:#[^)]*)?\)", open(p, encoding="utf-8", errors="replace").read()):
                    target = m.group(1)
                    if not target or target.startswith(("http://", "https://", "mailto:")):
                        continue
                    resolved = os.path.normpath(os.path.join(os.path.dirname(p), target))
                    if not os.path.exists(resolved):
                        bad.append(f"{os.path.relpath(p, REPO_ROOT)} -> {target}")
    if bad:
        die("unresolvable link(s) in migrated set:\n  " + "\n  ".join(sorted(set(bad))))
    return "[links] migrated-context links OK"


def regenerate(apply):
    if apply:
        subprocess.run([sys.executable, GENERATE_SUMMARY], check=True)
    return "[nav] SUMMARY.md regenerated via generate-summary.py"


def run_adopt(args):
    """The original fresh-adoption flow, unchanged for existing callers."""
    apply = args.yes
    src = args.source
    if os.path.basename(src) == "projects":
        src_projects = src
    elif os.path.isdir(os.path.join(src, "projects")):
        src_projects = os.path.join(src, "projects")
    else:
        die(f"--source is not a projects/ dir or a repo root with one: {src}")

    contexts = []
    for name in sorted(os.listdir(src_projects)):
        d = os.path.join(src_projects, name)
        idx = os.path.join(d, "index.md")
        if os.path.isdir(d) and os.path.isfile(idx):
            contexts.append({"name": name, "id": slug_id(name), "dir": d,
                             "title": re.sub(r"[-_]+", " ", name).title(),
                             "purpose": "project-context", "status": "active"})
    if not contexts:
        die(f"no project contexts found under {src_projects}")

    if not apply:
        print(f"migrate-projects: DRY-RUN - {len(contexts)} context(s); pass --yes to apply")

    for c in contexts:
        dest_dir = os.path.join(PROJECTS, c["name"])
        if os.path.isdir(dest_dir):
            print(f"[existing] {c['id']} already present; not overwritten")
        else:
            print(f"[copy] {c['id']} -> {os.path.relpath(dest_dir, REPO_ROOT)}")
            if apply:
                shutil.copytree(c["dir"], dest_dir)
        idx_path = os.path.join(dest_dir if os.path.isdir(dest_dir) else c["dir"], "index.md")
        changed, notes, _ = ensure_context_index(idx_path, c["id"])
        if changed:
            print(f"[repair] {c['id']} index.md" + (f" ({', '.join(notes)})" if notes else ""))
            if apply:
                with open(idx_path, "w", encoding="utf-8") as f:
                    f.write(_)

    print(update_projects_index(contexts, apply))
    print(update_nav(contexts, apply))
    print(verify_links(contexts))
    print(regenerate(apply))
    if apply:
        print("migrate-projects: OK")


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
                if fn in IGNORE_NAMES:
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
                if fn in IGNORE_NAMES or fn == ASSURANCE_MANIFEST:
                    continue
                p = os.path.join(root, fn)
                rel = os.path.relpath(p, ctx_dest).replace(os.sep, "/")
                digests[rel] = sha256_file(p)
        manifest = {
            "context": ctx["id"],
            "generated": "",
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
                for m in re.finditer(r"\]\(([^)#]+)(?:#[^)]*)?\)", text):
                    target = m.group(1).strip()
                    if not target or target.startswith(("http://", "https://", "mailto:", "#")):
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
    src = args.source
    if os.path.basename(src) == "projects":
        src_projects = src
    elif os.path.isdir(os.path.join(src, "projects")):
        src_projects = os.path.join(src, "projects")
    else:
        die(f"--source is not a projects/ dir or a repo root with one: {src}")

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
    ap.add_argument("--source", required=True, help="prior harness root or its projects/ dir")
    ap.add_argument("--mode", choices=("adopt", "recover"), default="adopt",
                    help="adopt (fresh, default) | recover (additive)")
    ap.add_argument("--yes", action="store_true", help="apply changes (default is dry run)")
    ap.add_argument("--source-rev", default=None, help="pin the source revision (recover mode)")
    ap.add_argument("--target-rev", default=None, help="pin the target revision (recover mode)")
    ap.add_argument("--exclude", action="append", default=[], help="exclude a source path glob (recover mode)")
    ap.add_argument("--hold", action="append", default=[], help="hold a source path glob for inspection (recover mode)")
    ap.add_argument("--approve", action="append", default=[], help="accept a held/differing source path (recover mode)")
    ap.add_argument("--accept-dest", action="append", default=[], help="accept a differing destination (recover mode)")
    ap.add_argument("--report", default=None, help="write the recovery report to a file (recover mode)")
    ap.add_argument("--certify-bundle", action="store_true", help="certify the destination bundle(s) (ADR-0044 D4; recover mode)")
    ap.add_argument("--assurance-verification", default="verified", help="certification verification value (default verified)")
    ap.add_argument("--certified-by", default="HIL", help="certifier (docs-reviewer|security-reviewer|HIL; default HIL)")
    ap.add_argument("--security-scan", default="clean", help="security_scan value (clean|scoped|not-scanned; default clean)")
    ap.add_argument("--review-ref", default="manual-certify", help="review_ref for the certification (default manual-certify)")
    ap.add_argument("--provenance-ticket", default="", help="provenance_ticket (AC-XXXX) for the certification")
    args = ap.parse_args()

    if args.mode == "recover":
        run_recover(args)
    else:
        run_adopt(args)


if __name__ == "__main__":
    main()
