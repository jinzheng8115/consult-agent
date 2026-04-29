# V1 顾问对话 App 中文 UI 重设计实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将现有 V1 顾问对话 Web App 重构为中文、移动端优先、具备陪伴式顾问气质的 H5 产品界面，同时保持现有首页、单聊、compare、顾问详情的核心链路可用。

**Architecture:** 保留现有 Next.js 页面路由与 API 请求方式，把改造重点放在展示层和交互层。通过新增全局样式入口、重构首页/聊天/compare/顾问详情组件、统一中文文案与移动端布局，逐步把当前功能原型升级为完整产品 UI。

**Tech Stack:** Next.js 16、React 19、TypeScript、原生 CSS（新增全局样式）、Testing Library、Vitest、Playwright。

---

## 文件结构

本次计划主要涉及以下文件：

- 创建：`apps/web/src/app/globals.css`
  - 全站中文 UI 的色彩、排版、版心、卡片、按钮、输入框、移动端安全区样式
- 修改：`apps/web/src/app/layout.tsx`
  - 引入全局样式，设置 `lang="zh-CN"` 与基础页面容器
- 修改：`apps/web/src/app/page.tsx`
  - 为首页传入新的中文标题与结构化内容
- 修改：`apps/web/src/components/home/home-shell.tsx`
  - 重构首页结构为品牌区、Hero、提问区、推荐顾问区、最近对话区
- 修改：`apps/web/src/components/home/home-prompt-actions.tsx`
  - 统一中文文案与按钮层级，保留跳转逻辑
- 修改：`apps/web/src/components/home/recent-sessions.tsx`
  - 将历史记录区改成“继续上次对话”的中文体验
- 修改：`apps/web/src/components/persona/persona-card.tsx`
  - 重构顾问卡片样式与中文 aria 文案
- 修改：`apps/web/src/app/chat/page.tsx`
  - 传入新的页面标题与首轮消息上下文
- 修改：`apps/web/src/components/chat/chat-experience.tsx`
  - 重构为真实对话体验，显示用户首条消息、顾问回复、追问建议、中文输入区
- 修改：`apps/web/src/components/chat/compare-experience.tsx`
  - 把 compare 页改造成“多顾问会诊页”
- 修改：`apps/web/src/components/chat/compare-shell.tsx`
  - 新增问题摘要条、会诊标题、纵向卡片布局
- 修改：`apps/web/src/components/chat/message-card.tsx`
  - 将 compare 卡片改为中文顾问会诊卡片，并保留进入单聊链接
- 修改：`apps/web/src/app/compare/page.tsx`
  - 传入新的中文标题和描述性 props
- 修改：`apps/web/src/app/personas/[slug]/page.tsx`
  - 重构顾问详情页为中文介绍页与行动按钮页
- 修改：`apps/web/src/app/page.test.tsx`
  - 更新首页测试为中文文案与新结构
- 修改：`apps/web/src/app/chat/page.test.tsx`
  - 更新聊天页测试为中文消息流体验
- 修改：`apps/web/src/app/compare/page.test.tsx`
  - 更新 compare 页测试为“会诊 -> 深聊”路径
- 修改：`apps/web/src/app/personas/[slug]/page.test.tsx`
  - 更新顾问详情测试为中文内容与行动入口
- 复用：`apps/web/src/lib/api.ts`
  - 不改接口，仅继续消费现有数据

## 任务顺序

1. 建立全站中文视觉基础
2. 重构首页与推荐顾问入口
3. 重构单顾问聊天体验
4. 重构 compare 会诊页与跳转链路表达
5. 重构顾问详情页
6. 更新测试与真机验证

### Task 1: 建立全站中文视觉基础

**Files:**
- Create: `apps/web/src/app/globals.css`
- Modify: `apps/web/src/app/layout.tsx`
- Test: `pnpm --filter web build`

- [ ] **Step 1: 先引入失败校验，确认当前没有全局样式入口**

Run:

```bash
test -f apps/web/src/app/globals.css && echo EXISTS
```

Expected: no output, non-zero exit code because the file does not exist yet.

- [ ] **Step 2: 创建全局样式文件**

Write `apps/web/src/app/globals.css`:

