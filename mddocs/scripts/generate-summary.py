#!/usr/bin/env python3
"""
Generate / validate the mdBook navigation pane (mddocs/SUMMARY.md).

The mdBook sidebar is derived entirely from `SUMMARY.md`. This tool makes that
file a *rendered artifact* of a declarative manifest, `mddocs/nav.yaml`, so the
navigation is a validated, machine-readable source of truth rather than a
hand-edited markdown file.

What it enforces:

  * **Path existence (fail-closed).** Every `path` in `nav.yaml` must resolve to
    a real file under `mddocs/`. A stale or typo'd nav entry is a hard error in
    `--check` mode, matching the `check-links.sh` philosophy.
  * **Determinism.** The rendered `SUMMARY.md` is produced from the manifest in a
    fixed format; `--check` verifies the on-disk file is in sync (stale nav =
    non-zero exit), so the nav cannot silently drift from the taxonomy.
  * **Label integrity (advisory).** Each file's first H1 and the manifest label
    should agree (mdBook MDBOOK023). Because this book deliberately uses curated
    short labels that differ from some verbose H1s, mismatches are reported by
    `--warn-labels` (and in `--check`) as *warnings*, not failures.

Usage:
  python3 mddocs/scripts/generate-summary.py              # write mddocs/SUMMARY.md
  python3 mddocs/scripts/generate-summary.py --check      # verify in-sync + paths (gate)
  python3 mddocs/scripts/generate-summary.py --warn-labels# also surface label/H1 mismatches
  python3 mddocs/scripts/generate-summary.py --init       # bootstrap nav.yaml from SUMMARY.md

Exit codes: 0 OK; 1 failure/out-of-sync (only in --check).
"""

import argparse
import os
import re
import sys
import yaml

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BOOK_DIR = os.path.dirname(SCRIPT_DIR)          # mddocs/
REPO_ROOT = os.path.dirname(BOOK_DIR)
NAV_YAML = os.path.join(BOOK_DIR, "nav.yaml")
SUMMARY_PATH = os.path.join(BOOK_DIR, "SUMMARY.md")

CHAPTER_RE = re.compile(r"^(\s*)- \[([^\]]+)\]\(([^)]+)\)\s*$")
PREFIX_RE = re.compile(r"^\[([^\]]+)\]\(([^)]+)\)\s*$")
HEADING_RE = re.compile(r"^#\s+(.+?)\s*$")


def read_h1(path):
    """Return the first H1 of a book-relative path, or None."""
    full = os.path.join(BOOK_DIR, path)
    if not os.path.isfile(full):
        return None
    with open(full, encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.lstrip()
            if s.startswith("# ") and not s.startswith("## "):
                return s[2:].strip()
    return None


def resolve_title(node):
    """Emit the manifest label, falling back to the file H1, then basename."""
    if node.get("title"):
        return node["title"]
    p = node.get("path")
    if p:
        return read_h1(p) or os.path.basename(p).replace(".md", "")
    return node.get("heading", "?")


def check_path(path, problems):
    if not path:
        return
    if not os.path.isfile(os.path.join(BOOK_DIR, path)):
        problems.append(f"missing nav target: {path}")


def render_node(node, indent, out, problems):
    path = node.get("path")
    title = resolve_title(node)
    check_path(path, problems)
    pad = "  " * indent
    out.append(f"{pad}- [{title}]({path})")
    for child in node.get("children", []):
        if "heading" in child:
            out.append(f"{pad}  # {child['heading']}")
        else:
            render_node(child, indent + 1, out, problems)


def render_manifest(manifest, problems):
    out = ["# Summary", ""]
    has_prefix = False
    for node in manifest.get("nav", []):
        if "heading" in node:
            if has_prefix:
                out.append("")
                out.append("---")
                out.append("")
            out.append(f"# {node['heading']}")
            out.append("")
        elif node.get("prefix"):
            path = node["path"]
            check_path(path, problems)
            out.append(f"[{resolve_title(node)}]({path})")
            has_prefix = True
        else:
            render_node(node, 0, out, problems)
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out) + "\n"


def normalize(text):
    """Strip blank and `---` separator lines so compare ignores formatting."""
    lines = []
    for ln in text.splitlines():
        s = ln.strip()
        if s == "" or s == "---":
            continue
        lines.append(s)
    return "\n".join(lines)


