"use client";

import React, { useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";

import { type PersonaSummary, compareAdvisorAnswers } from "../../lib/api";
import { getAdvisorDisplayName, getAdvisorSummary } from "../../lib/advisor-catalog";
import { chooseBestComparePersonas } from "../../lib/persona-selection";
import {
  endChatSession,
  readChatHistory,
  readChatSession,
  upsertChatSession,
  type StoredChatMessage,
} from "../../lib/recent-sessions";
import { CompareShell } from "./compare-shell";
import { type CompareMessageItem } from "./message-card";

type CompareRound = {
  id: string;
  items: CompareMessageItem[];
  question: string;
};

type CompareExperienceProps = {
  historySessionId?: string;
  initialItems: CompareMessageItem[];
  personas: PersonaSummary[];
  initialQuestion: string;
  personaSlugs: string[];
  routeConfidence?: number;
  routeReason?: string;
};

const EMPTY_COMPARE_ITEMS: CompareMessageItem[] = [];

function shouldSkipAnimation() {
  return typeof navigator !== "undefined" && navigator.userAgent.includes("jsdom");
}

function normalizeSessionTitle(title: string) {
  return title.trim().replace(/\s+/g, " ").slice(0, 36);
}

function scopeCompareItemIds(items: CompareMessageItem[], roundId: string) {
  return items.map((item) => ({
    ...item,
    id: item.id.startsWith(`${roundId}-`) ? item.id : `${roundId}-${item.id}`,
  }));
}

function findReusableCompareSessionId(
  title: string,
  personaSlugs: string[],
) {
  const normalizedTitle = normalizeSessionTitle(title);
  return (
    readChatHistory().find((item) => {
      if (item.mode !== "compare" || item.endedAt || item.title !== normalizedTitle) {
        return false;
      }

      const storedSlugs = item.comparePersonaSlugs ?? [];
      return (
        storedSlugs.length === personaSlugs.length &&
        storedSlugs.every((slug, index) => slug === personaSlugs[index])
      );
    })?.id ?? undefined
  );
}

export function CompareExperience({
  historySessionId,
  initialItems,
  personas,
  initialQuestion,
  personaSlugs,
  routeConfidence,
  routeReason,
}: CompareExperienceProps) {
  const router = useRouter();
  const shouldAnimateRef = useRef(!shouldSkipAnimation());
  const [rounds, setRounds] = useState<CompareRound[]>(
    initialItems.length && initialQuestion.trim()
      ? [{
          id: "round-1",
          items: scopeCompareItemIds(initialItems, "round-1"),
          question: initialQuestion,
        }]
      : [],
  );
  const [activePersonaSlugs, setActivePersonaSlugs] = useState(personaSlugs);
  const [draftQuestion, setDraftQuestion] = useState("");
  const [isEnded, setIsEnded] = useState(false);
  const [sessionId, setSessionId] = useState<string | undefined>(historySessionId);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isPending, setIsPending] = useState(false);
  const [pendingQuestion, setPendingQuestion] = useState("");
  const [visibleCount, setVisibleCount] = useState(
    shouldAnimateRef.current ? 0 : initialItems.length,
  );
  const [streamingTextById, setStreamingTextById] = useState<Record<string, string>>(() =>
    Object.fromEntries(
      scopeCompareItemIds(initialItems, "round-1").map((item) => [item.id, item.message]),
    ),
  );
  const latestRequestIdRef = useRef(0);
  const sessionIdRef = useRef<string | undefined>(historySessionId);
  const initialPersistedRef = useRef(false);
  const latestRound = rounds.at(-1) ?? null;
  const latestQuestion = latestRound?.question ?? initialQuestion;
  const hasStarted = rounds.length > 0;
  const advisors = useMemo(
    () =>
      activePersonaSlugs.map((slug) => {
        const persona = personas.find((item) => item.slug === slug);
        return {
          slug,
          displayName: getAdvisorDisplayName(slug, persona?.name ?? slug),
          summary: getAdvisorSummary(
            slug,
            persona?.summary ?? "适合帮你从一个新的角度把问题想清楚。",
          ),
        };
      }),
    [activePersonaSlugs, personas],
  );
  const recommendedAdvisor = advisors[0] ?? null;
  const compareSummary = useMemo(() => {
    if (!advisors.length) {
      return "我先请了几位更贴近这个问题的顾问，一起给你不同角度的判断。";
    }

    const [leadAdvisor, ...otherAdvisors] = advisors;
    if (!otherAdvisors.length) {
      return `这次先由 ${leadAdvisor.displayName} 主答，帮你先抓主线。`;
    }

    const companionNames = otherAdvisors.map((advisor) => advisor.displayName).join("、");
    return `这次先由 ${leadAdvisor.displayName} 抓主线，再请 ${companionNames} 从互补角度补充。`;
  }, [advisors]);
  const latestItems = latestRound?.items ?? EMPTY_COMPARE_ITEMS;
  const visibleItems = useMemo(
    () =>
      latestItems.slice(0, visibleCount).map((item) => ({
        ...item,
        message: streamingTextById[item.id] ?? (shouldAnimateRef.current ? "" : item.message),
      })),
    [latestItems, streamingTextById, visibleCount],
  );
  const activeStreamingItem =
    latestItems
      .slice(0, visibleCount)
      .find((item) => (streamingTextById[item.id] ?? "").length < item.message.length) ?? null;
  const isRevealComplete =
    visibleCount >= latestItems.length &&
    latestItems.every((item) => (streamingTextById[item.id] ?? item.message) === item.message);
  const renderedRounds = useMemo(() => {
    if (!latestRound) {
      return [];
    }

    return rounds.map((round) =>
      round.id === latestRound.id
        ? {
            ...round,
            items: visibleItems,
          }
        : round,
    );
  }, [latestRound, rounds, visibleItems]);

  function buildErrorMessage(error: unknown) {
    if (error instanceof Error) {
      if (
        error.message.includes("before reaching the backend") ||
        error.message.includes("Failed to fetch")
      ) {
        return "后端接口还没有启动，请先运行 pnpm run run:v1。";
      }

      if (error.message.includes("502") || error.message.includes("LLM provider request failed")) {
        return "顾问请求已经到达后端，但模型调用失败了，请检查 .env 里的 LLM 配置。";
      }
    }

    return "这次咨询没有成功，你可以再试一次。";
  }

  function persistCompareSession(
    nextRounds: CompareRound[],
    nextPersonaSlugs: string[],
  ) {
    if (!nextRounds.length) {
      return;
    }

    const latestRoundForPersist = nextRounds.at(-1);
    const leadAdvisor = latestRoundForPersist?.items[0];
    if (!leadAdvisor) {
      return;
    }
    const storedMessages: StoredChatMessage[] = nextRounds.flatMap((round, roundIndex) => [
      {
        id: `compare-user-${roundIndex + 1}`,
        role: "user",
        text: round.question,
      },
      ...round.items.map((item) => ({
        id: item.id,
        role: "advisor" as const,
        text: item.message,
        personaSlug: item.personaSlug,
        personaName: item.displayName,
      })),
    ]);

    const initialQuestionTitle = nextRounds[0]?.question ?? initialQuestion.trim();
    const nextSessionId = upsertChatSession({
      sessionId:
        sessionIdRef.current ??
        findReusableCompareSessionId(initialQuestionTitle, nextPersonaSlugs),
      mode: "compare",
      routeMode: "adaptive",
      personaSlug: leadAdvisor.personaSlug,
      personaName: leadAdvisor.displayName,
      initialPersonaSlug: leadAdvisor.personaSlug,
      initialPersonaName: leadAdvisor.displayName,
      switchCount: 0,
      comparePersonaSlugs: nextPersonaSlugs,
      question: latestRoundForPersist.question,
      title: initialQuestionTitle,
      messages: storedMessages,
    });

    setSessionId(nextSessionId);
    sessionIdRef.current = nextSessionId;
  }

  function hydrateFromStoredSession(targetSessionId: string) {
    const session = readChatSession(targetSessionId);
    if (!session) {
      return;
    }

    const messagePersonaSlugs = Array.from(
      new Set(
        session.messages
          .map((message) => message.personaSlug)
          .filter((slug): slug is string => Boolean(slug)),
      ),
    );
    const nextPersonaSlugs =
      session.comparePersonaSlugs?.length
        ? session.comparePersonaSlugs
        : messagePersonaSlugs.length
          ? messagePersonaSlugs.slice(0, 3)
          : personas.slice(0, 3).map((persona) => persona.slug);
    const nextRounds: CompareRound[] = [];
    let currentRound: CompareRound | null = null;

    for (const message of session.messages) {
      if (message.role === "user") {
        currentRound = {
          id: `round-${nextRounds.length + 1}`,
          question: message.text,
          items: [],
        };
        nextRounds.push(currentRound);
        continue;
      }

      if (message.role !== "advisor") {
        continue;
      }

      if (!currentRound) {
        currentRound = {
          id: "round-1",
          question: session.title,
          items: [],
        };
        nextRounds.push(currentRound);
      }

      const personaSlug = message.personaSlug ?? nextPersonaSlugs[currentRound.items.length] ?? `advisor-${currentRound.items.length + 1}`;
      const persona = personas.find((item) => item.slug === personaSlug);
      currentRound.items.push({
        id: message.id,
        personaSlug,
        displayName:
          message.personaName ??
          getAdvisorDisplayName(personaSlug, persona?.name ?? personaSlug),
        summary: getAdvisorSummary(
          personaSlug,
          persona?.summary ?? "适合帮你从一个新的角度把问题想清楚。",
        ),
        message: message.text,
      });
      currentRound.items = scopeCompareItemIds(currentRound.items, currentRound.id);
    }

    setSessionId(session.id);
    sessionIdRef.current = session.id;
    setRounds(nextRounds);
    setActivePersonaSlugs(nextPersonaSlugs);
    setDraftQuestion("");
    setIsEnded(Boolean(session.endedAt));
    initialPersistedRef.current = true;
    if (shouldAnimateRef.current) {
      setVisibleCount(0);
      setStreamingTextById({});
    } else {
      const latestHydratedItems = nextRounds.at(-1)?.items ?? [];
      setVisibleCount(latestHydratedItems.length);
      setStreamingTextById(
        Object.fromEntries(latestHydratedItems.map((item) => [item.id, item.message])),
      );
    }
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isPending || isEnded) {
      return;
    }

    const nextQuestion = draftQuestion.trim();
    if (!nextQuestion) {
      setErrorMessage(
        rounds.length
          ? "先写下你想继续追问的问题，我再让几位顾问接着回答。"
          : "先写下你想咨询的问题，我再请几位顾问一起看。",
      );
      return;
    }

    const requestId = latestRequestIdRef.current + 1;
    latestRequestIdRef.current = requestId;
    setErrorMessage(null);
    setIsPending(true);
    setPendingQuestion(nextQuestion);
    setDraftQuestion("");

    try {
      const nextPersonaSlugs = rounds.length && activePersonaSlugs.length
        ? activePersonaSlugs
        : chooseBestComparePersonas(
            nextQuestion,
            personas,
            "steve-jobs",
          );
      const nextItems = await compareAdvisorAnswers(nextQuestion, nextPersonaSlugs);
      if (latestRequestIdRef.current !== requestId) {
        return;
      }

      const nextRoundId = `round-${rounds.length + 1}`;
      const nextRounds = [
        ...rounds,
        {
          id: nextRoundId,
          items: scopeCompareItemIds(nextItems, nextRoundId),
          question: nextQuestion,
        },
      ];
      setRounds(nextRounds);
      setActivePersonaSlugs(nextPersonaSlugs);
      setIsEnded(false);
      persistCompareSession(nextRounds, nextPersonaSlugs);
    } catch (error) {
      if (latestRequestIdRef.current !== requestId) {
        return;
      }

      setErrorMessage(buildErrorMessage(error));
      setDraftQuestion(nextQuestion);
    } finally {
      if (latestRequestIdRef.current === requestId) {
        setIsPending(false);
        setPendingQuestion("");
      }
    }
  }

  React.useEffect(() => {
    sessionIdRef.current = sessionId;
  }, [sessionId]);

  React.useEffect(() => {
    if (!historySessionId) {
      return;
    }

    hydrateFromStoredSession(historySessionId);
  }, [historySessionId, personas]);

  React.useEffect(() => {
    if (historySessionId || initialPersistedRef.current || !initialItems.length || !initialQuestion.trim()) {
      return;
    }

    persistCompareSession(
      [{
        id: "round-1",
        items: scopeCompareItemIds(initialItems, "round-1"),
        question: initialQuestion,
      }],
      personaSlugs,
    );
    initialPersistedRef.current = true;
  }, [historySessionId, initialItems, initialQuestion, personaSlugs]);

  React.useEffect(() => {
    if (!latestItems.length) {
      setVisibleCount(0);
      setStreamingTextById({});
      return;
    }

    if (!shouldAnimateRef.current) {
      setVisibleCount(latestItems.length);
      setStreamingTextById(Object.fromEntries(latestItems.map((item) => [item.id, item.message])));
      return;
    }

    setVisibleCount(0);
    setStreamingTextById({});
  }, [latestItems]);

  React.useEffect(() => {
    if (
      !shouldAnimateRef.current ||
      !latestItems.length ||
      visibleCount >= latestItems.length ||
      activeStreamingItem
    ) {
      return;
    }

    const timeoutId = window.setTimeout(() => {
      setVisibleCount((current) => Math.min(current + 1, latestItems.length));
    }, visibleCount === 0 ? 150 : 260);

    return () => window.clearTimeout(timeoutId);
  }, [activeStreamingItem, latestItems, visibleCount]);

  React.useEffect(() => {
    if (!shouldAnimateRef.current || !activeStreamingItem) {
      return;
    }

    const currentText = streamingTextById[activeStreamingItem.id] ?? "";
    const remainingLength = activeStreamingItem.message.length - currentText.length;
    const nextStep = Math.min(
      currentText.length + (remainingLength > 80 ? 8 : remainingLength > 36 ? 4 : 2),
      activeStreamingItem.message.length,
    );

    const timeoutId = window.setTimeout(() => {
      setStreamingTextById((current) => ({
        ...current,
        [activeStreamingItem.id]: activeStreamingItem.message.slice(0, nextStep),
      }));
    }, 18);

    return () => window.clearTimeout(timeoutId);
  }, [activeStreamingItem, streamingTextById]);

  function handleEndCompare() {
    if (sessionIdRef.current) {
      endChatSession(sessionIdRef.current);
    }
    setIsEnded(true);
    router.push("/");
  }

  return (
    <main className="page-shell compare-page" data-compare-page="true">
      <section aria-label="多顾问咨询" className="hero-card">
        <p className="eyebrow">多顾问咨询</p>
        <h1 className="page-hero-title">
          <span className="page-hero-title-top">把一个问题</span>
          <span className="page-hero-title-bottom">交给几位顾问一起看</span>
        </h1>
        <p className="page-hero-intro">同一个问题，几位顾问会从不同角度回应你。</p>
        {routeReason ? (
          <aside className="route-explanation-card" aria-label="顾问匹配说明">
            <p className="route-explanation-label">顾问匹配</p>
            <p className="route-explanation-reason">{routeReason}</p>
            {typeof routeConfidence === "number" ? (
              <p className="route-explanation-meta">
                匹配信心 {Math.round(routeConfidence * 100)}%
              </p>
            ) : null}
          </aside>
        ) : null}
        <form aria-label="多顾问提问表单" onSubmit={handleSubmit}>
          <input
            aria-label="多顾问问题"
            disabled={isEnded || isPending}
            onChange={(event) => {
              setDraftQuestion(event.target.value);
              if (errorMessage && event.target.value.trim()) {
                setErrorMessage(null);
              }
            }}
            placeholder={hasStarted ? "继续追问这件事，我会让这几位顾问接着回答" : "把你现在最想想清楚的事写下来"}
            type="text"
            value={draftQuestion}
          />
          <button disabled={isPending} type="submit">
            {isPending ? "顾问们正在整理…" : hasStarted ? "继续多顾问咨询" : "开始咨询"}
          </button>
        </form>
        {isPending ? (
          <div className="compare-pending-panel" role="status" aria-live="polite">
            <div>
              <p className="persona-kicker">正在咨询</p>
              <strong>{pendingQuestion || "这个问题"}</strong>
            </div>
            <ol className="compare-pending-steps">
              <li>匹配顾问视角</li>
              <li>整理多位顾问回复</li>
              <li>准备按轮次展示</li>
            </ol>
            <div className="typing-dots" aria-hidden="true">
              <span />
              <span />
              <span />
            </div>
          </div>
        ) : null}
        <div className="compare-header-actions">
          <a href="/">返回首页</a>
          <a href="/history">历史记录</a>
          <button type="button" onClick={handleEndCompare}>
            结束本次咨询
          </button>
        </div>
        {isPending ? <p className="compare-status-note">我已经把问题发给几位顾问，正在按顺序整理他们的看法。</p> : null}
        {rounds.length ? <p className="compare-status-note">你可以继续追问同一个问题链路，不用先选定某一位顾问。</p> : null}
        {isEnded ? <p className="compare-status-note">这次咨询已经结束，你也可以从历史记录里再回来继续看。</p> : null}
        {errorMessage ? <p role="alert">{errorMessage}</p> : null}
      </section>
      {hasStarted ? (
        <CompareShell
          advisors={advisors}
          compareSessionId={sessionId}
          rounds={renderedRounds}
          isRevealComplete={isRevealComplete}
          listLabel="顾问咨询结果"
          recommendedAdvisor={recommendedAdvisor}
          question={latestQuestion}
          summary={compareSummary}
          title={rounds.length > 1 ? "这几位顾问正在持续跟进你的问题" : "先看看这几位顾问会分别怎么回应你"}
        />
      ) : null}
    </main>
  );
}
