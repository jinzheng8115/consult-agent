# V1 Advisor Chat App Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a shippable V1 H5 advisor chat app with a curated persona library, single-persona chat, multi-persona compare mode, conversation history, and conditional retrieval.

**Architecture:** Use a modular monorepo with a Next.js H5 client, a FastAPI backend, and shared structured persona content generated from the existing `examples/` assets. Keep V1 as a modular monolith: one web app, one API app, one shared persona-content package, and clear module boundaries for persona, chat, session, and retrieval logic.

**Tech Stack:** Next.js 16 + TypeScript + Tailwind CSS, FastAPI + Pydantic + SQLAlchemy, PostgreSQL, Redis, pnpm workspaces, pytest, Vitest, Playwright, pgvector-ready schema.

---

## File Structure

Create and use this structure:

- `apps/web/`
  - H5 frontend
- `apps/api/`
  - FastAPI backend
- `packages/personas/`
  - Structured persona JSON generated from `examples/`
- `packages/shared/`
  - Shared TypeScript types for web app
- `scripts/build_personas.py`
  - Extracts structured persona data from example `SKILL.md` files
- `docs/superpowers/specs/2026-04-29-v1-advisor-chat-app-design.md`
  - Approved design spec
- `docs/superpowers/plans/2026-04-29-v1-advisor-chat-app.md`
  - This implementation plan

## Delivery Sequence

Implement in this order:

1. Workspace and app scaffolding
2. Persona content extraction pipeline
3. API data model and read endpoints
4. Chat orchestration and conditional retrieval
5. H5 homepage and persona browse flows
6. Single chat and multi-persona compare UI
7. Sessions, favorites, and retention helpers
8. End-to-end verification and docs

### Task 1: Create Monorepo Skeleton

**Files:**
- Create: `package.json`
- Create: `pnpm-workspace.yaml`
- Create: `apps/web/package.json`
- Create: `apps/api/pyproject.toml`
- Create: `packages/shared/package.json`
- Create: `README.md`
- Test: `package.json`

- [ ] **Step 1: Write the failing workspace validation check**

Use this shell check as the first failing validation:

```bash
test -f package.json && test -f pnpm-workspace.yaml && test -f apps/web/package.json && test -f apps/api/pyproject.toml
```

Expected: non-zero exit because the workspace files do not exist yet.

- [ ] **Step 2: Create the root workspace manifest**

Write `package.json`:

```json
{
  "name": "nuwa-v1-advisor-chat",
  "private": true,
  "packageManager": "pnpm@10.0.0",
  "scripts": {
    "lint": "pnpm -r lint",
    "test": "pnpm -r test",
    "dev:web": "pnpm --filter web dev",
    "build:web": "pnpm --filter web build"
  }
}
```

Write `pnpm-workspace.yaml`:

```yaml
packages:
  - apps/*
  - packages/*
```

- [ ] **Step 3: Create minimal app/package manifests**

Write `apps/web/package.json`:

```json
{
  "name": "web",
  "private": true,
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "lint": "next lint",
    "test": "vitest run"
  }
}
```

Write `apps/api/pyproject.toml`:

```toml
[project]
name = "nuwa-api"
version = "0.1.0"
requires-python = ">=3.11"

[tool.pytest.ini_options]
testpaths = ["tests"]
```

Write `packages/shared/package.json`:

```json
{
  "name": "@nuwa/shared",
  "private": true,
  "type": "module"
}
```

- [ ] **Step 4: Add a root README describing the V1 apps**

Write `README.md`:

```md
# Nuwa V1 Advisor Chat

- `apps/web`: H5 advisor chat frontend
- `apps/api`: FastAPI backend
- `packages/personas`: structured persona content
- `packages/shared`: shared frontend types
```

- [ ] **Step 5: Re-run the workspace validation**

Run:

```bash
test -f package.json && test -f pnpm-workspace.yaml && test -f apps/web/package.json && test -f apps/api/pyproject.toml && echo OK
```

Expected: prints `OK`

- [ ] **Step 6: Commit**

