import type { PersonaSummary } from "./api";

type IntentCategory =
  | "product"
  | "career-life"
  | "startup"
  | "learning"
  | "ai-research"
  | "engineering-systems"
  | "investment-risk"
  | "content-growth"
  | "attention-marketing"
  | "education-planning"
  | "organization-globalization"
  | "power-negotiation";

const CATEGORY_KEYWORDS: Record<IntentCategory, string[]> = {
  product: [
    "产品",
    "设计",
    "品牌",
    "定位",
    "体验",
    "发布",
    "战略",
    "取舍",
    "审美",
    "需求",
  ],
  "career-life": [
    "人生",
    "职业",
    "工作",
    "换工作",
    "长期",
    "自由",
    "选择",
    "方向",
    "关系",
    "幸福",
  ],
  startup: [
    "创业",
    "公司",
    "用户",
    "市场",
    "融资",
    "增长",
    "mvp",
    "点子",
    "创始人",
    "商业模式",
  ],
  learning: [
    "学习",
    "理解",
    "知识",
    "原理",
    "解释",
    "概念",
    "研究",
    "认知",
    "思维",
    "方法",
  ],
  "ai-research": [
    "ai",
    "人工智能",
    "模型",
    "大模型",
    "llm",
    "神经网络",
    "训练",
    "对齐",
    "安全",
    "研究品味",
  ],
  "engineering-systems": [
    "工程",
    "系统",
    "效率",
    "执行",
    "成本",
    "制造",
    "硬件",
    "技术路线",
    "基础设施",
    "架构",
  ],
  "investment-risk": [
    "投资",
    "风险",
    "决策",
    "判断",
    "概率",
    "黑天鹅",
    "反脆弱",
    "认知偏差",
    "复盘",
    "激励",
  ],
  "content-growth": [
    "内容",
    "短视频",
    "视频",
    "标题",
    "缩略图",
    "留存",
    "传播",
    "流量",
    "增长",
    "创作者",
  ],
  "attention-marketing": [
    "营销",
    "热点",
    "传播",
    "流量",
    "公关",
    "叙事",
    "注意力",
    "造势",
    "碰瓷",
    "话题",
  ],
  "education-planning": [
    "高考",
    "专业",
    "学校",
    "考研",
    "留学",
    "升学",
    "志愿",
    "教育",
    "就业",
    "选科",
  ],
  "organization-globalization": [
    "组织",
    "团队",
    "人才",
    "全球化",
    "国际化",
    "管理",
    "字节",
    "出海",
    "业务",
    "效率",
  ],
  "power-negotiation": [
    "谈判",
    "权力",
    "政治",
    "舆论",
    "博弈",
    "影响力",
    "媒体",
    "竞选",
    "压价",
    "施压",
  ],
};

const CATEGORY_PERSONAS: Record<IntentCategory, string[]> = {
  product: ["steve-jobs", "zhang-yiming", "paul-graham"],
  "career-life": ["naval", "munger", "taleb"],
  startup: ["paul-graham", "steve-jobs", "zhang-yiming"],
  learning: ["feynman", "andrej-karpathy", "zhangxuefeng"],
  "ai-research": ["andrej-karpathy", "ilya-sutskever", "feynman"],
  "engineering-systems": ["elon-musk", "andrej-karpathy", "zhang-yiming"],
  "investment-risk": ["munger", "taleb", "naval"],
  "content-growth": ["mrbeast", "x-mastery-mentor", "sun-yuchen"],
  "attention-marketing": ["sun-yuchen", "x-mastery-mentor", "trump"],
  "education-planning": ["zhangxuefeng", "naval", "zhang-yiming"],
  "organization-globalization": ["zhang-yiming", "steve-jobs", "elon-musk"],
  "power-negotiation": ["trump", "sun-yuchen", "taleb"],
};

