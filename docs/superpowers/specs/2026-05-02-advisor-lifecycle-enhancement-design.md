# Advisor Lifecycle Enhancement Design

## 1. Context

The current `ai-consult agent` V1 already supports:

- homepage question intake
- semantic advisor routing
- single-advisor chat
- multi-advisor consultation
- advisor discovery and advisor detail pages
- H5 advisor creation via `/advisors/new`
- runtime generation of `profile.json` and `SKILL.md`

The current gap is not feature coverage, but lifecycle quality:

1. Newly created advisors are often too generic when users only provide a name.
2. Single-chat navigation exists in code, but the overall return path between homepage, advisor detail, compare, and chat still feels fragmented.
3. Created advisors have no complete maintenance lifecycle for update, rebuild, or delete.

The recently created `段永平` advisor exposed all three issues at once:

- `profile.json` had some domain signals, but `SKILL.md` degraded into a generic fallback draft.
- The user could enter single chat, but the navigation model did not feel clearly structured.
- There was no product-level update/delete workflow after publish.

This design upgrades advisor creation into an advisor lifecycle system.

## 2. Goals

1. Users can create a stronger public-figure advisor by typing only a name.
2. The system should automatically enrich public-figure advisors with web research by default.
3. Single-chat navigation should clearly support return to homepage and return to the previous context when relevant.
4. Published advisors should support quick metadata edit, full rebuild, and soft delete.
5. Historical chats must remain readable even if the advisor is deleted.

## 3. Non-Goals

- No full generic agent-runtime marketplace in this iteration.
- No arbitrary autonomous multi-hour research jobs.
- No hard delete of advisor history.
- No requirement to generate all six `huashu-nuwa` research files in V1.1. We can phase into richer artifacts later.

## 4. Product Decisions Already Confirmed

- Advisor creation mode: `full automatic enrichment`
- Management entry pattern: `light entry in advisor list + full management in advisor detail`
- Update mode: `both quick edit and full rebuild`
- Delete behavior: `keep history, mark advisor deleted`

## 5. Reference Principle From Original Project

The original `huashu-nuwa` workflow is research-first:

- public figures default to web research
- research artifacts are persisted
- skill generation uses the research output rather than only user input

This project should not fully clone `huashu-nuwa`, but it should adopt the same principle:

`advisor quality comes from research artifacts, not from a single prompt over a name string`

## 6. End-to-End Lifecycle

```mermaid
flowchart TD
  A["/advisors/new 输入名字"] --> B["识别 advisor 类型"]
  B -->|公众人物/已知主题| C["自动联网调研"]
  B -->|普通自定义顾问| D["直接生成基础画像"]
  C --> E["生成 research artifacts"]
  D --> F["生成 profile + skill"]
  E --> F
  F --> G["任务页预览 /advisor-builds/:id"]
  G --> H["发布到 examples/custom"]
  H --> I["顾问详情 /personas/:slug"]
  I --> J["单聊 /chat?persona=..."]
  I --> K["多顾问咨询 /compare"]
  I --> L["快速编辑"]
  I --> M["重新调研并重建"]
  I --> N["软删除"]
```

## 7. Advisor Research Pipeline

### 7.1 Purpose

The research pipeline exists to make public-figure advisors feel specific rather than generic.

### 7.2 Entry Classification

When the user submits `/advisors/new`, backend performs a lightweight classification:

- `public_figure`
- `known_topic_or_brand`
- `custom_or_fictional`

Default behavior:

- `public_figure`: run automatic web enrichment
- `known_topic_or_brand`: run lighter research strategy
- `custom_or_fictional`: skip web research and generate from user input

### 7.3 Research Planning

Before fetching pages, build a small research brief with these dimensions:

- identity and key background
- signature beliefs and principles
- decision patterns and representative cases
- expression DNA and recurring language
- boundaries, limitations, and controversy

This keeps research targeted instead of broad crawling.

### 7.4 Retrieval Strategy

Two-layer retrieval:

1. `discovery`
   - search engine / web search provider returns candidate links
2. `content extraction`
   - fetch article bodies
   - strip noise
   - keep only high-value text fragments

Source priority:

1. first-party content
2. long interviews / talks / Q&A
3. reputable media or institutions
4. high-quality analysis
5. low-priority aggregators

### 7.5 Research Artifacts

Minimum V1.1 persisted artifacts per build:

- `research-sources.json`
- `research-summary.md`
- `research-signals.json`

Optional richer phase:

- `references/research/01-06.md`

Suggested `research-signals.json` structure:

```json
{
  "identity": [],
  "signatureBeliefs": [],
  "decisionPatterns": [],
  "expressionDna": [],
  "notableCases": [],
  "limits": [],
  "qualityScore": "medium"
}
```

### 7.6 Generation Inputs

Both `profile.json` and `SKILL.md` generation should consume:

- user request
- research summary
- structured research signals

This allows generated skills to express:

- recurring principles
- recognizable tone
- stronger evidence for mental models
- clearer honesty boundaries

### 7.7 Quality Tiers

Research output should be scored:

- `strong`
- `medium`
- `weak`

And surfaced to the user:

- `strong`: ready for publish
- `medium`: publishable with reminder
- `weak`: basic draft only, recommend rebuild or more source material

### 7.8 Timeout, Cost, and Cache

Protections:

- time budget for research stage
- source count cap
- cache by advisor name / slug for recent builds

If the model or research layer times out:

- continue the build
- degrade to a basic draft
- append an explicit quality warning
- preserve the build in `needs_review` rather than `failed` where possible

## 8. Chat Navigation and Interaction Closure

### 8.1 Problem

The current chat page has a homepage link, but the full navigation model is not clear enough to users.

### 8.2 Navigation Model

