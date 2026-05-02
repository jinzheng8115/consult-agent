# Minimal Advisor Creation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a homepage creation entry and simplify `/advisors/new` so users can create an advisor from one required input plus one optional use-case field.

**Architecture:** Keep the existing FastAPI advisor-build API and local Agent Runtime unchanged. Refactor the web creation form into a minimal default state with a hidden advanced section, then rely on the existing backend profile fallback/LLM generation to fill missing routing metadata. Add explicit tests for the new homepage CTA, minimal frontend submit path, advanced field submit path, and backend name-only creation.

**Tech Stack:** Next.js 16 App Router, React client components, TypeScript, Vitest + Testing Library, FastAPI, pytest.

---

## File Structure

- Create `apps/web/src/components/home/create-advisor-cta.tsx`: small homepage CTA linking to `/advisors/new`.
- Modify `apps/web/src/components/home/home-shell.tsx`: render the creation CTA after advisor discovery and before recent sessions.
- Modify `apps/web/src/app/page.test.tsx`: assert the homepage exposes the new creation entry.
- Create `apps/web/src/components/advisors/advisor-build-form.test.tsx`: component tests for minimal submit, advanced submit, and empty-name validation.
- Modify `apps/web/src/components/advisors/advisor-build-form.tsx`: make the default form minimal, add advanced toggle, preserve the existing payload fields.
- Modify `apps/web/src/app/advisors/new/page.tsx`: update hero copy to match “输入人物或主题，系统自动生成”.
- Modify `apps/web/src/app/globals.css`: add homepage CTA styling and minimal creation form helper styles.
- Modify `apps/api/tests/test_advisor_builds_route.py`: add explicit API regression for name-only advisor creation.
- Modify `README.md`, `docs/v1-runbook.md`, and `docs/h5-app-solution.md`: document the new minimal creation path.

## Task 1: Homepage Creation Entry

**Files:**
- Create: `apps/web/src/components/home/create-advisor-cta.tsx`
- Modify: `apps/web/src/components/home/home-shell.tsx`
- Modify: `apps/web/src/app/page.test.tsx`
- Modify: `apps/web/src/app/globals.css`

- [ ] **Step 1: Write the failing homepage test**

In `apps/web/src/app/page.test.tsx`, inside `it("renders the Chinese companion homepage entry points", ...)`, add these assertions after the `查看全部顾问` assertion:

```tsx
expect(
  screen.getByRole("heading", { level: 2, name: "没有合适的顾问？" }),
).toBeTruthy();
expect(
  screen.getByRole("link", { name: "创建自己的顾问" }).getAttribute("href"),
).toBe("/advisors/new");
```

- [ ] **Step 2: Run the homepage test to verify it fails**

Run:

```bash
pnpm --filter web test
```

Expected: FAIL in `src/app/page.test.tsx` because the heading `没有合适的顾问？` does not exist yet.

- [ ] **Step 3: Add the CTA component**

Create `apps/web/src/components/home/create-advisor-cta.tsx`:

```tsx
import React from "react";

export function CreateAdvisorCta() {
  return (
    <section className="home-create-advisor" aria-labelledby="home-create-advisor-title">
      <div>
        <p className="eyebrow">自建顾问</p>
        <h2 id="home-create-advisor-title">没有合适的顾问？</h2>
        <p>
          输入一个人物、主题或你想要的能力，我来生成新的顾问。
        </p>
      </div>
      <a className="home-create-advisor-link" href="/advisors/new">
        创建自己的顾问
      </a>
    </section>
  );
}
```

- [ ] **Step 4: Render the CTA on the homepage**

Modify `apps/web/src/components/home/home-shell.tsx`:

```tsx
import { CreateAdvisorCta } from "./create-advisor-cta";
```

Render it after `HomePersonaDiscovery` and before `RecentSessionsLive`:

```tsx
      <HomePersonaDiscovery
        browseAllHref={browseAllHref}
        initialItems={featuredPersonas}
        items={allFeaturedPersonas ?? featuredPersonas}
      />
      <CreateAdvisorCta />
      {recentSessions?.length ? (
        <RecentSessionsLive initialItems={recentSessions} />
      ) : null}
```

