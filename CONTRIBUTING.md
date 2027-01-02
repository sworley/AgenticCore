# Contributing to AgenticCore

Thanks for contributing. This is a harness for orchestrating AI agents; changes
are governed by the same discipline the harness enforces on its own agents.
Please read the architecture and the governance rules before making changes.

## Two Ways to Contribute

There are **two distinct paths** for improvements to reach AgenticCore, depending
on how you came to the framework:

- **Contributing to this repo directly** - you cloned or forked
  `<owner>/AgenticCore`. Feature work branches from `dev` (the integration and
  durability surface, ADR-0026) and lands through a HIL-owned pull request:
  branch, open a PR against `dev`, attach the `AC-NNNN` task id and governing ADR,
  and pass the required gates (below). `main` receives curated releases only and is
  append-only/merge-only.

- **You adopted the framework via `export-framework.sh`** - your copy is a
  **severed** release with no shared history with this repo, so a raw PR cannot
  be merged cleanly. Contribute improvements back through **Pattern Promotion**
  instead: abstract the portable pattern (strip all project-specific content),
  then open an `AC-NNNN` task against this repo and let `baseline-steward`
  evaluate the *abstraction*. See
  [`mddocs/management/reference/adoption/adopter-reconciliation.md`](mddocs/management/reference/adoption/adopter-reconciliation.md)
  §Pattern Promotion and ADR-0015 D-4.

## Ground Rules

- **All work goes through branches and pull requests.** No direct commits or
  pushes to `main` or `dev`. `main` is append-only and merge-only; `dev` is
  PR-only (ADR-0036). See `mddocs/management/governance/decisions/adr-0036-github-branch-protection-rulesets.md`
  and `mddocs/adr/adr-0004-main-branch-protection.md` (superseded by ADR-0036 for
  server-side enforcement). Both branches require PRs.
- **ADR discipline.** If a change affects governed behavior (task-queue rules,
  bench model, HIL gates, agent roster, security controls, branch protection),
  it must be authorized by an accepted ADR. Proposing new governed behavior
  requires a proposed ADR as part of the change.
- **No self-approval.** Your own change must be reviewed by a different
  reviewer (documentation and security use a two-role implementer/evaluator
  model - see `mddocs/AGENTICCORE_SPEC.md` §6.2 and §7).
- **Secrets hygiene.** Never commit credentials, tokens, or secrets. Use the
  credential store and reference variables.
- **External content gate.** Any change that incorporates external content
  (fetched URLs, upstream pull, external API data, pasted third-party text)
  must pass the security inspection gate before it is acted on.
- **Deployer-neutral hygiene.** Never commit operator-specific values: absolute
  local paths, private/LAN addresses, home-lab hostnames, or a personal GitHub
  identity/numeric id. Use portable placeholders (`<owner>`, `<repo>`,
  `<OWNER_ID>`, `${HOME}`) so the harness stays deployer-neutral. CI runs
  `mddocs/scripts/check-privacy.sh` to enforce this.
- **Metadata discipline.** Any change to a governed artifact (a script with a
  `.meta.yaml` companion, or a classified doc with YAML frontmatter) must
  maintain its metadata alongside the change: update `title`/`process`/`related`
  as the artifact's role or relationships change, and update the `metadata-standard.md`
  §8 registry when its classification (`allowed_in_adopter_repos`, class, owner,
  `enforces`) changes. CI runs `mddocs/scripts/reconcile-metadata-registry.py --check`
  (SH-0028), which is blocking on drift and on any missing field, missing
  referenced executable, or unresolved `related.paths` - so metadata cannot
  silently fall out of sync with the artifact.

## Main Branch Protection

`main` is protected at the repository level. GitHub enforces the following and
will block a merge until each is satisfied:

- **Pull requests only.** Direct commits and pushes to `main` are rejected
  (administrators included). All changes land via a pull request that is then
  merged.
- **CI must pass.** A pull request must pass the required `verify` status check
  from the CI workflow (mdBook build, internal-link check, `bash -n` over every
  script, and the adopt/provision test harnesses) before it can be merged.
- **Signed commits.** Every commit in the pull request must be GPG-signed
  (`git commit -S`, or `commit.gpgsign` enabled). Unsigned commits are rejected.
- **No force-push or deletion.** Rewriting, force-pushing, or deleting `main`
  directly is blocked.

Set up signing once:

```sh
git config --global user.signingkey <your-signing-key>
git config --global commit.gpgsign true
```

See `mddocs/adr/adr-0004-main-branch-protection.md` for the rationale behind
the append-only/merge-only `main` model.

## Getting Started

