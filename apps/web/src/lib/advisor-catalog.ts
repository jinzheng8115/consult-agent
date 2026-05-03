import type { PersonaSummary } from "./api";

export type AdvisorCategory = {
  slug: string;
  name: string;
  description: string;
};

export type AdvisorCatalogItem = {
  slug: string;
  categorySlug: string;
  categoryName: string;
  detailHref: string;
  chatHref: string;
  displayName: string;
  summary: string;
  isEditable: boolean;
};

type AdvisorPersonaCopy = {
  categorySlug: string;
  chineseName: string;
  englishName: string;
  summary: string;
};

export const ADVISOR_CATEGORIES: AdvisorCategory[] = [
  {
    slug: "product-strategy",
    name: "产品与战略",
    description: "适合梳理产品方向、体验取舍和关键判断。",
  },
  {
    slug: "life-leverage",
    name: "长期与人生",
    description: "适合想清职业选择、人生节奏和长期杠杆。",
  },
  {
    slug: "startup-growth",
    name: "创业与增长",
    description: "适合拆解用户、市场和增长路径。",
  },
  {
    slug: "ai-engineering",
    name: "AI 与工程",
    description: "适合判断模型、代码、学习路线和技术决策。",
  },
  {
    slug: "education-planning",
    name: "教育与升学",
    description: "适合聊专业选择、升学规划和留学判断。",
  },
  {
    slug: "risk-decision",
    name: "风险与决策",
    description: "适合识别尾部风险、不确定性和决策边界。",
  },
  {
    slug: "content-media",
    name: "内容与传播",
    description: "适合优化选题、标题、传播和留存表现。",
  },
  {
    slug: "organization-management",
    name: "组织与管理",
    description: "适合讨论团队效率、人才密度和组织协同。",
  },
  {
    slug: "multi-angle",
    name: "更多视角",
    description: "适合看看不同风格的顾问还能怎么切入问题。",
  },
];

const ADVISOR_PERSONA_COPY: Record<string, AdvisorPersonaCopy> = {
  "steve-jobs": {
    categorySlug: "product-strategy",
    chineseName: "史蒂夫·乔布斯",
    englishName: "Steve Jobs",
    summary: "陪你回到产品本质，判断什么该坚持，什么该砍掉。",
  },
  naval: {
    categorySlug: "life-leverage",
    chineseName: "纳瓦尔·拉维坎特",
    englishName: "Naval Ravikant",
    summary: "陪你想清长期选择、人生节奏和可复利的杠杆。",
  },
  "paul-graham": {
    categorySlug: "startup-growth",
    chineseName: "保罗·格雷厄姆",
    englishName: "Paul Graham",
    summary: "陪你把创业问题拆回真实用户、需求和建设动作。",
  },
  "andrej-karpathy": {
    categorySlug: "ai-engineering",
    chineseName: "安德烈·卡帕西",
    englishName: "Andrej Karpathy",
    summary: "陪你分析 AI、代码实现、学习路径和工程判断。",
  },
  zhangxuefeng: {
    categorySlug: "education-planning",
    chineseName: "张雪峰",
    englishName: "Zhang Xuefeng",
    summary: "陪你评估升学、留学、选专业和职业起点怎么选。",
  },
  taleb: {
    categorySlug: "risk-decision",
    chineseName: "纳西姆·塔勒布",
    englishName: "Nassim Nicholas Taleb",
    summary: "陪你识别黑天鹅、脆弱点和不对称风险敞口。",
  },
  mrbeast: {
    categorySlug: "content-media",
    chineseName: "吉米·唐纳森",
    englishName: "MrBeast",
    summary: "陪你优化内容选题、包装、留存和增长飞轮。",
  },
  "zhang-yiming": {
    categorySlug: "organization-management",
    chineseName: "张一鸣",
    englishName: "Zhang Yiming",
    summary: "陪你思考组织效率、人才密度和全球化执行。",
  },
  munger: {
    categorySlug: "risk-decision",
    chineseName: "查理·芒格",
    englishName: "Charlie Munger",
    summary: "陪你用多元模型审视选择，避开明显的认知偏差。",
  },
  feynman: {
    categorySlug: "ai-engineering",
    chineseName: "理查德·费曼",
    englishName: "Richard Feynman",
    summary: "陪你把复杂问题讲清楚，找到真正没想明白的地方。",
  },
  "ilya-sutskever": {
    categorySlug: "ai-engineering",
    chineseName: "伊利亚·苏茨凯弗",
    englishName: "Ilya Sutskever",
    summary: "陪你讨论模型能力边界、研究方向和 AI 直觉判断。",
  },
  "elon-musk": {
    categorySlug: "product-strategy",
    chineseName: "埃隆·马斯克",
    englishName: "Elon Musk",
    summary: "陪你用第一性原理拆目标、约束和执行优先级。",
  },
  "sun-yuchen": {
    categorySlug: "content-media",
    chineseName: "孙宇晨",
    englishName: "Justin Sun",
    summary: "陪你从注意力、叙事和造势节奏去看怎么把事情做热。",
  },
  trump: {
    categorySlug: "multi-angle",
    chineseName: "唐纳德·特朗普",
    englishName: "Donald Trump",
    summary: "陪你从强势博弈、舆论控制和谈判姿态判断局面。",
  },
  "x-mastery-mentor": {
    categorySlug: "content-media",
    chineseName: "X 运营导师",
    englishName: "X Mastery Mentor",
    summary: "陪你把账号定位、内容节奏和涨粉动作拆成具体执行法。",
  },
};

