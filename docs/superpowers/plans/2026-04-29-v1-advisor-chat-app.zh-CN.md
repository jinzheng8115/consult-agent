# V1 顾问对话 App 实施计划

> **给执行型 agent 的要求：** 必须使用 `superpowers:subagent-driven-development`（推荐）或 `superpowers:executing-plans` 按任务逐步实现。所有步骤使用 checkbox（`- [ ]`）格式跟踪。

**目标：** 构建一个可上线的 V1 H5 顾问对话 App，具备精选顾问库、单顾问聊天、多顾问对比、会话历史，以及按需触发的检索能力。

**架构：** 使用模块化 monorepo：`Next.js` 负责 H5 前端，`FastAPI` 负责后端接口，共享的结构化顾问内容来自现有 `examples/` 资产。V1 保持“模块化单体”形态：一个 Web 应用、一个 API 应用、一个共享 persona 内容包，并按 persona、chat、session、retrieval 划分清晰边界。

**技术栈：** Next.js 16 + TypeScript + Tailwind CSS、FastAPI + Pydantic + SQLAlchemy、PostgreSQL、Redis、pnpm workspaces、pytest、Vitest、Playwright、预留 pgvector 兼容能力。

---

## 文件结构

需要创建并使用以下结构：

- `apps/web/`
  - H5 前端
- `apps/api/`
  - FastAPI 后端
- `packages/personas/`
  - 由 `examples/` 生成的结构化 persona JSON
- `packages/shared/`
  - 前端共享 TypeScript 类型
- `scripts/build_personas.py`
  - 从示例 `SKILL.md` 中提取结构化 persona 数据
- `docs/superpowers/specs/2026-04-29-v1-advisor-chat-app-design.md`
  - 已确认的设计 spec
- `docs/superpowers/plans/2026-04-29-v1-advisor-chat-app.md`
  - 英文版实施计划
- `docs/superpowers/plans/2026-04-29-v1-advisor-chat-app.zh-CN.md`
  - 本中文实施计划

## 交付顺序

按以下顺序实现：

1. workspace 和应用骨架
2. persona 内容提取流水线
3. API 数据模型与只读接口
4. chat 编排与条件检索
5. H5 首页与 persona 发现流
6. 单聊与多顾问对比 UI
7. 会话、收藏与留存辅助能力
8. 端到端验证与开发文档

### 任务 1：创建 Monorepo 骨架

**文件：**
- 创建：`package.json`
- 创建：`pnpm-workspace.yaml`
- 创建：`apps/web/package.json`
- 创建：`apps/api/pyproject.toml`
- 创建：`packages/shared/package.json`
- 创建：`README.md`
- 测试：`package.json`

- [ ] **步骤 1：先写一个失败的 workspace 校验**

先运行这个 shell 检查，作为最初的失败校验：

```bash
test -f package.json && test -f pnpm-workspace.yaml && test -f apps/web/package.json && test -f apps/api/pyproject.toml
```

预期：返回非零退出码，因为这些 workspace 文件一开始还不存在。

- [ ] **步骤 2：创建根 workspace 清单**

写入 `package.json`：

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

写入 `pnpm-workspace.yaml`：

```yaml
packages:
  - apps/*
  - packages/*
```

- [ ] **步骤 3：创建最小应用与包清单**

写入 `apps/web/package.json`：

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

写入 `apps/api/pyproject.toml`：

```toml
[project]
name = "nuwa-api"
version = "0.1.0"
requires-python = ">=3.11"

[tool.pytest.ini_options]
testpaths = ["tests"]
```

写入 `packages/shared/package.json`：

```json
{
  "name": "@nuwa/shared",
  "private": true,
  "type": "module"
}
```

- [ ] **步骤 4：补一个根 README，说明 V1 应用结构**

写入 `README.md`：

```md
# Nuwa V1 Advisor Chat

- `apps/web`: H5 顾问对话前端
- `apps/api`: FastAPI 后端
- `packages/personas`: 结构化 persona 内容
- `packages/shared`: 前端共享类型
```

- [ ] **步骤 5：重新运行 workspace 校验**

运行：

```bash
test -f package.json && test -f pnpm-workspace.yaml && test -f apps/web/package.json && test -f apps/api/pyproject.toml && echo OK
```