```bash
git add package.json pnpm-workspace.yaml apps/web/package.json apps/api/pyproject.toml packages/shared/package.json README.md
git commit -m "chore: scaffold monorepo for V1 advisor app"
```

### Task 2: Scaffold Persona Extraction Pipeline

**Files:**
- Create: `scripts/build_personas.py`
- Create: `packages/personas/output/.gitkeep`
- Create: `packages/personas/README.md`
- Create: `apps/api/tests/test_build_personas.py`
- Test: `apps/api/tests/test_build_personas.py`

- [ ] **Step 1: Write the failing persona extraction test**

Write `apps/api/tests/test_build_personas.py`:

```python
from pathlib import Path

from scripts.build_personas import slugify


def test_slugify_persona_name():
    assert slugify("Steve Jobs") == "steve-jobs"


def test_examples_directory_exists():
    assert Path("examples").exists()
```

- [ ] **Step 2: Run the failing test**

Run:

```bash
pytest apps/api/tests/test_build_personas.py -v
```

Expected: FAIL with import error because `scripts/build_personas.py` does not exist yet.

- [ ] **Step 3: Write the minimal extractor module**

Write `scripts/build_personas.py`:

```python
from __future__ import annotations

import re
from pathlib import Path


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def main() -> int:
    output_dir = Path("packages/personas/output")
    output_dir.mkdir(parents=True, exist_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

Write `packages/personas/README.md`:

```md
# Personas Package

This package stores structured persona JSON generated from `examples/`.
```

- [ ] **Step 4: Run the test to verify it passes**

Run:

```bash
pytest apps/api/tests/test_build_personas.py -v
```

Expected: PASS

- [ ] **Step 5: Extend the extractor with structured persona output**

Add this function to `scripts/build_personas.py`:

```python
import json