- [ ] **Step 5: Add CTA CSS**

Append near the home/discovery CSS section in `apps/web/src/app/globals.css`:

```css
.home-create-advisor {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  align-items: center;
  justify-content: space-between;
  padding: 1rem;
  border: 1px solid rgba(47, 122, 120, 0.12);
  border-radius: var(--radius-xl);
  background:
    linear-gradient(135deg, rgba(255, 255, 255, 0.9), rgba(239, 248, 246, 0.72)),
    rgba(255, 255, 255, 0.78);
  box-shadow: var(--shadow);
}

.home-create-advisor h2,
.home-create-advisor p {
  margin: 0;
}

.home-create-advisor h2 {
  color: var(--ink);
  font-size: clamp(1.1rem, 4vw, 1.55rem);
  letter-spacing: -0.03em;
}

.home-create-advisor p:not(.eyebrow) {
  max-width: 34rem;
  color: var(--muted);
  line-height: 1.62;
}

.home-create-advisor-link {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 2.75rem;
  padding: 0.74rem 1rem;
  border-radius: 999px;
  background: linear-gradient(180deg, #2b726f 0%, #1f5d5b 100%);
  color: #f7fcfb;
  text-decoration: none;
  box-shadow: 0 14px 24px rgba(31, 93, 91, 0.18);
}
```

- [ ] **Step 6: Run the homepage test to verify it passes**

Run:

```bash
pnpm --filter web test
```

Expected: PASS for `src/app/page.test.tsx` and no regression in the web suite.

- [ ] **Step 7: Commit Task 1**

```bash
git add apps/web/src/components/home/create-advisor-cta.tsx \
  apps/web/src/components/home/home-shell.tsx \
  apps/web/src/app/page.test.tsx \
  apps/web/src/app/globals.css
git commit -m "feat: add homepage advisor creation entry"
```

## Task 2: Minimal Advisor Creation Form

**Files:**
- Create: `apps/web/src/components/advisors/advisor-build-form.test.tsx`
- Modify: `apps/web/src/components/advisors/advisor-build-form.tsx`
- Modify: `apps/web/src/app/advisors/new/page.tsx`
- Modify: `apps/web/src/app/globals.css`

- [ ] **Step 1: Write the failing form tests**

Create `apps/web/src/components/advisors/advisor-build-form.test.tsx`:

