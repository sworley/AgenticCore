"""Regression tests for migrate-projects.py.

Coverage:
  * `AdoptTests` (AC-0037) - current/legacy source resolution, coverage preflight,
    minimal/stable frontmatter repair, startup/metadata/link/anchor/em-dash/
    privacy/secret/nav/assurance preflight gates, destination merge and project
    sub-page nav/SUMMARY merge, read-only source/overlap guard, recover exit code,
    certify-bundle timestamp.
  * `RecoverTests` (AC-0028) - additive recovery disposition contract and the
    scenario set called out in the field report
    (project-migration-recovery-improvement.md, archived at tag
    archive/fix-friction-on-project-upgrades) and ticket AC-0028:

  1. an existing project context with a missing binary - recovered + hash-verified;
  2. two differently-edited editions of a deck - held, never clobbered;
  3. newer same-path destination text - destination kept authoritative;
  4. a legacy registry link that resolves while its target asset is absent;
  5. a held item that later passes targeted review (--hold -> --approve);
  6. an excluded nested repository.

The recover flow is a documentation-plane operation; these tests monkeypatch the
module's `PROJECTS` constant to a throwaway directory so nothing touches the
repo's real `mddocs/projects/` plane.
"""

import contextlib
import hashlib
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace

import yaml

from _path import REPO_ROOT  # noqa: F401  (ensures repo root importable)


