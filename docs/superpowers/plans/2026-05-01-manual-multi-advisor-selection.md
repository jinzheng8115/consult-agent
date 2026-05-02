# Manual Multi Advisor Selection Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let users manually choose up to 3 advisors from the advisors page and start a multi-advisor consultation with the same question.

**Architecture:** Reuse the existing `/compare` flow and `compareAdvisorAnswers(question, personaSlugs)` API. Add a homepage entry that routes to `/advisors?mode=multi&q=...`, extend the advisors client component with a single/multi selection mode, and keep `/compare` as the execution surface for selected advisor slugs.

**Tech Stack:** Next.js App Router, React client components, Vitest with Testing Library, existing CSS in `apps/web/src/app/globals.css`.

---

### Task 1: Lock `/compare` Explicit Persona Behavior

**Files:**
- Modify: `apps/web/src/app/compare/page.test.tsx`
- Review: `apps/web/src/app/compare/page.tsx`

- [ ] **Step 1: Write the failing/guard test**

Add this test to `apps/web/src/app/compare/page.test.tsx` inside `describe("ComparePage", ...)`:

```tsx
it("uses explicit persona slugs from the URL and limits them to three valid advisors", async () => {
  const initialQuestion = "我想同时听几位顾问怎么看增长问题";

  vi.mocked(listPersonas).mockResolvedValue(PERSONAS);
  vi.mocked(compareAdvisorAnswers).mockResolvedValue(
    buildItems(initialQuestion, ["naval", "paul-graham", "andrej-karpathy"]),
  );

  render(
    await ComparePage({
      searchParams: Promise.resolve({
        q: initialQuestion,
        personas: "naval,unknown,paul-graham,andrej-karpathy,feynman,naval",
      }),
    }),
  );

  await waitFor(() => {
    expect(compareAdvisorAnswers).toHaveBeenCalledWith(initialQuestion, [
      "naval",
      "paul-graham",
      "andrej-karpathy",
    ]);
  });
  expect(screen.getByText("纳瓦尔·拉维坎特 (Naval Ravikant)")).toBeTruthy();
  expect(screen.getByText("保罗·格雷厄姆 (Paul Graham)")).toBeTruthy();
  expect(screen.getByText("安德烈·卡帕西 (Andrej Karpathy)")).toBeTruthy();
});
```

- [ ] **Step 2: Run the focused test**

Run:

```bash
pnpm --filter web test src/app/compare/page.test.tsx
```

Expected: PASS if the existing `/compare` implementation already handles this; otherwise FAIL showing the missing URL handling.

- [ ] **Step 3: Implement only if needed**

If the test fails, update `apps/web/src/app/compare/page.tsx` so it:

```tsx
const explicitPersonaSlugs = resolvedSearchParams.personas
  ?.split(",")
  .map((slug) => slug.trim())
  .filter(Boolean);
const validExplicitPersonaSlugs = explicitPersonaSlugs
  ? Array.from(
      new Set(
        explicitPersonaSlugs.filter((slug) =>
          personas.some((persona) => persona.slug === slug),
        ),
      ),
    ).slice(0, 3)
  : [];
```

and uses `validExplicitPersonaSlugs` before semantic/default selection.

- [ ] **Step 4: Verify**

Run:

```bash
pnpm --filter web test src/app/compare/page.test.tsx
```

Expected: all compare tests pass.

### Task 2: Add Advisors Page Multi-Select Mode

**Files:**
- Modify: `apps/web/src/app/advisors/page.tsx`
- Modify: `apps/web/src/components/advisors/advisor-discovery.tsx`
- Modify: `apps/web/src/app/advisors/page.test.tsx`
- Modify: `apps/web/src/app/globals.css`

- [ ] **Step 1: Extend page props**

Update `apps/web/src/app/advisors/page.tsx`:

```tsx
type AdvisorsPageProps = {
  searchParams?: Promise<{
    mode?: string;
    q?: string;
  }>;
};

export default async function AdvisorsPage({
  searchParams,
}: AdvisorsPageProps = {}) {
  const resolvedSearchParams = searchParams ? await searchParams : {};
  const initialSelectionMode = resolvedSearchParams.mode === "multi" ? "multi" : "single";
  const initialQuestion = resolvedSearchParams.q?.trim() ?? "";
  const personas = await listPersonas();
  const { advisors, categories, defaultCategorySlug } = buildAdvisorCatalog(personas);

  return (
    <main className="page-shell advisor-page">
      ...
      <AdvisorDiscovery
        advisors={advisors}
        categories={categories}
        defaultCategorySlug={defaultCategorySlug}
        initialQuestion={initialQuestion}
        initialSelectionMode={initialSelectionMode}
      />
    </main>
  );
}
```

