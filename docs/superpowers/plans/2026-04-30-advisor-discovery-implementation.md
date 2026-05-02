# Advisor Discovery Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build homepage random advisor recommendations, add a full advisor discovery page with category-first browsing, and remove visible LLM model names from chat UI.

**Architecture:** Keep the backend API unchanged and implement advisor discovery entirely in the web app. Add a small front-end advisor metadata layer for display names, summaries, and categories, then reuse it across homepage, advisor detail, and the new `/advisors` page.

**Tech Stack:** Next.js App Router, React, TypeScript, Vitest, existing local CSS system

---

### Task 1: Advisor Metadata Layer

**Files:**
- Create: `apps/web/src/lib/advisor-catalog.ts`
- Modify: `apps/web/src/app/page.tsx`
- Modify: `apps/web/src/app/personas/[slug]/page.tsx`
- Test: `apps/web/src/lib/persona-selection.test.ts`

- [ ] Define front-end advisor metadata with display name, summary, and categories
- [ ] Reuse metadata helpers in homepage and persona detail page
- [ ] Keep existing automatic persona selection logic intact

### Task 2: Homepage Random Recommendations

**Files:**
- Modify: `apps/web/src/app/page.tsx`
- Modify: `apps/web/src/components/home/home-shell.tsx`
- Modify: `apps/web/src/app/page.test.tsx`

- [ ] Shuffle advisors per request/render and show up to 6 cards
- [ ] Add `查看全部顾问` entry in the homepage discovery section
- [ ] Preserve current direct-question flow and recent session behavior

### Task 3: Advisor Discovery Page

**Files:**
- Create: `apps/web/src/app/advisors/page.tsx`
- Create: `apps/web/src/app/advisors/page.test.tsx`
- Create: `apps/web/src/components/advisors/advisor-discovery.tsx`
- Modify: `apps/web/src/components/persona/persona-card.tsx`
- Modify: `apps/web/src/app/globals.css`

- [ ] Build `/advisors` page with two modes: `按类别挑选` and `查看全部`
- [ ] Add category chips and client-side filter switching
- [ ] Render advisor cards that can enter persona detail or start chat

### Task 4: Remove Visible Model Name

**Files:**
- Modify: `apps/web/src/components/chat/chat-experience.tsx`
- Modify: `apps/web/src/app/chat/page.test.tsx`

- [ ] Stop rendering LLM model names in visible chat bubbles
- [ ] Keep chat history persistence and existing tests green

### Task 5: Verification

**Files:**
- Modify: `apps/web/src/app/compare/page.test.tsx`
- Modify: `apps/web/src/app/personas/[slug]/page.test.tsx`
- Modify: `apps/web/src/app/page.test.tsx`
- Modify: `apps/web/src/app/globals.css`

- [ ] Run targeted web tests for homepage, chat, compare, persona detail, advisor discovery, and history
- [ ] Run `pnpm --filter web build`
- [ ] Fix any UI copy or layout regressions discovered during verification
