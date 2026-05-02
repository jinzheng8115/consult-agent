# Agent Runtime 新建顾问设计

## 背景

当前 `ai-consult agent` 已经具备顾问列表、顾问详情、单顾问聊天、多顾问咨询和语义路由能力。顾问来源主要是 `examples/*/SKILL.md`，后端 `Persona Service` 会读取这些 Skill 并暴露给前端。

原项目的“女娲造人”能力定义在根目录 `SKILL.md`：用户输入人名、主题或模糊需求后，系统通过调研、提炼、合成和校验生成一个新的可运行 `SKILL.md`。但这套能力原本依赖 Claude Code / 本地 Skill 执行环境，不适合直接作为 H5 线上功能。

本设计将新建顾问能力改造为一个通用的 Agent Runtime 工作流：不绑定 Claude Code，优先使用开源框架承载状态机和工具调用，继续复用现有 OpenAI / Anthropic / DeepSeek 兼容 LLM 配置。

## 目标

- 在当前系统中加入“创建顾问”能力。
- 用开源 Agent Runtime 承载 huashu-nuwa 的工作流，而不是依赖 Claude Code。
- 支持用户输入人物、主题、用途和补充资料，生成可预览、可发布的顾问 Skill。
- 生成后的顾问进入现有 `examples/*/SKILL.md` 读取链路，被顾问列表、单聊、多顾问咨询和路由系统识别。
- 一次性交付完整可用版本：包含任务系统、Agent Runtime、工具注册、资料抽取、生成、校验、预览、发布和现有对话链路集成。

## 非目标

- 不做账号系统、权限分层、团队协作或顾问市场。
- 不做公开/私有顾问治理和审核流，仅保留本地创建、发布和防覆盖边界。
- 不做复杂对象存储；本地文件持久化即可，但接口边界为后续接入对象存储预留。
- 不把 Claude Code 作为生产依赖；Claude Code Skill 工作流只作为产品和提示词设计参考。

## 推荐路线

采用“LangGraph 风格工作流 + 后端 Tool Registry + LLM Gateway”的产品化路线。

为了降低当前项目引入成本，实际落地先使用轻量 Python Agent Runtime 实现 LangGraph 风格的节点、状态、事件和工具调用接口；模块边界保持清晰，后续如需更强恢复、并行和可观测性，可以平滑替换为 LangGraph、PydanticAI、OpenAI Agents SDK 或 CrewAI 等开源/开放运行时。

## 总体架构

```mermaid
flowchart TD
  U[H5 创建顾问页] --> API[FastAPI Advisor Builds API]
  API --> J[Job Service]
  J --> R[Agent Runtime]
  R --> WF[顾问生成 Workflow]
  WF --> SR[Skill Registry]
  WF --> PC[Prompt Compiler]
  WF --> LLM[LLM Gateway]
  WF --> T[Tool Registry]
  T --> Fetch[URL Fetch Tool]
  T --> Files[Workspace File Tool]
  T --> Validate[Skill Validator]
  WF --> A[Artifacts Store]
  A --> Pub[Persona Publisher]
  Pub --> EX[examples/custom/*/SKILL.md]
  EX --> PS[Persona Service]
  PS --> U
```

## 核心模块

### 1. Advisor Builds API

负责创建和查询顾问生成任务。

接口建议：

- `POST /api/advisor-builds`
- `GET /api/advisor-builds/{job_id}`
- `GET /api/advisor-builds/{job_id}/events`
- `POST /api/advisor-builds/{job_id}/publish`

状态查询先支持轮询，事件接口返回任务事件列表；如前端需要更自然的生成进度，可在同一接口模型下增加 SSE，不影响业务结构。

### 2. Job Service

负责保存任务状态和步骤结果。

使用本地 JSON 文件持久化，避免服务重启后任务丢失：

```text
runtime/advisor-builds/<job_id>/job.json
runtime/advisor-builds/<job_id>/artifacts/
```

任务状态：

- `queued`
- `running`
- `needs_review`
- `failed`
- `published`

### 3. Agent Runtime

负责执行多步骤工作流。

完整工作流：

