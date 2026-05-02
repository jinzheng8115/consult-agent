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
- 第一阶段先实现可运行 MVP，第二阶段再增强深度调研、上传资料和多 Agent 并行。

## 非目标

- 第一阶段不做账号系统、权限分层、团队协作或顾问市场。
- 第一阶段不做复杂文件上传和对象存储。
- 第一阶段不要求完整复刻女娲 6 个调研 Agent 的全部联网深度能力。
- 第一阶段不把 Claude Code 作为生产依赖。

## 推荐路线

采用“LangGraph 风格工作流 + 后端 Tool Registry + LLM Gateway”的产品化路线。

如果项目暂时不想引入 LangGraph 依赖，第一版可以先用轻量 Python 状态机实现同样接口；但模块边界必须按 Agent Runtime 设计，后续可以平滑替换为 LangGraph。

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
  T --> Search[Search Tool]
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

第一阶段可以先不实现 SSE，使用轮询查询状态。

### 2. Job Service

负责保存任务状态和阶段结果。

第一阶段可使用本地 JSON 文件或内存加文件持久化：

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

第一阶段工作流：

1. `intake`：整理用户输入，判断人物顾问或主题顾问。
2. `outline`：生成顾问画像大纲。
3. `synthesize_skill`：按 `references/skill-template.md` 生成 `SKILL.md` 草稿。
4. `validate`：校验 frontmatter、description、标题、诚实边界、结构完整性。
5. `ready_for_review`：把结果交给前端预览。

第二阶段扩展：

1. `research_plan`
2. `parallel_research`
3. `source_extract`
4. `six_dimension_synthesis`
5. `quality_review`

### 4. Skill Registry

负责读取系统内的 Skill 说明，包括：

- 根目录 `SKILL.md` 中的 huashu-nuwa 工作流原则。
- `references/skill-template.md` 的输出结构。
- `references/extraction-framework.md` 的质量方法论。

第一阶段不需要让 LLM “自由执行”这些文档，而是由后端把关键约束编译进 Prompt。

### 5. Prompt Compiler

负责把用户输入、模板、质量规则和输出约束编译为 LLM messages。

第一阶段需要 3 类 prompt：

- 需求整理 prompt
- 顾问 Skill 生成 prompt
- 结构校验/修复 prompt

要求输出尽量结构化，避免模型生成不可解析内容。

### 6. Tool Registry

第一阶段工具：

- `write_artifact(path, content)`：只允许写任务 workspace。
- `read_template(name)`：读取白名单模板。
- `validate_skill_markdown(content)`：结构校验。
- `publish_persona(job_id, slug)`：发布到允许目录。

第二阶段工具：

- Web Search
- URL Fetch
- 文档解析
- 字幕处理
- 引用来源归档

### 7. Artifact Store

第一阶段保存：

```text
runtime/advisor-builds/<job_id>/
├── job.json
├── artifacts/
│   ├── SKILL.md
│   ├── profile.json
│   └── validation.json
└── logs/
    └── events.jsonl
```

第二阶段增加：

```text
references/research/
sources/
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

- 当前阶段
- 生成中的日志
- 生成结果预览
- 校验结果
- 发布按钮

发布成功后跳转：

```text
/personas/<slug>
```

## 后端数据模型

第一阶段 Pydantic 模型：

```python
class AdvisorBuildCreateRequest(BaseModel):
    name: str
    focus: str | None = None
    use_case: str | None = None
    notes: str | None = None
    reference_urls: list[str] = []
    mode: Literal["quick", "deep"] = "quick"

class AdvisorBuildStatus(BaseModel):
    id: str
    status: Literal["queued", "running", "needs_review", "failed", "published"]
    name: str
    slug: str
    current_step: str
    error: str | None = None
    artifact_preview: str | None = None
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
- 深度联网调研阶段需要来源记录，不能只输出无来源结论。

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

第一阶段新顾问没有手写 `PROFILE_OVERRIDES` 时，使用 `SKILL.md` description 和生成的 `profile.json` 作为 fallback router summary。

第二阶段在发布时生成：

```json
{
  "routerSummary": "...",
  "expertise": ["..."],
  "exampleQuestions": ["..."]
}
```

### Web Advisor Catalog

如果没有 `ADVISOR_PERSONA_COPY`，前端应使用后端返回的 name/summary fallback。后续可以给自建顾问增加分类选择。

## 分阶段实施

### Phase 1：Quick Build MVP

- 后端同步或短任务生成顾问 Skill 草稿。
- 前端创建页、状态页、预览、发布。
- 发布后进入顾问列表并可聊天。
- 不做联网深度调研。

### Phase 2：Agent Runtime 正式化

- 引入 LangGraph 或等价状态机。
- 每个 workflow step 有输入、输出、重试和日志。
- 支持任务恢复和失败重跑。

### Phase 3：Deep Build

- 支持搜索、URL 抽取、上传资料。
- 复刻女娲 6 个调研维度。
- 生成 `references/research/*.md`。

### Phase 4：版本与治理

- 顾问版本管理。
- 编辑后再发布。
- 用户私有顾问和公开顾问区分。
- 审核和删除能力。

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
- 第一阶段范围足够小，可以在当前 FastAPI + Next.js 架构中落地。
- LangGraph 是推荐运行时，但接口设计不强绑定某个框架，允许先用轻量状态机实现。
- 写文件能力有明确目录边界和发布校验。
- 新顾问最终进入现有 persona/chat/compare 链路，不需要重写对话系统。
