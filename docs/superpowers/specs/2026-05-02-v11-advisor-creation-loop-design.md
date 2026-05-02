# V1.1 顾问创建闭环增强设计

## 背景

V1 已完成首页提问、语义顾问路由、单顾问聊天、多顾问咨询、历史记录、顾问发现、顾问详情和 H5 创建顾问主链路。当前 Agent Runtime 已抽象为内部轻量运行时，顾问创建流程已经能生成 `profile.json` 与 `SKILL.md`，并发布到 `examples/custom/<slug>-perspective/`。

V1.1 的目标不是扩展成完整后台，而是补齐“创建后能被真正使用”的产品闭环和路由质量闭环。用户创建新顾问后，应能看清生成进度、确认画像质量、发布顾问，并立刻在顾问列表、详情页、单聊、多顾问咨询和语义路由中使用它。

## 目标

1. 用户能从 `/advisors/new` 创建顾问，并在 `/advisor-builds/<id>` 看清任务进度、生成结果和发布建议。
2. Runtime 生成更完整、可运营的 `profile.json`，用于分类展示、语义路由、开场问题和质量提示。
3. 发布后新顾问立即进入 `examples/custom/<slug>-perspective/`，刷新 persona 缓存，并能在 `/advisors`、`/personas/<slug>`、`/chat`、`/compare` 中使用。
4. 语义路由能兼容旧 profile，同时利用新字段提高新顾问召回质量。
5. 使用 `LLM_PROVIDER=stub` 时也能完成端到端闭环，真实 LLM 只增强质量，不成为测试唯一依赖。

## 非目标

1. 不做完整运营后台，例如创建任务列表、版本管理、草稿删除、批量审核和权限系统。
2. 不提供在线编辑 `SKILL.md` 的高级编辑器。
3. 不引入外部 agent 框架或队列系统，继续使用当前内部轻量 Agent Runtime。
4. 不改变现有发布目录和 API 路径。

## 用户链路

用户从 `/advisors/new` 进入创建页，填写顾问名称、定位、主要用途、补充说明和参考链接。V1.1 会引导用户补充“适合场景”和“不适合场景”，但这些字段应保持选填，避免创建门槛变高。

提交后进入 `/advisor-builds/<id>`。页面显示当前 Runtime 步骤：整理需求、读取资料、生成画像、生成 Skill、质量检查、等待发布。生成完成后，用户能看到路由画像、分类、适合/不适合场景、关键词、推荐开场问题、资料读取状态、质量提示和 Skill 预览。

用户确认后点击发布。发布成功后跳转到 `/personas/<slug>`。详情页提供三个清楚动作：立即单聊、加入多顾问咨询、返回顾问列表。用户不需要手动刷新、不需要重启服务，也不需要理解 Skill 文件结构。

## Runtime 输出

`profile.json` 保持向后兼容，原字段继续保留：

```json
{
  "routerSummary": "适合围绕 AI 产品增长、用户转化和商业化路径提供建议。",
  "expertise": ["AI 产品", "增长策略", "用户转化"],
  "exampleQuestions": ["我的 AI 产品留存低，该先改哪里？"]
}
```

V1.1 增加以下字段：

```json
{
  "categories": ["产品", "增长"],
  "bestFor": ["产品定位", "增长策略", "商业化路径"],
  "notBestFor": ["法律意见", "医疗诊断", "实时政策查询"],
  "routingKeywords": ["AI 产品", "增长", "留存", "转化", "商业化"],
  "conversationStarters": ["我现在的产品卡在增长上，你会先看哪三个指标？"],
  "qualityWarnings": ["参考资料较少，画像更偏通用方法论。"]
}
```

字段含义：

- `categories`：用于顾问发现页分类展示和筛选。
- `bestFor`：用于路由召回和详情页“适合咨询”说明。
- `notBestFor`：用于路由降权、详情页边界提示和模型诚实边界。
- `routingKeywords`：用于本地确定性召回和 LLM rerank 上下文。
- `conversationStarters`：用于详情页、聊天页和创建完成后的推荐开场。
- `qualityWarnings`：用于创建详情页展示可发布但建议改进的问题。

## Runtime 步骤

现有步骤保留：

1. `intake`：整理输入和读取参考链接。
2. `profile_generate`：生成顾问路由画像。
3. `synthesize_skill`：生成 `SKILL.md`。
4. `validate`：校验结构并必要时修复。

V1.1 将 `profile_generate` 升级为生成增强 profile，并在 `validate` 中加入 profile 质量检查。质量检查分两类：

