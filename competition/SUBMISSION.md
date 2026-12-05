# Submission

## Track

- Track: opt-gemma
- Best-use: modal
- Model: google/gemma-4-26B-A4B-it
- Category: data-processing
- Reference row: gemma4-26b-a4b-data-processing-cpu16
- Team lead: @krupadav3 (Krupa Dave)
- Public submission branch: pending

## What changed and why

Ordinary raw-text tokenization drops rejected rows inside its mapping pass, removing a separate full-corpus filter. A source that already has input_ids or attention_mask keeps the original row map and filter, preserving compatible source Arrow types and column order. Per-document tokenizer calls, EOS handling, retained values and packing remain unchanged. Chat and image preparation retain their existing path.

## Result

The compatibility-corrected runtime has no claimed performance result yet. The manifest result block is empty pending fresh paired measurements. Focused image tests, old-code regression controls and conventions passed; auxiliary cache-dependent cases were skipped and earlier failed attempts remain recorded. Earlier Gemma and Qwen comparisons remain historical evidence in artifacts; their measured source predates this correction. No hidden-point failure has been demonstrated.

## How to reproduce

On the official Halo image, from each clean checkout:

```bash
python scripts/benchmarks/reference/compare.py measure gemma4-26b-a4b-data-processing-cpu16
```

The same command exists on db5cca3f. Earlier cold rehearsals passed on preceding runtime; the corrected checkpoint and final public-fork clean-clone rehearsal remain pending. The historical run.minutes estimate is retained until verified again.

## What it builds on

The baseline is official Halo db5cca3f. Its reference kit, fixed FineWeb-Edu sample and pinned Gemma tokenizer are unchanged. Surya confirmed no additional published optimization or method was reused beyond Halo and documented libraries. Modal hosted the historical comparisons and rehearsals; section 6 records their scope. Agent entries record local metadata and Krupa-reported transcript inspection.

## Limits

This change targets CPU preparation; training-loop, GPU-compute and peak-memory improvements are unmeasured. The public branch, corrected-runtime measurements, final public-clone rehearsal, participant text review and public writeup remain pending. Native sessions stay private while privacy review is incomplete. The FAQ permits core judging without them; agent-work judging needs safe sessions. final_review remains false.

## Acknowledgment

<!-- Filled once per participant, after reading the Competition Terms and the README of this branch. -->

- Rules read and accepted by: @SurjaHead, 2026-12-01. Confirmed acceptance, Terms and competition README, deadline and public submission requirements, team definition, and selected-repository App installation in this session.
- Rules read and accepted by: @krupadav3, 2026-12-01. Confirmed in chat, line by line: accepted to the competition and read the Terms and the README of this branch; the Dec 10, 11:59 PM CET cutoff; the `halo-competition` App on the private copy under "Only select repositories" and how the work is recorded; the submission is the final code in the public fork with this file and the manifest filled in; the team definition.