1. `intake`：整理用户输入，判断人物顾问或主题顾问。
2. `research_plan`：基于人物/主题/用途生成调研计划。
3. `source_collect`：处理用户提供的参考链接，按白名单工具抓取可访问文本。
4. `source_extract`：提炼人物观点、方法论、表达风格、边界和适用场景。
5. `six_dimension_synthesis`：复用 huashu-nuwa 的六维顾问建模思想，生成稳定顾问画像。
6. `profile_generate`：生成 `profile.json`，为语义路由、顾问卡片和推荐问题提供结构化元数据。
7. `synthesize_skill`：按 `references/skill-template.md` 生成 `SKILL.md` 草稿。
8. `validate`：校验 frontmatter、description、标题、诚实边界、结构完整性、profile 一致性和来源记录。
9. `repair`：校验失败时调用 LLM 进行结构修复，最多重试固定次数。
10. `ready_for_review`：把结果交给前端预览。

### 4. Skill Registry

负责读取系统内的 Skill 说明，包括：

- 根目录 `SKILL.md` 中的 huashu-nuwa 工作流原则。
- `references/skill-template.md` 的输出结构。
- `references/extraction-framework.md` 的质量方法论。

不让 LLM “自由执行”这些文档，而是由后端把关键约束编译进 Prompt，并通过 Tool Registry 提供可控的读取、写入、校验和发布动作。

### 5. Prompt Compiler

负责把用户输入、模板、质量规则和输出约束编译为 LLM messages。

需要 6 类 prompt：

- 需求整理 prompt
- 调研计划 prompt
- 资料抽取 prompt
- 顾问 Skill 生成 prompt
- 结构校验/修复 prompt
- 路由 profile 生成 prompt

要求输出尽量结构化，避免模型生成不可解析内容。

### 6. Tool Registry

工具：

- `write_artifact(path, content)`：只允许写任务 workspace。
- `read_template(name)`：读取白名单模板。
- `validate_skill_markdown(content)`：结构校验。
- `publish_persona(job_id, slug)`：发布到允许目录。
- `fetch_url(url)`：抓取用户提供的参考链接，失败时记录原因并继续。
- `extract_text(source)`：从网页或纯文本资料中抽取可用内容。
- `write_source_record(source, summary)`：保存来源摘要和引用记录。
- `validate_profile_json(content)`：校验路由 metadata。

### 7. Artifact Store

保存：

```text
runtime/advisor-builds/<job_id>/
├── job.json
├── artifacts/
│   ├── SKILL.md
│   ├── profile.json
│   ├── validation.json
│   └── research-summary.md
├── sources/
│   └── sources.json
└── logs/
    └── events.jsonl
```

### 8. Persona Publisher

发布时将通过校验的产物复制到：

```text
examples/custom/<slug>-perspective/SKILL.md
```

或直接：

```text
examples/<slug>-perspective/SKILL.md
```

推荐使用 `examples/custom/`，避免和官方 examples 混在一起。为兼容当前读取逻辑，需要同步调整 `Persona Service` 支持递归读取：

```text
examples/**/SKILL.md
```

发布后清理 `load_personas()` 缓存，让新顾问立刻可见。

## 前端流程

新增页面：

```text
/advisors/new
/advisor-builds/[job_id]
```

创建页字段：

- 顾问名称或主题
- 用途
- 聚焦方向
- 额外说明
- 可选参考链接

任务页展示：

- 当前步骤
- 生成中的日志
- 生成结果预览
- 校验结果
- 发布按钮

发布成功后跳转：

```text
/personas/<slug>
```

## 后端数据模型

Pydantic 模型：

```python
class AdvisorBuildCreateRequest(BaseModel):
    name: str
    focus: str | None = None
    use_case: str | None = None
    notes: str | None = None
    reference_urls: list[str] = []

class AdvisorBuildStatus(BaseModel):
    id: str
    status: Literal["queued", "running", "needs_review", "failed", "published"]
    name: str
    slug: str
    current_step: str
    error: str | None = None
    artifact_preview: str | None = None
    profile_preview: dict[str, object] | None = None
    sources: list[dict[str, str]] = []
    validation: dict[str, object] | None = None
```

## 安全边界

