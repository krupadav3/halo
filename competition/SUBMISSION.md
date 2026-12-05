# Submission

## Track

- Track: opt-gemma; category: data-processing; best-use: modal
- Model: google/gemma-4-26B-A4B-it
- Reference row: gemma4-26b-a4b-data-processing-cpu16
- Team lead: @krupadav3 (Krupa Dave)
- Public branch: codex/training-raw-feature-compatibility (planned; not yet published)

## What changed and why

Ordinary raw-text tokenization drops rejected rows inside its mapping pass, removing a separate full-corpus filter. Sources with input_ids or attention_mask keep the original row map and filter to preserve compatible Arrow types and column order. Tokenizer calls, EOS handling, retained values and packing remain unchanged. Chat and image preparation keep their existing path.

## Result

The corrected runtime measured 3864.4 to 4216.4 input rows/s, a 9.1% gain, on 16 pinned CPUs of an RTX PRO 6000 host with its GPU unused. The official comparison used five timed repeats per side and one discarded warm-up per side. All launches produced the same ordered 22,159 packed rows and 90,458,604 tokens; the gain exceeded the kit's noise margin. Whole-launch medians were 41.4 and 38.4 seconds. Every slower repeat is retained. Earlier Gemma and Qwen results are historical and predate this correction.

## How to reproduce

From each clean checkout in the official Halo image:

```bash
python scripts/benchmarks/reference/compare.py measure gemma4-26b-a4b-data-processing-cpu16
```

The command passed four cold executions from separate fresh db5cca3f and corrected C2 clones, each with empty caches. Every complete command finished inside the conservative 1.5-minute estimate. Anonymous public checkout verification remains pending until publication is approved.

## What it builds on

Official Halo db5cca3f, its unchanged kit, fixed FineWeb-Edu sample and pinned Gemma tokenizer form the baseline. Surya confirmed no additional published optimization was reused. Modal hosted the comparisons and validation attempts; manifest section 6 records their scope.

## Limits

This measures CPU preparation. Training-loop, GPU-compute and memory gains are unmeasured. Focused tests and all conventions passed; the six old-code checks failed as expected; 41 cache-dependent consumer cases skipped, and the full data-directory attempt timed out. Failed attempts remain recorded. Public code, anonymous checkout verification, writeup and participant text review are pending. Native sessions remain private during privacy review; core judging permits their omission, while agent-work judging needs safe sessions. final_review remains false.

## Acknowledgment

<!-- Filled once per participant, after reading the Competition Terms and the README of this branch. -->

- Rules read and accepted by: @SurjaHead, 2026-12-01. Confirmed acceptance, Terms and competition README, deadline and public submission requirements, team definition, and selected-repository App installation in this session.
- Rules read and accepted by: @krupadav3, 2026-12-01. Confirmed in chat, line by line: accepted to the competition and read the Terms and the README of this branch; the Dec 10, 11:59 PM CET cutoff; the `halo-competition` App on the private copy under "Only select repositories" and how the work is recorded; the submission is the final code in the public fork with this file and the manifest filled in; the team definition.