```css
:root {
  --bg: #f6f1ea;
  --bg-soft: #fbf7f2;
  --card: rgba(255, 252, 247, 0.88);
  --card-strong: #fffdf9;
  --text: #2d241f;
  --muted: #74665d;
  --line: rgba(109, 87, 71, 0.14);
  --accent: #6f7f75;
  --accent-strong: #58675d;
  --accent-soft: rgba(111, 127, 117, 0.12);
  --shadow: 0 18px 40px rgba(94, 76, 61, 0.08);
  --radius-xl: 28px;
  --radius-lg: 22px;
  --radius-md: 16px;
  --page-max: 1120px;
}

* {
  box-sizing: border-box;
}

html {
  background:
    radial-gradient(circle at top, rgba(173, 189, 180, 0.18), transparent 32%),
    linear-gradient(180deg, #fcf8f4 0%, #f5eee6 100%);
  color: var(--text);
}

body {
  margin: 0;
  font-family: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
  min-height: 100vh;
}

a {
  color: inherit;
  text-decoration: none;
}

button,
input {
  font: inherit;
}
```

- [ ] **Step 3: 在 layout 中引入样式并切换中文语言环境**

Update `apps/web/src/app/layout.tsx`:

```tsx
import React from "react";

import "./globals.css";

type RootLayoutProps = {
  children: React.ReactNode;
};

export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
```

- [ ] **Step 4: 构建前端，确认样式入口有效**

Run:

```bash
pnpm --filter web build
```

Expected: build succeeds without missing stylesheet import errors.

- [ ] **Step 5: 提交视觉基础**

```bash
git add apps/web/src/app/globals.css apps/web/src/app/layout.tsx
git commit -m "feat: add chinese visual foundation for web ui"
```

### Task 2: 重构首页为中文陪伴式入口

**Files:**
- Modify: `apps/web/src/app/page.tsx`
- Modify: `apps/web/src/components/home/home-shell.tsx`
- Modify: `apps/web/src/components/home/home-prompt-actions.tsx`
- Modify: `apps/web/src/components/home/recent-sessions.tsx`
- Modify: `apps/web/src/components/persona/persona-card.tsx`
- Modify: `apps/web/src/app/page.test.tsx`

- [ ] **Step 1: 先写首页中文结构断言**

Update `apps/web/src/app/page.test.tsx` to assert:

```tsx
expect(screen.getByRole("heading", { name: "先把你现在最想解决的事说出来" })).toBeInTheDocument();
expect(screen.getByRole("button", { name: "和一位顾问聊聊" })).toBeInTheDocument();
expect(screen.getByRole("button", { name: "让几位顾问一起看看" })).toBeInTheDocument();
expect(screen.getByRole("heading", { name: "今天适合和谁聊聊" })).toBeInTheDocument();
```

- [ ] **Step 2: 运行首页测试，确认先失败**

Run:

```bash
pnpm --filter web test -- --runInBand apps/web/src/app/page.test.tsx
```

Expected: FAIL because the current page still renders English copy.

- [ ] **Step 3: 重写首页壳层与提示动作**

Update `apps/web/src/components/home/home-shell.tsx` and `apps/web/src/components/home/home-prompt-actions.tsx` so the page structure becomes:

```tsx
<main className="page-shell" data-home-shell="true">
  <section className="hero-card" aria-label="欢迎页主区域">
    <p className="eyebrow">女娲顾问</p>
    <h1>先把你现在最想解决的事说出来</h1>
    <p className="hero-copy">和一位顾问深聊，或者让几位顾问从不同角度陪你一起想。</p>
    <form aria-label="开始提问表单">
      <HomePromptActions defaultPersonaSlug={defaultPersonaSlug} />
    </form>
  </section>
  <section aria-labelledby="featured-personas-title">
    <div className="section-heading">
      <h2 id="featured-personas-title">今天适合和谁聊聊</h2>
      <p>从不同风格的顾问里，找到最适合你现在问题的那个视角。</p>
    </div>
    <div className="persona-grid">
      {featuredPersonas.map((persona) => (
        <PersonaCard key={persona.href} {...persona} />
      ))}
    </div>
  </section>
  {recentSessions?.length ? <RecentSessions items={recentSessions} /> : null}
</main>
```

And the action area becomes:

```tsx
<>
  <label className="sr-only" htmlFor="home-question">想聊什么</label>
  <input id="home-question" name="q" placeholder="例如：我现在该不该换工作？" type="text" />
  <div className="hero-actions">
    <button formAction={`/chat?persona=${defaultPersonaSlug}`}>和一位顾问聊聊</button>
    <button formAction="/compare">让几位顾问一起看看</button>
  </div>
</>
```

- [ ] **Step 4: 更新最近会话区和顾问卡片中文化**

Update `apps/web/src/components/home/recent-sessions.tsx` and `apps/web/src/components/persona/persona-card.tsx` so they render labels like:

```tsx
<section aria-labelledby="recent-sessions-title">
  <h2 id="recent-sessions-title">继续上次的思路</h2>
</section>
```

```tsx
<a href={href} aria-label={`打开顾问 ${name}`}>
  <p className="persona-kicker">顾问</p>
  <h3>{name}</h3>
  <p>{summary}</p>
</a>
```

- [ ] **Step 5: 更新首页入口标题**

Update `apps/web/src/app/page.tsx`:

```tsx
title="先把你现在最想解决的事说出来"
```

- [ ] **Step 6: 重新运行首页测试**

Run:

```bash
pnpm --filter web test -- --runInBand apps/web/src/app/page.test.tsx
```

Expected: PASS

- [ ] **Step 7: 提交首页重构**

```bash
git add apps/web/src/app/page.tsx apps/web/src/components/home/home-shell.tsx apps/web/src/components/home/home-prompt-actions.tsx apps/web/src/components/home/recent-sessions.tsx apps/web/src/components/persona/persona-card.tsx apps/web/src/app/page.test.tsx
git commit -m "feat: redesign homepage in chinese"
```

### Task 3: 重构单顾问聊天页为真实对话体验

**Files:**
- Modify: `apps/web/src/app/chat/page.tsx`
- Modify: `apps/web/src/components/chat/chat-experience.tsx`
- Modify: `apps/web/src/app/chat/page.test.tsx`

- [ ] **Step 1: 先补单聊体验测试**

Update `apps/web/src/app/chat/page.test.tsx` to assert:

```tsx
expect(screen.getByRole("heading", { name: "继续把你的情况告诉我" })).toBeInTheDocument();
expect(screen.getByText("你")).toBeInTheDocument();
expect(screen.getByPlaceholderText("继续说说你的情况")).toBeInTheDocument();
```

- [ ] **Step 2: 运行聊天页测试，确认失败**

Run:

```bash
pnpm --filter web test -- --runInBand apps/web/src/app/chat/page.test.tsx
```

Expected: FAIL because the current chat page only renders a simple English form.

- [ ] **Step 3: 重写聊天体验组件**

Update `apps/web/src/components/chat/chat-experience.tsx` so it renders:

```tsx
<section className="chat-page" aria-label="顾问对话空间">
  <header className="chat-header">
    <p className="eyebrow">正在陪你思考</p>
    <h2>{title}</h2>
  </header>

  <div className="message-stack">
    {question ? (
      <article className="message-bubble user">
        <span>你</span>
        <p>{question}</p>
      </article>
    ) : null}

    {response ? (
      <article className="message-bubble advisor">
        <span>顾问</span>
        <p>{response.answer}</p>
        <small>{response.model}</small>
      </article>
    ) : (
      <article className="message-bubble advisor placeholder">
        <span>顾问</span>
        <p>你可以先说说眼下最卡住的地方，我会陪你一起拆开看。</p>
      </article>
    )}
  </div>

  <div className="follow-up-hints">
    <button type="button">我应该先做哪一步？</button>
    <button type="button">你能帮我理清轻重缓急吗？</button>
  </div>

  <form aria-label="继续对话表单" onSubmit={handleSubmit}>
    <input placeholder="继续说说你的情况" value={question} />
    <button type="submit">{isPending ? "顾问正在整理思路…" : "发送"}</button>
  </form>
</section>
```

- [ ] **Step 4: 设置聊天页中文标题**

Update `apps/web/src/app/chat/page.tsx`:

```tsx
title="继续把你的情况告诉我"
```

- [ ] **Step 5: 重新运行聊天页测试**

Run:

```bash
pnpm --filter web test -- --runInBand apps/web/src/app/chat/page.test.tsx
```

Expected: PASS

- [ ] **Step 6: 提交聊天页重构**