- [ ] **Step 2: Write multi-select tests**

Add tests to `apps/web/src/app/advisors/page.test.tsx`:

```tsx
it("supports manually selecting up to three advisors for compare mode", async () => {
  render(
    await AdvisorsPage({
      searchParams: Promise.resolve({
        mode: "multi",
        q: "我想比较几个职业选择",
      }),
    }),
  );

  expect(screen.getByRole("button", { name: "多位顾问" }).getAttribute("aria-pressed")).toBe("true");
  expect(screen.getByText("已带入问题：我想比较几个职业选择")).toBeTruthy();

  fireEvent.click(screen.getByRole("button", { name: /选择 史蒂夫·乔布斯/ }));
  fireEvent.click(screen.getByRole("button", { name: /选择 纳瓦尔·拉维坎特/ }));
  fireEvent.click(screen.getByRole("button", { name: /选择 保罗·格雷厄姆/ }));

  expect(screen.getByText("已选择 3/3 位顾问")).toBeTruthy();
  expect(
    screen.getByRole("link", { name: "开始多顾问咨询" }).getAttribute("href"),
  ).toContain(
    "/compare?q=%E6%88%91%E6%83%B3%E6%AF%94%E8%BE%83%E5%87%A0%E4%B8%AA%E8%81%8C%E4%B8%9A%E9%80%89%E6%8B%A9&personas=steve-jobs%2Cnaval%2Cpaul-graham",
  );

  fireEvent.click(screen.getByRole("button", { name: /选择 安德烈·卡帕西/ }));
  expect(screen.getByRole("alert")).toHaveTextContent("最多选择 3 位顾问");

  fireEvent.click(screen.getByRole("button", { name: "清空选择" }));
  expect(screen.getByText("已选择 0/3 位顾问")).toBeTruthy();
});

it("asks for a question before starting manual multi-advisor consultation", async () => {
  render(
    await AdvisorsPage({
      searchParams: Promise.resolve({
        mode: "multi",
      }),
    }),
  );

  fireEvent.click(screen.getByRole("button", { name: /选择 史蒂夫·乔布斯/ }));
  fireEvent.click(screen.getByRole("button", { name: "开始多顾问咨询" }));

  expect(screen.getByRole("alert")).toHaveTextContent(
    "先补充一个问题，顾问才能围绕同一件事给建议。",
  );
});
```

- [ ] **Step 3: Implement client state**

In `apps/web/src/components/advisors/advisor-discovery.tsx`, add props:

```tsx
type SelectionMode = "single" | "multi";

type AdvisorDiscoveryProps = {
  advisors: AdvisorCatalogItem[];
  categories: AdvisorCategory[];
  defaultCategorySlug: string;
  initialQuestion?: string;
  initialSelectionMode?: SelectionMode;
};
```

Add state:

```tsx
const [selectionMode, setSelectionMode] = useState<SelectionMode>(initialSelectionMode);
const [selectedAdvisorSlugs, setSelectedAdvisorSlugs] = useState<string[]>([]);
const [selectionMessage, setSelectionMessage] = useState("");
const trimmedQuestion = initialQuestion.trim();
```

Add helpers:

```tsx
function toggleAdvisorSelection(slug: string) {
  setSelectionMessage("");
  setSelectedAdvisorSlugs((current) => {
    if (current.includes(slug)) {
      return current.filter((item) => item !== slug);
    }
    if (current.length >= 3) {
      setSelectionMessage("最多选择 3 位顾问，方便你比较观点而不被信息淹没。");
      return current;
    }
    return [...current, slug];
  });
}

function buildCompareHref() {
  const params = new URLSearchParams();
  params.set("q", trimmedQuestion);
  params.set("personas", selectedAdvisorSlugs.join(","));
  return `/compare?${params.toString()}`;
}
```

- [ ] **Step 4: Render selection mode UI**

Add a mode switch with buttons `单个顾问` and `多位顾问`. In multi mode, render each advisor as a button/card with `aria-pressed`, selected number badge, and no `直接开聊` primary CTA. Render a sticky footer:

