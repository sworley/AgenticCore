---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Architecture
purpose: Bench registry - registered worktree benches
---

# Bench Registry

**Purpose:** Track the state of all open and historical worktree benches.

**File:** `bench-registry.yaml` at repository root.

---

## Schema

```yaml
benches:
  - id: ".00"
    pattern: H
    role: owner           # optional provenance fields; live entries may use role/agent/task
    agent: hil-assistant
    branch: workspace/owner
    ticket: ""
    status: active        # active | idle | torn_down
    locked: true          # if true, worktree remove requires explicit HIL justification
    created: YYYY-MM-DD
    notes: "HIL workspace (hil-assistant persona) - never tear down"

  - id: ".01"
    pattern: A
    flavor: project
    role: lead-engineer
    agent: lead-engineer
    branch: main          # adopter default; framework integration branch is dev
    ticket: ""
    status: active
    locked: true
    created: YYYY-MM-DD
    notes: "Lead-engineer - management plane; never tear down"
```

Required fields: `id`, `status`; `locked` is a boolean guard (never a status value).
Keep optional provenance fields (`pattern`, `flavor`, `branch`, `ticket`, `role`,
`agent`, `task`, `created`, `notes`) consistent with the bench record.

## Status Values

| Status | Meaning |
|---|---|
| `active` | Bench is in use |
| `idle` | Bench exists but no active work |
| `torn_down` | Worktree removed; branch remains durable (ADR-0051) |
| (`locked: true`) | Boolean guard - cannot be torn down without explicit HIL justification; not a status value |

## Rules

- `.00` and `.01` are always `locked: true` (`.00` uses the `hil-assistant` persona on `lead-engineer`; ADR-0050)
- `.00` is provisioned by fresh adoption (`adopt.sh`) or explicit HIL direction; agents never auto-provision or modify `.00` (Invariant 7)
- Only `.01` Lead-Engineer creates/scales benches and owns Git/worktree administration; `.00` lead requests additional HIL-assisted workbenches through `.01` (ADR-0051)
- Never run `git worktree remove` on a bench with `locked: true` without written HIL instruction in the current conversation
- Update status to `torn_down` immediately after `git worktree remove`; the branch remains durable unless the HIL explicitly retires it
- Keep historical entries - do not delete torn-down entries
- `.00`/`.02+` are linked worktrees of `.01`; remote is optional and HIL-decided

## Operations

### List active benches

```sh
python3 -c "
import yaml
with open('bench-registry.yaml') as f:
    data = yaml.safe_load(f)
for b in data.get('benches', []):
    if b['status'] in ('active', 'idle'):
        print(f\"{b['id']:6s} {b['pattern']} {b['status']:10s} {b['branch']}\")
"
```

### Check for locked benches before teardown

```sh
python3 -c "
import yaml, sys
with open('bench-registry.yaml') as f:
    data = yaml.safe_load(f)
bench_id = sys.argv[1]
for b in data.get('benches', []):
    if b['id'] == bench_id:
        if b.get('locked'):
            print(f'BLOCKED: {bench_id} is locked - requires explicit HIL instruction')
            sys.exit(1)
        print(f'OK: {bench_id} is not locked')
" ".02"
```
