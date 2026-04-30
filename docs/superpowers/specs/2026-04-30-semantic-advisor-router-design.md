# Semantic Advisor Router Design

## 背景

当前项目已经支持用户不手动选择顾问时自动匹配顾问。首次匹配主要依赖前端关键词和评分规则，进入单聊后后端可以通过 LLM Router 在连续对话中决定是否切换或建议切换顾问。

下一阶段目标是把“直接提问后分配顾问”升级为语义理解式智能路由：系统不仅根据关键词判断，还要理解用户问题的真实意图、场景、约束、情绪和期望输出，并给出可解释、可回退、可评估的顾问分配结果。

## 目标

1. 首次提问时，由语义路由系统选择最合适的单顾问或多顾问组合。
2. 对话过程中，根据用户问题变化判断是否保持当前顾问、建议切换、或自动切换。
3. 每次路由都返回结构化结果，包括主顾问、候选顾问、置信度、理由和推荐交互模式。
4. 前端向用户自然展示分配结果，例如“我先请纳瓦尔帮你看，因为这个问题更偏长期选择”。
5. 保留现有规则路由作为 fallback，避免 LLM 或 embedding 不可用时功能中断。

## 非目标

1. 不在第一版训练专用 router model。
2. 不让 LLM 无约束地自由决定顾问，必须输出严格 JSON 并做 schema 校验。
3. 不允许对话中频繁跳顾问，同一会话自动切换次数需要受控。
4. 不在第一版引入复杂后台运营系统，顾问 metadata 先以代码或本地配置文件维护。

## 推荐架构

采用三层路由：

1. Embedding 召回：根据用户问题，从顾问能力库里召回 3 到 5 位候选顾问。
2. LLM Router 重排：基于问题、候选顾问、会话上下文，让 LLM 选择主顾问、补充顾问和路由理由。
3. 规则保护：对低置信度、手动选择、已切换次数、LLM 异常等情况做 fallback 和限流。

整体流程：

```text
用户问题
  -> 构建 RoutingRequest
  -> Embedding 召回候选顾问
  -> LLM Router 输出结构化决策
  -> Schema 校验和置信度门槛
  -> 规则保护与 fallback
  -> 返回 RoutingDecision
  -> 前端进入单聊或多顾问咨询
```

## 顾问能力库

每个顾问需要增加路由专用 metadata。metadata 不替代 skill 内容，而是让路由系统更稳定地理解“谁适合什么问题”。

建议结构：

```json
{
  "slug": "naval",
  "displayName": "纳瓦尔·拉维坎特 (Naval Ravikant)",
  "expertise": ["长期选择", "职业方向", "财富杠杆", "人生判断"],
  "bestFor": ["用户纠结人生方向", "职业选择", "长期主义问题"],
  "notBestFor": ["具体升学政策", "代码实现", "短视频标题优化"],
  "exampleQuestions": [
    "我该不该换工作？",
    "我现在的人生方向对吗？",
    "我应该追求自由还是稳定？"
  ],
  "routerSummary": "适合处理长期选择、职业方向、人生判断和杠杆型决策。"
}
```

Embedding 文本由 `displayName + expertise + bestFor + exampleQuestions + routerSummary` 拼接生成。第一版可以在启动时内存生成或预生成到本地 JSON 文件；后续可迁移到向量数据库。

## 路由决策模型

定义统一输出：

```json
{
  "recommendedMode": "single",
  "primaryAdvisorSlug": "naval",
  "backupAdvisorSlugs": ["munger", "taleb"],
  "confidence": 0.86,
  "intent": "career_decision",
  "reason": "用户在讨论换工作和长期方向，更适合长期选择与职业判断视角。",
  "shouldSwitch": false,
  "switchType": "none"
}
```

字段说明：

- `recommendedMode`: `single` 或 `compare`。
- `primaryAdvisorSlug`: 主答顾问。
- `backupAdvisorSlugs`: 备用或多顾问补充视角。
- `confidence`: 0 到 1 的置信度。
- `intent`: 简短意图标签，用于埋点和调试。
- `reason`: 给用户看的中文解释。
- `shouldSwitch`: 连续对话中是否需要切换。
- `switchType`: `none`、`suggest` 或 `auto`。

## 单顾问分配策略

首次提问时：

1. 如果 `confidence >= 0.78`，直接进入主顾问单聊。
2. 如果 `0.55 <= confidence < 0.78`，进入主顾问单聊，但前端展示“我先请这位顾问帮你看”。
3. 如果 `confidence < 0.55`，推荐多顾问咨询，避免误分配。
4. 如果 LLM Router 失败，回退到现有 `chooseBestPersonaSlug()`。

手动选择顾问时：

1. 默认 `routeMode=locked`。
2. 不自动切换顾问。
3. 如果语义路由判断另一位顾问明显更适合，只展示建议切换。

## 多顾问分配策略

多顾问不是简单取前三名，而是组合不同视角：

1. 主顾问：最贴近用户核心问题。
2. 补充顾问：提供互补框架或执行视角。
3. 风险顾问：指出风险、反例或边界。

例如用户问“我想换工作但又担心风险，应该怎么判断？”：

```text
主顾问：naval，负责长期选择和职业方向。
补充顾问：munger，负责决策框架和认知偏差。
风险顾问：taleb，负责不确定性和尾部风险。
```