预期：输出 `OK`

- [ ] **步骤 6：提交**

```bash
git add package.json pnpm-workspace.yaml apps/web/package.json apps/api/pyproject.toml packages/shared/package.json README.md
git commit -m "chore: scaffold monorepo for V1 advisor app"
```

### 任务 2：搭建 Persona 提取流水线骨架

**文件：**
- 创建：`scripts/build_personas.py`
- 创建：`packages/personas/output/.gitkeep`
- 创建：`packages/personas/README.md`
- 创建：`apps/api/tests/test_build_personas.py`
- 测试：`apps/api/tests/test_build_personas.py`

- [ ] **步骤 1：先写失败的 persona 提取测试**

写入 `apps/api/tests/test_build_personas.py`：

```python
from pathlib import Path

from scripts.build_personas import slugify


def test_slugify_persona_name():
    assert slugify("Steve Jobs") == "steve-jobs"


def test_examples_directory_exists():
    assert Path("examples").exists()
```

- [ ] **步骤 2：运行失败测试**

运行：

```bash
pytest apps/api/tests/test_build_personas.py -v
```

预期：FAIL，提示 `scripts/build_personas.py` 不存在导致 import error。

- [ ] **步骤 3：写最小可用提取模块**

写入 `scripts/build_personas.py`：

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

写入 `packages/personas/README.md`：

```md
# Personas Package

这个包用于存放从 `examples/` 生成的结构化 persona JSON。
```

- [ ] **步骤 4：重新运行测试，确认通过**

运行：

```bash
pytest apps/api/tests/test_build_personas.py -v
```

预期：PASS

- [ ] **步骤 5：扩展为结构化 persona 输出**

向 `scripts/build_personas.py` 追加以下函数：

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

- [ ] **步骤 6：创建输出目录占位并提交**

运行：

```bash
mkdir -p packages/personas/output && touch packages/personas/output/.gitkeep
git add scripts/build_personas.py packages/personas/README.md packages/personas/output/.gitkeep apps/api/tests/test_build_personas.py
git commit -m "feat: add persona extraction scaffold"
```

### 任务 3：定义共享 Persona 类型与种子数据契约

**文件：**
- 创建：`packages/shared/src/persona.ts`
- 创建：`packages/shared/src/index.ts`
- 创建：`apps/web/src/lib/persona-schema.test.ts`
- 测试：`apps/web/src/lib/persona-schema.test.ts`

- [ ] **步骤 1：先写失败的共享类型测试**

写入 `apps/web/src/lib/persona-schema.test.ts`：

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

- [ ] **步骤 2：运行失败测试**

运行：

```bash
pnpm --filter web test apps/web/src/lib/persona-schema.test.ts
```

预期：FAIL，因为 `@nuwa/shared` 还没有导出对应类型。

- [ ] **步骤 3：创建共享类型模块**

写入 `packages/shared/src/persona.ts`：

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

写入 `packages/shared/src/index.ts`：

```ts
export * from "./persona";
```

- [ ] **步骤 4：重新运行测试**

运行：

```bash
pnpm --filter web test apps/web/src/lib/persona-schema.test.ts
```

预期：PASS

- [ ] **步骤 5：提交**

```bash
git add packages/shared/src/persona.ts packages/shared/src/index.ts apps/web/src/lib/persona-schema.test.ts
git commit -m "feat: add shared persona types"
```

### 任务 4：构建 FastAPI Persona 只读接口

**文件：**
- 创建：`apps/api/app/main.py`
- 创建：`apps/api/app/personas/router.py`
- 创建：`apps/api/app/personas/service.py`
- 创建：`apps/api/tests/test_persona_routes.py`
- 测试：`apps/api/tests/test_persona_routes.py`

- [ ] **步骤 1：先写失败的 API 路由测试**

写入 `apps/api/tests/test_persona_routes.py`：

```python
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_list_personas_returns_ok():
    response = client.get("/api/personas")
    assert response.status_code == 200
    assert isinstance(response.json()["items"], list)
```

- [ ] **步骤 2：运行失败测试**

运行：

```bash
pytest apps/api/tests/test_persona_routes.py -v
```

预期：FAIL，因为 `app.main` 还不存在。

