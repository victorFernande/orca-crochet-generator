# Crochet intensity and exact geometry export Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a 0–100% crochet intensity control and preserve approved coordinates exactly through 3MF export.

**Architecture:** Keep the existing geometry pipeline and three action buttons. Normalize `crochet_intensity` (integer percentage, default 100), scale only modifier displacement, and bind preview approval to that percentage. Use nine significant digits for float32 3MF coordinates and retain full float32 values in small preview payloads.

**Tech Stack:** Python 3.12, NumPy, offline HTML/JS, unittest, Node VM and isolated headless Chromium checks.

**Spec:** `docs/superpowers/specs/2026-12-01-intensidade-e-fidelidade-design.md`, authorized by Victor's instruction to proceed on 01/12/2026.

## Global Constraints

- Intensity 0–100%, initial 100%; 20% scales default relief from 0.5 to 0.1 mm; 0% preserves input geometry and topology.
- Preserve explicit import, one logical object, conditional object selector, surface selection, explicit Preview and Apply approved copy.
- No native desktop/browser control, native installation, profile changes, merge or release publication in this task.
- Keep all ten offline locales, support footer, SDK/main-thread boundary, background cancellation and geometry lock.
- Preserve pre-existing dirty documentation and support changes; work on `feat/crochet-intensity-20261201`, based on `f2a7ad8`.
- Deliver source, built artifacts and a new PR; no tag or cloud upload. Native distortion remains unconfirmed without the affected model.

## Review Focus

- Percentage 0 remains zero; invalid/non-finite inputs sanitize to the existing default of 100%.
- Rapid slider changes during a worker run must prevent stale geometry from authorizing Apply.
- Language changes preserve intensity, selected surfaces and approved geometry.
- Tiny, negative and translated coordinates survive 3MF without coordinate collapse; sparse paint slots remain unchanged.
- Page/dock retain exactly three action buttons and one intensity slider with keyboard operation and a localized label.

### Task 1: Intensity, approval and UI

**Files:** `src/crochet_studio/{schema,studio_engine,preview_jobs,plugin_main,studio_workflow,studio_ui}.py`, `src/crochet_studio/locales/*.json`, `tests/test_intensity.py`, `tests/test_simple_plate_workflow.py`, `scripts/check_workflow.cjs`.

**Interfaces:** `normalize_params` supplies `crochet_intensity: int`; `PreviewJobs.completed_meshes(request_id, surface_ids, crochet_intensity=100)` returns only geometry approved for that percentage. Apply messages carry `crochet_intensity` explicitly, including zero. UI `setIntensity(value)` invalidates old preview without recalculation; `selectionSignature()` includes the percentage.

- [ ] Add tests for default/clamp/invalid input, zero identity, proportional displacement, unchanged protected surfaces and source; cache/request/intensity mismatch and cancellation.
- [ ] Extend Node workflow test for slider invalidation while running/completed, unchanged value, explicit Preview/Apply percentage and original restoration. Run new tests and observe missing-feature failures.
- [ ] Implement normalized percentage, zero early return and amplitude scaling after existing parameter normalization; do not alter pattern pitch, masks or original geometry.
- [ ] Bind both native apply paths and UI approval to intensity; add one range control before Preview, synchronize its value on refresh, disable while importing/applying and preserve it across language changes.
- [ ] Localize label, subtle/strong endpoints and help in ten catalogs. Update minimal-UI contract to allow exactly this slider. Run focused Python and Node tests.
- [ ] Commit only this task's source/tests; leave pre-existing documentation unstaged.

**Verification:** Python unittest `test_intensity.py`, existing `test_preview_and_languages.py`, and `node scripts/check_workflow.cjs` pass with no failures.

### Task 2: Exact preview and 3MF coordinates

**Files:** `src/crochet_studio/{studio_engine,exporters}.py`, `tests/test_export_precision.py`.

**Interfaces:** `mesh_preview` small payload coordinates deserialize to the exact mesh float32 values; `write_orca_3mf` writes nine significant coordinate digits without changing units, faces, material metadata or object grouping.

- [ ] Add a failing round-trip test with tiny nondegenerate edges, negative/far coordinates, multiple parts and sparse paint slots; compare vertices/faces/material IDs exactly. Add a small-preview exact-coordinate assertion and binary-STL round-trip coverage.
- [ ] Run tests and observe loss from `.4f` and preview rounding.
- [ ] Replace only coordinate formatting/preview rounding. Run precision and existing import/export/material regressions.
- [ ] Commit the task's tested change.

**Verification:** `test_export_precision.py`, `test_delicate_relief.py` and existing material tests pass.

### Task 3: Integration, package and review

**Files:** feature spec, this plan, `docs/INTENSITY_1.5.0.md`, README, changelog, version declarations and generated official dist artifacts.

- [ ] Update feature documentation and all version declarations to 1.5.0; preserve prior release history and support footer/descriptions.
- [ ] Run `scripts/verify_local.py` with Python 3.12, then Node workflow and isolated headless page/dock/ten-language checks. Verify source/wheel/bundle consistency and SDK boundary; do not install.
- [ ] Perform a fresh whole-branch review, address significant findings with failing regressions first, and record outcomes.
- [ ] Commit validated deliverables, push the feature branch and create a PR against main; inspect CI to completion and report its result separately from native validation.

**Verification:** existing plugin/publisher suites, build/smoke, workflow, page/dock checks and branch CI pass; PR contains only intended changes. No native distortion claim without real-case evidence.
