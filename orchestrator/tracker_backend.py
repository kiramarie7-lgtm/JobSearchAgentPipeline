"""
Tracker backend — owns the Notion <-> filesystem sync invariant (SPEC v2.1 3.1.3):

    Pipeline Status READY  iff  the approved draft file is in /outputs/.

The Notion MCP is callable by the orchestrating agent, not by this process, so the
backend is an interface with two implementations:

  - LocalBackend  : reads a local list, stages proposed writes to a dry-run file.
                    Fully runnable and the default for pipeline runs and tests.
  - NotionMCP     : a documented seam. The agent performs the actual MCP reads/
                    writes at runtime; calling it here raises by design so nothing
                    silently mutates the live tracker.

Writes are STAGED (dry-run) by default. Promoting a staged write to a live Notion
update is an explicit, agent-performed step, never automatic.
"""

import json
import os

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "orchestrator", "proposed_writes.json")

# Classification -> Pipeline Status on first classify. SKIP/FLAG/WATCH/HOLD do not
# enter the pipeline, so they carry no Pipeline Status until a human acts.
PIPELINE_ON_CLASSIFY = {"APPLY": "QUEUED", "SKIP": None, "FLAG": None, "WATCH": None, "HOLD": None}


class InvariantError(Exception):
    pass


class LocalBackend:
    def __init__(self, out_path=OUT):
        self.out_path = out_path
        self.staged = []

    def stage_write(self, company, classification, reason=None, pipeline_status="__default__",
                    work_clusters=None, revisit_trigger=None, outputs_path=None):
        if pipeline_status == "__default__":
            pipeline_status = PIPELINE_ON_CLASSIFY.get(classification)

        # Invariant: READY requires an approved draft file in /outputs/.
        if pipeline_status == "READY" and not outputs_path:
            raise InvariantError("READY set without an /outputs/ draft file for %s" % company)
        if outputs_path and pipeline_status != "READY":
            raise InvariantError("/outputs/ draft present but status is %s, not READY (%s)"
                                 % (pipeline_status, company))

        write = {
            "company": company,
            "Classification": classification,
            "Pipeline Status": pipeline_status,
            "Skip/Watch Reason": reason,
            "Work Cluster": work_clusters or [],
            "Revisit Trigger": revisit_trigger,
        }
        self.staged.append(write)
        return write

    def flush(self):
        with open(self.out_path, "w") as f:
            json.dump(self.staged, f, indent=2)
        return self.out_path


class NotionMCP:
    """Live tracker binding, fulfilled by the orchestrating agent via Notion MCP."""

    def stage_write(self, *a, **k):
        raise NotImplementedError(
            "Live Notion writes are performed by the agent via the Notion MCP "
            "(notion-update-page on collection://<workspace-collection-id>), "
            "not by this process. Run with LocalBackend for offline pipeline runs."
        )