```tsx
// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AdvisorBuildForm } from "./advisor-build-form";
import { createAdvisorBuild } from "../../lib/api";

vi.mock("../../lib/api", () => ({
  createAdvisorBuild: vi.fn(),
}));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

describe("AdvisorBuildForm", () => {
  it("submits with only the required advisor idea", async () => {
    const onCreated = vi.fn();
    vi.mocked(createAdvisorBuild).mockResolvedValue({
      id: "ab_minimal",
      status: "queued",
      slug: "li-xiang",
    });

    render(<AdvisorBuildForm onCreated={onCreated} />);

    fireEvent.change(screen.getByLabelText("想创建谁？"), {
      target: { value: "李想" },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始生成顾问" }));

    await waitFor(() => {
      expect(createAdvisorBuild).toHaveBeenCalledTimes(1);
    });
    expect(createAdvisorBuild).toHaveBeenCalledWith(
      expect.objectContaining({
        name: "李想",
        reference_urls: [],
        best_for: [],
        not_best_for: [],
        categories: [],
      }),
    );
    expect(onCreated).toHaveBeenCalledWith("ab_minimal");
  });

  it("passes the optional use case when provided", async () => {
    const onCreated = vi.fn();
    vi.mocked(createAdvisorBuild).mockResolvedValue({
      id: "ab_use_case",
      status: "queued",
      slug: "growth-advisor",
    });

    render(<AdvisorBuildForm onCreated={onCreated} />);

    fireEvent.change(screen.getByLabelText("想创建谁？"), {
      target: { value: "小红书增长顾问" },
    });
    fireEvent.change(screen.getByLabelText("希望 TA 主要帮你做什么？"), {
      target: { value: "帮我设计账号增长策略" },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始生成顾问" }));

    await waitFor(() => {
      expect(createAdvisorBuild).toHaveBeenCalledWith(
        expect.objectContaining({
          name: "小红书增长顾问",
          use_case: "帮我设计账号增长策略",
        }),
      );
    });
  });

  it("keeps advanced fields hidden until the user expands them", async () => {
    const onCreated = vi.fn();
    vi.mocked(createAdvisorBuild).mockResolvedValue({
      id: "ab_advanced",
      status: "queued",
      slug: "advanced-advisor",
    });

    render(<AdvisorBuildForm onCreated={onCreated} />);

    expect(screen.queryByLabelText("聚焦方向")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "补充资料和高级设置" }));

    fireEvent.change(screen.getByLabelText("想创建谁？"), {
      target: { value: "AI 产品增长顾问" },
    });
    fireEvent.change(screen.getByLabelText("聚焦方向"), {
      target: { value: "AI 产品增长和留存优化" },
    });
    fireEvent.change(screen.getByLabelText("适合咨询的问题"), {
      target: { value: "产品增长、留存优化" },
    });
    fireEvent.change(screen.getByLabelText("不适合处理的问题"), {
      target: { value: "医疗诊断" },
    });
    fireEvent.change(screen.getByLabelText("分类或标签"), {
      target: { value: "产品，增长" },
    });
    fireEvent.change(screen.getByLabelText("参考链接"), {
      target: { value: "https://example.com/article" },
    });
    fireEvent.change(screen.getByLabelText("补充说明"), {
      target: { value: "回答要具体，避免泛泛而谈。" },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始生成顾问" }));

    await waitFor(() => {
      expect(createAdvisorBuild).toHaveBeenCalledWith(
        expect.objectContaining({
          name: "AI 产品增长顾问",
          focus: "AI 产品增长和留存优化",
          notes: "回答要具体，避免泛泛而谈。",
          reference_urls: ["https://example.com/article"],
          best_for: ["产品增长", "留存优化"],
          not_best_for: ["医疗诊断"],
          categories: ["产品", "增长"],
        }),
      );
    });
  });

  it("asks for an advisor idea before submitting", () => {
    render(<AdvisorBuildForm onCreated={vi.fn()} />);

    fireEvent.click(screen.getByRole("button", { name: "开始生成顾问" }));

    expect(screen.getByRole("alert")).toHaveTextContent(
      "先输入你想创建的人物、主题或顾问能力。",
    );
    expect(createAdvisorBuild).not.toHaveBeenCalled();
  });
});
```

- [ ] **Step 2: Run the form tests to verify they fail**

Run:

```bash
pnpm --filter web test
```

Expected: FAIL because `AdvisorBuildForm` does not accept `onCreated`, labels still use the old wording, and advanced fields are visible by default.

- [ ] **Step 3: Refactor the form props and submit callback**

Modify the top of `apps/web/src/components/advisors/advisor-build-form.tsx`:

```tsx
"use client";

import React, { useState } from "react";

import { createAdvisorBuild } from "../../lib/api";

type AdvisorBuildFormProps = {
  onCreated?: (buildId: string) => void;
};
```

Change the component signature:

```tsx
export function AdvisorBuildForm({ onCreated }: AdvisorBuildFormProps = {}) {
```

Inside successful submit, replace the direct redirect with:

```tsx
      if (onCreated) {
        onCreated(build.id);
      } else {
        window.location.href = `/advisor-builds/${build.id}`;
      }
```

- [ ] **Step 4: Change validation copy and button text**

In `handleSubmit`, replace:

```tsx
setMessage("先给这位顾问一个名字或主题。");
```

with:

```tsx
setMessage("先输入你想创建的人物、主题或顾问能力。");
```

Change the submit button text from `开始创建顾问` to `开始生成顾问`:

```tsx
{isSubmitting ? "正在生成任务…" : "开始生成顾问"}
```

- [ ] **Step 5: Replace the default visible fields**

Replace the first visible form block in `AdvisorBuildForm` with:

