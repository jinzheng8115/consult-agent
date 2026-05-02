import { getAdvisorDisplayName, getAdvisorSummary } from "./advisor-catalog";

export type ChatMode = "single_persona" | "multi_persona";

export type ChatSessionContextMessage = {
  role: "user" | "advisor" | "system";
  text: string;
  personaSlug?: string;
  personaName?: string;
};

export type ChatSessionContext = {
  routeMode: "locked" | "adaptive";
  currentPersonaSlug: string;
  initialPersonaSlug: string;
  switchCount: number;
  messages: ChatSessionContextMessage[];
};

export type ChatPayload = {
  mode: ChatMode;
  question: string;
  personaSlugs: string[];
  sessionContext?: ChatSessionContext;
};

export type FollowUpSuggestionPayload = {
  question: string;
  advisorName: string;
  advisorSummary?: string;
  messages?: ChatSessionContextMessage[];
};

export type RoutingDecision = {
  recommendedMode: "single" | "compare";
  primaryAdvisorSlug: string;
  backupAdvisorSlugs: string[];
  confidence: number;
  intent: string;
  reason: string;
  shouldSwitch: boolean;
  switchType: "none" | "suggest" | "auto";
  candidates: Array<{
    slug: string;
    score: number;
    reason: string;
  }>;
};

export type RoutingPayload = {
  question: string;
  mode: "single" | "compare";
  routeMode?: "locked" | "adaptive";
  currentPersonaSlug?: string;
  initialPersonaSlug?: string;
  switchCount?: number;
  candidatePersonaSlugs?: string[];
  messages?: ChatSessionContextMessage[];
};

export type PersonaSummary = {
  name: string;
  slug: string;
  summary: string;
  profile?: EnhancedAdvisorProfile | null;
};

export type PersonaDetail = PersonaSummary & {
  skill_name: string;
  source_path: string;
};

export type EnhancedAdvisorProfile = {
  routerSummary?: string;
  expertise?: string[];
  exampleQuestions?: string[];
  categories?: string[];
  bestFor?: string[];
  notBestFor?: string[];
  routingKeywords?: string[];
  conversationStarters?: string[];
  qualityWarnings?: string[];
};

export type AdvisorBuildCreatePayload = {
  name: string;
  focus?: string;
  use_case?: string;
  notes?: string;
  reference_urls?: string[];
  best_for?: string[];
  not_best_for?: string[];
  categories?: string[];
};

export type AdvisorBuildEvent = {
  at: string;
  step: string;
  message: string;
};

export type AdvisorBuildStatus = {
  id: string;
  status: "queued" | "running" | "needs_review" | "failed" | "published";
  name: string;
  slug: string;
  current_step: string;
  error: string | null;
  artifact_preview: string | null;
  profile_preview: EnhancedAdvisorProfile | null;
  sources: Array<{
    url: string;
    title?: string | null;
    summary: string;
    status: "ok" | "failed";
  }>;
  validation: {
    ok: boolean;
    errors: string[];
    warnings?: string[];
  } | null;
  events: AdvisorBuildEvent[];
};

export type AdvisorBuildPublishResponse = {
  slug: string;
  detail_url: string;
  source_path: string;
};

export type SessionSummary = {
  id: string;
  title: string;
  updatedAt: string;
};

export type ChatUsage = {
  promptTokens: number;
  completionTokens: number;
  totalTokens: number;
};

export type ChatResponse = {
  classification: "framework" | "fact" | "mixed";
  usedRetrieval: boolean;
  answer: string;
  retrieval: {
    summary: string;
    sources: string[];
  } | null;
  model: string;
  usage: ChatUsage;
  activePersonaSlug: string;
  activePersonaName: string;
  personaSwitched: boolean;
  switchReason: string | null;
  suggestedPersonaSlug: string | null;
  suggestedPersonaName: string | null;
  suggestionReason: string | null;
};

