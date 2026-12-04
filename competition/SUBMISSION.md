# Submission

## Track

- Track: opt-gemma
- Model: google/gemma-4-26B-A4B-it
- Category: data-processing
- Reference row: gemma4-26b-a4b-data-processing-cpu16
- Team lead: @krupadav3 (Krupa Dave)
- Public submission branch: pending

## What changed and why

Raw-text tokenization now drops rejected rows inside its mapping pass, removing a separate full-corpus filter. Per-document tokenizer calls, EOS handling, rejection behavior, Arrow schema and packed row order are preserved. Chat and image preparation retain their existing path.

## Result

The official five-repeat comparison measured 3,629.9 baseline and 4,341.4 candidate input rows/s, a 19.6% gain. Both commits ran in one job on 16 pinned CPUs of an RTX PRO 6000 host; the GPU was unused. Every repeat passed the input, output-digest, cold-launch and whole-launch checks. The execution ledger retains the two earlier CPU VM development comparisons and failed diagnostics. Separate discarded-mask, HF-batching and native-ID experiments stayed within noise and are excluded.

## How to reproduce

On the official Halo image, from each clean checkout:

```bash
python scripts/benchmarks/reference/compare.py measure gemma4-26b-a4b-data-processing-cpu16
```

The exact command passed from clean db5cca3f and stable-candidate worktrees on one RTX PRO 6000 host, with the GPU hidden from the CPU workloads. Four actual base/head/head/base invocations also passed with separate empty caches and finished together within 30 minutes. The candidate came from a verified Git bundle. `run.minutes: 1.5` retains the earlier slower cold-command estimate.

## What it builds on

The baseline is official Halo db5cca3f. Its reference kit, fixed FineWeb-Edu sample and pinned Gemma tokenizer are unchanged. Agent-model entries record local Codex metadata and Krupa-reported transcript inspection. Participant published-reuse review remains pending.

## Limits

This result measures CPU preparation. SFT step time and peak memory improvements are unmeasured. The archived native implementation passed correctness checks without establishing an additional gain and remains on its separate branch. Cgroup CPU accounting and an OCI image digest were unavailable. The public branch, required final public-fork clean-clone rehearsal, published reuse review and public writeup remain pending. Extra read-only root, tmpfs and private IPC coverage is unverified and deferred. Unsafe trajectories stay private; core judging allows omission, while agent-use tracks need safe sessions. final_review remains false.

## Acknowledgment

<!-- Filled once per participant, after reading the Competition Terms and the README of this branch. -->

- Rules read and accepted by: @SurjaHead, 2026-12-01. Confirmed acceptance, Terms and competition README, deadline and public submission requirements, team definition, and selected-repository App installation in this session.
- Rules read and accepted by: @krupadav3, 2026-12-01. Confirmed in chat, line by line: accepted to the competition and read the Terms and the README of this branch; the Dec 10, 11:59 PM CET cutoff; the `halo-competition` App on the private copy under "Only select repositories" and how the work is recorded; the submission is the final code in the public fork with this file and the manifest filled in; the team definition.