- [ ] **步骤 3：创建 app 与 persona router**

写入 `apps/api/app/personas/service.py`：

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

写入 `apps/api/app/personas/router.py`：

```python
from fastapi import APIRouter

from .service import list_personas

router = APIRouter(prefix="/api/personas", tags=["personas"])


@router.get("")
def get_personas():
    return {"items": list_personas()}
```

写入 `apps/api/app/main.py`：

```python
from fastapi import FastAPI

from app.personas.router import router as persona_router

app = FastAPI(title="Nuwa API")
app.include_router(persona_router)
```

- [ ] **步骤 4：重新运行测试**

运行：

```bash
pytest apps/api/tests/test_persona_routes.py -v
```

预期：PASS

- [ ] **步骤 5：提交**

```bash
git add apps/api/app/main.py apps/api/app/personas/router.py apps/api/app/personas/service.py apps/api/tests/test_persona_routes.py
git commit -m "feat: add persona list API"
```

### 任务 5：加入 Chat 分类与条件检索

**文件：**
- 创建：`apps/api/app/chat/classifier.py`
- 创建：`apps/api/app/chat/retrieval.py`
- 创建：`apps/api/app/chat/router.py`
- 创建：`apps/api/tests/test_chat_classifier.py`
- 创建：`apps/api/tests/test_chat_route.py`
- 修改：`apps/api/app/main.py`
- 测试：`apps/api/tests/test_chat_classifier.py`
- 测试：`apps/api/tests/test_chat_route.py`

- [ ] **步骤 1：先写失败的分类器测试**

写入 `apps/api/tests/test_chat_classifier.py`：

```python
from app.chat.classifier import classify_question


def test_classify_framework_question():
    assert classify_question("费曼会怎么解释量子计算？") == "framework"


def test_classify_recent_fact_question():
    assert classify_question("OpenAI 和 Anthropic 现在谁方向更对？") == "mixed"
```

- [ ] **步骤 2：运行失败测试**

运行：

```bash
pytest apps/api/tests/test_chat_classifier.py -v
```

预期：FAIL，因为 chat classifier 模块尚不存在。

- [ ] **步骤 3：实现最小分类器和检索 stub**

写入 `apps/api/app/chat/classifier.py`：

```python
def classify_question(question: str) -> str:
    recent_markers = ["现在", "最近", "today", "latest", "目前"]
    if any(marker in question for marker in recent_markers):
        return "mixed"
    return "framework"
```

写入 `apps/api/app/chat/retrieval.py`：

```python
def retrieve_context(question: str) -> dict:
    return {
        "used_retrieval": True,
        "summary": f"Retrieved context for: {question}",
        "sources": [],
    }
```

- [ ] **步骤 4：先写失败的 chat route 测试**

写入 `apps/api/tests/test_chat_route.py`：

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

- [ ] **步骤 5：实现 chat route 并接入 app**

写入 `apps/api/app/chat/router.py`：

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

修改 `apps/api/app/main.py`：

```python
from fastapi import FastAPI

from app.chat.router import router as chat_router
from app.personas.router import router as persona_router

app = FastAPI(title="Nuwa API")
app.include_router(persona_router)
app.include_router(chat_router)
```

- [ ] **步骤 6：运行两组测试**

运行：

```bash
pytest apps/api/tests/test_chat_classifier.py apps/api/tests/test_chat_route.py -v
```

预期：PASS

- [ ] **步骤 7：提交**

```bash
git add apps/api/app/chat/classifier.py apps/api/app/chat/retrieval.py apps/api/app/chat/router.py apps/api/app/main.py apps/api/tests/test_chat_classifier.py apps/api/tests/test_chat_route.py
git commit -m "feat: add chat classification and retrieval stub"
```

### 任务 6：搭建 H5 首页与 Persona 发现流

**文件：**
- 创建：`apps/web/src/app/page.tsx`
- 创建：`apps/web/src/components/home/home-shell.tsx`
- 创建：`apps/web/src/components/persona/persona-card.tsx`
- 创建：`apps/web/src/lib/api.ts`
- 创建：`apps/web/src/app/page.test.tsx`
- 测试：`apps/web/src/app/page.test.tsx`

- [ ] **步骤 1：先写失败的首页渲染测试**

