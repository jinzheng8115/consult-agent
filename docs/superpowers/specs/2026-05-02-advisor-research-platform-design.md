# Advisor Research Platform Design

## 1. Context

The current `ai-consult agent` already supports:

- H5 advisor creation from `/advisors/new`
- runtime generation of `profile.json` and `SKILL.md`
- build preview, publish, rebuild, archive, and history-safe lifecycle handling
- lightweight research artifacts:
  - `research-sources.json`
  - `research-summary.md`
  - `research-signals.json`

This closes the V1 lifecycle loop, but the research layer is still intentionally lightweight:

- public figures are mostly handled by heuristic classification plus sparse presets
- topic advisors do not yet have a true retrieval and extraction workflow
- custom or fictional advisors work, but their evidence model is still shallow
- there is no user-facing research workspace for source review, source pruning, or generation reruns

The next stage is not another small enhancement to `research.py`. It is a structural upgrade:

`turn advisor creation into a unified advisor research platform`

This platform must support three advisor types through one coherent system:

1. public figures
2. topic advisors
3. custom or fictional advisors

And it must support two product modes:

1. full automatic mode for most users
2. advanced research mode for users who want to inspect and steer quality

## 2. Goals

1. Improve advisor generation quality substantially for public figures, topic advisors, and custom advisors.
2. Replace the current heuristic-only research stage with a structured research pipeline:
   - planning
   - retrieval
   - extraction
   - synthesis
   - scoring
   - build generation
3. Persist reusable research assets so rebuilds and future iteration do not require full regeneration every time.
4. Provide a product surface where most users can stay in full automatic mode, while advanced users can inspect sources and research signals.
5. Keep latency and cost in a practical range. This is a balanced system, not a quality-at-any-cost system.

## 3. Non-Goals

- No generic multi-purpose agent marketplace in this phase.
- No open-ended autonomous long-running research swarms.
- No requirement to support every file type or every web source on day one.
- No replacement of the existing advisor lifecycle model; this phase upgrades research quality, not the entire product direction.
- No full collaborative moderation console or multi-user workflow in this phase.

## 4. Product Decisions Already Confirmed

- Coverage scope: `public figures + topic advisors + custom/fictional advisors`
- Optimization priority: `balanced quality / speed / cost`
- Product mode: `dual mode`
  - default full automatic
  - optional advanced research mode

## 5. Product Model

### 5.1 Default Mode

Most users should still experience advisor creation as:

1. enter a name, topic, or advisor concept
2. optionally add focus / notes / links
3. wait for the platform to research, synthesize, and generate
4. review quality and preview
5. publish or rebuild

In this path, the system is primarily black-box but explainable:

- visible source count
- visible quality tier
- visible warnings
- visible concise research summary

### 5.2 Advanced Research Mode

Advanced mode exists for users who want to shape quality without editing raw files.

They can:

- inspect the research plan
- review sources
- disable weak sources from the build
- add custom sources
- inspect synthesized research signals
- rerun generation from the current research assets
- later compare versions or diffs

The advanced mode should not expose raw implementation complexity unless necessary. The main user-facing objects remain:

- sources
- research signals
- quality score
- generated advisor output

## 6. Unified Research Pipeline

The platform should upgrade advisor creation from:

`request -> heuristic research -> profile -> skill`

to:

`request -> classify -> research plan -> retrieve -> extract -> synthesize -> score -> build generate -> publish`

### 6.1 Step 1: Advisor Classification

Every request is first classified into:

- `public_figure`
- `topic_advisor`
- `custom_or_fictional`

This classification controls:

- source strategy
- extraction expectations
- scoring thresholds
- generation prompts
- warning logic

### 6.2 Step 2: Research Planning

The planner generates a compact `research-plan.json` with target slots such as:

- identity and background
- signature beliefs
- decision patterns
- expression style
- notable cases
- boundaries and limitations
- best-fit questions
- not-best-fit questions

The planner also defines:

- expected source types
- retrieval depth
- per-source budget
- stop conditions

This prevents the system from behaving like an unbounded crawler.