export const FALLBACK_PERSONAS: PersonaSummary[] = [
  {
    name: "Steve Jobs",
    slug: "steve-jobs",
    summary: "更适合陪你打磨产品判断、品味取舍与关键战略选择。",
  },
  {
    name: "Naval Ravikant",
    slug: "naval",
    summary: "更适合陪你想清长期选择、杠杆路径与人生/事业判断。",
  },
  {
    name: "Paul Graham",
    slug: "paul-graham",
    summary: "更适合陪你拆创业问题、识别模式并回到真实建设现场。",
  },
];

export const FALLBACK_SESSIONS: SessionSummary[] = [
  {
    id: "sess_1",
    title: "OpenAI 和 Anthropic 应该怎么选",
    updatedAt: "2026-04-29T00:00:00Z",
  },
];

function isBrowserRuntime() {
  return typeof window !== "undefined";
}

export function getApiBaseUrl() {
  if (process.env.NEXT_PUBLIC_API_BASE_URL) {
    return process.env.NEXT_PUBLIC_API_BASE_URL;
  }

  const currentLocation = isBrowserRuntime()
    ? (window as Window & { location?: Location }).location
    : undefined;
  if (currentLocation?.hostname) {
    return `${currentLocation.protocol}//${currentLocation.hostname}:8000`;
  }

  return "http://127.0.0.1:8000";
}

async function safeFetchJson<T>(path: string): Promise<T | null> {
  try {
    const response = await fetch(`${getApiBaseUrl()}${path}`, {
      cache: "no-store",
    });
    if (!response.ok) {
      return null;
    }
    return (await response.json()) as T;
  } catch {
    return null;
  }
}

async function readApiErrorMessage(response: Response, fallback: string) {
  const body = await response.text().catch(() => "");
  if (!body) {
    return fallback;
  }

  try {
    const payload = JSON.parse(body) as { detail?: unknown };
    if (typeof payload.detail === "string") {
      return payload.detail;
    }
  } catch {
    return body;
  }

  return body;
}

export function buildChatPayload(payload: ChatPayload): ChatPayload {
  return payload;
}

function buildFallbackRoutingDecision(payload: RoutingPayload): RoutingDecision {
  const primaryAdvisorSlug = payload.candidatePersonaSlugs?.[0] ?? "steve-jobs";
  const backupAdvisorSlugs =
    payload.candidatePersonaSlugs
      ?.filter((slug) => slug !== primaryAdvisorSlug)
      .slice(0, 2) ?? [];

  return {
    recommendedMode: payload.mode,
    primaryAdvisorSlug,
    backupAdvisorSlugs,
    confidence: 0,
    intent: "fallback",
    reason: "暂时无法完成语义匹配，我先用默认顾问帮你继续推进。",
    shouldSwitch: false,
    switchType: "none",
    candidates: [],
  };
}

export async function requestAdvisorRouting(
  payload: RoutingPayload,
): Promise<RoutingDecision> {
  try {
    const response = await fetch(`${getApiBaseUrl()}/api/router`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      return buildFallbackRoutingDecision(payload);
    }

    return (await response.json()) as RoutingDecision;
  } catch {
    return buildFallbackRoutingDecision(payload);
  }
}

export async function listPersonas(): Promise<PersonaSummary[]> {
  const response = await safeFetchJson<{ items: PersonaSummary[] }>("/api/personas");
  return response?.items?.length ? response.items : FALLBACK_PERSONAS;
}

export async function getPersonaBySlug(slug: string): Promise<PersonaDetail> {
  const response = await safeFetchJson<PersonaDetail>(`/api/personas/${slug}`);
  if (response) {
    return response;
  }

  const fallback = FALLBACK_PERSONAS.find((item) => item.slug === slug) ?? FALLBACK_PERSONAS[0];
  return {
    ...fallback,
    skill_name: `${fallback.slug}-perspective`,
    source_path: `examples/${fallback.slug}-perspective/SKILL.md`,
  };
}

export async function createAdvisorBuild(
  payload: AdvisorBuildCreatePayload,
): Promise<{ id: string; status: AdvisorBuildStatus["status"]; slug: string }> {
  const response = await fetch(`${getApiBaseUrl()}/api/advisor-builds`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(
      await readApiErrorMessage(response, `创建顾问失败：${response.status}`),
    );
  }

  return (await response.json()) as { id: string; status: AdvisorBuildStatus["status"]; slug: string };
}