```bash
git add apps/web/src/app/chat/page.tsx apps/web/src/components/chat/chat-experience.tsx apps/web/src/app/chat/page.test.tsx
git commit -m "feat: redesign advisor chat experience in chinese"
```

### Task 4: 重构 compare 页为多顾问会诊页

**Files:**
- Modify: `apps/web/src/app/compare/page.tsx`
- Modify: `apps/web/src/components/chat/compare-experience.tsx`
- Modify: `apps/web/src/components/chat/compare-shell.tsx`
- Modify: `apps/web/src/components/chat/message-card.tsx`
- Modify: `apps/web/src/app/compare/page.test.tsx`

- [ ] **Step 1: 先写 compare 页中文测试**

Update `apps/web/src/app/compare/page.test.tsx`:

```tsx
expect(screen.getByRole("heading", { name: "让几位顾问一起看看" })).toBeInTheDocument();
expect(screen.getByText("同一个问题，几位顾问会从不同角度回应你。")).toBeInTheDocument();
expect(screen.getByRole("link", { name: /继续和 .* 深聊/ })).toBeInTheDocument();
```

- [ ] **Step 2: 运行 compare 页测试，确认失败**

Run:

```bash
pnpm --filter web test -- --runInBand apps/web/src/app/compare/page.test.tsx
```

Expected: FAIL because the current compare page still uses English labels.

- [ ] **Step 3: 重构 compare 壳层与输入区**

Update `apps/web/src/components/chat/compare-experience.tsx`:

```tsx
<main className="page-shell compare-page" data-compare-page="true">
  <section className="hero-card" aria-label="多顾问会诊">
    <p className="eyebrow">多顾问会诊</p>
    <h1>让几位顾问一起看看</h1>
    <p>同一个问题，几位顾问会从不同角度回应你。</p>
    <form aria-label="多顾问提问表单" onSubmit={handleSubmit}>
      <input placeholder="把你现在最想想清楚的事写下来" value={question} />
      <button type="submit">{isPending ? "顾问们正在整理…" : "开始会诊"}</button>
    </form>
  </section>
  <CompareShell items={items} listLabel="顾问会诊结果" question={question} title="先看看不同顾问会怎么理解这件事" />
</main>
```

- [ ] **Step 4: 重构 compare 列表和卡片**

Update `apps/web/src/components/chat/compare-shell.tsx` and `apps/web/src/components/chat/message-card.tsx` to render:

```tsx
<section aria-labelledby="compare-shell-title" className="compare-results">
  <div className="section-heading">
    <h2 id="compare-shell-title">{title}</h2>
    {question ? <p className="question-strip">你正在讨论：{question}</p> : null}
  </div>
  <ul aria-label={listLabel} className="compare-list" data-compare-count={items.length}>
    {items.map((item) => (
      <li key={item.id}>
        <MessageCard item={item} question={question} />
      </li>
    ))}
  </ul>
</section>
```

```tsx
<article className="compare-card" aria-labelledby={titleId}>
  <p className="persona-kicker">顾问视角</p>
  <h3 id={titleId}>{item.displayName}</h3>
  <p>{item.message}</p>
  <a href={continueHref}>继续和 {item.displayName} 深聊</a>
</article>
```

- [ ] **Step 5: 重新运行 compare 页测试**

Run:

```bash
pnpm --filter web test -- --runInBand apps/web/src/app/compare/page.test.tsx
```

Expected: PASS

- [ ] **Step 6: 提交 compare 页重构**

```bash
git add apps/web/src/app/compare/page.tsx apps/web/src/components/chat/compare-experience.tsx apps/web/src/components/chat/compare-shell.tsx apps/web/src/components/chat/message-card.tsx apps/web/src/app/compare/page.test.tsx
git commit -m "feat: redesign compare experience in chinese"
```

### Task 5: 重构顾问详情页

**Files:**
- Modify: `apps/web/src/app/personas/[slug]/page.tsx`
- Modify: `apps/web/src/app/personas/[slug]/page.test.tsx`

- [ ] **Step 1: 先写详情页中文断言**

Update `apps/web/src/app/personas/[slug]/page.test.tsx`:

```tsx
expect(screen.getByRole("link", { name: "现在就和 TA 聊" })).toBeInTheDocument();
expect(screen.getByRole("link", { name: "加入多顾问一起看看" })).toBeInTheDocument();
expect(screen.getByText("适合这样开场")).toBeInTheDocument();
```

