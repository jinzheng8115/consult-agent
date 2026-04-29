export type ChatMode = "single_persona" | "multi_persona";

export type ChatPayload = {
  mode: ChatMode;
  question: string;
  personaSlugs: string[];
};

export type PersonaSummary = {
  name: string;
  slug: string;
  summary: string;
};

export type PersonaDetail = PersonaSummary & {
  skill_name: string;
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
};

export const FALLBACK_PERSONAS: PersonaSummary[] = [
  {
    name: "Steve Jobs",
    slug: "steve-jobs",
    summary: "Use Jobs' lens to sharpen product taste and strategic focus.",
  },
  {
    name: "Naval Ravikant",
    slug: "naval",
    summary: "Leverage-first thinking for wealth, clarity, and long-term decisions.",
  },
  {
    name: "Paul Graham",
    slug: "paul-graham",
    summary: "Startup pattern recognition and builder-first advice.",
  },
];

export const FALLBACK_SESSIONS: SessionSummary[] = [
  {
    id: "sess_1",
    title: "OpenAI vs Anthropic",
    updatedAt: "2026-04-29T00:00:00Z",
  },
];

function getApiBaseUrl() {
  return process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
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

export function buildChatPayload(payload: ChatPayload): ChatPayload {
  return payload;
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
  } catch {
    // Fall through to the local fallback.
  }

  return {
    classification: "framework",
    usedRetrieval: false,
    answer: `Fallback response for ${payload.personaSlugs.join(", ")}: ${payload.question}`,
    retrieval: null,
    model: "fallback-web-client",
    usage: {
      promptTokens: 0,
      completionTokens: 0,
      totalTokens: 0,
    },
  };
}

export async function compareAdvisorAnswers(
  question: string,
  personaSlugs: string[],
): Promise<
  {
    id: string;
    personaSlug: string;
    displayName: string;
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
      const displayName =
        personas.find((item) => item.slug === personaSlug)?.name ?? personaSlug;
      return {
        id: `cmp-${personaSlug}-${index + 1}`,
        personaSlug,
        displayName,
        message: result.answer,
      };
    }),
  );

  return answers;
}