export async function getAdvisorBuild(buildId: string): Promise<AdvisorBuildStatus> {
  const response = await fetch(`${getApiBaseUrl()}/api/advisor-builds/${buildId}`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`读取顾问创建任务失败：${response.status}`);
  }

  return (await response.json()) as AdvisorBuildStatus;
}

export async function publishAdvisorBuild(
  buildId: string,
): Promise<AdvisorBuildPublishResponse> {
  const response = await fetch(`${getApiBaseUrl()}/api/advisor-builds/${buildId}/publish`, {
    method: "POST",
  });

  if (!response.ok) {
    throw new Error(
      await readApiErrorMessage(response, `发布顾问失败：${response.status}`),
    );
  }

  return (await response.json()) as AdvisorBuildPublishResponse;
}

export async function listSessions(): Promise<SessionSummary[]> {
  const response = await safeFetchJson<{ items: SessionSummary[] }>("/api/sessions");
  return response?.items?.length ? response.items : FALLBACK_SESSIONS;
}

export async function requestAdvisorAnswer(payload: ChatPayload): Promise<ChatResponse> {
  try {
    const response = await fetch(`${getApiBaseUrl()}/api/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(buildChatPayload(payload)),
    });
    if (response.ok) {
      return (await response.json()) as ChatResponse;
    }

    const responseBody = await response.text().catch(() => "");
    if (isBrowserRuntime()) {
      throw new Error(
        `API chat request failed with status ${response.status}${responseBody ? `: ${responseBody}` : ""}`,
      );
    }
  } catch (error) {
    if (isBrowserRuntime()) {
      throw error instanceof Error
        ? error
        : new Error("API chat request failed before reaching the backend.");
    }
  }

  return {
    classification: "framework",
    usedRetrieval: false,
    answer: `这是 ${payload.personaSlugs.join(" / ")} 视角下的本地回退回复：${payload.question}`,
    retrieval: null,
    model: "fallback-web-client",
    usage: {
      promptTokens: 0,
      completionTokens: 0,
      totalTokens: 0,
    },
    activePersonaSlug: payload.personaSlugs[0] ?? "steve-jobs",
    activePersonaName: payload.personaSlugs[0] ?? "steve-jobs",
    personaSwitched: false,
    switchReason: null,
    suggestedPersonaSlug: null,
    suggestedPersonaName: null,
    suggestionReason: null,
  };
}

export async function requestFollowUpSuggestions(
  payload: FollowUpSuggestionPayload,
): Promise<string[]> {
  try {
    const response = await fetch(`${getApiBaseUrl()}/api/chat/follow-ups`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });
    if (!response.ok) {
      return [];
    }

    const data = (await response.json()) as { suggestions?: string[] };
    return Array.isArray(data.suggestions)
      ? data.suggestions.filter((suggestion) => suggestion.trim()).slice(0, 2)
      : [];
  } catch {
    return [];
  }
}

export async function compareAdvisorAnswers(
  question: string,
  personaSlugs: string[],
): Promise<
  {
    id: string;
    personaSlug: string;
    displayName: string;
    summary: string;
    message: string;
  }[]
> {
  const personas = await listPersonas();
  const answers = await Promise.all(
    personaSlugs.map(async (personaSlug, index) => {
      const result = await requestAdvisorAnswer({
        mode: personaSlugs.length > 1 ? "multi_persona" : "single_persona",
        question,
        personaSlugs: [personaSlug],
      });
      const persona = personas.find((item) => item.slug === personaSlug);
      const displayName = getAdvisorDisplayName(
        personaSlug,
        persona?.name ?? personaSlug,
      );
      const summary = getAdvisorSummary(
        personaSlug,
        persona?.summary ?? "适合帮你从一个新的角度把问题想清楚。",
      );
      return {
        id: `cmp-${personaSlug}-${index + 1}`,
        personaSlug,
        displayName,
        summary,
        message: result.answer,
      };
    }),
  );

  return answers;
}