```tsx
<div className="advisor-selection-bar" aria-live="polite">
  <div>
    <strong>已选择 {selectedAdvisorSlugs.length}/3 位顾问</strong>
    <p>{selectedAdvisorSlugs.length === 1 ? "多顾问咨询建议选择 2-3 位；如果只想聊一位，也可以进入单聊。" : "选好后，会把同一个问题交给这些顾问一起看。"}</p>
  </div>
  <div className="advisor-selection-actions">
    <button type="button" onClick={() => setSelectedAdvisorSlugs([])}>清空选择</button>
    {trimmedQuestion && selectedAdvisorSlugs.length > 0 ? (
      <a href={buildCompareHref()}>开始多顾问咨询</a>
    ) : (
      <button type="button" onClick={() => setSelectionMessage("先补充一个问题，顾问才能围绕同一件事给建议。")}>开始多顾问咨询</button>
    )}
  </div>
</div>
```

- [ ] **Step 5: Add CSS**

Add CSS classes in `apps/web/src/app/globals.css`:

```css
.advisor-selection-note,
.advisor-selection-error {
  font-size: 0.9rem;
}

.advisor-selection-error {
  color: #9f3d2f;
}

.advisor-card[data-selectable="true"] {
  cursor: pointer;
}

.advisor-card[data-selected="true"] {
  border-color: rgba(31, 93, 91, 0.38);
  background: linear-gradient(135deg, rgba(239, 248, 246, 0.98), rgba(255, 252, 244, 0.94));
}

.advisor-select-button {
  width: 100%;
  border: 0;
  background: transparent;
  color: inherit;
  text-align: left;
  padding: 0;
  box-shadow: none;
}

.advisor-selected-badge {
  display: inline-flex;
  width: 1.7rem;
  height: 1.7rem;
  align-items: center;
  justify-content: center;
  border-radius: 999px;
  background: var(--accent-strong);
  color: #fff;
  font-weight: 760;
}

.advisor-selection-bar {
  position: sticky;
  bottom: calc(0.75rem + var(--safe-bottom));
  z-index: 5;
  display: flex;
  justify-content: space-between;
  gap: 0.8rem;
  align-items: center;
  padding: 0.85rem;
  border: 1px solid rgba(47, 122, 120, 0.14);
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.9);
  box-shadow: 0 18px 38px rgba(23, 63, 63, 0.12);
  backdrop-filter: blur(14px);
}
```

- [ ] **Step 6: Verify**

Run:

```bash
pnpm --filter web test src/app/advisors/page.test.tsx
```

Expected: all advisor page tests pass.

### Task 3: Add Homepage Manual Multi-Select Entry

**Files:**
- Modify: `apps/web/src/components/home/home-prompt-actions.tsx`
- Modify: `apps/web/src/app/page.test.tsx`
- Modify: `apps/web/src/app/globals.css`

- [ ] **Step 1: Add homepage tests**

Add to `apps/web/src/app/page.test.tsx`:

```tsx
it("routes to manual multi-advisor selection after the user enters a question", async () => {
  render(await HomePage());

  fireEvent.change(screen.getByLabelText("想聊什么"), {
    target: { value: "我想自己选几位顾问比较一下" },
  });
  fireEvent.click(screen.getByRole("button", { name: "手动选择多位顾问" }));

  expect(pushMock).toHaveBeenCalledWith(
    "/advisors?mode=multi&q=%E6%88%91%E6%83%B3%E8%87%AA%E5%B7%B1%E9%80%89%E5%87%A0%E4%BD%8D%E9%A1%BE%E9%97%AE%E6%AF%94%E8%BE%83%E4%B8%80%E4%B8%8B",
  );
  expect(requestAdvisorRouting).not.toHaveBeenCalled();
});

it("asks for a question before manual multi-advisor selection", async () => {
  render(await HomePage());

  fireEvent.click(screen.getByRole("button", { name: "手动选择多位顾问" }));

  expect(screen.getByRole("alert")).toHaveTextContent(
    "先输入你想咨询的问题，再选择多位顾问。",
  );
  expect(pushMock).not.toHaveBeenCalled();
});
```

- [ ] **Step 2: Implement entry button**

In `apps/web/src/components/home/home-prompt-actions.tsx`, add:

```tsx
function handleManualMultiSelect() {
  const routedQuestion = question.trim();
  if (!routedQuestion) {
    setErrorMessage("先输入你想咨询的问题，再选择多位顾问。");
    inputRef.current?.focus();
    return;
  }

  const params = new URLSearchParams();
  params.set("mode", "multi");
  params.set("q", routedQuestion);
  router.push(`/advisors?${params.toString()}`);
}
```

Render a third button:

```tsx
<button
  className="secondary"
  disabled={isRouting}
  type="button"
  onClick={handleManualMultiSelect}
>
  手动选择多位顾问
</button>
```

- [ ] **Step 3: Style secondary action**

If needed, update `apps/web/src/app/globals.css`:

```css
.hero-actions button.secondary {
  background: rgba(255, 255, 255, 0.78);
  color: var(--accent-strong);
  border: 1px solid rgba(47, 122, 120, 0.16);
  box-shadow: none;
}
```

- [ ] **Step 4: Verify**

Run:

```bash
pnpm --filter web test src/app/page.test.tsx
```

Expected: all homepage tests pass.

### Task 4: Integration Verification and Polish

**Files:**
- Review: `apps/web/src/app/globals.css`
- Review: `docs/superpowers/specs/2026-05-01-manual-multi-advisor-selection-design.md`
- Review: `docs/superpowers/plans/2026-05-01-manual-multi-advisor-selection.md`

- [ ] **Step 1: Run focused tests**

Run:

```bash
pnpm --filter web test src/app/page.test.tsx src/app/advisors/page.test.tsx src/app/compare/page.test.tsx
```

Expected: homepage, advisors, and compare tests pass.

- [ ] **Step 2: Run full web verification**

Run:

```bash
pnpm --filter web test
pnpm --filter web exec tsc --noEmit
pnpm --filter web build
```

Expected: all commands pass.

- [ ] **Step 3: Manual UI checklist**

Inspect the final rendered UI or reason through the DOM:

- Homepage has three clear actions and the manual action does not call routing LLM.
- Advisors page `mode=multi` shows a problem note when `q` exists.
- Advisors page selected cards show stable numbers.
- Fourth selection shows the max-3 warning.
- Sticky selection bar is usable on mobile width.
- `/compare?q=...&personas=...` receives only selected slugs.

## Self-Review

- Spec coverage: homepage A+B entry, advisors max-3 multi-select, compare URL handoff, and testing are covered.
- Placeholder scan: no TBD/TODO placeholders.
- Type consistency: `SelectionMode`, `initialSelectionMode`, `initialQuestion`, and `selectedAdvisorSlugs` are used consistently across the planned page/component changes.

---

## Revision: Multi-Advisor Preparation Flow

**Goal:** Clicking `多顾问咨询` from the homepage should not require a question and should not immediately start `/compare`. It should open a preparation page where the user chooses either system recommendation or manual advisor selection.

### Revised Task 1: Homepage Entry

**Files:**
- Modify: `apps/web/src/components/home/home-prompt-actions.tsx`
- Modify: `apps/web/src/app/page.test.tsx`

- [ ] Remove the separate `手动选择多位顾问` homepage button.
- [ ] Keep only `先聊一位顾问` and `多顾问咨询`.
- [ ] `先聊一位顾问` still requires a question and calls `requestAdvisorRouting`.
- [ ] `多顾问咨询` routes directly to `/advisors?mode=compare` when the input is empty.
- [ ] If the homepage input has a question, `多顾问咨询` routes to `/advisors?mode=compare&q=<question>`.
- [ ] Add tests proving the multi-advisor button does not call `requestAdvisorRouting`.

### Revised Task 2: Advisors Preparation Page

**Files:**
- Modify: `apps/web/src/app/advisors/page.tsx`
- Modify: `apps/web/src/components/advisors/advisor-discovery.tsx`
- Modify: `apps/web/src/app/advisors/page.test.tsx`
- Modify: `apps/web/src/app/globals.css`

- [ ] Treat `mode=compare` as a multi-advisor preparation flow.
- [ ] Keep `mode=multi` as a backward-compatible alias for manual selection inside the preparation flow.
- [ ] Render two choice cards: `系统智能推荐` and `手动选择顾问`.
- [ ] System recommendation mode contains a question input. Clicking `生成推荐顾问` requires a question, calls `requestAdvisorRouting` with `mode: "compare"`, and shows 2-3 recommended advisors with reason and a `开始多顾问咨询` link.
- [ ] Manual mode contains a question input plus selectable advisor cards, max 3, with selected order badges and a `开始多顾问咨询` link once question and advisors exist.
- [ ] Preserve existing single-advisor discovery for normal `/advisors`.

### Revised Verification

- [ ] `pnpm --filter web test src/app/page.test.tsx src/app/advisors/page.test.tsx src/app/compare/page.test.tsx`
- [ ] `pnpm --filter web test`
- [ ] `pnpm --filter web exec tsc --noEmit`
- [ ] `pnpm --filter web build`