- [ ] **Step 2: 运行详情页测试，确认失败**

Run:

```bash
pnpm --filter web test -- --runInBand apps/web/src/app/personas/[slug]/page.test.tsx
```

Expected: FAIL because the current page only shows a basic English action link.

- [ ] **Step 3: 重构顾问详情页面**

Update `apps/web/src/app/personas/[slug]/page.tsx`:

```tsx
return (
  <main className="page-shell" data-persona-detail="true">
    <section className="persona-detail-card">
      <p className="eyebrow">认识这位顾问</p>
      <h1>{persona.name}</h1>
      <p>{persona.summary}</p>
      <div className="detail-block">
        <h2>适合这样开场</h2>
        <p>你可以先告诉 TA：你现在最想解决的是什么，以及你最担心的地方。</p>
      </div>
      <div className="detail-actions">
        <a href={`/chat?persona=${persona.slug}`}>现在就和 TA 聊</a>
        <a href={`/compare?q=&persona=${persona.slug}`}>加入多顾问一起看看</a>
      </div>
    </section>
  </main>
);
```

- [ ] **Step 4: 重新运行详情页测试**

Run:

```bash
pnpm --filter web test -- --runInBand apps/web/src/app/personas/[slug]/page.test.tsx
```

Expected: PASS

- [ ] **Step 5: 提交详情页重构**

```bash
git add 'apps/web/src/app/personas/[slug]/page.tsx' 'apps/web/src/app/personas/[slug]/page.test.tsx'
git commit -m "feat: redesign persona detail page in chinese"
```

### Task 6: 补齐样式细节与完整验证

**Files:**
- Modify: `apps/web/src/app/globals.css`
- Test: `pnpm --filter web test`
- Test: `pnpm --filter web build`
- Test: `pnpm --filter web exec playwright test`
- Test: `bash -n scripts/run-v1.sh`

- [ ] **Step 1: 为新结构补齐页面样式**

Extend `apps/web/src/app/globals.css` with classes used above:

```css
.page-shell {
  max-width: var(--page-max);
  margin: 0 auto;
  padding: 24px 16px calc(32px + env(safe-area-inset-bottom));
}

.hero-card,
.persona-detail-card,
.compare-card,
.message-bubble {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow);
}

.persona-grid,
.compare-list {
  display: grid;
  gap: 16px;
}

@media (min-width: 768px) {
  .page-shell {
    padding: 40px 24px 56px;
  }

  .persona-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
```

- [ ] **Step 2: 跑完整单元测试**

Run:

```bash
pnpm --filter web test
```

Expected: all web tests pass.

- [ ] **Step 3: 跑生产构建**

Run:

```bash
pnpm --filter web build
```

Expected: build passes.

- [ ] **Step 4: 跑端到端检查**

Run:

```bash
pnpm --filter web exec playwright test
```

Expected: Playwright passes on key homepage / compare / chat flows.

- [ ] **Step 5: 验证一键脚本没有语法回归**

Run:

```bash
bash -n scripts/run-v1.sh
```

Expected: no output, zero exit code.

- [ ] **Step 6: 提交收口**

```bash
git add apps/web/src/app/globals.css
git commit -m "feat: polish chinese mobile-first web ui"
```

## 自检

- Spec coverage:
  - 首页中文陪伴式入口由 Task 2 覆盖
  - 单顾问真实对话体验由 Task 3 覆盖
  - compare 会诊体验由 Task 4 覆盖
  - 顾问详情中文介绍页由 Task 5 覆盖
  - 视觉系统与移动端适配由 Task 1 和 Task 6 覆盖
- Placeholder scan:
  - 本计划未使用 TBD、TODO 或“稍后实现”占位语
- Type consistency:
  - 计划中的类名与文件路径仅引用现有页面和新增 `globals.css`，没有引入未定义 API

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-04-29-v1-advisor-chat-ui-redesign.md`. Two execution options:

1. Subagent-Driven (recommended) - I dispatch a fresh subagent per task, review between tasks, fast iteration
2. Inline Execution - Execute tasks in this session using executing-plans, batch execution with checkpoints

The user has already selected the recommended Subagent-Driven path earlier in this thread, so implementation should continue with `superpowers:subagent-driven-development`.
