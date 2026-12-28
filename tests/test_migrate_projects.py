"""Regression tests for migrate-projects.py additive recovery (AC-0028).

Covers the disposition contract and the scenario set called out in the field
report (project-migration-recovery-improvement.md, archived at tag
archive/fix-friction-on-project-upgrades) and in ticket AC-0028:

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


if __name__ == "__main__":
    unittest.main()