- 必须通过 `ADVISOR_CREATION_ENABLED=true` 开启。
- slug 必须 sanitize，只允许小写字母、数字和连字符。
- 禁止覆盖已有顾问，除非后续显式实现版本管理。
- 后端只允许写入 `runtime/advisor-builds/` 和 `examples/custom/`。
- 用户输入不得直接拼入 shell 命令。
- 发布前必须通过结构校验。
- 生成内容必须包含“基于公开资料/用户输入生成，不代表本人”的边界说明。
- 联网资料抽取必须保存来源记录；如果来源不可访问，任务仍可基于用户输入继续，但预览中要明确资料不足。

## 与现有系统的集成点

### Persona Service

修改读取逻辑：

- 当前：`examples/*/SKILL.md`
- 目标：`examples/*/SKILL.md` + `examples/custom/*/SKILL.md`

并提供缓存清理函数：

```python
def refresh_personas() -> None:
    load_personas.cache_clear()
```

### Advisor Router

新顾问发布时必须生成 `profile.json`，供路由和前端展示读取：

```json
{
  "routerSummary": "...",
  "expertise": ["..."],
  "exampleQuestions": ["..."]
}
```

### Web Advisor Catalog

如果没有 `ADVISOR_PERSONA_COPY`，前端应使用后端返回的 name/summary/profile fallback。自建顾问默认进入“自建顾问”分类，并可以参与“查看全部顾问”、手动多选和语义路由。

## 一次性交付范围

本需求按一个完整交付阶段实现，不再拆成两期。工程执行可以拆任务，但上线口径是一版完成：

- 后端新增 `advisor_builds` 模块，包含 API、Pydantic schema、Job Service、Artifact Store、Agent Runtime、Tool Registry、Prompt Compiler、Validator 和 Publisher。
- 顾问生成任务异步执行，状态可查询，事件可展示。
- 支持参考 URL 抽取、来源记录、研究摘要、`SKILL.md`、`profile.json` 和校验结果生成。
- 发布到 `examples/custom/<slug>-perspective/`，并刷新 Persona 缓存。
- `Persona Service` 支持递归读取 `examples/**/SKILL.md`，并识别自建顾问 profile。
- `Advisor Router` 使用自建顾问 `profile.json` 作为语义路由候选信息。
- 前端新增创建页、任务进度页、预览页和发布动作。
- 发布成功后，新顾问可进入详情页、单聊、多顾问咨询、手动多选和首页推荐链路。
- 文档补充运行方式、环境变量、目录边界、失败恢复和 smoke checks。

## 后续增强

这些不进入本次交付，但接口设计不阻断：

- 顾问版本管理。
- 编辑后再发布。
- 用户私有顾问和公开顾问区分。
- 审核、归档和删除能力。
- 文件上传、PDF/音视频/字幕解析。
- 更完整的 Web Search 和多 Agent 并行调研。
- 替换为 LangGraph、PydanticAI、OpenAI Agents SDK 或 CrewAI 等正式运行时。

## 测试计划

### 后端

- 创建任务成功。
- 关闭开关时返回 403。
- slug sanitize。
- 已存在 slug 不覆盖。
- 生成 artifact 包含合法 `SKILL.md`。
- 发布后 `GET /api/personas` 能看到新顾问。
- 发布后 `GET /api/personas/{slug}` 返回详情。

### 前端

- `/advisors/new` 能提交创建任务。
- 空名称显示校验错误。
- 状态页能展示 running / failed / needs_review / published。
- 预览页能展示生成的 Skill 摘要。
- 发布成功跳转顾问详情页。

### 集成

- 新顾问发布后可进入 `/chat?persona=<slug>`。
- 新顾问可在多顾问手动选择中出现。
- 路由系统可在 fallback summary 下选择新顾问。

## 自检结论

- 本设计不再绑定 Claude Code，符合“LLM provider + tool calling + Agent Runtime + Skill Registry”的方向。
- 交付口径已从“两阶段”合并为“一次性交付”，避免先做半套再返工。
- Runtime 接口设计不强绑定某个框架，允许先用轻量状态机实现，后续平滑替换为更完整的开源 Agent Runtime。
- 写文件能力有明确目录边界和发布校验。
- 新顾问最终进入现有 persona/chat/compare 链路，不需要重写对话系统。