写入 `apps/web/src/app/page.test.tsx`：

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

- [ ] **步骤 2：运行失败的首页测试**

运行：

```bash
pnpm --filter web test apps/web/src/app/page.test.tsx
```

预期：FAIL，因为 `page.tsx` 尚不存在。

- [ ] **步骤 3：实现最小首页骨架**

写入 `apps/web/src/components/persona/persona-card.tsx`：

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

写入 `apps/web/src/components/home/home-shell.tsx`：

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

写入 `apps/web/src/app/page.tsx`：

```tsx
import { HomeShell } from "@/components/home/home-shell";

export default function HomePage() {
  return <HomeShell />;
}
```

- [ ] **步骤 4：重新运行首页测试**

运行：

```bash
pnpm --filter web test apps/web/src/app/page.test.tsx
```

预期：PASS

- [ ] **步骤 5：补充 persona 发现模块**

更新 `apps/web/src/components/home/home-shell.tsx`：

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

- [ ] **步骤 6：提交**

```bash
git add apps/web/src/app/page.tsx apps/web/src/components/home/home-shell.tsx apps/web/src/components/persona/persona-card.tsx apps/web/src/app/page.test.tsx
git commit -m "feat: add homepage and persona discovery UI"
```

### 任务 7：实现单顾问聊天与多顾问对比 UI

**文件：**
- 创建：`apps/web/src/app/chat/page.tsx`
- 创建：`apps/web/src/components/chat/chat-shell.tsx`
- 创建：`apps/web/src/components/chat/compare-shell.tsx`
- 创建：`apps/web/src/components/chat/message-card.tsx`
- 创建：`apps/web/src/app/chat/page.test.tsx`
- 测试：`apps/web/src/app/chat/page.test.tsx`

- [ ] **步骤 1：先写失败的聊天页测试**

写入 `apps/web/src/app/chat/page.test.tsx`：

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

- [ ] **步骤 2：运行失败的聊天页测试**

运行：

```bash
pnpm --filter web test apps/web/src/app/chat/page.test.tsx
```

预期：FAIL，因为聊天页模块还不存在。

- [ ] **步骤 3：实现聊天骨架**

写入 `apps/web/src/components/chat/message-card.tsx`：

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

写入 `apps/web/src/components/chat/compare-shell.tsx`：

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

写入 `apps/web/src/components/chat/chat-shell.tsx`：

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

写入 `apps/web/src/app/chat/page.tsx`：

```tsx
import { ChatShell } from "@/components/chat/chat-shell";

export default function ChatPage() {
  return <ChatShell />;
}
```

- [ ] **步骤 4：重新运行聊天页测试**

运行：

```bash
pnpm --filter web test apps/web/src/app/chat/page.test.tsx
```

预期：PASS

- [ ] **步骤 5：提交**

```bash
git add apps/web/src/app/chat/page.tsx apps/web/src/components/chat/chat-shell.tsx apps/web/src/components/chat/compare-shell.tsx apps/web/src/components/chat/message-card.tsx apps/web/src/app/chat/page.test.tsx
git commit -m "feat: add chat and compare UI shells"
```

### 任务 8：加入会话、收藏与继续会话流

**文件：**
- 创建：`apps/api/app/sessions/router.py`
- 创建：`apps/api/app/sessions/service.py`
- 创建：`apps/api/tests/test_sessions_routes.py`
- 创建：`apps/web/src/components/home/recent-sessions.tsx`
- 创建：`apps/web/src/components/persona/favorite-button.tsx`
- 测试：`apps/api/tests/test_sessions_routes.py`

- [ ] **步骤 1：先写失败的 sessions API 测试**

写入 `apps/api/tests/test_sessions_routes.py`：

```python
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_sessions_route_returns_items():
    response = client.get("/api/sessions")
    assert response.status_code == 200
    assert isinstance(response.json()["items"], list)
```

- [ ] **步骤 2：运行失败测试**

运行：

```bash
pytest apps/api/tests/test_sessions_routes.py -v
```

预期：FAIL，因为 sessions router 还不存在。

- [ ] **步骤 3：实现最小 sessions service 与 router**

写入 `apps/api/app/sessions/service.py`：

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

写入 `apps/api/app/sessions/router.py`：

