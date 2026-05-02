# Advisor Creation Hardening Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Harden the current H5 advisor creation workflow without introducing a new Agent Runtime dependency.

**Architecture:** Keep the lightweight Python runtime and local JSON artifact store. Add restart recovery, deterministic safe slugs, stricter validation, atomic publish semantics, and clearer Chinese UI states around the existing `advisor_builds` module.

**Tech Stack:** FastAPI, Pydantic, local filesystem JSON artifacts, Next.js client components, Vitest, pytest.

---

## File Map

- Modify `apps/api/app/advisor_builds/service.py`: task recovery, slug strategy, validation, atomic publishing.
- Modify `apps/api/app/advisor_builds/router.py`: add optional retry endpoint if a failed build needs to be resumed.
- Modify `apps/api/app/main.py`: run advisor build recovery on startup.
- Modify `apps/api/tests/test_advisor_builds_route.py`: cover Chinese slug, failed validation, publish idempotency, startup recovery helpers.
- Modify `apps/web/src/components/advisors/advisor-build-detail.tsx`: localize status labels and improve failed/retry guidance.
- Modify `apps/web/src/lib/api.ts`: add retry helper only if backend retry endpoint is added.
- Modify `apps/web/src/lib/api.test.ts`: cover retry helper only if added.
- Modify `docs/v1-runbook.md`: document task recovery and slug behavior.

## Task 1: Restart Recovery

**Files:**
- Modify: `apps/api/app/advisor_builds/service.py`
- Modify: `apps/api/app/main.py`
- Test: `apps/api/tests/test_advisor_builds_route.py`

- [x] **Step 1: Add a recovery helper test**

Add a test that creates a queued job file, calls `recover_pending_advisor_builds(run_inline=True)`, and expects the task to reach `needs_review`.

- [x] **Step 2: Implement recovery helper**

Add `recover_pending_advisor_builds(run_inline: bool = False) -> int` that scans `runtime/advisor-builds/*/job.json` and re-runs jobs with status `queued` or `running`. Use inline execution in tests and daemon threads at startup.

- [x] **Step 3: Wire startup recovery**

Call `recover_pending_advisor_builds()` in FastAPI startup so interrupted jobs continue after restart.

- [x] **Step 4: Run backend tests**

Run: `PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py -q`

## Task 2: Deterministic Safe Slugs

**Files:**
- Modify: `apps/api/app/advisor_builds/service.py`
- Test: `apps/api/tests/test_advisor_builds_route.py`

- [x] **Step 1: Add Chinese slug test**

Assert that a Chinese-only advisor name produces a stable ASCII slug like `advisor-<hash>` instead of a random UUID suffix.

- [x] **Step 2: Implement deterministic hash fallback**

Update `_slugify()` to keep ASCII names readable and convert non-ASCII-only names to `advisor-<sha1-prefix>`.

- [x] **Step 3: Preserve existing duplicate suffix behavior**

Keep `_make_available_slug()` suffixing with `-2`, `-3` when a slug already exists.

- [x] **Step 4: Run backend tests**

Run: `PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py -q`

## Task 3: Strict Validation And Repair Consistency

**Files:**
- Modify: `apps/api/app/advisor_builds/service.py`
- Test: `apps/api/tests/test_advisor_builds_route.py`

- [x] **Step 1: Add validation tests**

Cover missing frontmatter close, mismatched frontmatter `name`, missing profile lists, and repair fallback preserving the original job slug.

- [x] **Step 2: Implement frontmatter parser**

Add `_extract_frontmatter()` and validate that the markdown starts with `---`, contains a closing `---`, and includes `name` plus `description`.

- [x] **Step 3: Validate name matches slug**

Change `_validate_skill(markdown, profile, slug)` so generated `name` must equal `<slug>-perspective`.

- [x] **Step 4: Preserve slug during repair**

Pass the job slug into `_repair_skill_markdown()` instead of regenerating one from the display name.

- [x] **Step 5: Run backend tests**

Run: `PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py -q`

## Task 4: Atomic Publish

**Files:**
- Modify: `apps/api/app/advisor_builds/service.py`
- Test: `apps/api/tests/test_advisor_builds_route.py`

- [x] **Step 1: Add publish safety tests**

Cover publishing a missing artifact and publishing twice. First publish should succeed; second publish should return the same published detail without corrupting files.

- [x] **Step 2: Implement temp directory publish**

Copy artifacts into `<target>.tmp-<build_id>`, then atomically rename to the final target. If final target already exists for a published build, return success.

- [x] **Step 3: Run backend tests**

Run: `PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py -q`

## Task 5: Chinese UI State Labels

**Files:**
- Modify: `apps/web/src/components/advisors/advisor-build-detail.tsx`
- Modify: `apps/web/src/lib/api.ts` if retry endpoint is added.
- Test: `pnpm --filter web test`

- [x] **Step 1: Replace raw status display**

Render `queued/running/needs_review/failed/published` as `排队中/生成中/等待确认/生成失败/已发布`.

- [x] **Step 2: Improve failed and disabled publish messages**

When validation has not passed, show why publish is disabled. When failed, guide the user to return and create again unless retry is implemented.

- [x] **Step 3: Run frontend checks**

Run: `pnpm --filter web test`, `pnpm --filter web exec tsc --noEmit`, and `pnpm --filter web build`.

## Self-Review

- Spec coverage: covers the five approved A-route hardening points.
- Placeholder scan: no open TODO/TBD items.
- Type consistency: backend status names remain unchanged; frontend only changes labels.
