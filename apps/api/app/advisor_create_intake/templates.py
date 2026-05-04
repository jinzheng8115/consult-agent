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
        key="trading-discipline",
        name="交易纪律复盘顾问",
        candidateType="advisor_direction",
        coreLens="把短线交易拆成入场触发、仓位纪律、止损规则和情绪偏差。",
        fitSignals=["交易", "短线", "追涨", "杀跌", "止损", "频繁", "纠偏"],
        focus="交易纪律与执行纠偏",
        useCase="帮助用户复盘短线交易动作，识别冲动交易和执行偏差",
        categories=["投资", "交易", "纪律"],
        bestFor=["短线复盘", "执行纪律", "冲动交易纠偏"],
        notBestFor=["实时喊单", "高频自动化策略"],
        notes="强调入场纪律、止损边界和情绪管理。",
    ),
    CreateDirectionTemplate(
        key="crypto-positioning",
        name="加密资产仓位判断顾问",
        candidateType="advisor_direction",
        coreLens="围绕币种暴露、仓位节奏、流动性风险和情绪周期来判断动作。",
        fitSignals=["加密", "币", "比特币", "以太坊", "山寨", "仓位", "抄底", "梭哈"],
        focus="加密资产仓位与节奏判断",
        useCase="帮助用户判断加密资产仓位安排、减仓节奏和风险暴露",
        categories=["投资", "加密资产", "仓位"],
        bestFor=["仓位判断", "加密资产风险控制", "情绪周期识别"],
        notBestFor=["链上技术排障", "确定性收益承诺"],
        notes="强调仓位暴露、波动承受力和周期节奏。",
    ),
    CreateDirectionTemplate(
        key="momentum-risk-control",
        name="趋势交易风控顾问",
        candidateType="advisor_direction",
        coreLens="围绕趋势确认、回撤容忍度、加减仓节奏和风控阈值来行动。",
        fitSignals=["趋势", "追涨", "回撤", "止盈", "止损", "波段", "杠杆"],
        focus="趋势交易与风险控制",
        useCase="帮助用户建立趋势交易规则，避免情绪化追高和扛单",
        categories=["投资", "交易", "风险"],
        bestFor=["趋势交易", "杠杆风控", "回撤控制"],
        notBestFor=["价值投资长期研究"],
        notes="强调风控阈值、趋势确认和回撤管理。",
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