```python
from fastapi import APIRouter

from .service import list_sessions

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.get("")
def get_sessions():
    return {"items": list_sessions()}
```

修改 `apps/api/app/main.py`：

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

- [ ] **步骤 4：重新运行 sessions API 测试**

运行：

```bash
pytest apps/api/tests/test_sessions_routes.py -v
```

预期：PASS

- [ ] **步骤 5：补充 recent sessions 与 favorite UI**

写入 `apps/web/src/components/home/recent-sessions.tsx`：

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

写入 `apps/web/src/components/persona/favorite-button.tsx`：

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

- [ ] **步骤 6：提交**

```bash
git add apps/api/app/sessions/router.py apps/api/app/sessions/service.py apps/api/tests/test_sessions_routes.py apps/api/app/main.py apps/web/src/components/home/recent-sessions.tsx apps/web/src/components/persona/favorite-button.tsx
git commit -m "feat: add sessions and favorites primitives"
```

### 任务 9：加入检索感知的 API 契约与前端客户端

**文件：**
- 创建：`apps/web/src/lib/api.ts`
- 创建：`apps/web/src/lib/api.test.ts`
- 修改：`apps/web/src/components/chat/chat-shell.tsx`
- 修改：`apps/web/src/components/chat/compare-shell.tsx`
- 测试：`apps/web/src/lib/api.test.ts`

- [ ] **步骤 1：先写失败的 API client 测试**

写入 `apps/web/src/lib/api.test.ts`：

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

- [ ] **步骤 2：运行失败测试**

运行：

```bash
pnpm --filter web test apps/web/src/lib/api.test.ts
```

预期：FAIL，因为 `api.ts` 尚不存在或没有导出该函数。

- [ ] **步骤 3：实现 API client helper**

写入 `apps/web/src/lib/api.ts`：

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

- [ ] **步骤 4：重新运行测试**

运行：

```bash
pnpm --filter web test apps/web/src/lib/api.test.ts
```

预期：PASS

- [ ] **步骤 5：让聊天组件接入 payload 契约**

更新 `apps/web/src/components/chat/chat-shell.tsx`：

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

- [ ] **步骤 6：提交**

```bash
git add apps/web/src/lib/api.ts apps/web/src/lib/api.test.ts apps/web/src/components/chat/chat-shell.tsx
git commit -m "feat: add frontend chat API contract"
```

### 任务 10：端到端验证与开发文档

**文件：**
- 创建：`apps/web/playwright.config.ts`
- 创建：`apps/web/e2e/home-to-compare.spec.ts`
- 创建：`docs/v1-runbook.md`
- 测试：`apps/web/e2e/home-to-compare.spec.ts`

- [ ] **步骤 1：写 Playwright 流程用例**

写入 `apps/web/e2e/home-to-compare.spec.ts`：

```ts
import { test, expect } from "@playwright/test";

test("home to compare entry renders", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Compare advisors")).toBeVisible();
});
```

- [ ] **步骤 2：加入最小 Playwright 配置**

写入 `apps/web/playwright.config.ts`：

```ts
import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  use: {
    baseURL: "http://localhost:3000",
  },
});
```

- [ ] **步骤 3：添加开发 runbook**

写入 `docs/v1-runbook.md`：

```md
# V1 Runbook

## 启动前端

```bash
pnpm --filter web dev
```

## 启动后端

```bash
uvicorn app.main:app --reload --app-dir apps/api
```

## 运行 API 测试

```bash
pytest apps/api/tests -v
```

## 运行 Web 测试

```bash
pnpm --filter web test
```
```

- [ ] **步骤 4：运行验收命令**

运行：

```bash
pytest apps/api/tests -v
pnpm --filter web test
pnpm --filter web exec playwright test
```

预期：

- API tests PASS
- Web unit tests PASS
- 本地应用启动后，Playwright 用例 PASS

- [ ] **步骤 5：提交**

```bash
git add apps/web/playwright.config.ts apps/web/e2e/home-to-compare.spec.ts docs/v1-runbook.md
git commit -m "test: add e2e verification and runbook"
```

### 任务 11：接入真实 LLM Runtime 与 skill 调用链

