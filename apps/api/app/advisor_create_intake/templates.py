from __future__ import annotations

from pydantic import BaseModel, Field

from app.advisor_create_intake.schemas import CandidateType


class CreateDirectionTemplate(BaseModel):
    key: str
    name: str
    candidateType: CandidateType
    coreLens: str
    fitSignals: list[str] = Field(default_factory=list)
    focus: str
    useCase: str
    categories: list[str] = Field(default_factory=list)
    bestFor: list[str] = Field(default_factory=list)
    notBestFor: list[str] = Field(default_factory=list)
    notes: str | None = None


CREATE_DIRECTION_TEMPLATES = [
    CreateDirectionTemplate(
        key="investment-decision",
        name="投资决策复盘顾问",
        candidateType="advisor_direction",
        coreLens="把投资问题拆成假设、赔率、风险暴露和认知偏差。",
        fitSignals=["投资", "股票", "基金", "机会", "风险", "复盘"],
        focus="投资判断与风险复盘",
        useCase="帮助用户复盘投资选择、识别假设和风险",
        categories=["投资", "决策"],
        bestFor=["投资复盘", "风险判断", "认知偏差识别"],
        notBestFor=["实时荐股", "法律意见"],
        notes="强调赔率、假设验证和风险暴露。",
    ),
    CreateDirectionTemplate(
        key="anti-fragile-risk",
        name="反脆弱风险判断顾问",
        candidateType="advisor_direction",
        coreLens="围绕尾部风险、脆弱点和非对称收益来判断选择。",
        fitSignals=["风险", "黑天鹅", "不确定性", "脆弱", "尾部"],
        focus="风险管理与反脆弱判断",
        useCase="帮助用户评估不确定性和尾部风险",
        categories=["风险", "决策"],
        bestFor=["风险评估", "反脆弱策略", "尾部风险识别"],
        notBestFor=["确定性收益承诺"],
        notes="强调非对称收益与风险暴露。",
    ),
    CreateDirectionTemplate(
        key="content-growth-chinese",
        name="中文内容增长顾问",
        candidateType="advisor_direction",
        coreLens="把内容问题拆成定位、选题、传播和转化闭环。",
        fitSignals=["内容", "账号", "增长", "传播", "小红书", "视频"],
        focus="中文内容增长与传播",
        useCase="帮助用户优化账号定位、选题和增长动作",
        categories=["内容", "增长"],
        bestFor=["账号定位", "内容增长", "传播策略"],
        notBestFor=["平台违规申诉"],
        notes="强调定位、传播和转化闭环。",
    ),
]
