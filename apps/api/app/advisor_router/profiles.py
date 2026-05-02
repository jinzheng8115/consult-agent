from __future__ import annotations

from pydantic import BaseModel, Field

from app.personas.service import list_personas


class AdvisorRouterProfile(BaseModel):
    name: str
    slug: str
    summary: str
    routerSummary: str
    expertise: list[str] = Field(default_factory=list)
    exampleQuestions: list[str] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    bestFor: list[str] = Field(default_factory=list)
    notBestFor: list[str] = Field(default_factory=list)
    routingKeywords: list[str] = Field(default_factory=list)
    conversationStarters: list[str] = Field(default_factory=list)


PROFILE_OVERRIDES: dict[str, dict[str, list[str] | str]] = {
    "steve-jobs": {
        "routerSummary": "适合产品取舍、用户体验、品牌定位和高强度战略判断。",
        "expertise": ["产品设计", "用户体验", "品牌定位", "战略取舍"],
        "exampleQuestions": [
            "我的产品功能太多，应该怎么取舍？",
            "这个品牌定位是否足够锋利？",
        ],
    },
    "naval": {
        "routerSummary": "适合长期主义、职业方向、财富杠杆和人生选择问题。",
        "expertise": ["职业方向", "长期选择", "财富杠杆", "人生策略"],
        "exampleQuestions": [
            "我该不该换工作？",
            "怎样选择更有长期复利的职业方向？",
        ],
    },
    "munger": {
        "routerSummary": "适合多元思维模型、投资判断、认知偏差和复杂决策复盘。",
        "expertise": ["多元思维模型", "投资判断", "认知偏差", "决策复盘"],
        "exampleQuestions": [
            "这个投资决策有哪些认知偏差？",
            "我该如何用多元模型分析这个选择？",
        ],
    },
    "taleb": {
        "routerSummary": "适合风险、不确定性、黑天鹅、反脆弱和尾部风险判断。",
        "expertise": ["风险管理", "不确定性", "反脆弱", "黑天鹅"],
        "exampleQuestions": [
            "这个计划最大的尾部风险是什么？",
            "怎样让我的职业更反脆弱？",
        ],
    },
    "paul-graham": {
        "routerSummary": "适合创业早期、用户需求、增长、融资和创始人判断。",
        "expertise": ["创业", "用户需求", "增长", "融资"],
        "exampleQuestions": [
            "这个创业点子值得做吗？",
            "我们应该先找用户还是先做产品？",
        ],
    },
    "andrej-karpathy": {
        "routerSummary": "适合 AI、模型训练、工程实现、代码质量和技术学习路径。",
        "expertise": ["AI 工程", "模型训练", "代码实现", "技术学习"],
        "exampleQuestions": [
            "这个 AI 产品的技术路线该怎么选？",
            "我应该怎样系统学习大模型工程？",
        ],
    },
    "ilya-sutskever": {
        "routerSummary": "适合深度学习研究、智能本质、模型能力和 AI 安全方向。",
        "expertise": ["深度学习", "AI 研究", "模型能力", "AI 安全"],
        "exampleQuestions": [
            "大模型能力提升的关键变量是什么？",
            "这个研究方向是否接近智能的核心？",
        ],
    },
    "zhangxuefeng": {
        "routerSummary": "适合升学、专业选择、就业导向、院校判断和教育规划。",
        "expertise": ["升学规划", "专业选择", "就业导向", "院校判断"],
        "exampleQuestions": [
            "这个专业未来就业怎么样？",
            "我应该优先选城市、学校还是专业？",
        ],
    },
    "mrbeast": {
        "routerSummary": "适合内容增长、视频选题、留存、标题包装和传播机制。",
        "expertise": ["内容增长", "视频选题", "用户留存", "传播机制"],
        "exampleQuestions": [
            "这个视频选题怎么改才更有传播性？",
            "我的内容为什么留存率不高？",
        ],
    },
    "x-mastery-mentor": {
        "routerSummary": "适合 X/Twitter 账号定位、内容策略、增长和商业化。",
        "expertise": ["账号定位", "内容策略", "社媒增长", "商业化"],
        "exampleQuestions": [
            "我的 X 账号应该怎么定位？",
            "怎样把专业内容写得更容易传播？",
        ],
    },
    "sun-yuchen": {
        "routerSummary": "适合热点营销、加密叙事、个人品牌和高曝光传播策略。",
        "expertise": ["热点营销", "加密叙事", "个人品牌", "传播策略"],
        "exampleQuestions": [
            "这个热点我应该怎么借势？",
            "怎样设计更有话题性的传播动作？",
        ],
    },
    "zhang-yiming": {
        "routerSummary": "适合组织效率、人才密度、全球化、管理系统和长期战略。",
        "expertise": ["组织管理", "人才密度", "全球化", "长期战略"],
        "exampleQuestions": [
            "团队效率低应该先改哪里？",
            "这个业务是否适合全球化扩张？",
        ],
    },
    "elon-musk": {
        "routerSummary": "适合第一性原理、硬科技、极限执行、工程降本和宏大目标。",
        "expertise": ["第一性原理", "硬科技", "工程执行", "降本增效"],
        "exampleQuestions": [
            "这个工程方案怎样用第一性原理重做？",
            "如何把项目周期压缩一半？",
        ],
    },
    "trump": {
        "routerSummary": "适合谈判、媒体叙事、政治传播、强势定位和公众注意力。",
        "expertise": ["谈判", "媒体叙事", "政治传播", "公众注意力"],
        "exampleQuestions": [
            "这场谈判我该如何制造筹码？",
            "怎样让一个观点更容易被大众记住？",
        ],
    },
}


def _fallback_router_summary(summary: str) -> str:
    return summary or "适合基于该顾问人格的通用问题路由。"


def _profile_list(profile: dict[str, object], key: str) -> list[str]:
    value = profile.get(key)
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def list_advisor_profiles() -> list[AdvisorRouterProfile]:
    profiles: list[AdvisorRouterProfile] = []
    for persona in list_personas():
        override = PROFILE_OVERRIDES.get(persona.slug, {})
        persona_profile = persona.profile or {}
        profiles.append(
            AdvisorRouterProfile(
                name=persona.name,
                slug=persona.slug,
                summary=persona.summary,
                routerSummary=str(
                    override.get(
                        "routerSummary",
                        persona_profile.get(
                            "routerSummary",
                            _fallback_router_summary(persona.summary),
                        ),
                    )
                ),
                expertise=list(
                    override.get(
                        "expertise",
                        _profile_list(persona_profile, "expertise"),
                    )
                ),
                exampleQuestions=list(
                    override.get(
                        "exampleQuestions",
                        _profile_list(persona_profile, "exampleQuestions"),
                    )
                ),
                categories=_profile_list(persona_profile, "categories"),
                bestFor=_profile_list(persona_profile, "bestFor"),
                notBestFor=_profile_list(persona_profile, "notBestFor"),
                routingKeywords=_profile_list(persona_profile, "routingKeywords"),
                conversationStarters=_profile_list(
                    persona_profile,
                    "conversationStarters",
                ),
            )
        )
    return profiles