Single chat header should always expose:

- `返回首页`
- current advisor identity
- `结束对话`

Conditional secondary return links:

- from advisor detail: `返回顾问详情`
- from compare handoff: `返回多顾问咨询`

### 8.3 Entry Semantics

- homepage auto-match -> chat shows `系统为你匹配了这位顾问`
- advisor detail -> chat shows `你正在和这位顾问单聊`
- compare handoff -> chat shows `你已从多顾问咨询切换到单聊`

### 8.4 Composer Behavior

- entering from advisor detail must not auto-send any old question
- entering from compare handoff restores that advisor's prior compare answers
- composer stays empty and waits for a new user question

### 8.5 Homepage Closure

After chat ends or returns:

- homepage recent session must reflect the latest session
- "continue previous thread" must point to the actual latest session

## 9. Advisor Management Closure

### 9.1 Entry Design

`/advisors` list page:

- show lightweight management entry only
- no destructive action directly on cards

`/personas/[slug]` detail page:

- main management hub
- quick edit
- rebuild with fresh research
- delete advisor

### 9.2 Quick Edit

Quick edit changes metadata only:

- display name
- summary
- categories
- bestFor / notBestFor
- notes

No research rerun, no full skill regeneration.

### 9.3 Full Rebuild

Full rebuild preserves advisor identity but reruns:

- research
- profile generation
- skill generation
- validation

The rebuild should create a new build job and preview page before re-publish.

### 9.4 Delete Model

Delete must be soft delete, not hard delete.

User-facing behavior:

- advisor disappears from active advisor list
- historical chat remains visible
- advisor cannot be selected for new chat

System-facing behavior:

- advisor state becomes `archived`
- advisor metadata remains resolvable for history rendering
- history UI can show `已删除顾问（原：段永平）`

### 9.5 Delete Confirmation

Delete requires a confirmation step stating:

- the advisor will be removed from active discovery
- history will remain available
- new conversations with this advisor will be disabled

## 10. Backend Changes

### 10.1 New or Extended Build Steps

Current build steps:

- intake
- profile_generate
- synthesize_skill
- validate

New build steps:

- intake
- advisor_classify
- research_discovery
- research_extract
- profile_generate
- synthesize_skill
- validate

### 10.2 New Build Artifacts

Under `runtime/advisor-builds/<id>/`:

- `research-sources.json`
- `research-summary.md`
- `research-signals.json`

Published advisor directory in V1.1 should include:

- `references/research/summary.md`
- `references/research/signals.json`

This keeps published custom advisors self-contained without requiring all six long-form research files on day one.

### 10.3 Persona Metadata

Published advisor metadata should support lifecycle state:

- `active`
- `archived`

In V1.1, lifecycle metadata should be embedded into `profile.json`, for example:

- `lifecycleState`
- `archivedAt`
- `archivedReason`

### 10.4 API Surface

New or extended endpoints:

- `POST /api/advisor-builds`
  - create build with automatic research when applicable
- `POST /api/personas/{slug}/rebuild`
  - create a rebuild job from existing advisor
- `PATCH /api/personas/{slug}`
  - quick metadata edit
- `DELETE /api/personas/{slug}`
  - soft delete advisor

Existing list/detail endpoints should filter archived advisors from active discovery by default while still allowing archived lookup for history rendering.

## 11. Frontend Changes

### 11.1 Advisor Creation Page

Keep the input simple:

- required: advisor name
- optional: main use case

UI copy should explain that public figures are automatically enriched with web research by default.

### 11.2 Build Detail Page

Add visible research quality information:

- source count
- research quality tier
- whether result is fallback/basic draft

If degraded:

- show clear warning
- recommend `rebuild later`

### 11.3 Advisor Detail Page

Upgrade detail page into a true lifecycle hub:

- chat with this advisor
- join multi-advisor consultation
- quick edit
- rebuild advisor
- delete advisor

### 11.4 Chat Page

Promote navigation actions into a stable, obvious top area.

### 11.5 List Page

Add light management affordance without making the discovery UI feel like an admin table.

## 12. Error Handling

### 12.1 Research Failure

- if research fails completely, continue with basic draft
- append warning to events and quality warnings

### 12.2 LLM Timeout

- continue with fallback skill generation
- surface "basic draft" state to user

### 12.3 Delete Edge Cases

- if advisor is already archived, delete endpoint is idempotent
- if history references archived advisor, render stub identity safely

### 12.4 Rebuild Race

- rebuild should not overwrite the live advisor until the new draft passes preview and publish

## 13. Testing Strategy

Backend:

- advisor classification tests
- research artifact generation tests
- fallback behavior when research or LLM times out
- rebuild endpoint tests
- soft delete endpoint tests
- archived advisor history rendering tests

Frontend:

- `/advisors/new` copy and create flow
- `/advisor-builds/[id]` research quality states
- `/personas/[slug]` management actions
- `/chat` navigation by entry source
- homepage recent session correctness after chat end

Smoke checks:

1. create `段永平` with only a name
2. verify research artifacts exist
3. verify generated skill contains more specific persona signals
4. quick edit advisor metadata
5. rebuild advisor into a new preview
6. archive advisor
7. confirm old history still renders

## 14. Rollout Order

Recommended implementation order:

1. research pipeline minimum viable version
2. build detail research quality visibility
3. advisor detail management hub
4. quick edit flow
5. full rebuild flow
6. soft delete with history compatibility
7. chat navigation polish

This order solves the biggest quality problem first while keeping product risk controlled.

## 15. Recommendation

Implement the `enhanced creation + light management closure` path rather than a full admin-style advisor studio.

This keeps the product focused on consultation while still making advisors feel maintainable, trustworthy, and specific.