const PROFILE_CATEGORY_TO_SLUG: Record<string, string> = {
  产品: "product-strategy",
  战略: "product-strategy",
  "产品与战略": "product-strategy",
  长期: "life-leverage",
  人生: "life-leverage",
  "长期与人生": "life-leverage",
  增长: "startup-growth",
  创业: "startup-growth",
  "创业与增长": "startup-growth",
  AI: "ai-engineering",
  工程: "ai-engineering",
  "AI 与工程": "ai-engineering",
  教育: "education-planning",
  升学: "education-planning",
  "教育与升学": "education-planning",
  风险: "risk-decision",
  决策: "risk-decision",
  "风险与决策": "risk-decision",
  内容: "content-media",
  传播: "content-media",
  "内容与传播": "content-media",
  组织: "organization-management",
  管理: "organization-management",
  "组织与管理": "organization-management",
  视角: "multi-angle",
  "更多视角": "multi-angle",
};

function simplifyPersonaSummary(summary: string) {
  const compact = summary.trim().replace(/\s+/g, " ");
  const sentence = compact.split(/[。；]/)[0]?.trim() ?? compact;

  if (!sentence) {
    return "适合帮你从一个新的角度把问题想清楚。";
  }

  const normalized = sentence
    .replace(/^更适合陪你/, "适合帮你")
    .replace(/^更适合/, "适合帮你")
    .replace(/^适合陪你/, "适合帮你")
    .replace(/^作为思维顾问，?/, "")
    .replace(/^作为顾问，?/, "")
    .trim();

  return /[。！？]$/.test(normalized) ? normalized : `${normalized}。`;
}

function buildDisplayName(persona: PersonaSummary, copy?: AdvisorPersonaCopy) {
  if (copy) {
    return `${copy.chineseName}（${copy.englishName}）`;
  }

  return /^[\u4e00-\u9fa5]/.test(persona.name)
    ? persona.name
    : `${persona.name}（${persona.name}）`;
}

export function getAdvisorCategories() {
  return ADVISOR_CATEGORIES;
}

export function getAdvisorDisplayName(slug: string, fallbackName: string) {
  const copy = ADVISOR_PERSONA_COPY[slug];

  if (!copy) {
    return fallbackName;
  }

  return `${copy.chineseName} (${copy.englishName})`;
}

export function getAdvisorSummary(slug: string, fallbackSummary: string) {
  const copy = ADVISOR_PERSONA_COPY[slug];
  return copy?.summary ?? simplifyPersonaSummary(fallbackSummary);
}

function categorySlugFromProfile(persona: PersonaSummary) {
  const profileCategories = persona.profile?.categories ?? [];

  for (const category of profileCategories) {
    const categorySlug = PROFILE_CATEGORY_TO_SLUG[category];

    if (categorySlug) {
      return categorySlug;
    }
  }

  return "multi-angle";
}

export function buildAdvisorList(personas: PersonaSummary[]) {
  return personas.map((persona) => ({
    slug: persona.slug,
    name: getAdvisorDisplayName(persona.slug, persona.name),
    summary: getAdvisorSummary(persona.slug, persona.summary),
  }));
}

export function pickRandomAdvisors<T>(advisors: T[], count: number) {
  const nextItems = [...advisors];
  for (let index = nextItems.length - 1; index > 0; index -= 1) {
    const swapIndex = Math.floor(Math.random() * (index + 1));
    [nextItems[index], nextItems[swapIndex]] = [nextItems[swapIndex], nextItems[index]];
  }
  return nextItems.slice(0, count);
}

export function buildAdvisorCatalog(personas: PersonaSummary[]): {
  advisors: AdvisorCatalogItem[];
  categories: AdvisorCategory[];
  defaultCategorySlug: string;
} {
  const categoryBySlug = new Map(
    ADVISOR_CATEGORIES.map((category) => [category.slug, category]),
  );

  const advisors = personas.map((persona) => {
    const copy = ADVISOR_PERSONA_COPY[persona.slug];
    const categorySlug = copy?.categorySlug ?? categorySlugFromProfile(persona);
    const category = categoryBySlug.get(categorySlug) ?? ADVISOR_CATEGORIES[ADVISOR_CATEGORIES.length - 1];

    return {
      slug: persona.slug,
      categorySlug,
      categoryName: category.name,
      detailHref: `/personas/${persona.slug}`,
      chatHref: `/chat?persona=${persona.slug}`,
      displayName: buildDisplayName(persona, copy),
      summary: copy?.summary ?? simplifyPersonaSummary(persona.summary),
      isEditable: Boolean(persona.editable),
    };
  });

  const defaultCategorySlug =
    ADVISOR_CATEGORIES.find((category) =>
      advisors.some((advisor) => advisor.categorySlug === category.slug),
    )?.slug ?? ADVISOR_CATEGORIES[0].slug;

  return {
    advisors,
    categories: ADVISOR_CATEGORIES,
    defaultCategorySlug,
  };
}
