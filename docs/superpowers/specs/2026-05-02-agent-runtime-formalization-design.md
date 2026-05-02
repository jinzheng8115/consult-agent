# Agent Runtime 正式化设计

## 背景

V1 已经完成主链路验收，当前创建顾问功能由 `apps/api/app/advisor_builds/service.py` 承载。它已经具备任务创建、状态持久化、参考 URL 读取、`profile.json` 生成、`SKILL.md` 生成、校验、修复、发布和重启恢复能力。

但现在的实现仍然把 workflow 编排、artifact 读写、工具调用、校验、发布、恢复和 LLM prompt 逻辑放在一个 service 文件里。继续叠加文件上传、深度资料抽取、多 Agent 调研、版本管理或人工编辑后发布时，这个文件会越来越难维护。

本设计将当前轻量工作流正式抽象为项目内 Agent Runtime。目标不是立刻引入 LangGraph / CrewAI，而是先稳定内部接口，让后续可以平滑替换为更完整的开源 Runtime。

## 目标

- 把当前 `advisor_builds/service.py` 拆成清晰的 Runtime 边界。
- 保持现有 API、前端页面、任务目录和发布目录兼容。
- 保持 V1 创建顾问能力不回退。
- 为后续深度资料抽取、多步骤重试、并行调研、工具扩展和 Runtime 替换预留接口。
- 所有变更必须能由现有测试和新增 Runtime 单元测试覆盖。

## 非目标

- 不在本阶段引入 LangGraph、CrewAI、PydanticAI 或 OpenAI Agents SDK。
- 不新增账号、权限、审批或顾问市场。
- 不做文件上传、PDF 解析、音视频解析。
- 不改变前端创建顾问页面的核心交互。
- 不改变 LLM provider 配置方式，仍沿用 `LLM_PROVIDER=openai|anthropic|stub` 和 DeepSeek 的 OpenAI-compatible 配置。

## 推荐方案

采用“内部轻量 Runtime 抽象”。

当前 `advisor_builds` 保留为业务模块，新增 `agent_runtime` 作为通用执行层：

```text
apps/api/app/
├── agent_runtime/
│   ├── __init__.py
│   ├── artifacts.py
│   ├── engine.py
│   ├── events.py
│   ├── schemas.py
│   └── tools.py
└── advisor_builds/
    ├── router.py
    ├── schemas.py
    ├── service.py
    ├── validator.py
    ├── publisher.py
    ├── prompts.py
    └── workflow.py
```

`agent_runtime` 只关心“如何执行一个带状态、事件、artifact 和工具的 workflow”。`advisor_builds` 只关心“如何创建一个顾问”。

## 模块职责

### `agent_runtime/schemas.py`

定义通用 Runtime 类型：

- `RuntimeStatus`: `queued | running | needs_review | failed | published`
- `RuntimeEvent`: 时间、step、message
- `RuntimeJob`: id、status、current_step、error、request、timestamps
- `RuntimeStepResult`: step 执行结果、artifact 更新、下一状态

这些类型不包含“顾问”业务词汇。

### `agent_runtime/artifacts.py`

统一封装本地文件持久化：

- 写入和读取 `job.json`
- 写入和读取 `artifacts/*`
- 写入和读取 `sources/*`
- 追加和读取 `logs/events.jsonl`
- 扫描未完成任务

所有路径必须限定在指定 runtime root 内，避免工具误写项目其它目录。

### `agent_runtime/events.py`

提供事件追加和读取的薄封装，保证所有事件格式一致。

### `agent_runtime/tools.py`

提供 Tool Registry：

- 注册工具名到 callable
- 调用工具时做白名单校验
- 保留工具调用错误信息，交给 workflow 决定是否继续

V1 先迁移已有工具能力：

- `fetch_url`
- `write_artifact`
- `read_artifact`
- `validate_artifact`
- `publish_artifact`

### `agent_runtime/engine.py`

执行 workflow：

- 接收 `RuntimeJob` 和 step 列表
- 执行每个 step
- 自动写入 `running/current_step`
- step 成功后继续
- step 失败后写入 `failed`
- 支持 `recover_pending_jobs`

Engine 不直接知道 LLM、Skill、Persona 或 FastAPI。

### `advisor_builds/workflow.py`

定义创建顾问 workflow：

1. `intake`
2. `source_collect`
3. `research_summary`
4. `profile_generate`
5. `synthesize_skill`
6. `validate`
7. `repair`
8. `ready_for_review`

每个 step 接收 Runtime context，返回 step result。这里可以调用 `prompts.py`、`validator.py`、`publisher.py` 和 tool registry。

