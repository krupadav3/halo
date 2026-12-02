# Submission

## Track

- Track: opt-gemma
- Model: google/gemma-4-26B-A4B-it
- Category: sft-step-time, provisional while CPU preparation candidates are investigated
- Reference row: gemma4-26b-a4b-sft-ep2
- Team lead: @krupadav3 (Krupa Dave)
- Public submission branch: pending

## What changed and why

Training work starts from the approved official baseline. The investigation covers full BF16 Gemma SFT throughput and memory, with CPU preparation candidates examined in parallel. A training optimization has not yet been implemented or measured. Prior inference work remains on its separate development branches.

## Result

No training speed or memory improvement is reported. The execution ledger records source/image checks, CPU baselines, failures and remaining validation.

## How to reproduce

The final command is pending a validated candidate and clean-checkout rehearsal. The official reference row will supply the measured protocol.

## What it builds on

Published reuse and versions will be recorded with the selected method before final review.

## Limits

Actual GPU topology, fit, training correctness, the complete comparison grid and cold reproduction remain unverified. Source checks and one-sided preparation runs supply diagnostic evidence.

## Acknowledgment

<!-- Filled once per participant, after reading the Competition Terms and the README of this branch. -->

- Rules read and accepted by: @SurjaHead, 2026-12-01. Confirmed acceptance, Terms and competition README, deadline and public submission requirements, team definition, and selected-repository App installation in this session.
- Rules read and accepted by: @krupadav3, 2026-12-01. Confirmed in chat, line by line: accepted to the competition and read the Terms and the README of this branch; the Dec 10, 11:59 PM CET cutoff; the `halo-competition` App on the private copy under "Only select repositories" and how the work is recorded; the submission is the final code in the public fork with this file and the manifest filled in; the team definition.