**文件：**
- 创建：`apps/api/app/llm/client.py`
- 创建：`apps/api/app/llm/schemas.py`
- 创建：`apps/api/app/llm/service.py`
- 修改：`apps/api/app/chat/router.py`
- 修改：`apps/api/app/chat/retrieval.py`
- 创建：`apps/api/tests/test_llm_service.py`
- 修改：`apps/api/tests/test_chat_route.py`

- [ ] **步骤 1：先写失败的 LLM service 测试**

写入 `apps/api/tests/test_llm_service.py`：

```python
from app.llm.service import build_chat_messages


def test_build_chat_messages_includes_persona_and_user_question():
    messages = build_chat_messages(
        persona_name="Steve Jobs",
        persona_summary="Sharp product judgment.",
        question="How should I simplify this product?",
        retrieval_summary=None,
    )

    assert messages[0]["role"] == "system"
    assert "Steve Jobs" in messages[0]["content"]
    assert messages[-1] == {
        "role": "user",
        "content": "How should I simplify this product?",
    }
```

- [ ] **步骤 2：运行失败测试**

运行：

```bash
pytest apps/api/tests/test_llm_service.py -v
```

预期：FAIL，因为 `llm` 模块尚不存在。

- [ ] **步骤 3：实现最小 LLM Runtime**

要求：

- `client.py` 负责封装模型供应商调用
- `schemas.py` 定义：
  - `ChatMessage`
  - `LlmUsage`
  - `LlmResult`
- `service.py` 负责：
  - `build_chat_messages()`
  - `generate_advisor_answer()`
- 第一版允许先提供 stub provider，但接口必须显式包含：
  - `model`
  - `messages`
  - `usage`
  - `finish_reason`

- [ ] **步骤 4：让 chat route 接入 LLM Runtime**

修改 `apps/api/app/chat/router.py`，使 `/api/chat` 不再只返回固定占位字符串，而是：

- 先分类
- 视情况取 retrieval 摘要
- 读取 persona runtime 信息
- 调用 `generate_advisor_answer()`
- 返回：
  - `classification`
  - `usedRetrieval`
  - `answer`
  - `retrieval`
  - `usage`
  - `model`

- [ ] **步骤 5：补充 chat route 测试**

修改 `apps/api/tests/test_chat_route.py`，至少断言：

- response 中有 `answer`
- response 中有 `model`
- response 中有 `usage`
- fact / mixed 问题仍保留 retrieval 行为

- [ ] **步骤 6：重新运行测试**

运行：

```bash
pytest apps/api/tests/test_llm_service.py -v
pytest apps/api/tests/test_chat_route.py -v
```

预期：PASS

- [ ] **步骤 7：补充运行配置说明**

在 `docs/v1-runbook.md` 增加：

- 所需环境变量，例如：
  - `OPENAI_API_KEY`
  - `OPENAI_MODEL`
  - 或统一的 `LLM_PROVIDER`
- 本地无 key 时如何使用 stub provider

- [ ] **步骤 8：提交**

```bash
git add apps/api/app/llm apps/api/app/chat/router.py apps/api/app/chat/retrieval.py apps/api/tests/test_llm_service.py apps/api/tests/test_chat_route.py docs/v1-runbook.md
git commit -m "feat: add llm runtime integration"
```

## Spec 覆盖检查

- 首页、persona 浏览、单聊、多顾问对比：由任务 6 和任务 7 覆盖
- persona 内容提取与结构化 persona profile：由任务 2 和任务 3 覆盖
- persona、chat、session、retrieval 后端模块：由任务 4、5、8 覆盖
- 条件检索策略：由任务 5、任务 9 与任务 11 覆盖
- 留存辅助能力（收藏、继续会话）：由任务 8 覆盖
- LLM Runtime 与 skill 调用链：由任务 11 覆盖
- 验证、测试与开发 runbook：由任务 10 与任务 11 覆盖

## 占位词检查

本计划避免未解决的占位项和模糊的延后实现表述。每个任务都给出了明确文件、命令和首个实现切片所需的代码片段。

## 类型一致性检查

- Chat mode 全程统一为：`single_persona` 与 `multi_persona`
- 共享 persona 契约统一使用：`mentalModels`、`decisionHeuristics`、`expressionDna`、`boundaries`
- 后端路由前缀统一使用：`/api/personas`、`/api/chat`、`/api/sessions`
