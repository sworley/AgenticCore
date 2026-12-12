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

Per migrated context it:
  1. Copies `projects/<context>/` into `mddocs/projects/` (idempotent).
  2. Repairs `<context>/index.md` front-matter to the ADR-0031 contract
     (schema_version, id: CTX-<slug>, kind: context, title, purpose, status).
  3. Registers the context in `projects/index.md` -> "Current contexts".
  4. Wires it into the Projects Plane node of `nav.yaml` and regenerates
     `SUMMARY.md` (via generate-summary.py, SH-0054).
  5. Verifies links across the migrated set.

Usage:
  python3 mddocs/scripts/migrate-projects.py --source <dir> [--yes]

  --source <dir>   Prior harness root or its `projects/` directory.
  --yes            Apply the changes. Without it, this is a dry run.

Exit codes: 0 ok; 1 error / unresolved.
"""

import argparse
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


def main():
    ap = argparse.ArgumentParser(description="Migrate project contexts into the projects plane")
    ap.add_argument("--source", required=True, help="prior harness root or its projects/ dir")
    ap.add_argument("--yes", action="store_true", help="apply changes (default is dry run)")
    args = ap.parse_args()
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


if __name__ == "__main__":
    main()
