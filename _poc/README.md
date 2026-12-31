# POC Scorecard (retired special lifecycle)

POC, COA, R&D, operational, and delivery work are ordinary task types in the
`.00` HIL workbench and bench model. There is no separate `_poc/` lifecycle or
retained `poc/<AC-ID>-<slug>` branch policy.

Work is created through the standard ticket/branch/bench process (ADR-0051):
`.01` Lead-Engineer provisions the bench and owns Git/worktree reconciliation;
bench branches remain durable after worktree decommissioning; selected branches
may be integrated into the repository integration branch (`dev` for this
framework, `main`/adopter branch as applicable) under HIL approval and governance.

This directory is retained only as a historical pointer. See
`mddocs/AGENTICCORE_SPEC.md` and `ADR-0051` for the current workflow.