def _load_module():
    spec = importlib.util.spec_from_file_location(
        "migrate_projects", os.path.join(REPO_ROOT, "mddocs", "scripts", "migrate-projects.py")
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MP = _load_module()


def _write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    mode = "wb" if isinstance(content, bytes) else "w"
    with open(path, mode) as f:
        f.write(content)


def _git(path, *args):
    env = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null")
    subprocess.run(
        ["git", "-C", path, "-c", "user.name=t", "-c", "user.email=t@t",
         "-c", "commit.gpgsign=false", *args],
        check=True, capture_output=True, env=env,
    )


def _init_git(path):
    _git(path, "init", "-q")


INDEX = (
    "---\n"
    "schema_version: \"1.0\"\n"
    "id: CTX-acme\n"
    "kind: context\n"
    "title: Acme Project\n"
    "purpose: customer-engineering\n"
    "status: active\n"
    "---\n\n"
    "# Acme Project\n"
)


def _make_source(base, ctx="acme", files=None, nested_repo=None):
    """Create a source harness root with a single project context. Returns the
    source root (which contains `projects/<ctx>/`)."""
    src = os.path.join(base, "src")
    cdir = os.path.join(src, "projects", ctx)
    _write(os.path.join(cdir, "index.md"), INDEX)
    for rel, content in (files or {}).items():
        _write(os.path.join(cdir, rel), content)
    if nested_repo:
        nrdir = os.path.join(cdir, nested_repo)
        os.makedirs(nrdir, exist_ok=True)
        _write(os.path.join(nrdir, "customer-file.md"), "customer\n")
        _init_git(nrdir)
        _git(nrdir, "add", "-A")
        _git(nrdir, "commit", "-q", "-m", "init")
    _init_git(src)
    _git(src, "add", "-A")
    _git(src, "commit", "-q", "-m", "init")
    return src


def _make_dest(base, ctx="acme", index=True, files=None):
    """Create a destination projects plane with an (optionally) existing context."""
    dest = os.path.join(base, "dest")
    cdir = os.path.join(dest, ctx)
    if index:
        _write(os.path.join(cdir, "index.md"), INDEX)
    for rel, content in (files or {}).items():
        _write(os.path.join(cdir, rel), content)
    return dest


def _index_with_assurance(verification="verified", reviewed_by="HIL"):
    fm = {"schema_version": "1.0", "id": "CTX-ACME", "kind": "context",
          "title": "Acme Project", "purpose": "customer-engineering",
          "status": "active",
          "assurance": {"verification": verification, "reviewed_by": reviewed_by,
                        "review_ref": "review-ledger/x", "security_scan": "clean"}}
    return ("---\n" + yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip()
            + "\n---\n\n# Acme Project\n")


def _certified_source(base, ctx="acme", files=None, verification="verified", reviewed_by="HIL"):
    """Create a source harness root whose context carries an assurance block and a
    per-path manifest. `files` maps context-relative path -> str/bytes content."""
    src = os.path.join(base, "src")
    cdir = os.path.join(src, "projects", ctx)
    os.makedirs(cdir, exist_ok=True)
    content = {"index.md": _index_with_assurance(verification, reviewed_by)}
    for rel, data in (files or {}).items():
        _write(os.path.join(cdir, rel), data)
        content[rel] = data
    _write(os.path.join(cdir, "index.md"), content["index.md"])
    digests = {}
    for rel, data in content.items():
        raw = data.encode() if isinstance(data, str) else data
        digests[rel] = hashlib.sha256(raw).hexdigest()
    manifest = {"context": "CTX-ACME", "verification": verification,
                "reviewed_by": reviewed_by, "review_ref": "review-ledger/x",
                "security_scan": "clean", "sha256": digests}
    _write(os.path.join(cdir, "assurance.manifest.yaml"), yaml.safe_dump(manifest, sort_keys=False))
    _init_git(src)
    _git(src, "add", "-A")
    _git(src, "commit", "-q", "-m", "init")
    return src


def _args(source, yes=False, exclude=None, hold=None, approve=None,
          accept_dest=None, report=None, source_rev=None, target_rev=None,
          certify_bundle=False, assurance_verification="verified",
          certified_by="HIL", security_scan="clean", review_ref="manual-certify",
          provenance_ticket=""):
    return SimpleNamespace(
        source=source, yes=yes, mode="recover",
        source_rev=source_rev, target_rev=target_rev,
        exclude=exclude or [], hold=hold or [],
        approve=approve or [], accept_dest=accept_dest or [],
        report=report,
        certify_bundle=certify_bundle,
        assurance_verification=assurance_verification,
        certified_by=certified_by, security_scan=security_scan,
        review_ref=review_ref, provenance_ticket=provenance_ticket,
    )


def _run(source, dest, **kw):
    """Run the recover flow with the module's PROJECTS pointed at a throwaway dest."""
    MP.PROJECTS = dest
    args = _args(source, **kw)
    with contextlib.redirect_stdout(io.StringIO()):
        return MP.run_recover(args)


def _sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class RecoverTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="mp-ac0028-")
        self.addCleanup(self._tmp.cleanup)
        self.base = self._tmp.name

    def test_existing_project_missing_binary_copied_with_hash_verify(self):
        src = _make_source(self.base, files={"artifacts/tool.bin": b"\x00BINDATA\x01"})
        dest = _make_dest(self.base)  # existing context, missing the binary
        res = _run(src, dest, yes=True)
        entry = next(e for e in res["entries"] if e["rel"].endswith("tool.bin"))
        self.assertEqual(entry["disposition"], "verified copy")
        self.assertEqual(res["copied"], 1)  # index identical (already present); only the binary copies
        self.assertEqual(_sha(os.path.join(dest, "acme", "artifacts", "tool.bin")),
                         _sha(os.path.join(src, "projects", "acme", "artifacts", "tool.bin")))

    def test_two_differently_edited_deck_editions_held(self):
        src = _make_source(self.base, files={"assets/deck.pptx": b"DECK-SOURCE-v2"})
        dest = _make_dest(self.base, files={"assets/deck.pptx": b"DECK-DEST-v1"})
        res = _run(src, dest, yes=True)
        entry = next(e for e in res["entries"] if e["rel"].endswith("deck.pptx"))
        self.assertEqual(entry["disposition"], "HIL decision required")
        self.assertFalse(res["complete"])
        # The differing destination edition is never clobbered by default.
        self.assertEqual(_sha(os.path.join(dest, "acme", "assets", "deck.pptx")),
                         hashlib.sha256(b"DECK-DEST-v1").hexdigest())

    def test_newer_same_path_destination_text_kept(self):
        src = _make_source(self.base, files={"docs/guide.md": "# guide (older source)\n"})
        dest = _make_dest(self.base, files={"docs/guide.md": "# guide (newer destination)\n"})
        res = _run(src, dest, yes=True)
        entry = next(e for e in res["entries"] if e["rel"].endswith("docs/guide.md"))
        self.assertEqual(entry["disposition"], "HIL decision required")
        # Destination is authoritative -> retained.
        with open(os.path.join(dest, "acme", "docs", "guide.md")) as f:
            self.assertIn("newer destination", f.read())
        # --accept-dest resolves the hold so the recovery can complete.
        res2 = _run(src, dest, yes=True, accept_dest=["acme/docs/guide.md"])
        entry2 = next(e for e in res2["entries"] if e["rel"].endswith("docs/guide.md"))
        self.assertEqual(entry2["disposition"], "already present")

    def test_legacy_registry_link_asset_absent_flagged(self):
        src = _make_source(self.base, files={"assets/tool.bin": b"BIN"})
        # Legacy doc exists at the destination and references an absent asset.
        dest = _make_dest(self.base, files={
            "references/registry.md": "[download](../assets/tool.bin)\n",
        })
        res = _run(src, dest, yes=False)  # dry-run: asset not yet recovered
        self.assertEqual(len(res["assets"]), 1)
        self.assertEqual(res["assets"][0]["rel"], "acme/assets/tool.bin")
        self.assertTrue(res["assets"][0]["at_source"])
        # Recovering the asset clears the referenced-asset finding.
        res2 = _run(src, dest, yes=True)
        self.assertEqual(len(res2["assets"]), 0)
        self.assertTrue(os.path.exists(os.path.join(dest, "acme", "assets", "tool.bin")))

    def test_held_item_later_passes_targeted_review(self):
        src = _make_source(self.base, files={"artifacts/tool.bin": b"BIN"})
        dest = _make_dest(self.base)
        held = _run(src, dest, yes=False, hold=["acme/artifacts/tool.bin"])
        held_entry = next(e for e in held["entries"] if e["rel"].endswith("tool.bin"))
        self.assertEqual(held_entry["disposition"], "pending inspection")
        self.assertFalse(held["complete"])
        # Targeted review clears it: --approve overrides --hold and copies it.
        res = _run(src, dest, yes=True, hold=["acme/artifacts/tool.bin"],
                   approve=["acme/artifacts/tool.bin"])
        entry = next(e for e in res["entries"] if e["rel"].endswith("tool.bin"))
        self.assertEqual(entry["disposition"], "verified copy")
        self.assertTrue(os.path.exists(os.path.join(dest, "acme", "artifacts", "tool.bin")))

    def test_excluded_nested_repository(self):
        src = _make_source(self.base, nested_repo="customer-nested")
        dest = _make_dest(self.base)
        res = _run(src, dest, yes=True)
        dirs = [e for e in res["entries"] if e["is_dir"]]
        self.assertEqual(len(dirs), 1)
        self.assertEqual(dirs[0]["rel"], "acme/customer-nested")
        self.assertEqual(dirs[0]["disposition"], "explicitly excluded")
        self.assertIn("ADR-0006", dirs[0]["rule"])
        # The nested repo content is not copied into the harness plane.
        self.assertFalse(os.path.exists(os.path.join(dest, "acme", "customer-nested", "customer-file.md")))

    def test_tracked_and_local_only_reported_separately(self):
        # Add a source file that is intentionally not tracked by git.
        src_root = os.path.join(self.base, "src")
        os.makedirs(src_root, exist_ok=True)
        _init_git(src_root)
        src_ctx = os.path.join(src_root, "projects", "acme")
        os.makedirs(src_ctx, exist_ok=True)
        _write(os.path.join(src_ctx, "index.md"), INDEX)
        _write(os.path.join(src_ctx, "tracked.md"), "tracked\n")
        _write(os.path.join(src_ctx, "untracked.md"), "untracked\n")
        _git(src_root, "add", "projects/acme/index.md", "projects/acme/tracked.md")
        _git(src_root, "commit", "-q", "-m", "init")
        dest = _make_dest(self.base)
        res = _run(src_root, dest, yes=False)
        by_rel = {e["rel"].replace(os.sep, "/"): e for e in res["entries"]}
        self.assertTrue(by_rel["acme/tracked.md"]["tracked"])
        self.assertTrue(by_rel["acme/untracked.md"]["tracked"] is False)

    def test_complete_recovery_reserved_for_fully_resolved_scope(self):
        src = _make_source(self.base, files={"docs/guide.md": "# source text\n"})
        dest = _make_dest(self.base, files={"docs/guide.md": "# newer destination\n"})
        res = _run(src, dest, yes=False)
        self.assertFalse(res["complete"])
        resolved = _run(src, dest, yes=False, accept_dest=["acme/docs/guide.md"])
        self.assertTrue(resolved["complete"])

    def test_independent_approved_items_proceed_while_others_held(self):
        src = _make_source(self.base, files={
            "artifacts/tool.bin": b"BIN",
            "docs/report.md": "# report\n",
        })
        dest = _make_dest(self.base)
        res = _run(src, dest, yes=True, hold=["acme/artifacts/tool.bin"])
        held = next(e for e in res["entries"] if e["rel"].endswith("tool.bin"))
        copied = next(e for e in res["entries"] if e["rel"].endswith("docs/report.md"))
        self.assertEqual(held["disposition"], "pending inspection")
        self.assertEqual(copied["disposition"], "verified copy")
        # The held item is not copied, but the independent approved item is.
        self.assertFalse(os.path.exists(os.path.join(dest, "acme", "artifacts", "tool.bin")))
        self.assertTrue(os.path.exists(os.path.join(dest, "acme", "docs", "report.md")))

    def test_report_keeps_policy_scope_coverage_merge_distinguishable(self):
        src = _make_source(self.base, files={"docs/guide.md": "# guide (source)\n"})
        dest = _make_dest(self.base, files={"docs/guide.md": "# guide (destination)\n"})
        res = _run(src, dest, yes=False, report=os.path.join(self.base, "recovery.md"))
        for section in ("## Policy intake", "## Scope approval",
                        "## Content coverage", "## Merge approval"):
            self.assertIn(section, res["report"])
        # A held item carries the full per-path evidence.
        entry = next(e for e in res["entries"] if e["rel"].endswith("docs/guide.md"))
        self.assertEqual(entry["disposition"], "HIL decision required")
        self.assertTrue(entry["source_rev"])
        self.assertTrue(entry["reason"])
        self.assertTrue(entry["rule"])
        self.assertTrue(entry["owner"])
        self.assertTrue(entry["way_forward"])

    # --- Assurance / certification trust path (ADR-0044) ---------------------

    def test_certified_unchanged_bundle_trusted(self):
        src = _certified_source(self.base, files={"assets/tool.bin": b"BIN-CERTIFIED"})
        dest = _make_dest(self.base)
        res = _run(src, dest, yes=True)
        entry = next(e for e in res["entries"] if e["rel"].endswith("tool.bin"))
        self.assertTrue(entry["certified"])
        self.assertEqual(entry["disposition"], "verified copy")
        self.assertIn("trusted bundle", entry["reason"])
        self.assertEqual(_sha(os.path.join(dest, "acme", "assets", "tool.bin")),
                         _sha(os.path.join(src, "projects", "acme", "assets", "tool.bin")))

    def test_uncertified_not_trusted(self):
        src = _make_source(self.base, files={"docs/guide.md": "# source text\n"})
        dest = _make_dest(self.base, files={"docs/guide.md": "# destination text\n"})
        res = _run(src, dest, yes=False)
        entry = next(e for e in res["entries"] if e["rel"].endswith("docs/guide.md"))
        self.assertFalse(entry["certified"])
        # Verify-before-trust: no assurance record -> not a trusted bundle.
        self.assertEqual(entry["disposition"], "HIL decision required")

    def test_certified_content_changed_forces_reverify(self):
        src = _certified_source(self.base, files={"docs/guide.md": "# source v1\n"})
        # Content changes after certification; on-disk hash no longer matches the manifest.
        _write(os.path.join(src, "projects", "acme", "docs", "guide.md"), "# source v2 changed after cert\n")
        dest = _make_dest(self.base, files={"docs/guide.md": "# destination\n"})
        res = _run(src, dest, yes=False)
        entry = next(e for e in res["entries"] if e["rel"].endswith("docs/guide.md"))
        self.assertFalse(entry["certified"])
        # Certification does not inherit over a change -> re-verify.
        self.assertEqual(entry["disposition"], "HIL decision required")

    def test_certify_bundle_writes_manifest_and_assurance(self):
        src = _make_source(self.base, files={"assets/tool.bin": b"BIN"})
        dest = _make_dest(self.base, files={"assets/tool.bin": b"BIN"})
        res = _run(src, dest, yes=True, certify_bundle=True)
        self.assertIn("acme", res["certified"])
        manifest_path = os.path.join(dest, "acme", "assurance.manifest.yaml")
        self.assertTrue(os.path.exists(manifest_path))
        with open(manifest_path) as f:
            manifest = yaml.safe_load(f.read())
        self.assertEqual(manifest["sha256"]["assets/tool.bin"], _sha(os.path.join(dest, "acme", "assets", "tool.bin")))
        with open(os.path.join(dest, "acme", "index.md")) as f:
            index = f.read()
        self.assertIn("verification: verified", index)
        self.assertIn("reviewed_by: HIL", index)
        self.assertTrue(manifest.get("generated"), "certify_bundle must stamp a generated timestamp")