def write_persona_stub(name: str) -> Path:
    output_path = Path("packages/personas/output") / f"{slugify(name)}.json"
    output_path.write_text(
        json.dumps(
            {
                "name": name,
                "slug": slugify(name),
                "summary": "",
                "mental_models": [],
                "decision_heuristics": [],
                "expression_dna": {},
                "boundaries": [],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return output_path
```

- [ ] **Step 6: Create output directory placeholder and commit**

Run:

```bash
mkdir -p packages/personas/output && touch packages/personas/output/.gitkeep
git add scripts/build_personas.py packages/personas/README.md packages/personas/output/.gitkeep apps/api/tests/test_build_personas.py
git commit -m "feat: add persona extraction scaffold"
```

### Task 3: Define Shared Persona Types and Seed Data Contract

**Files:**
- Create: `packages/shared/src/persona.ts`
- Create: `packages/shared/src/index.ts`
- Create: `apps/web/src/lib/persona-schema.test.ts`
- Test: `apps/web/src/lib/persona-schema.test.ts`

- [ ] **Step 1: Write the failing shared type test**

Write `apps/web/src/lib/persona-schema.test.ts`:

```ts
import { describe, expect, it } from "vitest";
import type { PersonaProfile } from "@nuwa/shared";

describe("PersonaProfile", () => {
  it("accepts required fields", () => {
    const profile: PersonaProfile = {
      name: "Steve Jobs",
      slug: "steve-jobs",
      summary: "Product advisor",
      mentalModels: [],
      decisionHeuristics: [],
      expressionDna: {
        tone: "direct"
      },
      boundaries: []
    };

    expect(profile.slug).toBe("steve-jobs");
  });
});
```

- [ ] **Step 2: Run the failing test**

Run:

```bash
pnpm --filter web test apps/web/src/lib/persona-schema.test.ts
```

Expected: FAIL because `@nuwa/shared` exports do not exist yet.

- [ ] **Step 3: Create the shared type module**

Write `packages/shared/src/persona.ts`:

```ts
export type PersonaExpressionDna = {
  tone: string;
  rhythm?: string;
  vocabulary?: string[];
};

export type PersonaProfile = {
  name: string;
  slug: string;
  summary: string;
  mentalModels: string[];
  decisionHeuristics: string[];
  expressionDna: PersonaExpressionDna;
  boundaries: string[];
};
```

Write `packages/shared/src/index.ts`:

```ts
export * from "./persona";
```

- [ ] **Step 4: Re-run the test**

Run:

```bash
pnpm --filter web test apps/web/src/lib/persona-schema.test.ts
```

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add packages/shared/src/persona.ts packages/shared/src/index.ts apps/web/src/lib/persona-schema.test.ts
git commit -m "feat: add shared persona types"
```

### Task 4: Build FastAPI Persona Read Endpoints

**Files:**
- Create: `apps/api/app/main.py`
- Create: `apps/api/app/personas/router.py`
- Create: `apps/api/app/personas/service.py`
- Create: `apps/api/tests/test_persona_routes.py`
- Test: `apps/api/tests/test_persona_routes.py`

- [ ] **Step 1: Write the failing API route test**

Write `apps/api/tests/test_persona_routes.py`:

```python
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_list_personas_returns_ok():
    response = client.get("/api/personas")
    assert response.status_code == 200
    assert isinstance(response.json()["items"], list)
```

- [ ] **Step 2: Run the failing test**

Run:

```bash
pytest apps/api/tests/test_persona_routes.py -v
```

Expected: FAIL because `app.main` does not exist yet.

- [ ] **Step 3: Create the app and persona router**

Write `apps/api/app/personas/service.py`:

```python
def list_personas() -> list[dict]:
    return [
        {
            "name": "Steve Jobs",
            "slug": "steve-jobs",
            "summary": "Product advisor",
        }
    ]
```

Write `apps/api/app/personas/router.py`:

```python
from fastapi import APIRouter

from .service import list_personas

router = APIRouter(prefix="/api/personas", tags=["personas"])


@router.get("")
def get_personas():
    return {"items": list_personas()}
```

Write `apps/api/app/main.py`:

```python
from fastapi import FastAPI

from app.personas.router import router as persona_router

app = FastAPI(title="Nuwa API")
app.include_router(persona_router)
```

- [ ] **Step 4: Re-run the test**

Run:

```bash
pytest apps/api/tests/test_persona_routes.py -v
```

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add apps/api/app/main.py apps/api/app/personas/router.py apps/api/app/personas/service.py apps/api/tests/test_persona_routes.py
git commit -m "feat: add persona list API"
```

### Task 5: Add Chat Classification and Conditional Retrieval

**Files:**
- Create: `apps/api/app/chat/classifier.py`
- Create: `apps/api/app/chat/retrieval.py`
- Create: `apps/api/app/chat/router.py`
- Create: `apps/api/tests/test_chat_classifier.py`
- Create: `apps/api/tests/test_chat_route.py`
- Modify: `apps/api/app/main.py`
- Test: `apps/api/tests/test_chat_classifier.py`
- Test: `apps/api/tests/test_chat_route.py`

- [ ] **Step 1: Write the failing classifier tests**

Write `apps/api/tests/test_chat_classifier.py`:

```python
from app.chat.classifier import classify_question


def test_classify_framework_question():
    assert classify_question("费曼会怎么解释量子计算？") == "framework"


def test_classify_recent_fact_question():
    assert classify_question("OpenAI 和 Anthropic 现在谁方向更对？") == "mixed"
```

- [ ] **Step 2: Run the failing classifier tests**

Run:

```bash
pytest apps/api/tests/test_chat_classifier.py -v
```

Expected: FAIL because chat classifier module does not exist yet.

- [ ] **Step 3: Implement minimal classifier and retrieval stub**

Write `apps/api/app/chat/classifier.py`:

```python
def classify_question(question: str) -> str:
    recent_markers = ["现在", "最近", "today", "latest", "目前"]
    if any(marker in question for marker in recent_markers):
        return "mixed"
    return "framework"
```

Write `apps/api/app/chat/retrieval.py`:

```python
def retrieve_context(question: str) -> dict:
    return {
        "used_retrieval": True,
        "summary": f"Retrieved context for: {question}",
        "sources": [],
    }
```

- [ ] **Step 4: Write the failing chat route test**

Write `apps/api/tests/test_chat_route.py`:

```python
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_chat_route_returns_message_payload():
    response = client.post(
        "/api/chat",
        json={"mode": "single_persona", "question": "费曼会怎么解释量子计算？", "personaSlugs": ["feynman"]},
    )
    assert response.status_code == 200
    assert "answer" in response.json()
    assert "classification" in response.json()
```

- [ ] **Step 5: Implement chat route and wire it into app**

Write `apps/api/app/chat/router.py`:

```python
from fastapi import APIRouter
from pydantic import BaseModel

from .classifier import classify_question
from .retrieval import retrieve_context

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    mode: str
    question: str
    personaSlugs: list[str]


@router.post("")
def create_chat_response(request: ChatRequest):
    classification = classify_question(request.question)
    retrieval = None
    if classification in {"fact", "mixed"}:
        retrieval = retrieve_context(request.question)

    return {
        "classification": classification,
        "usedRetrieval": retrieval is not None,
        "answer": f"[{','.join(request.personaSlugs)}] {request.question}",
    }
```

Modify `apps/api/app/main.py`:

```python
from fastapi import FastAPI

from app.chat.router import router as chat_router
from app.personas.router import router as persona_router

app = FastAPI(title="Nuwa API")
app.include_router(persona_router)
app.include_router(chat_router)
```

- [ ] **Step 6: Run both tests**

Run:

```bash
pytest apps/api/tests/test_chat_classifier.py apps/api/tests/test_chat_route.py -v
```

Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add apps/api/app/chat/classifier.py apps/api/app/chat/retrieval.py apps/api/app/chat/router.py apps/api/app/main.py apps/api/tests/test_chat_classifier.py apps/api/tests/test_chat_route.py
git commit -m "feat: add chat classification and retrieval stub"
```

### Task 6: Build H5 Homepage and Persona Discovery Flow

**Files:**
- Create: `apps/web/src/app/page.tsx`
- Create: `apps/web/src/components/home/home-shell.tsx`
- Create: `apps/web/src/components/persona/persona-card.tsx`
- Create: `apps/web/src/lib/api.ts`
- Create: `apps/web/src/app/page.test.tsx`
- Test: `apps/web/src/app/page.test.tsx`

- [ ] **Step 1: Write the failing homepage render test**

Write `apps/web/src/app/page.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import HomePage from "./page";

describe("HomePage", () => {
  it("renders the main advisor prompt entry", () => {
    render(<HomePage />);
    expect(screen.getByPlaceholderText("Ask a question...")).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run the failing homepage test**

Run:

```bash
pnpm --filter web test apps/web/src/app/page.test.tsx
```

Expected: FAIL because `page.tsx` does not exist yet.

- [ ] **Step 3: Implement minimal homepage shell**

Write `apps/web/src/components/persona/persona-card.tsx`:

```tsx
type PersonaCardProps = {
  name: string;
  summary: string;
};

export function PersonaCard({ name, summary }: PersonaCardProps) {
  return (
    <article>
      <h3>{name}</h3>
      <p>{summary}</p>
    </article>
  );
}
```

Write `apps/web/src/components/home/home-shell.tsx`:

```tsx
export function HomeShell() {
  return (
    <main>
      <h1>Borrow the best minds</h1>
      <input placeholder="Ask a question..." />
    </main>
  );
}
```

Write `apps/web/src/app/page.tsx`:

```tsx
import { HomeShell } from "@/components/home/home-shell";

export default function HomePage() {
  return <HomeShell />;
}
```

- [ ] **Step 4: Re-run the homepage test**

Run:

```bash
pnpm --filter web test apps/web/src/app/page.test.tsx
```

Expected: PASS

- [ ] **Step 5: Add the persona discovery sections**

Update `apps/web/src/components/home/home-shell.tsx`:

```tsx
import { PersonaCard } from "@/components/persona/persona-card";

const featured = [
  { name: "Steve Jobs", summary: "Product strategy and taste" },
  { name: "Charlie Munger", summary: "Investment and judgment" },
];

export function HomeShell() {
  return (
    <main>
      <section>
        <h1>Borrow the best minds</h1>
        <p>Ask one advisor or compare multiple perspectives.</p>
        <input placeholder="Ask a question..." />
        <button>Ask one advisor</button>
        <button>Compare advisors</button>
      </section>

      <section>
        <h2>Featured advisors</h2>
        {featured.map((persona) => (
          <PersonaCard key={persona.name} {...persona} />
        ))}
      </section>
    </main>
  );
}
```

- [ ] **Step 6: Commit**

```bash
git add apps/web/src/app/page.tsx apps/web/src/components/home/home-shell.tsx apps/web/src/components/persona/persona-card.tsx apps/web/src/app/page.test.tsx
git commit -m "feat: add homepage and persona discovery UI"
```

### Task 7: Implement Single-Advisor Chat and Multi-Advisor Compare UI

**Files:**
- Create: `apps/web/src/app/chat/page.tsx`
- Create: `apps/web/src/components/chat/chat-shell.tsx`
- Create: `apps/web/src/components/chat/compare-shell.tsx`
- Create: `apps/web/src/components/chat/message-card.tsx`
- Create: `apps/web/src/app/chat/page.test.tsx`
- Test: `apps/web/src/app/chat/page.test.tsx`

- [ ] **Step 1: Write the failing chat page test**

Write `apps/web/src/app/chat/page.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import ChatPage from "./page";

describe("ChatPage", () => {
  it("renders chat input and compare CTA", () => {
    render(<ChatPage />);
    expect(screen.getByPlaceholderText("Continue the conversation...")).toBeInTheDocument();
    expect(screen.getByText("Compare advisors")).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run the failing chat page test**

Run:

```bash
pnpm --filter web test apps/web/src/app/chat/page.test.tsx
```

Expected: FAIL because chat page modules do not exist yet.

- [ ] **Step 3: Implement the chat shells**

Write `apps/web/src/components/chat/message-card.tsx`:

```tsx
type MessageCardProps = {
  title: string;
  body: string;
};

export function MessageCard({ title, body }: MessageCardProps) {
  return (
    <article>
      <h3>{title}</h3>
      <p>{body}</p>
    </article>
  );
}
```

Write `apps/web/src/components/chat/compare-shell.tsx`:

```tsx
import { MessageCard } from "./message-card";

export function CompareShell() {
  return (
    <section>
      <h2>Same question, different minds</h2>
      <MessageCard title="Steve Jobs" body="Focus on the product taste." />
      <MessageCard title="Charlie Munger" body="Invert the decision first." />
    </section>
  );
}
```

Write `apps/web/src/components/chat/chat-shell.tsx`:

```tsx
import { CompareShell } from "./compare-shell";

export function ChatShell() {
  return (
    <main>
      <input placeholder="Continue the conversation..." />
      <button>Compare advisors</button>
      <CompareShell />
    </main>
  );
}
```

Write `apps/web/src/app/chat/page.tsx`:

```tsx
import { ChatShell } from "@/components/chat/chat-shell";

export default function ChatPage() {
  return <ChatShell />;
}
```

- [ ] **Step 4: Re-run the chat page test**

Run:

```bash
pnpm --filter web test apps/web/src/app/chat/page.test.tsx
```

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/app/chat/page.tsx apps/web/src/components/chat/chat-shell.tsx apps/web/src/components/chat/compare-shell.tsx apps/web/src/components/chat/message-card.tsx apps/web/src/app/chat/page.test.tsx
git commit -m "feat: add chat and compare UI shells"
```

### Task 8: Add Sessions, Favorites, and Continue-Conversations Flow

**Files:**
- Create: `apps/api/app/sessions/router.py`
- Create: `apps/api/app/sessions/service.py`
- Create: `apps/api/tests/test_sessions_routes.py`
- Create: `apps/web/src/components/home/recent-sessions.tsx`
- Create: `apps/web/src/components/persona/favorite-button.tsx`
- Test: `apps/api/tests/test_sessions_routes.py`

- [ ] **Step 1: Write the failing sessions API test**

Write `apps/api/tests/test_sessions_routes.py`:

```python
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_sessions_route_returns_items():
    response = client.get("/api/sessions")
    assert response.status_code == 200
    assert isinstance(response.json()["items"], list)
```

- [ ] **Step 2: Run the failing sessions test**

Run:

```bash
pytest apps/api/tests/test_sessions_routes.py -v
```

Expected: FAIL because sessions router does not exist yet.

- [ ] **Step 3: Implement minimal sessions service and router**

Write `apps/api/app/sessions/service.py`:

```python
def list_sessions() -> list[dict]:
    return [
        {
            "id": "sess_1",
            "title": "OpenAI vs Anthropic",
            "updatedAt": "2026-04-29T00:00:00Z",
        }
    ]
```

Write `apps/api/app/sessions/router.py`:

```python
from fastapi import APIRouter

from .service import list_sessions

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.get("")
def get_sessions():
    return {"items": list_sessions()}
```

Modify `apps/api/app/main.py`:

```python
from fastapi import FastAPI

from app.chat.router import router as chat_router
from app.personas.router import router as persona_router
from app.sessions.router import router as sessions_router

app = FastAPI(title="Nuwa API")
app.include_router(persona_router)
app.include_router(chat_router)
app.include_router(sessions_router)
```

- [ ] **Step 4: Re-run the sessions API test**

Run:

```bash
pytest apps/api/tests/test_sessions_routes.py -v
```

Expected: PASS

- [ ] **Step 5: Add recent sessions and favorite UI**

Write `apps/web/src/components/home/recent-sessions.tsx`:

```tsx
type RecentSession = {
  id: string;
  title: string;
};

export function RecentSessions({ items }: { items: RecentSession[] }) {
  return (
    <section>
      <h2>Continue conversations</h2>
      {items.map((item) => (
        <a key={item.id} href={`/chat?session=${item.id}`}>
          {item.title}
        </a>
      ))}
    </section>
  );
}
```

Write `apps/web/src/components/persona/favorite-button.tsx`:

```tsx
"use client";

import { useState } from "react";

export function FavoriteButton() {
  const [isFavorite, setIsFavorite] = useState(false);

  return (
    <button onClick={() => setIsFavorite((value) => !value)}>
      {isFavorite ? "Favorited" : "Add to favorites"}
    </button>
  );
}
```

- [ ] **Step 6: Commit**

```bash
git add apps/api/app/sessions/router.py apps/api/app/sessions/service.py apps/api/tests/test_sessions_routes.py apps/api/app/main.py apps/web/src/components/home/recent-sessions.tsx apps/web/src/components/persona/favorite-button.tsx
git commit -m "feat: add sessions and favorites primitives"
```

### Task 9: Add Retrieval-Aware API Contract and Frontend Client

**Files:**
- Create: `apps/web/src/lib/api.ts`
- Create: `apps/web/src/lib/api.test.ts`
- Modify: `apps/web/src/components/chat/chat-shell.tsx`
- Modify: `apps/web/src/components/chat/compare-shell.tsx`
- Test: `apps/web/src/lib/api.test.ts`

- [ ] **Step 1: Write the failing API client test**

Write `apps/web/src/lib/api.test.ts`:

```ts
import { describe, expect, it } from "vitest";
import { buildChatPayload } from "./api";

describe("buildChatPayload", () => {
  it("creates a single persona payload", () => {
    expect(
      buildChatPayload({
        mode: "single_persona",
        question: "What would Jobs say?",
        personaSlugs: ["steve-jobs"],
      }),
    ).toEqual({
      mode: "single_persona",
      question: "What would Jobs say?",
      personaSlugs: ["steve-jobs"],
    });
  });
});
```

- [ ] **Step 2: Run the failing test**

Run:

```bash
pnpm --filter web test apps/web/src/lib/api.test.ts
```

Expected: FAIL because `api.ts` does not exist or export the function.

- [ ] **Step 3: Implement the API client helper**

Write `apps/web/src/lib/api.ts`:

```ts
export type ChatPayload = {
  mode: "single_persona" | "multi_persona";
  question: string;
  personaSlugs: string[];
};

export function buildChatPayload(payload: ChatPayload): ChatPayload {
  return payload;
}
```

- [ ] **Step 4: Re-run the test**

Run:

```bash
pnpm --filter web test apps/web/src/lib/api.test.ts
```

Expected: PASS

- [ ] **Step 5: Wire chat components to the payload contract**

Update `apps/web/src/components/chat/chat-shell.tsx`:

```tsx
import { buildChatPayload } from "@/lib/api";
import { CompareShell } from "./compare-shell";

export function ChatShell() {
  const payload = buildChatPayload({
    mode: "single_persona",
    question: "",
    personaSlugs: ["steve-jobs"],
  });

  return (
    <main data-mode={payload.mode}>
      <input placeholder="Continue the conversation..." />
      <button>Compare advisors</button>
      <CompareShell />
    </main>
  );
}
```

- [ ] **Step 6: Commit**

```bash
git add apps/web/src/lib/api.ts apps/web/src/lib/api.test.ts apps/web/src/components/chat/chat-shell.tsx
git commit -m "feat: add frontend chat API contract"
```

### Task 10: End-to-End Verification and Developer Docs

**Files:**
- Create: `apps/web/playwright.config.ts`
- Create: `apps/web/e2e/home-to-compare.spec.ts`
- Create: `docs/v1-runbook.md`
- Test: `apps/web/e2e/home-to-compare.spec.ts`

- [ ] **Step 1: Write the Playwright flow spec**

Write `apps/web/e2e/home-to-compare.spec.ts`:

```ts
import { test, expect } from "@playwright/test";

test("home to compare entry renders", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Compare advisors")).toBeVisible();
});
```

- [ ] **Step 2: Add minimal Playwright config**

Write `apps/web/playwright.config.ts`:

```ts
import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  use: {
    baseURL: "http://localhost:3000",
  },
});
```

- [ ] **Step 3: Add a developer runbook**

Write `docs/v1-runbook.md`:

```md
# V1 Runbook

## Start frontend

```bash
pnpm --filter web dev
```

## Start backend

```bash
uvicorn app.main:app --reload --app-dir apps/api
```

## Run API tests

```bash
pytest apps/api/tests -v
```

## Run web tests

```bash
pnpm --filter web test
```
```

- [ ] **Step 4: Run the verification commands**

Run:

```bash
pytest apps/api/tests -v
pnpm --filter web test
pnpm --filter web exec playwright test
```

Expected:

- API tests PASS
- Web unit tests PASS
- Playwright spec PASS after local apps are running

- [ ] **Step 5: Commit**

```bash
git add apps/web/playwright.config.ts apps/web/e2e/home-to-compare.spec.ts docs/v1-runbook.md
git commit -m "test: add e2e verification and runbook"
```

## Spec Coverage Check

- Homepage, persona browse, single chat, multi-persona compare: covered by Tasks 6 and 7
- Persona content extraction and structured persona profile pipeline: covered by Tasks 2 and 3
- Persona, chat, session, and retrieval backend modules: covered by Tasks 4, 5, and 8
- Conditional retrieval strategy: covered by Task 5 and Task 9
- Retention helpers including favorites and continue-conversation flow: covered by Task 8
- Verification, tests, and developer runbook: covered by Task 10

## Placeholder Scan

This plan avoids unresolved placeholders and vague deferred-work wording. Every task includes exact files, commands, and code snippets for the first implementation slice.

## Type Consistency Check

- Chat modes use the same values throughout: `single_persona` and `multi_persona`
- Shared persona contract consistently uses `mentalModels`, `decisionHeuristics`, `expressionDna`, and `boundaries`
- Backend route prefixes consistently use `/api/personas`, `/api/chat`, and `/api/sessions`
