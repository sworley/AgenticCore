# .agents/skills - AgenticCore reusable skills

Tool-neutral skill source root. Both **opencode** and **codex** auto-discover
skills in this directory (`SKILL.md` files), so a skill here is usable by either
runtime with no per-tool adapter. Skills join `.agents/` as another **canonical,
tool-neutral** surface (see
[`mddocs/reference.architecture/tooling-contract.md`](../../mddocs/reference.architecture/tooling-contract.md));
they are not an adapter.

## Skill vs agent

- **Agents** = role/gate layer: *who owns what*, with permissions and a model
  tier. They cannot be shared across tools without a per-tool adapter.
- **Skills** = procedure library: *how to do a task*, shared across roles *and*
  tools. Both tools read the same `.agents/skills/` source.

Rule of thumb: applies to **every** task -> `AGENTS.md` / instructions. Applies to
**one kind** of task -> a skill. Needs live external data -> pair it with MCP.

## Naming convention

Framework-provided skills use the **`ac-` prefix** (AgenticCore): `ac-release`,
`ac-adr`, `ac-security-review`. Adopter-custom skills use their own prefix (or
none). The prefix makes origin unambiguous and keeps framework skills grouped in
a tool's skill list.

## Skill structure

Each skill is a directory containing a required `SKILL.md`, plus optional
supporting files:

```text
.agents/skills/
├── ac-release/            # skill id = "ac-release"
│   ├── SKILL.md           # required: name + description + instructions
│   ├── scripts/           # optional runnable helpers
│   ├── references/        # optional longer docs, loaded on demand
│   └── assets/            # optional templates / resources
└── README.md              # this file - index, not a skill
```

- **opencode**: the skill id is the directory containing `SKILL.md` (lowercase
  kebab-case, 1-64 chars, aligned with the directory name).
- **codex**: the same `SKILL.md` format (Agent Skills standard), from
  `.agents/skills`.

> **Gotcha:** opencode treats a top-level `.md` at a skills source root as a
> skill (a `README.md` here would register as id `readme`). This file stays
> frontmatter-less / without a `description`, so it is **not advertised**; real
> skills live in directories.

## Frontmatter discipline

Every `SKILL.md` needs at minimum `name` and `description`. The `description` is
what the model uses to pick the skill - front-load the use case and trigger
words. Author the body focused; push long material into `references/`.

Template:

```markdown
---
name: ac-release
description: Prepare release notes, version bump, and tag for an AgenticCore release. Use when cutting a release.
metadata:
  opencode/autoinvoke: false   # optional: keep out of the model's default list
# Optional framework metadata (consistency with the metadata standard; see
# mddocs/scripts/metadata-standard.md). Not required for discovery or shipping.
document_type: reference
domain: Management
category: Delivery
allowed_in_adopter_repos: true
---

## Workflow
1. Read `references/release-policy.md`.
2. Summarize merged changes since the previous tag.
3. Propose the version bump before changing files.
4. Run `scripts/changelog.ts` only after the HIL approves the version.
```

Optional fields:

| Field | Behavior |
|---|---|
| `metadata.opencode/autoinvoke: false` | Hide from opencode's model list (still loadable by id). |
| `document_type` / `domain` / `category` / `owner` | Framework metadata discipline (consistency only; `.agents/` is not scanned by the registry). |
| `allowed_in_adopter_repos: true` | Declare the skill ships to adopters (the shipping gate enforces this only under `mddocs/scripts` and `mddocs/management/tooling`, but set it for clarity). |

## Adoption & shipping

`.agents/skills/` ships to adopters as part of the canonical `.agents/` tree -
`export-framework.sh` does **not** exclude it (the `allowed_in_adopter_repos`
gate applies only to `mddocs/scripts` and `mddocs/management/tooling`). Skills
are auto-discovered by the runtime on first use, so **no extra adoption wiring is
required**. Adopter-specific skills live in the adopter repo's `.agents/skills/`;
personal ones in `~/.agents/skills`.

## Adding a skill

1. Create a directory under `.agents/skills/` named `<ac-|adopter-><kebab-id>`.
2. Add a `SKILL.md` (`name` + `description`; use the template above).
3. Add supporting `scripts/`, `references/`, `assets/` as needed.
4. Run `typos` on the new files, then invoke `docs-reviewer` before marking the
   branch `branch_ready` (per `.agents/_docs-policy.md`).