- 阻断错误：缺少 `routerSummary`、`expertise`、`exampleQuestions`，或 `SKILL.md` 结构不合法。
- 非阻断警告：参考资料较少、`bestFor` 太泛、`notBestFor` 缺失、`conversationStarters` 不足、关键词过少。

阻断错误会让任务进入 `failed`。非阻断警告写入 `qualityWarnings`，并在创建详情页提示用户，但不阻止发布。

## 前端交互

### 创建页

`/advisors/new` 保持单页表单，但文案更像创建向导。新增选填输入：

- 适合咨询的问题
- 不适合处理的问题
- 期望分类或标签

如果用户不填，Runtime 会根据名称、定位、用途和参考资料自动补齐。

### 生成页

`/advisor-builds/<id>` 分成四个区域：

1. 顶部进度条：展示当前步骤和状态。
2. 路由画像卡片：展示一句话定位、分类、适合场景、不适合场景、关键词、推荐开场。
3. 质量提示卡片：展示是否可发布、阻断错误和非阻断建议。
4. Skill 预览：只读展示生成内容，不提供高级编辑。

发布按钮只在结构校验通过时启用。发布成功后跳转到顾问详情页。

### 顾问详情页

详情页展示增强 profile 字段，并提供：

- 立即单聊
- 加入多顾问咨询
- 返回顾问列表

如果有 `conversationStarters`，详情页优先展示这些问题作为开场建议。

## 路由闭环

`advisor_router.profiles` 继续兼容旧字段：`routerSummary`、`expertise`、`exampleQuestions`。当新字段存在时，候选召回和 LLM rerank 上下文应额外使用：

- `categories`
- `bestFor`
- `notBestFor`
- `routingKeywords`
- `conversationStarters`

本地确定性召回可把 `bestFor`、`routingKeywords`、`categories` 加入正向匹配文本，把 `notBestFor` 作为降权依据。LLM rerank prompt 可把这些字段作为候选顾问说明的一部分。路由结果仍返回现有 schema，避免前端大改。

## 发布闭环

发布逻辑继续写入：

```text
examples/custom/<slug>-perspective/SKILL.md
examples/custom/<slug>-perspective/profile.json
```

发布成功后必须调用 `refresh_personas()`。发布响应继续返回 `slug`、`detail_url`、`source_path`，前端跳转到 `detail_url`。发布后 `/api/personas/<slug>` 应立即返回 200，`/api/router` 应能把该顾问纳入候选。

## 错误处理

- URL 读取失败：记录到 `sources`，不阻断生成。
- LLM profile 生成失败：使用增强 fallback profile。
- LLM Skill 生成失败或返回格式不合法：使用 fallback Skill。
- profile 质量不足：写入 `qualityWarnings`，不阻断发布。
- Skill 结构不合法且修复失败：任务进入 `failed`。
- 发布目标目录已存在：返回 409，不覆盖已有顾问。

## 测试策略

后端测试：

- 增强 profile fallback 能生成所有 V1.1 字段。
- validator 能区分阻断错误和非阻断质量警告。
- 创建顾问后 `profile_preview` 包含新字段。
- 发布后 `refresh_personas()` 生效，`/api/personas/<slug>` 可读取新顾问。
- `/api/router` 能把新顾问纳入候选或主顾问。

前端测试：

- 创建表单能提交新增选填字段。
- 生成详情页能展示新 profile 字段、质量提示和发布状态。
- 发布成功后跳转详情页。
- 顾问详情页展示增强 profile，并保留单聊和多顾问入口。

端到端 smoke check：

1. 使用 `LLM_PROVIDER=stub` 和 `ADVISOR_CREATION_ENABLED=true`。
2. 创建一个测试顾问。
3. 等待生成进入 `needs_review`。
4. 发布顾问。
5. 验证 `/api/personas/<slug>` 返回 200。
6. 验证 `/api/router` 对相关问题能返回该顾问为候选或主顾问。
7. 验证 `/chat?persona=<slug>` 可用。
8. 验证 `/compare` 可带上该顾问参与多顾问咨询。

## 验收标准

- 新顾问创建、生成、发布、列表展示、详情展示、单聊、多顾问咨询、语义路由召回形成完整闭环。
- `LLM_PROVIDER=stub` 下端到端测试稳定通过。
- 旧顾问和旧 `profile.json` 不需要迁移即可继续工作。
- 不改变现有 API 路径和 artifact 路径。
- 文档更新到 `docs/v1-runbook.md`，说明 V1.1 创建闭环字段、配置和 smoke check。