const PERSONA_KEYWORDS: Record<string, string[]> = {
  "steve-jobs": [
    "产品",
    "产品策略",
    "设计",
    "用户体验",
    "品牌",
    "定位",
    "审美",
    "发布",
    "取舍",
    "战略",
  ],
  naval: [
    "人生",
    "长期",
    "选择",
    "职业",
    "方向",
    "自由",
    "财富",
    "杠杆",
    "幸福",
    "关系",
    "工作",
    "换工作",
    "specific knowledge",
  ],
  "paul-graham": [
    "创业",
    "公司",
    "增长",
    "用户",
    "市场",
    "融资",
    "点子",
    "创始人",
    "mvp",
    "创业方向",
    "商业模式",
  ],
  feynman: [
    "学习",
    "理解",
    "知识",
    "解释",
    "科学",
    "研究",
    "概念",
    "原理",
    "费曼学习法",
    "cargo cult",
  ],
  "andrej-karpathy": [
    "ai",
    "人工智能",
    "模型",
    "编程",
    "工程",
    "神经网络",
    "算法",
    "代码",
    "学习路线",
    "技术趋势",
    "vibe coding",
  ],
  "elon-musk": [
    "第一性原理",
    "效率",
    "制造",
    "执行",
    "工程管理",
    "硬件",
    "极限",
    "火箭",
    "能源",
    "垂直整合",
  ],
  munger: [
    "决策",
    "判断",
    "风险",
    "投资",
    "概率",
    "认知偏差",
    "模型",
    "复盘",
    "逆向思考",
    "激励",
  ],
  mrbeast: [
    "内容",
    "流量",
    "短视频",
    "传播",
    "增长",
    "社交媒体",
    "youtube",
    "创作者",
    "标题",
    "缩略图",
    "留存",
  ],
  "ilya-sutskever": [
    "ai安全",
    "对齐",
    "研究品味",
    "模型能力",
    "超级智能",
    "前沿研究",
    "研究方向",
    "大模型安全",
  ],
  "sun-yuchen": [
    "营销",
    "热点",
    "公关",
    "注意力",
    "叙事",
    "话题",
    "造势",
    "蹭热点",
    "流量操盘",
  ],
  taleb: [
    "黑天鹅",
    "反脆弱",
    "尾部风险",
    "skin in the game",
    "杠铃策略",
    "极端风险",
    "脆弱性",
    "不确定性",
  ],
  trump: [
    "谈判",
    "权力",
    "传播",
    "舆论",
    "竞选",
    "媒体",
    "博弈",
    "强势",
    "压价",
  ],
  "x-mastery-mentor": [
    "x",
    "twitter",
    "推特",
    "推文",
    "涨粉",
    "thread",
    "社媒运营",
    "个人ip",
    "发推",
  ],
  "zhang-yiming": [
    "组织",
    "全球化",
    "出海",
    "人才",
    "管理",
    "字节",
    "头条",
    "团队效率",
    "国际化",
  ],
  zhangxuefeng: [
    "高考",
    "志愿",
    "专业",
    "学校",
    "考研",
    "留学",
    "升学",
    "选科",
    "就业",
    "教育规划",
  ],
};

const PERSONA_ALIASES: Record<string, string[]> = {
  "steve-jobs": ["jobs", "乔布斯", "steve jobs"],
  naval: ["naval", "纳瓦尔"],
  "paul-graham": ["pg", "paul graham", "保罗格雷厄姆", "保罗·格雷厄姆"],
  feynman: ["费曼", "feynman"],
  "andrej-karpathy": ["karpathy", "卡帕西", "安德烈", "andrej"],
  "elon-musk": ["musk", "elon", "马斯克", "埃隆"],
  munger: ["芒格", "munger", "查理"],
  mrbeast: ["mrbeast", "beast", "吉米", "唐纳森"],
  "ilya-sutskever": ["ilya", "sutskever", "伊利亚"],
  "sun-yuchen": ["孙宇晨", "孙割", "justin sun"],
  taleb: ["taleb", "塔勒布", "反脆弱"],
  trump: ["trump", "特朗普", "懂王"],
  "x-mastery-mentor": ["twitter", "x运营", "推特", "推文", "x账号"],
  "zhang-yiming": ["张一鸣", "字节", "头条"],
  zhangxuefeng: ["张雪峰", "雪峰"],
};

const DEFAULT_COMPARE_PERSONAS = ["steve-jobs", "naval", "paul-graham"];

function normalizeText(text: string) {
  return text.trim().toLowerCase();
}

function scoreCategory(question: string, category: IntentCategory) {
  const normalizedQuestion = normalizeText(question);
  let score = 0;

  for (const keyword of CATEGORY_KEYWORDS[category]) {
    if (normalizedQuestion.includes(normalizeText(keyword))) {
      score += keyword.length >= 4 ? 4 : 2;
    }
  }

  return score;
}

function getTopCategories(question: string) {
  const categoryScores = (Object.keys(CATEGORY_KEYWORDS) as IntentCategory[])
    .map((category) => ({
      category,
      score: scoreCategory(question, category),
    }))
    .filter((item) => item.score > 0)
    .sort((left, right) => right.score - left.score);

  return categoryScores.slice(0, 2).map((item) => item.category);
}

function buildCandidatePool(question: string, personas: PersonaSummary[]) {
  const topCategories = getTopCategories(question);
  if (!topCategories.length) {
    return personas;
  }

  const slugSet = new Set<string>();
  for (const category of topCategories) {
    for (const slug of CATEGORY_PERSONAS[category]) {
      slugSet.add(slug);
    }
  }

  const candidates = personas.filter((persona) => slugSet.has(persona.slug));
  return candidates.length ? candidates : personas;
}

