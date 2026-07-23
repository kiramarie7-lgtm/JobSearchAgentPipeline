# Orchestrator shell — Validation

Built (SPEC v2.1 section 3): routing/state-machine + retry budget, the audit log
(sole writer), and the tracker write-back with the Notion<->filesystem invariant.
Does not classify/draft/validate/send — it wires the validated components.

Files: orchestrator/orchestrator.py (ingest + retry + routing), audit.py
(append-only JSONL), tracker_backend.py (dry-run writes + READY invariant),
run_pipeline.py (the run). Run: `python3 orchestrator/run_pipeline.py`.

## Pipeline run — 73 targets end to end

```
Classification funnel:
  APPLY 39  -> Outreach Architect      (Pipeline Status QUEUED)
  FLAG  10  -> Human Gate
  HOLD   1  -> Human Gate (blocking)
  WATCH  1  -> watch-queue             (revisit trigger carried)
  SKIP  22  -> closed                  (documented reason)
Pipeline vs human labels: 70/73 (96%)
```

The 2 acceptance-criterion targets ran the FULL path (raw Scout fixture -> adapter
-> classifier): Cedar AI -> SKIP (matches human; data-gap closed in-pipeline),
NorthStar AI -> APPLY (correction). The other 71 ran as post-Scout records. 96% vs
95% classifier-only = Cedar AI flipping to a match once real headcount flows.

## What was verified
- 3-stage audit trail per target (extract -> classify -> route), Orchestrator the
  sole writer; 148 records for the run at audit/2026-06.jsonl.
- Staged writes correct per verdict: APPLY -> QUEUED; SKIP -> reason, no status;
  WATCH -> reason + revisit trigger; FLAG/HOLD -> no status (await human).
- Retry budget (default 2) wraps each stage; exhaustion -> escalate (audited).
- Invariant enforced both directions: Pipeline Status READY iff an /outputs/ draft
  file exists. Tested.
- Writes are STAGED (dry-run) to orchestrator/proposed_writes.json. Live Notion
  updates are an explicit agent step via the Notion MCP (NotionMCP backend seam),
  never automatic — nothing in this run mutated the live tracker.

## Seams left for later builds (Orchestrator-owned, not yet wired)
- APPLY -> Outreach Architect drafting (Architect not built).
- FLAG/HOLD -> Human Gate CLI (not built).
- Time-based SENT -> DEAD and WATCH revisit: scheduled passes, need the outreach
  stages to exist first.
- Two-step outreach (connection-accepted -> follow-up DM) actor.