### 6.3 Step 3: Retrieval

Retrieval differs by advisor type.

For `public_figure`:

- first-party pages
- interviews
- talks
- reputable profiles
- long-form articles

For `topic_advisor`:

- official documentation
- canonical frameworks
- method explainers
- reputable educational sources
- long-form practical guides

For `custom_or_fictional`:

- default: no public retrieval
- use user input, notes, and user-supplied references
- optional public retrieval only when the user explicitly enables it or supplies URLs

### 6.4 Step 4: Extraction

Each selected source is processed into a structured extraction object rather than a single summary.

At minimum it should extract:

- key claims
- principles
- decision heuristics
- tone descriptors
- examples or cases
- limits or caveats
- source quality notes

### 6.5 Step 5: Synthesis

The synthesizer merges source-level extractions into unified research signals:

- deduplicate overlapping claims
- down-weight low-quality or weakly relevant sources
- surface conflicts
- preserve useful style and boundary information

The synthesized `research-signals.json` becomes the primary generation input.

### 6.6 Step 6: Quality Scoring

Each research run should generate a structured quality score based on:

- source quality
- coverage completeness
- internal consistency
- advisor specificity
- hallucination risk

This results in a visible overall tier:

- `strong`
- `medium`
- `weak`

### 6.7 Step 7: Build Generation

`profile.json` and `SKILL.md` become derived artifacts generated from:

- user request
- research plan
- selected sources
- synthesized research signals
- quality score

This phase should also emit:

- router summary
- routing keywords
- conversation starters
- best-fit / not-best-fit guidance
- explicit honesty boundaries

## 7. Advisor-Type Strategy

The system is unified, but each advisor type is optimized differently.

### 7.1 Public Figures

Primary objective:

`feel recognizably like the person`

Important signals:

- recurring beliefs
- judgment style
- memorable cases
- public language style
- areas where the person is not a safe proxy

### 7.2 Topic Advisors

Primary objective:

`feel like a coherent expert advisor built from a mature method`

Important signals:

- framework completeness
- problem taxonomy
- step-by-step methods
- applicability boundaries
- terminology consistency

### 7.3 Custom or Fictional Advisors

Primary objective:

`faithfully follow the user-defined concept`

Important signals:

- internal consistency
- alignment with user notes
- controlled tone
- explicit boundaries
- stability across regenerations

## 8. Research Assets

The platform should separate `research assets` from `build assets`.

### 8.1 Research Assets

Persisted under the build runtime:

- `research-plan.json`
- `research-sources.json`
- `research-extractions.json`
- `research-signals.json`
- `research-score.json`
- `research-summary.md`

### 8.2 Build Assets

- `profile.json`
- `SKILL.md`
- `validation.json`

### 8.3 Why the Split Matters

This separation enables:

- rebuild without re-research
- partial refresh of sources
- source pruning and rerun
- future version diffing
- future “recover archived advisor” flows based on prior research assets

## 9. Data Model

### 9.1 `research-plan.json`

Should include:

- advisor type
- research slots
- retrieval strategy
- source caps
- timeout budget
- whether public retrieval is enabled

### 9.2 `research-sources.json`

Each source should include fields like:

- `id`
- `url`
- `title`
- `sourceType`
- `credibility`
- `status`
- `selected`
- `summary`

### 9.3 `research-extractions.json`

Each extraction should include:

- source id
- extracted beliefs
- patterns
- tone
- cases
- limits
- supporting snippets or evidence notes

### 9.4 `research-signals.json`

Should be the cross-source merged representation used for generation.

Expected sections:

- identity
- signature beliefs
- decision patterns
- expression DNA
- notable cases
- limits
- best-for hints
- not-best-for hints

### 9.5 `research-score.json`

Suggested fields:

- `sourceQualityScore`
- `coverageScore`
- `consistencyScore`
- `specificityScore`
- `hallucinationRisk`
- `overallTier`
- `warnings`

## 10. Backend Architecture

The current single workflow should be decomposed into four backend responsibilities.

### 10.1 Research Planner

Responsibilities:

