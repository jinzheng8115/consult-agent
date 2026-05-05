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
  editable?: boolean;
  profile?: EnhancedAdvisorProfile | null;
};

export type PersonaDetail = PersonaSummary & {
  skill_name: string;
  source_path: string;
};

export type EnhancedAdvisorProfile = {
  name?: string;
  summary?: string;
  routerSummary?: string;
  expertise?: string[];
  exampleQuestions?: string[];
  categories?: string[];
  bestFor?: string[];
  notBestFor?: string[];
  routingKeywords?: string[];
  conversationStarters?: string[];
  qualityWarnings?: string[];
  notes?: string;
  lifecycleState?: "active" | "archived" | "deleted" | string;
  archivedAt?: string | null;
  archivedReason?: string | null;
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
  source_ids?: string[];
  source_texts?: string[];
};

export type AdvisorSourceUploadItem = {
  sourceId: string;
  kind: string;
  title?: string | null;
  mediaType?: string | null;
  sizeBytes?: number | null;
};

export type AdvisorSourceUploadResponse = {
  items: AdvisorSourceUploadItem[];
};

export type AdvisorCreateIntakePayload = {
  query: string;
  creationType: "persona" | "direction";
  useCase?: string;
  notes?: string;
};

export type AdvisorCreatePrefill = {
  name: string;
  focus?: string;
  useCase?: string;
  categories?: string[];
  bestFor?: string[];
  notBestFor?: string[];
  notes?: string;
};

export type AdvisorCreateCandidate = {
  key: string;
  name: string;
  candidateType: "persona_direction" | "theme_direction" | "advisor_direction";
  candidateRank: "primary" | "alternative";
  generationSource: "llm" | "template_fallback";
  coreLens: string;
  whyFit: string;
  limitations: string;
  prefill: AdvisorCreatePrefill;
};

export type AdvisorCreateIntakeResult =
  | {
      mode: "direct_build";
      normalizedQuery: string;
      prefill: AdvisorCreatePrefill;
      normalizedNeed?: null;
      candidates?: [];
    }
  | {
      mode: "candidate_choice";
      normalizedNeed: string;
      candidates: AdvisorCreateCandidate[];
      normalizedQuery?: null;
      prefill?: null;
    };

export type AdvisorBuildEvent = {
  at: string;
  step: string;
  message: string;
};

export type AdvisorBuildResearchPlan = {
  advisorType?: string;
  slots?: string[];
  publicWebEnabled?: boolean;
};

export type AdvisorBuildResearchScore = {
  overallTier?: string;
  coverageScore?: number;
  sourceQualityScore?: number;
  consistencyScore?: number;
  specificityScore?: number;
  hallucinationRisk?: number;
  warnings?: string[];
};

export type AdvisorBuildResearchPreview = {
  mode: string;
  qualityTier: "strong" | "medium" | "weak";
  sourceCount: number;
  artifacts: string[];
  plan?: AdvisorBuildResearchPlan | null;
  score?: AdvisorBuildResearchScore | null;
};

export type AdvisorBuildDarwinDimension = {
  key?: string;
  label?: string;
  weight?: number;
  rawScore?: number;
  weightedScore?: number;
  suggestion?: string;
};

export type AdvisorBuildDarwinReport = {
  enabled?: boolean | null;
  threshold?: number;
  provider?: string;
  attempted?: boolean | null;
  applied?: boolean | null;
  reason?: string;
  error?: string;
  before?: {
    mode?: string;
    overallScore?: number;
    dimensions?: AdvisorBuildDarwinDimension[];
    weakestDimensions?: AdvisorBuildDarwinDimension[];
  } | null;
  after?: {
    mode?: string;
    overallScore?: number;
    dimensions?: AdvisorBuildDarwinDimension[];
    weakestDimensions?: AdvisorBuildDarwinDimension[];
  } | null;
  mode?: string;
  overallScore?: number;
  dimensions?: AdvisorBuildDarwinDimension[];
  weakestDimensions?: AdvisorBuildDarwinDimension[];
};

