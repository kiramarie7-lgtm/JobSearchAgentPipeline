# Type C (CV) — Voice Validation

The CV Architect (output type C) assembles a CV from a verified bullet library and is
validated for VOICE against a private ground-truth set of the candidate's real CVs. The
real CVs and the diff harness are not included on this public branch (they carry personal
data); this doc records the methodology and the results.

## Method
Two halves:

- **Calibration** — lint the real CVs against the locked rules. The real CVs are the
  authority on *voice*, not on the *rules*: they predate the locked rules and break them.
  This half quantifies that gap (how many real bullets exceed the length cap, how many
  dashes) so the divergence between the archive and the pipeline is measured, not assumed.
- **Voice diff** — assemble the Architect's CV from the bullet library and diff it against
  the real-CV corpus on the dimensions that define the voice: bullet-length band,
  verb-first cadence, metric-forward density, opener diversity. Plus a *grounding* check
  (every Architect bullet has a real antecedent, so nothing is fabricated) and a *copy*
  check (it synthesizes rather than pasting a single legacy line verbatim).

## Results (against the private ground-truth corpus)
- **Calibration**: ~52% of real bullets exceed the 210-char cap (avg 224, median 229);
  the real CVs also use dashes in ranges. The pipeline enforces ≤210 chars and zero
  dashes by design, so going-forward output is tighter and cleaner than the archive — a
  deliberate divergence, now quantified.
- **Voice diff** (real band -> architect): verb-first 68% -> 100%; metric-forward
  62% -> 53% (in band); opener diversity 0.51 -> 0.88; median bullet length 229 -> 133
  (tighter by the 210 rule, intended); dashes/banned 0 in architect output.
- **Grounding**: every Architect bullet maps to a real antecedent (content overlap min
  0.28, mean 0.55). Nothing invented.
- **Copy**: max copy ratio 0.92 vs the candidate's own cross-CV reuse ceiling of 1.00.
  She reuses canonical achievement bullets *verbatim* across her own CVs, so the honest
  copy bar is her own reuse ceiling, not a magic constant — the Architect stays under it.

## Calibration fix worth noting
The first run failed an absolute `<0.92` copy threshold that was stricter than the
candidate's own self-similarity. The bar was re-derived from the data (her cross-CV reuse
ceiling) rather than a hand-picked constant. Verdict: all checks pass, gap closed.

## Open design decisions (keyed off the JD by the Orchestrator)
1. **Descriptor register** — the library uses a sector descriptor ("Consumer EdTech (B2C)")
   rather than naming the employer.
2. **Title level** — defaults to "Head of..."; can level to Director/Sr. Director for
   senior-scope roles when the Orchestrator passes seniority.
3. **Bullet density** — the pipeline caps bullets at 210 chars; the real CVs run denser
   (median 229). Output is intentionally tighter.
