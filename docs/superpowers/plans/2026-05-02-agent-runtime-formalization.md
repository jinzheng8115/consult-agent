# Agent Runtime Formalization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extract the current advisor creation workflow into a project-local lightweight Agent Runtime while preserving V1 API, UI, artifacts, and behavior.

**Status:** Completed and merged into `main` on 2026-05-02. The unchecked task boxes below are retained as the original implementation plan format; current canonical operation and smoke checks live in `docs/v1-runbook.md`.

**Architecture:** Add a generic `agent_runtime` package for job persistence, events, tools, and workflow execution. Move advisor-specific prompts, validation, publishing, and workflow steps into focused `advisor_builds` modules, leaving `advisor_builds/service.py` as the API-facing orchestration layer.

**Tech Stack:** FastAPI, Pydantic, local JSON artifact store, pytest, Next.js/Vitest for regression checks.

---

## File Structure

- Create `apps/api/app/agent_runtime/__init__.py`: package marker.
- Create `apps/api/app/agent_runtime/schemas.py`: generic runtime dataclasses and Pydantic models.
- Create `apps/api/app/agent_runtime/artifacts.py`: safe local artifact store for `job.json`, artifacts, sources, and event logs.
- Create `apps/api/app/agent_runtime/tools.py`: minimal tool registry.
- Create `apps/api/app/agent_runtime/engine.py`: sequential workflow engine and recovery.
- Create `apps/api/app/advisor_builds/prompts.py`: prompt builders for profile, skill, and repair.
- Create `apps/api/app/advisor_builds/validator.py`: Skill/profile validation.
- Create `apps/api/app/advisor_builds/publisher.py`: atomic publish logic.
- Create `apps/api/app/advisor_builds/workflow.py`: advisor creation workflow steps and deterministic fallback generation.
- Modify `apps/api/app/advisor_builds/service.py`: become thin job service using runtime modules.
- Modify `apps/api/app/main.py`: keep startup recovery through the service.
- Add `apps/api/tests/test_agent_runtime.py`: runtime artifact, engine, and tool tests.
- Update `apps/api/tests/test_advisor_builds_route.py`: preserve current behavior tests.
- Update `docs/v1-runbook.md`: mention internal Runtime module after refactor.

## Task 1: Runtime Core

**Files:**
- Create: `apps/api/app/agent_runtime/__init__.py`
- Create: `apps/api/app/agent_runtime/schemas.py`
- Create: `apps/api/app/agent_runtime/artifacts.py`
- Create: `apps/api/app/agent_runtime/tools.py`
- Create: `apps/api/tests/test_agent_runtime.py`

- [x] **Step 1: Add Runtime schemas**

Create `RuntimeJob`, `RuntimeEvent`, `RuntimeContext`, `RuntimeStep`, and `ToolRegistry` support types without advisor-specific names.

- [x] **Step 2: Add ArtifactStore**

Implement safe path handling, JSON/text read/write helpers, event append/read, and pending job scan limited to the runtime root.

- [x] **Step 3: Add ToolRegistry**

Implement register/call behavior and reject unknown tools with a clear error.

- [x] **Step 4: Test Runtime primitives**

Add tests for safe artifact writes, event log roundtrip, pending job scan, and unknown tool rejection.

## Task 2: Runtime Engine

**Files:**
- Create: `apps/api/app/agent_runtime/engine.py`
- Update: `apps/api/tests/test_agent_runtime.py`

- [x] **Step 1: Add sequential engine**

Implement `RuntimeEngine.run(job_id, steps)` that marks the job running, records current step, executes each step, and lets steps update artifacts.

- [x] **Step 2: Add failure handling**

If a step raises, set job status to `failed`, set `current_step=failed`, persist error, and append a failed event.

- [x] **Step 3: Add recovery helper**

Implement `recover_pending_jobs(run_inline=False)` using `ArtifactStore.iter_pending_jobs()`.

- [x] **Step 4: Test engine**

Cover successful ordered execution and failed step persistence.

## Task 3: Advisor Build Business Modules

**Files:**
- Create: `apps/api/app/advisor_builds/prompts.py`
- Create: `apps/api/app/advisor_builds/validator.py`
- Create: `apps/api/app/advisor_builds/publisher.py`
- Create: `apps/api/app/advisor_builds/workflow.py`
- Modify: `apps/api/app/advisor_builds/service.py`
- Test: `apps/api/tests/test_advisor_builds_route.py`

- [x] **Step 1: Move prompt construction**

Move profile, skill, and repair message creation into `prompts.py`; prompt functions return `list[ChatMessage]` and do not call LLM.

- [x] **Step 2: Move validation**

Move `_extract_frontmatter()` and `_validate_skill()` into `validator.py` as public `validate_skill(markdown, profile, slug)`.

- [x] **Step 3: Move publishing**

Move atomic publish and cache refresh into `publisher.py`.

- [x] **Step 4: Move workflow steps**

Move URL fetch, research summary, profile generation, skill generation, repair, fallback content, and source writing into `workflow.py`.

- [x] **Step 5: Thin service**

Keep `service.py` responsible for feature flag, job creation, status mapping, workflow launch, recovery launch, and publish delegation.

## Task 4: Compatibility And Docs

**Files:**
- Modify: `apps/api/app/main.py`
- Modify: `docs/v1-runbook.md`
- Test: full backend and web commands.

- [x] **Step 1: Preserve startup recovery**

Keep `recover_pending_advisor_builds()` as the startup entrypoint in `main.py`.

- [x] **Step 2: Document Runtime split**

Add a short note to `docs/v1-runbook.md` that advisor creation now uses internal Agent Runtime modules.

- [x] **Step 3: Run full verification**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests -q
pnpm --filter web test
pnpm --filter web exec tsc --noEmit
pnpm --filter web build
pnpm --filter web exec playwright test
```

## Self-Review

- Spec coverage: maps to runtime schemas, artifact store, tools, engine, advisor workflow, prompts, validator, publisher, thin service, and compatibility tests.
- Placeholder scan: no open TODO/TBD placeholders.
- Type consistency: runtime uses generic names; advisor-specific behavior stays under `advisor_builds`.
