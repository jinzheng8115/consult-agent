# 创建顾问入口 LLM 动态方向与候选卡片优化设计

## 背景

上一轮 [创建顾问入口增强设计](/Volumes/Code/github_project/nuwa-skill/docs/superpowers/specs/2026-05-04-create-advisor-intake-enhancement-design.md) 已经把 `/advisors/new` 改造成“创建专用”的双分流入口：

1. 明确对象时直接进入草稿确认。
2. 模糊需求时返回 2-3 个候选顾问方向。
3. 创建链路不再跳转到现有顾问聊天，也不影响主咨询流程。

当前仍有两个明显问题：

1. 候选顾问方向主要来自固定模板匹配，`希望 TA 主要帮你做什么` 还没有真正参与方向生成。
2. 候选卡片 UI 过于笨重，尤其是整行大按钮和顶部搜索引擎 pills，既不好看，也会误导用户把实现细节当成产品功能。

因此，本次设计是在现有创建入口增强基础上的一次增量升级：让模糊需求候选方向由 LLM 半结构化动态生成，并把候选方向卡片做成更克制、更精致的选择器 UI。

## 目标

1. 模糊需求进入 `candidate_choice` 时，候选方向应由 LLM 结合 `query + useCase + notes` 动态生成，而不是只靠固定模板。
2. 方向生成仍然必须受结构约束，不能让 LLM 自由输出不可控字段。
3. 当 LLM 不可用、超时或返回非法结果时，系统必须自动回退到模板兜底，保证创建链路可用。
4. 候选卡片 UI 应弱化按钮、强化信息层级，解决“大按钮太难看”的问题。
5. 顶部 `Tavily / DuckDuckGo / 可选 SearXNG` 展示应从创建页首屏移除。

## 非目标

1. 不改首页、`/advisors`、`/chat`、`/compare`、`/api/router` 的主咨询逻辑。
2. 不改变 `direct_build` 的主路径，仅在必要时补充更稳定的判断。
3. 不把搜索引擎品牌或研究来源直接前置展示给普通用户。
4. 不重做整个创建页，只优化候选方向生成和候选展示区。
5. 不把候选方向变成“现有顾问卡片”或“直接聊天入口”。

## 用户问题定义

### 问题一：方向不够“理解用户”

当前模糊需求的候选方向主要由模板命中决定。这样虽然稳定，但会导致：

1. 用户填写的 `希望 TA 主要帮你做什么` 价值不足。
2. 候选名称、为什么适合、局限说明偏固定话术。
3. 用户容易感觉系统只是“套模板”，而不是在理解具体需求。

### 问题二：候选区视觉层级失衡

当前候选区主要问题有：

1. 整行主按钮占据过多视觉权重。
2. 卡片正文和按钮层级倒置，用户先看到按钮，而不是先理解方向。
3. 搜索引擎 pills 占据顶部位置，既分散注意力，也显得杂乱。

## 推荐方案

采用“LLM 半结构化生成 + 模板兜底 + 候选卡片瘦身”的组合方案。

### 核心原则

1. 明确对象仍然优先走规则快速直达。
2. 模糊需求候选由 LLM 动态生成，但输出严格受现有 schema 约束。
3. 模板库继续保留，既作为提示词参考语义锚点，也作为失败回退结果。
4. UI 上先优化信息理解，再提供动作按钮，避免 CTA 压过内容。

## 后端设计

### 路由边界

仍然只使用现有接口：

`POST /api/advisor-create/intake`

不新增前端新入口，也不把候选方向逻辑并入 `/api/router`。

### 输入

保持当前请求结构不变：

```json
{
  "query": "AI 增长顾问",
  "useCase": "面向出海 SaaS 产品，帮我拆增长动作",
  "notes": "希望更偏内容增长与转化"
}
```

其中：

1. `query` 仍然是主输入。
2. `useCase` 从“透传字段”提升为候选方向生成的重要上下文。
3. `notes` 作为补充语气、禁区、偏好信息参与生成。

### 分流逻辑

#### 1. `direct_build`

明确对象场景延续当前规则判断：

1. 像真实人物名。
2. 像带括号身份说明的人物。
3. 像明确主题型顾问名称。

这一路径不依赖 LLM，保持低延迟和稳定性。

#### 2. `candidate_choice`

当输入更像模糊需求时，进入 LLM intake 生成流程：

1. 先整理 `query + useCase + notes`。
2. 取模板库作为参考维度。
3. 调用 intake LLM 生成 2-3 个候选方向。
4. 对返回结果做 schema 校验。
5. 若校验失败、超时、空结果或当前 provider 为 `stub`，自动回退模板匹配结果。

### LLM 生成模式

采用“半结构化生成”，不是完全自由生成。

每个候选方向仍必须返回：

1. `name`
2. `candidateType`
3. `coreLens`
4. `whyFit`
5. `limitations`
6. `prefill.name`
7. `prefill.focus`
8. `prefill.useCase`
9. `prefill.categories`
10. `prefill.bestFor`
11. `prefill.notBestFor`
12. `prefill.notes`

LLM 可以动态改写这些字段，但必须遵守：