function scorePersona(
  question: string,
  persona: PersonaSummary,
  categoryBoosts: Map<string, number>,
) {
  const normalizedQuestion = normalizeText(question);
  const haystack = `${normalizeText(persona.name)} ${normalizeText(persona.summary)}`;
  const keywords = PERSONA_KEYWORDS[persona.slug] ?? [];
  const aliases = PERSONA_ALIASES[persona.slug] ?? [];

  let score = categoryBoosts.get(persona.slug) ?? 0;

  for (const alias of aliases) {
    if (normalizedQuestion.includes(normalizeText(alias))) {
      score += 8;
    }
  }

  for (const keyword of keywords) {
    if (normalizedQuestion.includes(normalizeText(keyword))) {
      score += keyword.length >= 4 ? 5 : 3;
    }
  }

  for (const token of normalizedQuestion.split(/[，。！？、；：\s/]+/).filter(Boolean)) {
    if (token.length >= 2 && haystack.includes(token)) {
      score += token.length >= 4 ? 3 : 1;
    }
  }

  return score;
}

function buildCategoryBoosts(question: string) {
  const boosts = new Map<string, number>();
  for (const category of getTopCategories(question)) {
    for (const [index, slug] of CATEGORY_PERSONAS[category].entries()) {
      boosts.set(slug, (boosts.get(slug) ?? 0) + (index === 0 ? 6 : index === 1 ? 3 : 1));
    }
  }
  return boosts;
}

export function chooseBestPersonaSlug(
  question: string,
  personas: PersonaSummary[],
  fallbackSlug: string,
) {
  const trimmedQuestion = question.trim();
  if (!trimmedQuestion || !personas.length) {
    return fallbackSlug;
  }

  const categoryBoosts = buildCategoryBoosts(trimmedQuestion);
  const candidates = buildCandidatePool(trimmedQuestion, personas);

  let bestSlug = fallbackSlug;
  let bestScore = -1;

  for (const persona of candidates) {
    const score = scorePersona(trimmedQuestion, persona, categoryBoosts);
    if (score > bestScore) {
      bestScore = score;
      bestSlug = persona.slug;
    }
  }

  return bestSlug;
}

export function chooseBestComparePersonas(
  question: string,
  personas: PersonaSummary[],
  fallbackSlug: string,
) {
  if (!personas.length) {
    return [fallbackSlug].filter(Boolean);
  }

  const trimmedQuestion = question.trim();
  const defaultFallbacks = [
    fallbackSlug,
    ...DEFAULT_COMPARE_PERSONAS.filter((slug) => slug !== fallbackSlug),
  ].filter((slug, index, source) => source.indexOf(slug) === index);

  if (!trimmedQuestion) {
    return defaultFallbacks.filter((slug) => personas.some((persona) => persona.slug === slug)).slice(0, 3);
  }

  const leadSlug = chooseBestPersonaSlug(question, personas, fallbackSlug);
  const categoryBoosts = buildCategoryBoosts(trimmedQuestion);
  const prioritizedCategories = getTopCategories(trimmedQuestion);
  const pickedSlugs = new Set<string>([leadSlug]);
  const result = [leadSlug];

  for (const category of prioritizedCategories) {
    for (const slug of CATEGORY_PERSONAS[category]) {
      if (pickedSlugs.has(slug)) {
        continue;
      }

      const persona = personas.find((item) => item.slug === slug);
      if (!persona) {
        continue;
      }

      pickedSlugs.add(slug);
      result.push(slug);
      if (result.length === 3) {
        return result;
      }
    }
  }

  const rankedPersonas = personas
    .map((persona) => ({
      slug: persona.slug,
      score: scorePersona(trimmedQuestion, persona, categoryBoosts),
    }))
    .sort((left, right) => right.score - left.score);

  const bestScore = rankedPersonas[0]?.score ?? 0;
  if (!prioritizedCategories.length && bestScore <= 0) {
    return defaultFallbacks.filter((slug) => personas.some((persona) => persona.slug === slug)).slice(0, 3);
  }

  for (const persona of rankedPersonas) {
    if (pickedSlugs.has(persona.slug)) {
      continue;
    }

    pickedSlugs.add(persona.slug);
    result.push(persona.slug);
    if (result.length === 3) {
      return result;
    }
  }

  for (const persona of personas) {
    if (pickedSlugs.has(persona.slug)) {
      continue;
    }

    pickedSlugs.add(persona.slug);
    result.push(persona.slug);
    if (result.length === 3) {
      break;
    }
  }

  return result;
}