export type AdvisorBuildSlotSummaryItem = {
  key?: string;
  status?: string;
  sourceCount?: number;
  highlights?: string[];
};

export type AdvisorBuildSlotSummary = {
  completedSlots?: string[];
  degradedSlots?: string[];
  items?: AdvisorBuildSlotSummaryItem[];
};

export type AdvisorBuildDistillationSummary = {
  coreMentalModels?: string[];
  decisionHeuristics?: string[];
  voiceProfile?: string[];
  boundaryNotes?: string[];
};

export type AdvisorBuildStatus = {
  id: string;
  status: "queued" | "running" | "needs_review" | "failed" | "published";
  name: string;
  slug: string;
  current_step: string;
  slot_summary?: AdvisorBuildSlotSummary | null;
  distillation_summary?: AdvisorBuildDistillationSummary | null;
  error: string | null;
  artifact_preview: string | null;
  profile_preview: EnhancedAdvisorProfile | null;
  research_preview?: AdvisorBuildResearchPreview | null;
  darwin_preview?: AdvisorBuildDarwinReport | null;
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

export type AdvisorBuildCreateResponse = {
  id: string;
  status: AdvisorBuildStatus["status"];
  slug: string;
};

export type PersonaPatchPayload = {
  name?: string;
  summary?: string;
  categories?: string[];
  bestFor?: string[];
  notBestFor?: string[];
  notes?: string;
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
    editable: false,
  },
  {
    name: "Naval Ravikant",
    slug: "naval",
    summary: "更适合陪你想清长期选择、杠杆路径与人生/事业判断。",
    editable: false,
  },
  {
    name: "Paul Graham",
    slug: "paul-graham",
    summary: "更适合陪你拆创业问题、识别模式并回到真实建设现场。",
    editable: false,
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

function normalizeResearchPreview(value: unknown): AdvisorBuildResearchPreview | null {
  if (!value || typeof value !== "object") {
    return null;
  }

  const preview = value as Record<string, unknown>;
  const normalizedQualityTier = normalizeTrimmedString(preview.qualityTier);
  const qualityTier =
    normalizedQualityTier === "strong" ||
    normalizedQualityTier === "medium" ||
    normalizedQualityTier === "weak"
      ? normalizedQualityTier
      : "weak";

  return {
    mode: normalizeTrimmedString(preview.mode) ?? "custom_or_fictional",
    qualityTier,
    sourceCount: normalizeNonNegativeInteger(preview.sourceCount),
    artifacts: Array.isArray(preview.artifacts)
      ? preview.artifacts
          .map((item) => String(item).trim())
          .filter(Boolean)
      : [],
    plan: normalizeResearchPlan(preview.plan),
    score: normalizeResearchScore(preview.score),
  };
}

function normalizeStringList(value: unknown) {
  if (!Array.isArray(value)) {
    return [];
  }

  return value
    .filter((item): item is string => typeof item === "string")
    .map((item) => item.trim())
    .filter(Boolean);
}

function normalizeTrimmedString(value: unknown) {
  if (typeof value !== "string") {
    return undefined;
  }

  const normalized = value.trim();
  return normalized || undefined;
}

function normalizeNonNegativeInteger(value: unknown) {
  const normalized = normalizeOptionalNumber(value);
  if (normalized === undefined || normalized <= 0) {
    return 0;
  }

  return Math.floor(normalized);
}

function normalizeOptionalNumber(value: unknown) {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }

  if (typeof value === "string") {
    if (!value.trim()) {
      return undefined;
    }
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : undefined;
  }

  return undefined;
}

function normalizeResearchPlan(value: unknown): AdvisorBuildResearchPlan | null {
  if (!value || typeof value !== "object") {
    return null;
  }

  const plan = value as Record<string, unknown>;
  const slots = normalizeStringList(plan.slots);
  const normalizedPlan: AdvisorBuildResearchPlan = {
    advisorType: normalizeTrimmedString(plan.advisorType),
    slots,
    publicWebEnabled:
      typeof plan.publicWebEnabled === "boolean" ? plan.publicWebEnabled : undefined,
  };

  return normalizedPlan.advisorType || normalizedPlan.publicWebEnabled !== undefined || slots.length
    ? normalizedPlan
    : null;
}

function normalizeResearchScore(value: unknown): AdvisorBuildResearchScore | null {
  if (!value || typeof value !== "object") {
    return null;
  }

  const score = value as Record<string, unknown>;
  const warnings = normalizeStringList(score.warnings);
  const normalizedScore: AdvisorBuildResearchScore = {
    overallTier: normalizeTrimmedString(score.overallTier),
    coverageScore: normalizeOptionalNumber(score.coverageScore),
    sourceQualityScore: normalizeOptionalNumber(score.sourceQualityScore),
    consistencyScore: normalizeOptionalNumber(score.consistencyScore),
    specificityScore: normalizeOptionalNumber(score.specificityScore),
    hallucinationRisk: normalizeOptionalNumber(score.hallucinationRisk),
    warnings,
  };

  return normalizedScore.overallTier ||
    normalizedScore.coverageScore !== undefined ||
    normalizedScore.sourceQualityScore !== undefined ||
    normalizedScore.consistencyScore !== undefined ||
    normalizedScore.specificityScore !== undefined ||
    normalizedScore.hallucinationRisk !== undefined ||
    warnings.length
    ? normalizedScore
    : null;
}

function normalizeDarwinDimension(value: unknown): AdvisorBuildDarwinDimension | null {
  if (!value || typeof value !== "object") {
    return null;
  }

  const dimension = value as Record<string, unknown>;
  const normalized: AdvisorBuildDarwinDimension = {
    key: normalizeTrimmedString(dimension.key) ?? undefined,
    label: normalizeTrimmedString(dimension.label) ?? undefined,
    weight: normalizeOptionalNumber(dimension.weight),
    rawScore: normalizeOptionalNumber(dimension.rawScore),
    weightedScore: normalizeOptionalNumber(dimension.weightedScore),
    suggestion: normalizeTrimmedString(dimension.suggestion) ?? undefined,
  };

  return normalized.key || normalized.label || normalized.suggestion ||
    normalized.weight !== undefined || normalized.rawScore !== undefined ||
    normalized.weightedScore !== undefined
    ? normalized
    : null;
}

function normalizeDarwinDimensionList(value: unknown): AdvisorBuildDarwinDimension[] {
  if (!Array.isArray(value)) {
    return [];
  }

  return value
    .map((item) => normalizeDarwinDimension(item))
    .filter((item): item is AdvisorBuildDarwinDimension => Boolean(item));
}

function normalizeDarwinSnapshot(
  value: unknown,
): AdvisorBuildDarwinReport["before"] | AdvisorBuildDarwinReport["after"] | null {
  if (!value || typeof value !== "object") {
    return null;
  }

  const snapshot = value as Record<string, unknown>;
  const normalized = {
    mode: normalizeTrimmedString(snapshot.mode) ?? undefined,
    overallScore: normalizeOptionalNumber(snapshot.overallScore),
    dimensions: normalizeDarwinDimensionList(snapshot.dimensions),
    weakestDimensions: normalizeDarwinDimensionList(snapshot.weakestDimensions),
  };

  return normalized.mode || normalized.overallScore !== undefined ||
    normalized.dimensions.length || normalized.weakestDimensions.length
    ? normalized
    : null;
}

function normalizeDarwinPreview(value: unknown): AdvisorBuildDarwinReport | null {
  if (!value || typeof value !== "object") {
    return null;
  }

  const report = value as Record<string, unknown>;
  const normalized: AdvisorBuildDarwinReport = {
    enabled: typeof report.enabled === "boolean" ? report.enabled : null,
    threshold: normalizeOptionalNumber(report.threshold),
    provider: normalizeTrimmedString(report.provider) ?? undefined,
    attempted: typeof report.attempted === "boolean" ? report.attempted : null,
    applied: typeof report.applied === "boolean" ? report.applied : null,
    reason: normalizeTrimmedString(report.reason) ?? undefined,
    error: normalizeTrimmedString(report.error) ?? undefined,
    before: normalizeDarwinSnapshot(report.before),
    after: normalizeDarwinSnapshot(report.after),
    mode: normalizeTrimmedString(report.mode) ?? undefined,
    overallScore: normalizeOptionalNumber(report.overallScore),
    dimensions: normalizeDarwinDimensionList(report.dimensions),
    weakestDimensions: normalizeDarwinDimensionList(report.weakestDimensions),
  };

  return normalized.enabled !== null || normalized.threshold !== undefined ||
    normalized.provider || normalized.attempted !== null || normalized.applied !== null ||
    normalized.reason || normalized.error || normalized.before || normalized.after ||
    normalized.mode || normalized.overallScore !== undefined ||
    normalized.dimensions?.length || normalized.weakestDimensions?.length
    ? normalized
    : null;
}

function normalizeSlotSummaryItem(value: unknown): AdvisorBuildSlotSummaryItem | null {
  if (!value || typeof value !== "object") {
    return null;
  }

  const item = value as Record<string, unknown>;
  const highlights = normalizeStringList(item.highlights);
  const normalized: AdvisorBuildSlotSummaryItem = {
    key: normalizeTrimmedString(item.key) ?? undefined,
    status: normalizeTrimmedString(item.status) ?? undefined,
    sourceCount: normalizeOptionalNumber(item.sourceCount),
    highlights,
  };

  return normalized.key || normalized.status || normalized.sourceCount !== undefined || highlights.length
    ? normalized
    : null;
}

function normalizeSlotSummary(value: unknown): AdvisorBuildSlotSummary | null {
  if (!value || typeof value !== "object") {
    return null;
  }

  const summary = value as Record<string, unknown>;
  const completedSlots = normalizeStringList(summary.completedSlots);
  const degradedSlots = normalizeStringList(summary.degradedSlots);
  const items = Array.isArray(summary.items)
    ? summary.items
        .map((item) => normalizeSlotSummaryItem(item))
        .filter((item): item is AdvisorBuildSlotSummaryItem => Boolean(item))
    : [];
  const normalized: AdvisorBuildSlotSummary = {
    completedSlots,
    degradedSlots,
    items,
  };

  return completedSlots.length || degradedSlots.length || items.length ? normalized : null;
}

function normalizeDistillationSummary(value: unknown): AdvisorBuildDistillationSummary | null {
  if (!value || typeof value !== "object") {
    return null;
  }

  const summary = value as Record<string, unknown>;
  const normalized: AdvisorBuildDistillationSummary = {
    coreMentalModels: normalizeStringList(summary.coreMentalModels),
    decisionHeuristics: normalizeStringList(summary.decisionHeuristics),
    voiceProfile: normalizeStringList(summary.voiceProfile),
    boundaryNotes: normalizeStringList(summary.boundaryNotes),
  };

  return normalized.coreMentalModels?.length || normalized.decisionHeuristics?.length ||
    normalized.voiceProfile?.length || normalized.boundaryNotes?.length
    ? normalized
    : null;
}

function normalizeAdvisorBuildStatus(
  value: AdvisorBuildStatus,
): AdvisorBuildStatus {
  return {
    ...value,
    slot_summary: normalizeSlotSummary(value.slot_summary),
    distillation_summary: normalizeDistillationSummary(value.distillation_summary),
    research_preview: normalizeResearchPreview(value.research_preview),
    darwin_preview: normalizeDarwinPreview(value.darwin_preview),
  };
}

function normalizeAdvisorCreateCandidate(
  value: AdvisorCreateCandidate,
): AdvisorCreateCandidate {
  return {
    ...value,
    candidateRank: value.candidateRank,
    generationSource: value.generationSource,
    prefill: {
      ...value.prefill,
    },
  };
}

function normalizeAdvisorCreateIntakeResult(
  value: AdvisorCreateIntakeResult,
): AdvisorCreateIntakeResult {
  if (value.mode === "candidate_choice") {
    return {
      ...value,
      candidates: value.candidates.map(normalizeAdvisorCreateCandidate),
    };
  }

  return {
    ...value,
    prefill: {
      ...value.prefill,
    },
  };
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
  try {
    const response = await fetch(`${getApiBaseUrl()}/api/personas/${slug}`, {
      cache: "no-store",
    });

    if (response.ok) {
      return (await response.json()) as PersonaDetail;
    }

    const fallback = FALLBACK_PERSONAS.find((item) => item.slug === slug);
    if (fallback) {
      return {
        ...fallback,
        skill_name: `${fallback.slug}-perspective`,
        source_path: `examples/${fallback.slug}-perspective/SKILL.md`,
        editable: false,
      };
    }

    throw new Error(
      await readApiErrorMessage(response, `读取顾问详情失败：${response.status}`),
    );
  } catch (error) {
    const fallback = FALLBACK_PERSONAS.find((item) => item.slug === slug);
    if (fallback) {
      return {
        ...fallback,
        skill_name: `${fallback.slug}-perspective`,
        source_path: `examples/${fallback.slug}-perspective/SKILL.md`,
        editable: false,
      };
    }

    throw error instanceof Error ? error : new Error("读取顾问详情失败。");
  }
}

export async function createAdvisorBuild(
  payload: AdvisorBuildCreatePayload,
): Promise<AdvisorBuildCreateResponse> {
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

  return (await response.json()) as AdvisorBuildCreateResponse;
}

export async function uploadAdvisorSource(
  file: File,
): Promise<AdvisorSourceUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${getApiBaseUrl()}/api/advisor-sources/upload`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(
      await readApiErrorMessage(response, `上传顾问资料失败：${response.status}`),
    );
  }

  return (await response.json()) as AdvisorSourceUploadResponse;
}

export async function requestAdvisorCreateIntake(
  payload: AdvisorCreateIntakePayload,
): Promise<AdvisorCreateIntakeResult> {
  const response = await fetch(`${getApiBaseUrl()}/api/advisor-create/intake`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(
      await readApiErrorMessage(response, `创建顾问入口判断失败：${response.status}`),
    );
  }

  return normalizeAdvisorCreateIntakeResult(
    (await response.json()) as AdvisorCreateIntakeResult,
  );
}

export async function getAdvisorBuild(buildId: string): Promise<AdvisorBuildStatus> {
  const response = await fetch(`${getApiBaseUrl()}/api/advisor-builds/${buildId}`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`读取顾问创建任务失败：${response.status}`);
  }

  return normalizeAdvisorBuildStatus((await response.json()) as AdvisorBuildStatus);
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

export async function updatePersona(
  slug: string,
  payload: PersonaPatchPayload,
): Promise<PersonaDetail> {
  const response = await fetch(`${getApiBaseUrl()}/api/personas/${slug}`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(
      await readApiErrorMessage(response, `更新顾问失败：${response.status}`),
    );
  }

  return (await response.json()) as PersonaDetail;
}

export async function rebuildPersona(
  slug: string,
): Promise<AdvisorBuildCreateResponse> {
  const response = await fetch(`${getApiBaseUrl()}/api/personas/${slug}/rebuild`, {
    method: "POST",
  });

  if (!response.ok) {
    throw new Error(
      await readApiErrorMessage(response, `重建顾问失败：${response.status}`),
    );
  }

  return (await response.json()) as AdvisorBuildCreateResponse;
}

export async function deletePersona(slug: string): Promise<PersonaDetail> {
  const response = await fetch(`${getApiBaseUrl()}/api/personas/${slug}`, {
    method: "DELETE",
  });

  if (!response.ok) {
    throw new Error(
      await readApiErrorMessage(response, `删除顾问失败：${response.status}`),
    );
  }

  return (await response.json()) as PersonaDetail;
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