ADOPT_INDEX = (
    "---\n"
    "schema_version: \"1.0\"\n"
    "id: CTX-ACME\n"
    "kind: context\n"
    "title: Acme Project\n"
    "purpose: customer-engineering\n"
    "status: active\n"
    "---\n\n"
    "# Acme Project\n\n"
    "Harness-owned documentation about the Acme project context.\n"
)

ADOPT_ACTIVITY = (
    "---\n"
    "document_type: analysis\n"
    "category: Work\n"
    "title: Activity 9001\n"
    "---\n\n"
    "# Activity 9001\n"
)


def _adopt_args(source, yes=False, exclude=None, report=None, mode="adopt",
                relink_mddocs=False, record_file_hashes=False,
                source_rev=None, target_rev=None):
    return SimpleNamespace(source=source, yes=yes, mode=mode,
                           relink_mddocs=relink_mddocs,
                           record_file_hashes=record_file_hashes,
                           source_rev=source_rev, target_rev=target_rev,
                           exclude=exclude or [], report=report)


class AdoptTests(unittest.TestCase):
    """Regression tests for the hardened adopt flow (AC-0037)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="mp-ac0037-")
        self.addCleanup(self._tmp.cleanup)
        self.base = self._tmp.name
        self._orig = {n: getattr(MP, n) for n in (
            "PROJECTS", "PROJECTS_INDEX", "NAV_YAML", "MDDOCS",
            "GENERATE_SUMMARY", "REPO_ROOT")}
        for name, val in self._orig.items():
            self.addCleanup(setattr, MP, name, val)

        self.target = os.path.join(self.base, "target")
        self.mddocs = os.path.join(self.target, "mddocs")
        os.makedirs(os.path.join(self.mddocs, "scripts"))
        os.makedirs(os.path.join(self.mddocs, "projects"))
        os.makedirs(os.path.join(self.mddocs, "management"))
        _write(os.path.join(self.mddocs, "management", "index.md"),
               "---\ndocument_type: index\ncategory: Governance\n---\n\n# Management Plane\n")
        _write(os.path.join(self.mddocs, "projects", "index.md"),
               "---\ndocument_type: index\ncategory: Reference\n---\n\n# Projects Plane\n\n"
               "## Current contexts\n\n_None yet._\n")
        _write(os.path.join(self.mddocs, "nav.yaml"),
               "schema: nav/v1\nnav:\n"
               "- path: management/index.md\n  title: Management Plane\n"
               "- path: projects/index.md\n  title: Projects Plane\n")
        shutil.copy(os.path.join(REPO_ROOT, "mddocs", "scripts", "metadata-standard.md"),
                    os.path.join(self.mddocs, "scripts", "metadata-standard.md"))
        shutil.copy(os.path.join(REPO_ROOT, "mddocs", "scripts", "generate-summary.py"),
                    os.path.join(self.mddocs, "scripts", "generate-summary.py"))
        MP.PROJECTS = os.path.join(self.mddocs, "projects")
        MP.PROJECTS_INDEX = os.path.join(MP.PROJECTS, "index.md")
        MP.NAV_YAML = os.path.join(self.mddocs, "nav.yaml")
        MP.MDDOCS = self.mddocs
        MP.GENERATE_SUMMARY = os.path.join(self.mddocs, "scripts", "generate-summary.py")
        MP.REPO_ROOT = self.target

    def _make_source(self, name="old", ctx="acme", files=None, index=ADOPT_INDEX,
                     summary=None, legacy_root=False):
        root = os.path.join(self.base, name)
        projects = os.path.join(root, "projects") if legacy_root else os.path.join(root, "mddocs", "projects")
        cdir = os.path.join(projects, ctx)
        _write(os.path.join(cdir, "index.md"), index)
        for rel, content in (files or {}).items():
            _write(os.path.join(cdir, rel), content)
        if summary is not None:
            mddocs = os.path.join(root, "mddocs")
            _write(os.path.join(mddocs, "SUMMARY.md"), summary)
        _init_git(root)
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "init")
        return root

    def _run_adopt(self, source, **kw):
        args = _adopt_args(source, **kw)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return MP.run_adopt(args)

    def _snapshot(self, root):
        out = {}
        for dirpath, _dirs, files in os.walk(root):
            for fn in files:
                p = os.path.join(dirpath, fn)
                with open(p, "rb") as f:
                    out[os.path.relpath(p, root)] = hashlib.sha256(f.read()).hexdigest()
        return out

    def test_source_root_resolves_mddocs_projects_and_legacy_projects(self):
        current = self._make_source(name="current")
        legacy = self._make_source(name="legacy", legacy_root=True)
        self.assertEqual(os.path.normpath(MP.resolve_source_projects(current)),
                         os.path.join(current, "mddocs", "projects"))
        self.assertEqual(os.path.normpath(MP.resolve_source_projects(legacy)),
                         os.path.join(legacy, "projects"))
        res = self._run_adopt(current)
        self.assertEqual(len(res["plan"]["contexts"]), 1)
        self.assertFalse(res["applied"])

    def test_adopt_copies_context_and_merges_summary_nav_metadata(self):
        summary = (
            "# Summary\n\n"
            "- [Projects Plane](projects/index.md)\n"
            "  - [Acme Project](projects/acme/index.md)\n"
            "    - [Activity 9001](projects/acme/activities/ac-9001/index.md)\n"
        )
        src = self._make_source(files={"activities/ac-9001/index.md": ADOPT_ACTIVITY,
                                       "assets/data.bin": b"\x00BIN\x01"},
                                summary=summary)
        before = self._snapshot(src)
        report = os.path.join(self.base, "adopt-report.md")
        res = self._run_adopt(src, report=report)
        self.assertFalse(res["applied"])
        self.assertEqual(os.listdir(MP.PROJECTS), ["index.md"])  # dry-run writes nothing
        self.assertIn("Coverage inventory", open(report).read())
        self.assertIn("DRY-RUN", open(report).read())

        res = self._run_adopt(src, yes=True, report=report)
        self.assertTrue(res["applied"])
        self.assertEqual(res["copied"], 3)
        self.assertEqual(self._snapshot(src), before)  # source read-only
        with open(os.path.join(MP.PROJECTS, "acme", "index.md"), "rb") as f:
            with open(os.path.join(src, "mddocs", "projects", "acme", "index.md"), "rb") as g:
                self.assertEqual(f.read(), g.read())  # compliant index not rewritten
        registry = open(MP.PROJECTS_INDEX).read()
        self.assertIn("| CTX-ACME | Acme Project | customer-engineering | active |", registry)
        nav = open(MP.NAV_YAML).read()
        self.assertIn("path: projects/acme/index.md", nav)
        self.assertIn("title: Acme Project", nav)
        self.assertIn("path: projects/acme/activities/ac-9001/index.md", nav)
        self.assertIn("title: Activity 9001", nav)
        summary_out = open(os.path.join(self.mddocs, "SUMMARY.md")).read()
        self.assertIn("[Acme Project](projects/acme/index.md)", summary_out)
        self.assertIn("[Activity 9001](projects/acme/activities/ac-9001/index.md)", summary_out)
        self.assertIn("Management Plane", summary_out)
        report_text = open(report).read()
        self.assertIn("**Status:** applied", report_text)

    def test_stable_id_preserved_and_index_repair_preserves_unknown_fields(self):
        index = (
            "---\n"
            "schema_version: \"1.0\"\n"
            "id: CTX-STABLE-ID\n"
            "kind: context\n"
            "title: Custom Title\n"
            "custom_field: keep-me\n"
            "status: active\n"
            "---\n\n# Custom\n"
        )
        src = self._make_source(ctx="renamed-dir", index=index)
        res = self._run_adopt(src, yes=True)
        ctx = res["plan"]["contexts"][0]
        self.assertEqual(ctx["id"], "CTX-STABLE-ID")
        self.assertTrue(ctx["index_changed"])  # purpose is added
        self.assertIn("purpose", ctx["index_changes"])
        out = open(os.path.join(MP.PROJECTS, "renamed-dir", "index.md")).read()
        self.assertIn("id: CTX-STABLE-ID", out)
        self.assertIn("custom_field: keep-me", out)
        self.assertIn("purpose:", out)
        registry = open(MP.PROJECTS_INDEX).read()
        self.assertIn("CTX-STABLE-ID", registry)
        self.assertIn("Custom Title", registry)

    def test_malformed_frontmatter_blocks_without_writing(self):
        bad = "---\nid: CTX-BAD\nkind: context\ntitle: [unclosed\n---\n# Bad\n"
        src = self._make_source(ctx="bad", index=bad)
        report = os.path.join(self.base, "bad-report.md")
        with self.assertRaises(SystemExit):
            self._run_adopt(src, yes=True, report=report)
        self.assertFalse(os.path.exists(os.path.join(MP.PROJECTS, "bad")))
        self.assertIn("malformed YAML frontmatter", open(report).read())

    def test_uncovered_paths_block_until_excluded(self):
        src = self._make_source()
        root_projects = os.path.join(src, "mddocs", "projects")
        _write(os.path.join(root_projects, "NoIndexProject", "notes.md"), "# no index\n")
        _write(os.path.join(root_projects, "README.txt"), "top-level\n")
        _init_git(src)
        _git(src, "add", "-A")
        _git(src, "commit", "-q", "-m", "extras")
        with self.assertRaises(SystemExit):
            self._run_adopt(src, yes=True)
        self.assertEqual(os.listdir(MP.PROJECTS), ["index.md"])
        res = self._run_adopt(src, yes=True, exclude=["NoIndexProject", "README.txt"])
        self.assertTrue(res["applied"])
        self.assertTrue(os.path.isfile(os.path.join(MP.PROJECTS, "acme", "index.md")))
        self.assertFalse(os.path.exists(os.path.join(MP.PROJECTS, "NoIndexProject")))
        self.assertFalse(os.path.exists(os.path.join(MP.PROJECTS, "README.txt")))

    def test_nested_repo_excluded_and_tracked_local_only_reported(self):
        src = self._make_source(files={"activities/a/index.md": ADOPT_ACTIVITY})
        root_projects = os.path.join(src, "mddocs", "projects")
        nested = os.path.join(root_projects, "acme", "nested-repo")
        os.makedirs(nested)
        _write(os.path.join(nested, "customer.md"), "customer\n")
        _init_git(nested)
        _git(nested, "add", "-A")
        _git(nested, "commit", "-q", "-m", "nested")
        # local-only file (not tracked by source git)
        local_only = os.path.join(root_projects, "acme", "local-only.md")
        with open(local_only, "w") as f:
            f.write("---\ndocument_type: reference\ncategory: Reference\n---\n# Local\n")
        _write(os.path.join(root_projects, "acme", "notes.md"),
               "---\ndocument_type: reference\ncategory: Reference\n---\n# Notes\n")
        _git(src, "add", "mddocs/projects/acme/notes.md")
        _git(src, "commit", "-q", "-m", "add notes")
        report = os.path.join(self.base, "report.md")
        res = self._run_adopt(src, yes=True, report=report)
        self.assertFalse(os.path.exists(os.path.join(MP.PROJECTS, "acme", "nested-repo")))
        self.assertTrue(os.path.exists(os.path.join(MP.PROJECTS, "acme", "local-only.md")))
        self.assertIn("nested Git repository", " ".join(e["reason"] for e in res["plan"]["excluded"]))
        text = open(report).read()
        self.assertIn("tracked=", text)
        self.assertIn("local-only=", text)
        self.assertIn("local-only=1", text)

    def test_assurance_manifest_mismatch_is_blocking(self):
        src = self._make_source()
        cdir = os.path.join(src, "mddocs", "projects", "acme")
        # Replace index with a certified bundle that needs repair (missing purpose).
        index_assured = (
            "---\n"
            "schema_version: \"1.0\"\n"
            "id: CTX-ACME\n"
            "kind: context\n"
            "title: Acme Project\n"
            "status: active\n"
            "assurance:\n"
            "  verification: verified\n"
            "  reviewed_by: HIL\n"
            "  review_ref: review-ledger/x\n"
            "  security_scan: clean\n"
            "---\n\n# Acme Project\n"
        )
        _write(os.path.join(cdir, "index.md"), index_assured)
        _write(os.path.join(cdir, "activities", "ac-9001", "index.md"), ADOPT_ACTIVITY)
        digests = {}
        for dirpath, _dirs, files in os.walk(cdir):
            for fn in files:
                p = os.path.join(dirpath, fn)
                rel = os.path.relpath(p, cdir).replace(os.sep, "/")
                digests[rel] = _sha(p)
        _write(os.path.join(cdir, "assurance.manifest.yaml"),
               yaml.safe_dump({"context": "CTX-ACME", "verification": "verified",
                               "reviewed_by": "HIL", "review_ref": "review-ledger/x",
                               "security_scan": "clean", "sha256": digests}, sort_keys=False))
        _init_git(src)
        _git(src, "add", "-A")
        _git(src, "commit", "-q", "-m", "certified")
        report = os.path.join(self.base, "assurance-report.md")
        with self.assertRaises(SystemExit):
            self._run_adopt(src, yes=True, report=report)
        self.assertNotIn("acme", os.listdir(MP.PROJECTS))
        self.assertIn("certification invalidated", open(report).read())

    def test_preflight_metadata_link_anchor_emdash_privacy_and_secret_findings(self):
        files = {
            "bad-meta.md": "---\ndocument_type: activity\ncategory: Reference\n---\n# Bad meta\n",
            "em.md": "---\ndocument_type: reference\ncategory: Reference\n---\n\n# Em\n\nThis has an em dash \u2014 here.\n",
            "links.md": (
                "---\ndocument_type: reference\ncategory: Reference\n---\n\n# Links\n\n"
                "[broken](../nope.md)\n"
                "[anchor](index.md#nonexistent-heading)\n"
                "```\n[ignored-in-code](../also-nope.md)\n```\n"
            ),
            "privacy.md": (
                "---\ndocument_type: reference\ncategory: Reference\n---\n\n"
                "Path " + "/home" + "/" + "alice/secret\n"
                "TOKEN ghp_ABCDEFGHIJKLMNOPQRSTUVWX\n"
            ),
        }
        src = self._make_source(files=files)
        with self.assertRaises(SystemExit):
            self._run_adopt(src, yes=False)
        plan = MP.build_adopt_plan(MP.resolve_source_projects(src), _adopt_args(src))
        messages = [f["message"] for f in plan["findings"]]
        cats = {f["category"] for f in plan["findings"]}
        self.assertIn("metadata", cats)
        self.assertIn("em-dash", cats)
        self.assertIn("link", cats)
        self.assertIn("privacy", cats)
        self.assertIn("secret", cats)
        self.assertTrue(any("document_type 'activity'" in m for m in messages))
        link_msgs = [f["message"] for f in plan["findings"] if f["category"] == "link"]
        self.assertTrue(any("broken link target" in m and "../nope.md" in m for m in link_msgs))
        self.assertTrue(any("broken anchor" in m and "#nonexistent-heading" in m for m in link_msgs))
        self.assertFalse(any("../also-nope.md" in m for m in link_msgs))
        self.assertEqual(os.listdir(MP.PROJECTS), ["index.md"])

    def test_nav_target_missing_blocks(self):
        summary = (
            "# Summary\n\n"
            "- [Projects Plane](projects/index.md)\n"
            "  - [Acme Project](projects/acme/index.md)\n"
            "    - [Missing](projects/acme/missing.md)\n"
        )
        src = self._make_source(summary=summary)
        with self.assertRaises(SystemExit):
            self._run_adopt(src, yes=True)
        self.assertEqual(os.listdir(MP.PROJECTS), ["index.md"])
        plan = MP.build_adopt_plan(MP.resolve_source_projects(src), _adopt_args(src))
        self.assertTrue(any(f["category"] == "nav" and "projects/acme/missing.md" in f["path"]
                            for f in plan["findings"]))

    def test_merge_preserves_existing_destination_contexts_and_nav(self):
        # Existing destination context + nav entry (not in source).
        existing_dir = os.path.join(MP.PROJECTS, "existing")
        _write(os.path.join(existing_dir, "index.md"),
               "---\nschema_version: \"1.0\"\nid: CTX-EXISTING\nkind: context\n"
               "title: Existing Project\npurpose: research\nstatus: active\n---\n\n# Existing Project\n")
        _write(os.path.join(existing_dir, "page.md"),
               "---\ndocument_type: reference\ncategory: Reference\n---\n\n# Existing Page\n")
        _write(MP.NAV_YAML,
               "schema: nav/v1\nnav:\n"
               "- path: management/index.md\n  title: Management Plane\n"
               "- path: projects/index.md\n  title: Projects Plane\n"
               "  children:\n  - path: projects/existing/index.md\n    title: Existing Project\n"
               "    children:\n    - path: projects/existing/page.md\n      title: Existing Page\n")
        # Old source summary has both context index + a subpage for the new context.
        summary = (
            "# Summary\n\n"
            "- [Projects Plane](projects/index.md)\n"
            "  - [Acme Project](projects/acme/index.md)\n"
            "    - [Activity 9001](projects/acme/activities/ac-9001/index.md)\n"
        )
        src = self._make_source(files={"activities/ac-9001/index.md": ADOPT_ACTIVITY}, summary=summary)
        self._run_adopt(src, yes=True)
        self.assertTrue(os.path.exists(os.path.join(existing_dir, "page.md")))
        self.assertTrue(os.path.exists(os.path.join(MP.PROJECTS, "acme", "index.md")))
        registry = open(MP.PROJECTS_INDEX).read()
        self.assertIn("CTX-EXISTING", registry)
        self.assertIn("CTX-ACME", registry)
        nav = open(MP.NAV_YAML).read()
        self.assertIn("path: projects/existing/index.md", nav)
        self.assertIn("path: projects/existing/page.md", nav)
        self.assertIn("path: projects/acme/index.md", nav)
        self.assertIn("path: projects/acme/activities/ac-9001/index.md", nav)
        summary_out = open(os.path.join(self.mddocs, "SUMMARY.md")).read()
        self.assertIn("[Existing Project](projects/existing/index.md)", summary_out)
        self.assertIn("[Existing Page](projects/existing/page.md)", summary_out)
        self.assertIn("[Acme Project](projects/acme/index.md)", summary_out)

    def test_source_destination_overlap_is_refused(self):
        with self.assertRaises(SystemExit):
            MP.check_source_target_separation(MP.PROJECTS)
        # Also refuse running with the destination as --source.
        with self.assertRaises(SystemExit):
            self._run_adopt(self.target, yes=True)

    def test_preserve_mode_copies_raw_reports_advisory_and_records_provenance(self):
        files = {
            "bad-meta.md": "---\ndocument_type: activity\ncategory: Reference\n---\n# Bad meta\n",
            "em.md": "---\ndocument_type: reference\ncategory: Reference\n---\n\n# Em\n\nThis has an em dash \u2014 here.\n",
            "privacy.md": "Path " + "/home" + "/" + "alice/internal.txt\n",
            "session.db": b"\x00\x01\x02SQLite format\x00opaque\xff",
        }
        src = self._make_source(files=files)
        report = os.path.join(self.base, "preserve-report.md")
        res = self._run_adopt(src, yes=True, mode="preserve", report=report)
        self.assertTrue(res["applied"])
        # Project files are copied byte-for-byte; no metadata rewriting.
        for rel, content in files.items():
            dest = os.path.join(MP.PROJECTS, "acme", rel)
            mode = "rb" if isinstance(content, bytes) else "r"
            with open(dest, mode) as f:
                self.assertEqual(f.read(), content)
        # Migration provenance: top-level ledger + per-context sidecar.
        ledger_path = os.path.join(MP.PROJECTS, "migration-manifest.yaml")
        sidecar_path = os.path.join(MP.PROJECTS, "acme", "migration.manifest.yaml")
        self.assertTrue(os.path.isfile(ledger_path))
        self.assertTrue(os.path.isfile(sidecar_path))
        ledger = yaml.safe_load(open(ledger_path, encoding="utf-8").read())
        self.assertEqual(ledger["kind"], "project-plane-migrations")
        migration = ledger["migrations"][0]
        self.assertEqual(migration["mode"], "preserve")
        self.assertEqual(migration["contexts"][0]["id"], "CTX-ACME")
        self.assertIn("metadata", migration["advisory"])
        self.assertIn("em-dash", migration["advisory"])
        self.assertIn("privacy", migration["advisory"])
        self.assertEqual(migration["contexts"][0]["files"], 5)
        self.assertIn("snapshot_sha256", migration["contexts"][0])
        self.assertFalse(migration["file_hashes_recorded"])
        sidecar = yaml.safe_load(open(sidecar_path, encoding="utf-8").read())
        self.assertEqual(sidecar["context"], "CTX-ACME")
        self.assertEqual(sidecar["file_count"], 5)
        self.assertIn("source_snapshot_sha256", sidecar)
        self.assertNotIn("files", sidecar)
        report_text = open(report, encoding="utf-8").read()
        self.assertIn("preserve (raw project import)", report_text)
        self.assertIn("Advisory counts (non-blocking)", report_text)
        # A later run detects the prior migration from the ledger.
        plan = MP.build_adopt_plan(MP.resolve_source_projects(src),
                                   _adopt_args(src, mode="preserve"))
        acme = next(c for c in plan["contexts"] if c["name"] == "acme")
        self.assertIn(migration["id"], acme["previous_migrations"])

    def test_preserve_mode_opt_in_records_per_file_hashes(self):
        files = {
            "asset.txt": "asset\n",
            "session.db": b"\x00\x01SQLite\xff",
        }
        src = self._make_source(files=files)
        res = self._run_adopt(src, yes=True, mode="preserve", record_file_hashes=True)
        self.assertTrue(res["applied"])
        sidecar_path = os.path.join(MP.PROJECTS, "acme", "migration.manifest.yaml")
        sidecar = yaml.safe_load(open(sidecar_path, encoding="utf-8").read())
        self.assertIn("files", sidecar)
        self.assertIn("index.md", sidecar["files"])
        self.assertIn("asset.txt", sidecar["files"])
        self.assertIn("session.db", sidecar["files"])
        self.assertEqual(sidecar["files"]["session.db"]["source_sha256"],
                         sidecar["files"]["session.db"]["destination_sha256"])
        ledger = yaml.safe_load(open(os.path.join(MP.PROJECTS, "migration-manifest.yaml"),
                                     encoding="utf-8").read())
        migration = ledger["migrations"][0]
        self.assertTrue(migration["file_hashes_recorded"])
        self.assertEqual(migration["contexts"][0]["files"], 3)

    def test_preserve_mode_blocks_secret_until_excluded(self):
        files = {"secret.md": "TOKEN ghp_ABCDEFGHIJKLMNOPQRSTUVWX\n"}
        src = self._make_source(files=files)
        report = os.path.join(self.base, "secret-report.md")
        with self.assertRaises(SystemExit):
            self._run_adopt(src, yes=True, mode="preserve", report=report)
        self.assertFalse(os.path.exists(os.path.join(MP.PROJECTS, "acme")))
        report_text = open(report, encoding="utf-8").read()
        self.assertIn("BLOCKING secret", report_text)
        # Excluding the secret path lets the preserve import proceed.
        res = self._run_adopt(src, yes=True, mode="preserve", exclude=["acme/secret.md"])
        self.assertTrue(res["applied"])
        self.assertFalse(os.path.exists(os.path.join(MP.PROJECTS, "acme", "secret.md")))

    def test_preserve_mode_link_policy_only_inspects_mddocs_targets(self):
        files = {
            "links.md": (
                "# Links\n\n"
                "[project](missing-in-project.md)\n"
                "[management](../../management/missing.md)\n"
                "[outside](../../../../customer/code.py)\n"
                "[external](https://example.com/x)\n"
            ),
        }
        src = self._make_source(files=files)
        args = _adopt_args(src, mode="preserve")
        plan = MP.build_adopt_plan(MP.resolve_source_projects(src), args)
        cats = {f["category"] for f in plan["findings"]}
        self.assertIn("project-link", cats)
        self.assertIn("management-link", cats)
        messages = " ".join(f["message"] for f in plan["findings"])
        self.assertNotIn("customer/code.py", messages)
        self.assertNotIn("example.com", messages)
        res = self._run_adopt(src, yes=True, mode="preserve")
        self.assertTrue(res["applied"])
        self.assertTrue(os.path.isfile(os.path.join(MP.PROJECTS, "acme", "links.md")))

    def test_preserve_mode_preserves_unscoped_content_and_prunes_stale_nav(self):
        summary = (
            "# Summary\n\n"
            "- [Projects Plane](projects/index.md)\n"
            "  - [Acme Project](projects/acme/index.md)\n"
            "    - [Missing](projects/acme/missing.md)\n"
        )
        src = self._make_source(summary=summary)
        _write(os.path.join(src, "mddocs", "projects", "notes.md"), "# Unscoped notes\n")
        res = self._run_adopt(src, yes=True, mode="preserve")
        self.assertTrue(res["applied"])
        self.assertEqual(open(os.path.join(MP.PROJECTS, "notes.md"), encoding="utf-8").read(),
                         "# Unscoped notes\n")
        nav = open(MP.NAV_YAML, encoding="utf-8").read()
        self.assertNotIn("projects/acme/missing.md", nav)
        ledger = yaml.safe_load(open(os.path.join(MP.PROJECTS, "migration-manifest.yaml"),
                                     encoding="utf-8").read())
        migration = ledger["migrations"][0]
        self.assertEqual([u["path"] for u in migration["unscoped"]], ["notes.md"])
        self.assertGreaterEqual(migration["advisory"].get("nav", 0), 1)

    def test_preserve_mode_opt_in_relinks_management_redirects_only(self):
        _write(os.path.join(self.mddocs, "management", "new.md"),
               "---\ndocument_type: reference\ncategory: Reference\n---\n\n# New\n")
        _write(os.path.join(self.mddocs, "management", "old.md"),
               "---\ndocument_type: reference\ncategory: Reference\nredirect: new.md\n---\n\n# Old\n")
        files = {"ref.md": "# Ref\n\n[mgmt](../../management/old.md)\n"}
        src = self._make_source(files=files)
        res = self._run_adopt(src, yes=True, mode="preserve", relink_mddocs=True)
        self.assertTrue(res["applied"])
        text = open(os.path.join(MP.PROJECTS, "acme", "ref.md"), encoding="utf-8").read()
        self.assertIn("[mgmt](../../management/new.md)", text)
        self.assertNotIn("management/old.md", text)

    def test_recover_main_exits_nonzero_on_unresolved_holds(self):
        orig = MP.run_recover
        MP.run_recover = lambda args: {"unresolved": [object()]}
        orig_argv = sys.argv
        try:
            sys.argv = ["migrate-projects.py", "--source", self.base, "--mode", "recover"]
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as cm:
                    MP.main()
            self.assertEqual(cm.exception.code, 1)
        finally:
            MP.run_recover = orig
            sys.argv = orig_argv


if __name__ == "__main__":
    unittest.main()