- classify advisor type
- build research plan
- set retrieval budget and stop conditions

### 10.2 Research Executor

Responsibilities:

- search
- fetch
- normalize pages
- extract structured source-level outputs
- handle retries and timeouts

### 10.3 Research Synthesizer

Responsibilities:

- merge extractions
- detect conflicts
- generate score
- produce final research signals

### 10.4 Build Generator

Responsibilities:

- generate `profile.json`
- generate `SKILL.md`
- validate
- support rerun from current research assets

## 11. Frontend Product Surfaces

### 11.1 `/advisors/new`

Keep this page lightweight:

- simple default form
- clear “full automatic” default
- optional entry into advanced research mode

### 11.2 `/advisor-builds/[id]`

Upgrade this page from a task preview into a research-aware build workspace.

Default view:

- status
- advisor type
- source count
- quality tier
- warnings
- preview

Expanded advanced view:

- research plan
- source list
- selected vs ignored sources
- synthesized research signals
- rerun generation action

### 11.3 `/personas/[slug]`

Keep persona detail as the lifecycle hub, but later extend it with:

- latest research status
- rebuild from latest research
- future version history

## 12. API Direction

This phase does not require final endpoint names to be frozen, but the platform should conceptually support:

- create build
- get build status
- list build events
- get research sources
- update source selection
- add user-provided source
- rerun build from current research assets
- optionally rerun research

The existing lifecycle APIs remain valid:

- `PATCH /api/personas/{slug}`
- `POST /api/personas/{slug}/rebuild`
- `DELETE /api/personas/{slug}`

## 13. Cost, Latency, and Safety

This system is explicitly balanced, not maximally exhaustive.

### 13.1 Cost Controls

- source count caps by advisor type
- source text size cap
- extraction token budget
- optional cache by advisor slug and source URL

### 13.2 Latency Controls

- stop once coverage reaches “good enough”
- skip public retrieval for custom advisors by default
- allow build generation from partial-but-sufficient research

### 13.3 Safety

- always preserve honesty boundaries
- visibly mark weak-quality outputs
- separate “selected sources” from “retrieved sources”
- never pretend that weak evidence is strong evidence

## 14. Rollout Strategy

This should be implemented in three phases.

### Phase A: Research Asset Layer

- add `research-plan.json`
- add `research-extractions.json`
- add `research-score.json`
- refactor workflow around research assets
- keep UI changes minimal

### Phase B: Real Network Research

- add real search + fetch + extraction
- support three advisor types with different strategies
- improve build detail visibility for research quality and source structure

### Phase C: Advanced Research Workspace

- source review UI
- source pruning
- add custom sources
- rerun generation
- future diff/version support

## 15. Recommended Next Implementation Slice

The recommended next implementation slice is:

`Phase A + Phase B mainline`

Specifically:

1. research asset structure upgrade
2. real retrieval and extraction
3. stronger build generation quality
4. research-aware build detail page

This gives the biggest quality improvement without forcing the full advanced workspace in one pass.

## 16. Testing Strategy

Backend:

- advisor type classification tests
- planner output tests
- retrieval/extraction tests
- score calculation tests
- partial failure degradation tests
- rebuild-from-research-assets tests

Frontend:

- `/advisors/new` dual-mode entry behavior
- `/advisor-builds/[id]` research visibility
- source selection interactions in advanced mode
- rerun generation state changes

Smoke checks:

1. create a public figure advisor from name only
2. verify real retrieved sources are stored
3. verify research signals include recognizable persona-specific cues
4. create a topic advisor and verify framework-style signals
5. create a custom advisor and verify no forced public retrieval by default
6. disable a weak source in advanced mode and rerun build
7. verify archived advisor history still renders safely

## 17. Recommendation

Implement the platform as a `research asset system with dual-mode product UX`, not as a one-off retrieval patch and not as a heavyweight agent studio.

This is the smallest architecture that:

- meaningfully improves advisor quality
- supports all three advisor types
- stays practical on cost and latency
- leaves space for source management, diffing, and advanced rebuild workflows later