def load_manifest():
    if not os.path.isfile(NAV_YAML):
        sys.stderr.write(f"generate-summary: ERROR - no manifest at {NAV_YAML}\n")
        sys.exit(1)
    with open(NAV_YAML, encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_label_warnings(manifest):
    warnings = []
    def walk(node):
        if "path" in node:
            h1 = read_h1(node["path"])
            label = node.get("title")
            if h1 and label and h1 != label:
                warnings.append(
                    f"label '{label}' != H1 '{h1}' ({node['path']})"
                )
            for c in node.get("children", []):
                walk(c)
    for node in manifest.get("nav", []):
        walk(node)
    return warnings


def cmd_write(args):
    manifest = load_manifest()
    problems = []
    summary = render_manifest(manifest, problems)
    if problems:
        for p in problems:
            sys.stderr.write(f"generate-summary: ERROR - {p}\n")
        sys.exit(1)
    with open(SUMMARY_PATH, "w", encoding="utf-8") as f:
        f.write(summary)
    if args.warn_labels or args.check:
        for w in build_label_warnings(manifest):
            print(f"  warn: {w}")
    print(f"generate-summary: wrote {os.path.relpath(SUMMARY_PATH, REPO_ROOT)}")


def cmd_check(args):
    manifest = load_manifest()
    problems = []
    generated = render_manifest(manifest, problems)
    if problems:
        for p in problems:
            sys.stderr.write(f"generate-summary: ERROR - {p}\n")
        sys.exit(1)
    if not os.path.isfile(SUMMARY_PATH):
        sys.stderr.write("generate-summary: ERROR - SUMMARY.md missing\n")
        sys.exit(1)
    with open(SUMMARY_PATH, encoding="utf-8") as f:
        current = f.read()
    if normalize(current) != normalize(generated):
        sys.stderr.write(
            "generate-summary: FAILED - SUMMARY.md is out of sync with nav.yaml; "
            "re-run without --check to regenerate.\n"
        )
        sys.exit(1)
    for w in build_label_warnings(manifest):
        print(f"  warn: {w}")
    print("generate-summary: in sync (OK)")


def cmd_init(args):
    """Bootstrap nav.yaml from an existing SUMMARY.md (authoritative curated labels)."""
    if not os.path.isfile(SUMMARY_PATH):
        sys.stderr.write("generate-summary: ERROR - no SUMMARY.md to bootstrap from\n")
        sys.exit(1)
    lines = open(SUMMARY_PATH, encoding="utf-8").read().splitlines()
    nav = []
    stack = []          # (indent, node) stack for building nested children
    for ln in lines:
        s = ln.strip()
        if s.startswith("# "):
            # part title (skip the leading '# Summary' title line)
            if s != "# Summary":
                nav.append({"heading": s[2:].strip()})
            continue
        if s == "---" or s == "":
            continue
        m = CHAPTER_RE.match(ln)
        if m:
            indent, label, path = m.groups()
            depth = len(indent) // 2
            node = {"path": path, "title": label, "children": []}
            while stack and stack[-1][0] >= depth:
                stack.pop()
            if stack:
                stack[-1][1]["children"].append(node)
            else:
                nav.append(node)
            stack.append((depth, node))
            continue
        m = PREFIX_RE.match(s)
        if m:
            label, path = m.groups()
            nav.append({"prefix": True, "path": path, "title": label})
            continue
        sys.stderr.write(f"generate-summary: skipping unrecognized line: {ln}\n")
    # prune empty children lists for a tidy manifest
    def remove_empty_children(node):
        for c in node.get("children", []):
            remove_empty_children(c)
        if "children" in node and not node["children"]:
            del node["children"]
    for n in nav:
        remove_empty_children(n)
    manifest = {"schema": "nav/v1", "nav": nav}
    with open(NAV_YAML, "w", encoding="utf-8") as f:
        f.write("# mddocs/nav.yaml - authoritative mdBook navigation taxonomy (schema nav/v1).\n")
        f.write("# Rendered to SUMMARY.md by scripts/generate-summary.py. Labels are curated.\n")
        f.write("schema: nav/v1\n")
        f.write("nav:\n")
        f.write(yaml.dump(manifest["nav"], default_flow_style=False, sort_keys=False))
    print(f"generate-summary: bootstrapped {os.path.relpath(NAV_YAML, REPO_ROOT)}")


def main():
    p = argparse.ArgumentParser(description="Generate/validate mddocs/SUMMARY.md")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true", help="verify in-sync + paths (exit non-zero on drift)")
    g.add_argument("--init", action="store_true", help="bootstrap nav.yaml from an existing SUMMARY.md")
    p.add_argument("--warn-labels", action="store_true", help="also report curated-label vs H1 mismatches")
    args = p.parse_args()
    if args.init:
        cmd_init(args)
    elif args.check:
        cmd_check(args)
    else:
        cmd_write(args)


if __name__ == "__main__":
    main()