1. 字段完整。
2. 中文表达自然。
3. `whyFit` 必须体现 `query` 与 `useCase` 的关联。
4. `limitations` 必须保留诚实边界。
5. `bestFor` 与 `notBestFor` 不能写成过度宽泛的空话。

### 模板库角色

模板库不再只是“最终候选来源”，而变成两层用途：

1. 给 LLM 提供参考维度：
   - 常见方向名
   - 常见 `coreLens`
   - 常见 `bestFor / notBestFor` 结构
2. 在 LLM 不可用或结果非法时作为回退输出：
   - 继续使用当前稳定的模板打分逻辑
   - 确保始终返回 2-3 个可创建方向

### 新配置

新增：

```bash
ADVISOR_CREATE_INTAKE_MODEL=
```

行为约定：

1. 留空时，沿用当前默认 provider 的模型。
2. 有值时，只覆盖创建入口方向判断这一次 LLM 调用。
3. 当前 provider 为 `stub` 时，不调用 LLM，直接走模板兜底。

## 前端设计

### 顶部区优化

删除当前创建页顶部的搜索引擎 pills：

- `Tavily`
- `DuckDuckGo`
- `可选 SearXNG`

原因：

1. 这是内部实现细节，不是用户决策信息。
2. 会分散注意力。
3. 会让页面显得像工具后台，而不是产品入口。

如果后续需要表达“系统会做研究”，应用轻文案说明，而不是品牌 pill。

### 候选区信息结构

候选区继续保留 `candidate_choice` 状态，但卡片改成“内容优先”的结构：

1. 标题：候选方向名
2. 一句核心摘要：`coreLens`
3. 一条“为什么适合你”：`whyFit`
4. 一条“适用边界”：`limitations`
5. 卡片右下角小号主按钮：`按此方向创建`

### 按钮层级

主按钮样式调整为：

1. 小尺寸、内容宽度自适应。
2. 放在卡片底部右侧，而不是整行铺满。
3. 仍保留主按钮色，但降低高度和阴影。

次级动作调整为：

1. `重新描述我的需求` 改为次级边框按钮或文本按钮。
2. 不再与主按钮同样巨大。
3. 放在候选区底部左侧或标题旁。

### 视觉目标

候选区应更像：

- “系统给出 2-3 个精炼建议方向”

而不是：

- “页面堆了几块大按钮等你点”

用户浏览顺序应变成：

1. 先看方向名。
2. 再看为什么适合。
3. 最后决定是否创建。

## 文案策略

### 候选卡片文案

为了防止文案过长，LLM 输出建议控制为：

1. `name`：12 个中文字符以内优先。
2. `coreLens`：1 句话。
3. `whyFit`：1 句话，明确呼应用户需求。
4. `limitations`：1 句话，强调边界而非免责声明堆砌。

### 按钮文案

主按钮统一为：

- `按此方向创建`

不再使用整行巨大 CTA 风格。

## 错误处理与回退

### LLM 不可用

以下情况统一回退模板兜底：

1. `LLM_PROVIDER=stub`
2. intake 模型请求失败
3. 超时
4. 返回 JSON 不合法
5. 返回字段不满足 schema
6. 返回候选数量为 0

### 前端提示

前端不需要把“LLM 失败”显式暴露给用户。用户看到的应始终是：

1. 有候选方向可选，或者
2. 直接进入草稿确认

只有在整个 intake 接口调用失败时，才显示现有错误提示。

## 测试方案

### 后端测试

新增或扩展测试覆盖：

1. `useCase` 会影响候选方向生成请求内容。
2. LLM 成功返回合法候选时，接口返回动态生成结果。
3. LLM 返回非法 JSON 时回退模板。
4. LLM 返回字段缺失时回退模板。
5. `stub` provider 时直接回退模板。

### 前端测试

新增或扩展测试覆盖：

1. 创建页不再渲染搜索引擎 pills。
2. 候选卡片按钮文案为 `按此方向创建`。
3. 候选卡片不再使用整行 CTA 结构。
4. `candidate_choice -> draft_confirm` 主链路保持正常。

### 验证

最小验证集：

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_create_intake_service.py apps/api/tests/test_advisor_create_intake_route.py -q
pnpm --filter web test -- --run src/lib/api.test.ts src/components/advisors/advisor-build-form.test.tsx
pnpm --filter web exec tsc --noEmit
```

## 实现边界

本次实现只涉及：

1. `apps/api/app/advisor_create_intake/*`
2. `apps/api/app/llm/*` 中 intake 相关能力
3. `apps/web/src/components/advisors/advisor-build-form.tsx`
4. `apps/web/src/app/globals.css`
5. 必要时 `docs/v1-runbook.md`

明确不改：

1. `/api/router`
2. `/chat`
3. `/compare`
4. 首页咨询主链路
5. 已发布顾问的对话和切换逻辑

## 成功标准

满足以下条件即视为完成：

1. 模糊需求候选方向由 LLM 动态生成，且 `useCase` 明确参与。
2. LLM 失败时，模板兜底仍能稳定返回 2-3 个方向。
3. 创建页顶部不再出现搜索引擎品牌 pills。
4. 候选卡片按钮明显缩小，视觉层级优于现状。
5. 不影响现有创建执行器和主咨询链路。