```tsx
      <div className="advisor-build-intro">
        <p>只填第一项也可以开始。系统会自动补齐画像、生成 Skill，并在发布前给你确认。</p>
      </div>

      <div className="advisor-build-field">
        <label htmlFor="advisor-build-name">想创建谁？</label>
        <input
          id="advisor-build-name"
          onChange={(event) => setName(event.target.value)}
          placeholder="例如：李想、小红书增长顾问、我的留学申请教练"
          type="text"
          value={name}
        />
      </div>

      <div className="advisor-build-field">
        <label htmlFor="advisor-build-use-case">希望 TA 主要帮你做什么？</label>
        <textarea
          id="advisor-build-use-case"
          onChange={(event) => setUseCase(event.target.value)}
          placeholder="可选。例如：帮我判断产品方向和用户增长。"
          rows={3}
          value={useCase}
        />
      </div>
```

- [ ] **Step 6: Add advanced toggle state**

Add state near the other `useState` calls:

```tsx
const [showAdvanced, setShowAdvanced] = useState(false);
```

Render the advanced section after the use-case field:

```tsx
      <div className="advisor-build-advanced">
        <button
          aria-expanded={showAdvanced}
          className="advisor-build-advanced-toggle"
          onClick={() => setShowAdvanced((current) => !current)}
          type="button"
        >
          补充资料和高级设置
        </button>
        {showAdvanced ? (
          <div className="advisor-build-advanced-panel">
            <div className="advisor-build-field">
              <label htmlFor="advisor-build-focus">聚焦方向</label>
              <input
                id="advisor-build-focus"
                onChange={(event) => setFocus(event.target.value)}
                placeholder="例如：产品战略、职业选择、内容增长"
                type="text"
                value={focus}
              />
            </div>

            <div className="advisor-build-field">
              <label htmlFor="advisor-build-reference-urls">参考链接</label>
              <textarea
                id="advisor-build-reference-urls"
                onChange={(event) => setReferenceUrls(event.target.value)}
                placeholder="每行一个链接，最多 5 个。参考链接能提高准确度，但不是必须。"
                rows={4}
                value={referenceUrls}
              />
              <small>系统会尽量读取链接内容；读取失败也会继续基于你的输入生成。</small>
            </div>

            <div className="advisor-build-grid">
              <div className="advisor-build-field">
                <label htmlFor="advisor-build-best-for">适合咨询的问题</label>
                <textarea
                  id="advisor-build-best-for"
                  onChange={(event) => setBestFor(event.target.value)}
                  placeholder="例如：产品取舍、增长策略、关键决策复盘"
                  rows={4}
                  value={bestFor}
                />
              </div>
              <div className="advisor-build-field">
                <label htmlFor="advisor-build-not-best-for">不适合处理的问题</label>
                <textarea
                  id="advisor-build-not-best-for"
                  onChange={(event) => setNotBestFor(event.target.value)}
                  placeholder="例如：医疗诊断、法律结论、实时投资建议"
                  rows={4}
                  value={notBestFor}
                />
              </div>
            </div>

            <div className="advisor-build-field">
              <label htmlFor="advisor-build-categories">分类或标签</label>
              <input
                id="advisor-build-categories"
                onChange={(event) => setCategories(event.target.value)}
                placeholder="例如：产品、创业、增长"
                type="text"
                value={categories}
              />
              <small>可用换行、逗号、顿号分隔多个标签。</small>
            </div>

            <div className="advisor-build-field">
              <label htmlFor="advisor-build-notes">补充说明</label>
              <textarea
                id="advisor-build-notes"
                onChange={(event) => setNotes(event.target.value)}
                placeholder="可以写这位顾问的语气、禁区、你希望他重点帮助用户处理的问题。"
                rows={5}
                value={notes}
              />
            </div>
          </div>
        ) : null}
      </div>
```

Remove the old always-visible blocks for `focus`, `notes`, `bestFor`, `notBestFor`, `categories`, and `referenceUrls`.

- [ ] **Step 7: Update the new advisor page hero copy**

Modify `apps/web/src/app/advisors/new/page.tsx`:

```tsx
            <p className="eyebrow">创建顾问</p>
            <h1 className="page-hero-title advisor-page-title">
              <span className="page-hero-title-top">输入一个人物或主题</span>
              <span className="page-hero-title-bottom">生成可对话顾问</span>
            </h1>
            <p className="page-hero-intro">
              只需要先告诉我想创建谁。系统会自动补齐画像、生成 Skill，并在发布前给你确认。
            </p>
```