1. Read `mddocs/AGENTICCORE_SPEC.md` (the synchronized normative reference derived
   from the ADRs; ADRs are the decision authority) and `.core/invariants.md`
   (absolute prohibitions).
2. Read `mddocs/management/reference/adoption/getting-started.md`.
3. Provision a worker bench for your change (see
   `mddocs/management/architecture/system/provision-worker-bench.md`).
4. Write your change on a branch.

## Branch Naming

```
<type>/<ticket-id>-<short-slug>
```

Types: `feat/`, `fix/`, `docs/`, `chore/`, `security/`. If your change is tied
to a task in `tasks.yaml`, use its `AC-NNNN` id in the branch name.

## Commit Discipline

- **One change per commit.** Commit after each discrete unit of work; do not
  accumulate unrelated changes. Each commit is independently reviewable and
  revertible, and is GPG-signed (see Ground Rules).
- **Traceable message.** Use a concise summary line, then a body explaining the
  *why*. Reference the governing task (`[AC-NNNN]`) and, where applicable, the
  governing ADR (`ADR-XXXX`). The commit message is the durable, human-readable
  link from the change to its ticket/decision.
- **History is provenance.** The git log is the authoritative historical and
  provenance record for the management layer. Never rewrite, squash, or
  force-push shared branch history; use `git log` / `git show` to inspect prior
  versions. Review happens change-by-change so the record stays legible.

## Management-Layer Scope & Guardrails

This discipline governs the **management layer**: AgenticCore itself (the
framework/harness - `.01` + `.02+` Pattern A) and the management layer of any
project that adopts AgenticCore as a project support tool (the `.01`
`lead-engineer`, the enforcer for the team). Guardrails are why the harness
exists: the management layer exists to enforce them, not to relax them.

It does **not** govern how the HIL `.00` session interacts with the project it
supports - project code, project slugs, API access, or CLI/SDK development.
Each adoption is different and will reasonably require different standards
depending on the contract requirements, the customer, the environment, the
activity, or the standards we choose to establish. That `.00` surface stays
naturally flexible.

**Caution on harness implications:** flexibility in `.00` is expected, but a
management-layer change must never compromise the harness's guardrails or
integrity. Where a framework improvement is needed, follow the same traced,
reviewed lifecycle and capture behavioral changes in an ADR so the decision and
its rationale persist.

## Pull Requests

- Open a PR against `dev` (the integration branch); `main` is for curated releases only.
- Attach the task id (`AC-NNNN`) and the governing ADR(s).
- Ensure the docs build cleanly: `cd mddocs && mdbook clean && mdbook build`.
- Ensure all scripts pass `bash -n` and (where applicable) `shellcheck`.
- If the change touches security, hooks, secrets management, or compliance,
  request a `security-reviewer` pass and include the verdict.

## Documentation

- All documentation lives in `mddocs/` and builds via mdBook. Documentation authority
  is ADRs > synchronized `AGENTICCORE_SPEC.md` > all other `.md` docs (ADR-0052).
- **No em-dashes.** Never use the em-dash character (U+2014) in any doc, code, or
  comment. Use an ASCII hyphen, comma, colon, or parentheses instead; remove any
  em-dash you encounter rather than preserving it. The `check-links.sh` em-dash
  guard fails on any em-dash, so keep new prose clean.
- ADRs are forward-only: released ADRs are never edited in place and supersessions
  are recorded in `mddocs/management/governance/decisions/supersession-ledger.yaml`
  (ADR-0035). Add new active ADRs under `mddocs/management/governance/decisions/`,
  update `mddocs/management/governance/decisions/index.md`, register pages in
  `mddocs/nav.yaml`, regenerate `mddocs/SUMMARY.md` with
  `python3 mddocs/scripts/generate-summary.py`, and regenerate
  `knowledge-map.md`. Update `mddocs/AGENTICCORE_SPEC.md` in the same PR when
  governed behavior changes (ADR-0052).
- Run `mdbook clean && mdbook build` after any `mddocs/` change - zero errors required.
- Keep node labels short in diagrams; prefer Mermaid only when it helps.

## Testing

- Every script should have a companion runbook in
  `mddocs/management/agentic/procedures/` (the `mddocs/operations/runbooks/` pages
  are compatibility redirects).
- Run the agent sync to confirm the roster is consistent:
  `sh .agents/sync-agents.sh`
- Run the environment check: `sh mddocs/scripts/check-env.sh`.

## Community Expectations

- Be respectful and constructive. See `CODE_OF_CONDUCT.md`.
- Do not introduce content that is proprietary, customer-identifying, or
  organization-specific. This harness is open-source ready.