## 动态切换策略

进入单聊后，每轮用户追问都可以构造 RoutingRequest，但切换需要克制：

1. 当前顾问仍然适合时，保持不变。
2. 新问题明显转向另一个领域时，adaptive 模式允许自动切换。
3. locked 模式只允许建议切换，不自动切换。
4. 同一会话自动切换最多 1 次，避免用户感觉系统不稳定。
5. 如果置信度不足，只保持当前顾问。

示例：

```text
前几轮：职业选择 -> naval
新问题：如果我要做一个 AI 产品，技术路线怎么选？
结果：建议或切换到 andrej-karpathy
```

## 后端组件

新增或重构为以下边界：

1. `AdvisorProfileRepository`
   - 读取顾问路由 metadata。
   - 暴露所有可路由顾问。

2. `EmbeddingCandidateRetriever`
   - 输入用户问题和会话摘要。
   - 输出候选顾问 slug、相似度和召回理由。

3. `LlmAdvisorRouter`
   - 输入候选顾问、用户问题、会话上下文。
   - 输出结构化 RoutingDecision。

4. `RoutingGuard`
   - 校验 JSON schema。
   - 应用置信度门槛、切换次数、手动锁定和 fallback。

5. `AdvisorRouterService`
   - 对外提供统一接口。
   - 被 `/api/chat` 和未来 `/api/router` 调用。

## 前端交互

首页直接提问后：

1. 点击“先聊一位顾问”时，先调用路由接口。
2. 页面进入聊天页时展示一张轻提示卡片：
   - “我先请纳瓦尔帮你看”
   - “原因：这个问题更偏长期选择和职业判断”
3. 如果推荐多顾问，前端可以提示：
   - “这个问题有几个角度，我建议用多顾问咨询。”
   - 用户仍可选择继续单聊。

多顾问咨询页：

1. 展示主顾问和补充顾问角色。
2. 每位顾问显示“为什么请他参与”。
3. 后续追问默认保持同一组顾问，除非 Router 判断需要调整组合。

单聊动态切换：

1. 自动切换时显示系统消息：“这个问题更偏 AI 技术路线，我帮你切到卡帕西继续看。”
2. 建议切换时显示按钮：“转给卡帕西继续聊”。
3. 用户手动选择顾问后，不自动跳走。

## 错误处理与回退

1. Embedding 服务不可用：跳过召回，使用全部顾问或规则候选。
2. LLM Router 超时：使用现有规则路由。
3. LLM 返回非法 JSON：记录错误，使用规则路由。
4. 置信度低：推荐多顾问或保持当前顾问。
5. 目标顾问不存在：丢弃该决策并 fallback。

## 配置

建议新增环境变量：

```env
ADVISOR_ROUTER_MODE=hybrid
ADVISOR_ROUTER_MIN_CONFIDENCE=0.78
ADVISOR_ROUTER_COMPARE_THRESHOLD=0.55
ADVISOR_ROUTER_MAX_AUTO_SWITCHES=1
ADVISOR_ROUTER_EMBEDDING_PROVIDER=openai
ADVISOR_ROUTER_EMBEDDING_MODEL=text-embedding-3-small
ADVISOR_ROUTER_LLM_MODEL=
```

`ADVISOR_ROUTER_MODE` 可选：

- `rules`: 只用现有规则。
- `llm`: 只用 LLM Router，不推荐生产默认。
- `hybrid`: embedding + LLM + fallback，推荐默认。

## 测试策略

1. 单元测试
   - metadata 读取。
   - embedding 召回排序。
   - LLM Router JSON 解析。
   - 低置信度 fallback。
   - locked/adaptive 切换策略。

2. 契约测试
   - Router API 返回稳定 schema。
   - 前端能消费 RoutingDecision。

3. 回归测试
   - 典型问题样本集：
     - 换工作 -> naval/munger/taleb。
     - AI 学习 -> andrej-karpathy/ilya/feynman。
     - 升学专业 -> zhangxuefeng。
     - 内容增长 -> mrbeast/x-mastery-mentor。
     - 产品设计 -> steve-jobs。

4. 人工评估
   - 记录问题、分配顾问、理由、用户是否继续聊。
   - 定期抽样检查路由是否合理。

## 分阶段实施

### Phase 1: LLM Router First

保留现有规则路由，新增后端统一 RouterDecision schema。首次提问和后续对话都可以调用 LLM Router，失败时回退规则。

### Phase 2: Advisor Metadata

为所有顾问补充路由 metadata，并把 metadata 接入 Router prompt。此阶段不一定需要 embedding。

### Phase 3: Embedding Candidate Retrieval

引入 embedding 召回，先召回候选顾问，再让 LLM Router 重排。减少 LLM 上下文长度，提高选择稳定性。

### Phase 4: Frontend Explanation

前端展示“为什么分配这位顾问”和“是否建议多顾问”的自然语言提示。

### Phase 5: Evaluation Loop

增加路由日志和样本集评估，为后续优化 metadata、prompt 或专用 router model 做准备。

## 推荐结论

第一版应采用 hybrid 路线：现有规则继续作为安全网，新增 LLM Router 做语义判断，再逐步补齐顾问 metadata 和 embedding 召回。这样可以快速提升智能感，同时保持稳定性、可解释性和可回退能力。