- [ ] **Step 8: Add form CSS for intro and advanced section**

Append near the existing advisor build form CSS in `apps/web/src/app/globals.css`:

```css
.advisor-build-intro {
  padding: 0.85rem;
  border-radius: 18px;
  background: rgba(47, 122, 120, 0.08);
}

.advisor-build-intro p {
  margin: 0;
  color: var(--muted);
  line-height: 1.62;
}

.advisor-build-advanced {
  display: grid;
  gap: 0.85rem;
}

.advisor-build-advanced-toggle {
  width: fit-content;
  border: 0;
  background: transparent;
  color: var(--accent-strong);
  font-weight: 760;
  text-decoration: underline;
  text-underline-offset: 0.22rem;
}

.advisor-build-advanced-toggle[aria-expanded="true"] {
  color: #9a5c37;
}

.advisor-build-advanced-panel {
  display: grid;
  gap: 0.86rem;
  padding-top: 0.25rem;
}
```

- [ ] **Step 9: Run the form tests to verify they pass**

Run:

```bash
pnpm --filter web test
```

Expected: PASS for `advisor-build-form.test.tsx` and no web regressions.

- [ ] **Step 10: Commit Task 2**

```bash
git add apps/web/src/components/advisors/advisor-build-form.test.tsx \
  apps/web/src/components/advisors/advisor-build-form.tsx \
  apps/web/src/app/advisors/new/page.tsx \
  apps/web/src/app/globals.css
git commit -m "feat: simplify advisor creation form"
```

## Task 3: Backend Name-Only Creation Regression

**Files:**
- Modify: `apps/api/tests/test_advisor_builds_route.py`

- [ ] **Step 1: Add a name-only API test**

Append this test to `apps/api/tests/test_advisor_builds_route.py` after `test_advisor_build_can_generate_and_publish`:

```python
def test_advisor_build_accepts_name_only_creation(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "true")
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    build_id = None
    slug = None

    try:
        create_response = client.post(
            "/api/advisor-builds",
            json={"name": "李想"},
        )

        assert create_response.status_code == 200
        created = create_response.json()
        build_id = created["id"]
        slug = created["slug"]

        status_response = client.get(f"/api/advisor-builds/{build_id}")
        assert status_response.status_code == 200
        status = status_response.json()

        assert status["status"] == "needs_review"
        assert status["validation"]["ok"] is True
        assert status["profile_preview"]["routerSummary"]
        assert status["profile_preview"]["bestFor"]
        assert status["profile_preview"]["notBestFor"]
        assert status["profile_preview"]["conversationStarters"]
        assert "不代表本人" in status["artifact_preview"]
    finally:
        _clean_build_artifacts(build_id, slug)
```

- [ ] **Step 2: Run the focused backend test**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py::test_advisor_build_accepts_name_only_creation -q
```

Expected: PASS. If it fails, fix only the minimal backend bug that prevents name-only creation. The expected no-code-change path is PASS because `AdvisorBuildCreateRequest.name` is the only required schema field and `fallback_profile()` already supplies missing profile metadata.

- [ ] **Step 3: Commit Task 3**

```bash
git add apps/api/tests/test_advisor_builds_route.py
git commit -m "test: cover name-only advisor creation"
```

## Task 4: Documentation Sync

**Files:**
- Modify: `README.md`
- Modify: `docs/v1-runbook.md`
- Modify: `docs/h5-app-solution.md`

- [ ] **Step 1: Update README current capability copy**

In `README.md`, under `### 当前已落地能力`, add or adjust bullets so this exact meaning is present:

```markdown
- 首页提供 `创建自己的顾问` 入口，可直接进入 `/advisors/new`
- 创建顾问默认只需要输入人物、主题或顾问能力；用途、参考链接、适合场景、不适合场景和分类都是可选增强
```

- [ ] **Step 2: Update runbook creation flow**

In `docs/v1-runbook.md`, under `## 创建顾问`, replace the local flow steps with:

```markdown
本地流程：

1. 打开 `http://localhost:3000/advisors/new`，或从首页点击 `创建自己的顾问`
2. 在 `想创建谁？` 中输入人物、主题或顾问能力，例如 `李想` 或 `小红书增长顾问`
3. 可选填写 `希望 TA 主要帮你做什么？`
4. 如需提高质量，展开 `补充资料和高级设置`，补充参考链接、聚焦方向、适合/不适合问题和分类
5. 提交后进入 `/advisor-builds/<job_id>` 查看进度
6. 校验通过后点击发布
7. 发布后顾问写入 `examples/custom/<slug>-perspective/`，并自动刷新顾问缓存
```

Update the smoke check step that says “填写名称、聚焦方向、用途，并补充 best-fit / not-best-fit / categories” to:

```markdown
3. 创建一个测试顾问；最小路径只填写 `想创建谁？`，增强路径可展开高级设置补充 best-fit / not-best-fit / categories
```

- [ ] **Step 3: Update H5 solution status**

In `docs/h5-app-solution.md`, update the V1.1 status paragraph so it includes:

```markdown
V1.1 已更新：用户系统、上传资料、商业化能力和完整运营后台仍未落地；但 Web 前端、后端 API、基础会话历史、语义顾问路由、单聊、多顾问咨询、创建顾问任务、极简创建入口、进度展示、生成预览、质量提示和发布闭环已经在 `apps/web` 与 `apps/api` 中实现。
```

- [ ] **Step 4: Run markdown sanity checks**

Run:

```bash
rg "填写名称、聚焦方向、用途|pnpm run run:v1" README.md docs/v1-runbook.md docs/h5-app-solution.md
```

Expected: no stale creation-flow text. `pnpm run run:v1` may still appear only if it is explicitly described as a legacy alias; if it appears as the recommended command, replace it with `pnpm dev`.

- [ ] **Step 5: Commit Task 4**

```bash
git add README.md docs/v1-runbook.md docs/h5-app-solution.md
git commit -m "docs: document minimal advisor creation"
```

## Task 5: Full Verification

**Files:**
- No new files.

- [ ] **Step 1: Run backend tests**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests -q
```

Expected: all backend tests pass.

- [ ] **Step 2: Run web tests**

Run:

```bash
pnpm --filter web test
```

Expected: all Vitest tests pass.

- [ ] **Step 3: Run TypeScript check**

Run:

```bash
pnpm --filter web exec tsc --noEmit
```

Expected: exits with code 0.

- [ ] **Step 4: Run production build**

Run:

```bash
pnpm --filter web build
```

Expected: build succeeds. If `apps/web/next-env.d.ts` changes from `./.next/types/routes.d.ts` to `./.next/dev/types/routes.d.ts`, restore that generated noise line to:

```ts
import "./.next/types/routes.d.ts";
```

- [ ] **Step 5: Run Playwright smoke test**

Run:

```bash
pnpm --filter web exec playwright test
```

Expected: Playwright passes. Ignore `NO_COLOR` / `FORCE_COLOR` warnings if tests pass.

- [ ] **Step 6: Run git sanity checks**

Run:

```bash
git diff --check
git status --short --branch
```

Expected: no whitespace errors. The only untracked non-feature item that may remain is `.superpowers/`.

- [ ] **Step 7: Commit final verification note if needed**

If verification required any generated-noise cleanup or tiny doc correction, commit it:

```bash
git add <changed-files>
git commit -m "chore: finalize minimal advisor creation"
```

If there are no changes after verification, do not create an empty commit.

## Self-Review

- Spec coverage: Task 1 covers the homepage creation entry. Task 2 covers the one required input, optional use-case field, hidden advanced settings, copy changes, and preserved advanced payload fields. Task 3 covers backend name-only creation. Task 4 covers README, runbook, and H5 solution docs. Task 5 covers verification.
- Placeholder scan: This plan contains no `TBD`, no unresolved implementation placeholders, and no “write tests” steps without exact test content.
- Type consistency: Frontend payload keys match `AdvisorBuildCreatePayload`: `name`, `focus`, `use_case`, `notes`, `reference_urls`, `best_for`, `not_best_for`, `categories`. Backend test uses the existing `/api/advisor-builds` route and existing response fields.
- Scope check: The plan does not add accounts, permissions, task lists, online editing, new APIs, or changes to Runtime artifact paths.