### `advisor_builds/prompts.py`

迁移现有 prompt 组装逻辑：

- profile 生成 prompt
- skill 生成 prompt
- repair prompt

要求 prompt 函数只返回 messages，不直接调用 LLM。

### `advisor_builds/validator.py`

迁移并加强现有校验：

- YAML frontmatter 存在且闭合
- `name` 等于 `<slug>-perspective`
- `description` 存在
- 一级标题存在
- 包含诚实边界和“不代表本人”
- `profile.json` 包含 `routerSummary`、`expertise`、`exampleQuestions`

### `advisor_builds/publisher.py`

迁移现有发布逻辑：

- 校验 artifact 存在
- 使用临时目录再 rename
- 已发布任务幂等返回
- 发布后刷新 persona cache

### `advisor_builds/service.py`

变成 API-facing service：

- 检查 `ADVISOR_CREATION_ENABLED`
- 创建 build job
- 启动 Runtime engine
- 查询 build 状态
- 发布 build

它不再直接包含 workflow step 细节。

## 数据流

```mermaid
flowchart TD
  API[Advisor Builds API] --> S[advisor_builds.service]
  S --> Store[agent_runtime.artifacts]
  S --> Engine[agent_runtime.engine]
  Engine --> WF[advisor_builds.workflow]
  WF --> Tools[agent_runtime.tools]
  WF --> Prompts[advisor_builds.prompts]
  WF --> LLM[LLM Client]
  WF --> Validator[advisor_builds.validator]
  S --> Publisher[advisor_builds.publisher]
  Publisher --> Personas[examples/custom/*]
```

## 兼容策略

- API path 不变：`/api/advisor-builds`
- 前端页面不变：`/advisors/new`、`/advisor-builds/[id]`
- runtime 目录不变：`runtime/advisor-builds/<job_id>`
- artifact 名称不变：`SKILL.md`、`profile.json`、`validation.json`、`research-summary.md`
- sources 记录不变：`sources/sources.json`
- event log 不变：`logs/events.jsonl`

这保证现有任务、测试和文档不需要整体迁移。

## 错误处理

- step 抛错：Engine 记录 `failed` 和错误信息。
- URL 读取失败：作为 source `failed` 记录，不中断 workflow。
- LLM profile 生成失败：fallback 到确定性 profile。
- LLM skill 生成失败：fallback 到确定性 `SKILL.md`。
- validation 失败：先执行 repair；repair 后仍失败则任务进入 `failed`。
- publish 失败：不改变已生成 artifact；前端可继续显示错误。
- 服务重启：startup 恢复 `queued/running` 任务。

## 测试计划

### Runtime 单元测试

- Artifact store 只能写 runtime root 内路径。
- Event log 可追加和读取。
- Engine 可以按顺序执行 step。
- Engine 在 step 失败时写入 `failed`。
- Recovery 可以发现并恢复 `queued/running` job。

### Advisor Builds 测试

- 创建任务成功并进入 `needs_review`。
- feature flag 关闭时返回 403。
- 中文名称 slug 稳定。
- validation 拒绝错误 frontmatter。
- repair 保持 job slug。
- publish 幂等。
- 发布后 persona 可读取。

### Web 回归测试

- `/advisors/new` 创建任务后跳转任务页。
- 任务页展示中文状态。
- 发布按钮只在校验通过后可用。
- 现有 chat/compare/advisors/history 测试全部通过。

## 验收标准

- `PYTHONPATH=apps/api pytest apps/api/tests -q` 通过。
- `pnpm --filter web test` 通过。
- `pnpm --filter web exec tsc --noEmit` 通过。
- `pnpm --filter web build` 通过。
- `pnpm --filter web exec playwright test` 通过。
- `advisor_builds/service.py` 明显变薄，不再承载完整 workflow 细节。
- 新增 Runtime 模块不包含 advisor-specific 命名。
- V1 创建顾问体验保持不变。

## 后续演进

Runtime 抽象稳定后，下一步可以逐步增加：

- 深度 URL 抽取。
- 文件上传和文档解析。
- 多 Agent 并行调研。
- workflow step 重试策略。
- 可视化事件流。
- 正式替换为 LangGraph、PydanticAI、OpenAI Agents SDK 或 CrewAI。

## 自检结论

- 本设计聚焦 Agent Runtime 正式化，不扩大产品范围。
- 模块边界清晰：Runtime 负责执行，advisor_builds 负责业务。
- 兼容现有 API、前端、runtime 文件结构和发布目录。
- 没有要求立即引入外部框架，降低实施风险。
- 后续替换开源 Runtime 的接口位置已经明确。
