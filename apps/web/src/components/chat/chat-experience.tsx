"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";

import {
  requestAdvisorAnswer,
  requestFollowUpSuggestions,
  type ChatResponse,
} from "../../lib/api";
import {
  endChatSession,
  readChatSession,
  type StoredChatMessage,
  upsertChatSession,
} from "../../lib/recent-sessions";
import { getAdvisorDisplayName } from "../../lib/advisor-catalog";
import { MarkdownMessage } from "./markdown-message";

type ChatExperienceProps = {
  compareHistorySessionId?: string;
  entrySource: "home" | "persona-detail" | "compare" | "history";
  historySessionId?: string;
  initialPersonaName: string;
  initialPersonaSlug: string;
  initialPersonaSummary?: string;
  initialQuestion?: string;
  routeConfidence?: number;
  routeReason?: string;
  secondaryReturnHref?: string;
  secondaryReturnLabel?: string;
  selectionMode: "manual" | "matched" | "history" | "compare-handoff";
  title: string;
};

type ChatMessage = {
  id: string;
  role: "user" | "advisor" | "system";
  text: string;
  displayText?: string;
  isStreaming?: boolean;
  kind?: "handoff" | "suggestion";
  personaSlug?: string;
  personaName?: string;
  previousPersonaSlug?: string;
  previousPersonaName?: string;
};

type PersonaSuggestion = {
  targetSlug: string;
  targetName: string;
  reason: string;
};

const DEFAULT_FOLLOW_UP_HINTS = [
  "我该先从哪里讲起？",
  "你先帮我把问题拆开看看。",
] as const;

const KNOWN_ADVISOR_SLUGS = [
  "steve-jobs",
  "naval",
  "paul-graham",
  "andrej-karpathy",
  "zhangxuefeng",
  "taleb",
  "mrbeast",
  "zhang-yiming",
  "munger",
  "feynman",
  "ilya-sutskever",
  "elon-musk",
  "sun-yuchen",
  "trump",
  "x-mastery-mentor",
] as const;

const PENDING_MESSAGE_BUILDERS = [
  (topic: string, personaName: string) => `${personaName} 正在先抓重点，先从「${topic}」这个点想一想。`,
  (topic: string, personaName: string) => `${personaName} 在整理思路，准备先回应「${topic}」这部分。`,
  (topic: string) => `先把「${topic}」拆开看一下，马上接着和你聊。`,
] as const;

function shouldSkipTypewriter() {
  return typeof navigator !== "undefined" && navigator.userAgent.includes("jsdom");
}

function normalizeAdvisorAnswer(text: string) {
  return text
    .replace(/\r\n/g, "\n")
    .replace(/[ \t]+\n/g, "\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

function buildShortAdvisorName(personaName: string) {
  return personaName
    .split("（")[0]
    .split(" (")[0]
    .trim();
}

function escapeRegExp(value: string) {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function sanitizePersonaSuggestionReason(reason: string) {
  let nextReason = reason.trim();

  for (const slug of KNOWN_ADVISOR_SLUGS) {
    nextReason = nextReason.replace(
      new RegExp(`(^|[^A-Za-z0-9_-])${escapeRegExp(slug)}(?=$|[^A-Za-z0-9_-])`, "g"),
      `$1${getAdvisorDisplayName(slug, slug)}`,
    );
  }

  return nextReason
    .replace(/retrieval[_ -]?score/gi, "匹配度")
    .replace(/semantic[_ -]?score/gi, "语义匹配度")
    .replace(/route[_ -]?score/gi, "匹配度")
    .replace(/\s+/g, " ")
    .replace(/，\s*/g, "，")
    .replace(/；\s*/g, "；")
    .replace(/。\s*/g, "。")
    .trim();
}

function summarizeQuestion(question: string) {
  const normalized = question.replace(/[\r\n]+/g, " ").replace(/\s+/g, " ").trim();
  const compact = normalized.replace(/[。！？!?]$/g, "");
  if (!compact) {
    return "这个问题";
  }

  return compact.length > 14 ? `${compact.slice(0, 14)}…` : compact;
}

function buildPendingMessage(question: string, personaName: string, requestId: number) {
  const topic = summarizeQuestion(question);
  const shortName = buildShortAdvisorName(personaName);
  const builder =
    PENDING_MESSAGE_BUILDERS[(requestId - 1) % PENDING_MESSAGE_BUILDERS.length] ??
    PENDING_MESSAGE_BUILDERS[0];

  return builder(topic, shortName);
}

function buildFollowUpHints(question: string) {
  const topic = summarizeQuestion(question);
  if (topic === "这个问题") {
    return DEFAULT_FOLLOW_UP_HINTS;
  }

  return [
    `围绕「${topic}」，下一步最小动作是什么？`,
    `这个问题里，最需要先验证的假设是什么？`,
  ];
}

function buildAdvisorMonogram(personaName: string) {
  const shortName = buildShortAdvisorName(personaName);
  const chineseMatch = shortName.match(/[\u4e00-\u9fa5]/g);
  if (chineseMatch?.length) {
    return chineseMatch.slice(0, 2).join("");
  }

  const letters = shortName
    .split(/\s+/)
    .map((part) => part[0])
    .filter(Boolean)
    .slice(0, 2)
    .join("")
    .toUpperCase();

  return letters || shortName.slice(0, 2).toUpperCase();
}

function buildAdvisorDisplayName(slug: string, fallbackName: string) {
  return getAdvisorDisplayName(slug, fallbackName);
}

function buildCompareHandoffMessages(
  compareSessionId: string,
  targetPersonaSlug: string,
  targetPersonaName: string,
): ChatMessage[] {
  const session = readChatSession(compareSessionId);
  if (!session || session.mode !== "compare") {
    return [];
  }

  const nextMessages: ChatMessage[] = [];
  let currentQuestion: StoredChatMessage | null = null;
  let currentQuestionAdded = false;

  for (const message of session.messages) {
    if (message.role === "user") {
      currentQuestion = message;
      currentQuestionAdded = false;
      continue;
    }

    if (message.role !== "advisor" || message.personaSlug !== targetPersonaSlug) {
      continue;
    }

    if (currentQuestion && !currentQuestionAdded) {
      nextMessages.push({
        id: `compare-handoff-user-${nextMessages.length + 1}`,
        role: "user",
        text: currentQuestion.text,
      });
      currentQuestionAdded = true;
    }

    nextMessages.push({
      id: `compare-handoff-advisor-${nextMessages.length + 1}`,
      role: "advisor",
      text: message.text,
      displayText: message.text,
      isStreaming: false,
      personaSlug: targetPersonaSlug,
      personaName: message.personaName ?? targetPersonaName,
    });
  }

  return nextMessages;
}

export function ChatExperience({
  compareHistorySessionId,
  entrySource,
  historySessionId,
  initialPersonaName,
  initialPersonaSlug,
  initialPersonaSummary = "",
  initialQuestion = "",
  routeConfidence,
  routeReason,
  secondaryReturnHref,
  secondaryReturnLabel,
  selectionMode,
  title,
}: ChatExperienceProps) {
  const router = useRouter();
  const shouldAnimate = useMemo(() => !shouldSkipTypewriter(), []);
  const initialAutoSendDoneRef = useRef(false);
  const activeRequestIdRef = useRef(0);
  const followUpRequestIdRef = useRef(0);
  const isConversationClosedRef = useRef(false);
  const sessionIdRef = useRef<string | undefined>(historySessionId);
  const initialPersonaRef = useRef({
    slug: initialPersonaSlug,
    name: initialPersonaName,
  });
  const [question, setQuestion] = useState("");
  const [sessionId, setSessionId] = useState<string | undefined>(historySessionId);
  const [routeMode, setRouteMode] = useState<"locked" | "adaptive">(
    selectionMode === "manual" ? "locked" : "adaptive",
  );
  const [personaSlug, setPersonaSlug] = useState(initialPersonaSlug);
  const [personaName, setPersonaName] = useState(initialPersonaName);
  const [isEnded, setIsEnded] = useState(false);
  const [switchCount, setSwitchCount] = useState(0);
  const [pendingMessage, setPendingMessage] = useState("");
  const [personaSuggestion, setPersonaSuggestion] = useState<PersonaSuggestion | null>(null);
  const [followUpHints, setFollowUpHints] = useState<readonly string[]>(() =>
    buildFollowUpHints(initialQuestion),
  );
  const [messages, setMessages] = useState<ChatMessage[]>(() => {
    if (historySessionId) {
      return [];
    }

    const firstQuestion = initialQuestion.trim();

    if (!firstQuestion) {
      return [];
    }

    return [
      {
        id: "user-initial",
        role: "user",
        text: firstQuestion,
      },
    ];
  });
  const [errorMessage, setErrorMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const messageEndRef = useRef<HTMLDivElement | null>(null);
  const advisorLabel = useMemo(() => buildShortAdvisorName(personaName), [personaName]);
  const advisorMonogram = useMemo(() => buildAdvisorMonogram(personaName), [personaName]);
  const readablePersonaSuggestionReason = useMemo(
    () =>
      personaSuggestion ? sanitizePersonaSuggestionReason(personaSuggestion.reason) : "",
    [personaSuggestion],
  );
  const latestUserQuestion = useMemo(() => {
    for (let index = messages.length - 1; index >= 0; index -= 1) {
      if (messages[index]?.role === "user") {
        return messages[index].text;
      }
    }
    return initialQuestion;
  }, [initialQuestion, messages]);
  const localFollowUpHints = useMemo(
    () => buildFollowUpHints(latestUserQuestion),
    [latestUserQuestion],
  );
  const advisorSelectionText =
    selectionMode === "compare-handoff"
      ? "从多顾问咨询转来"
      : entrySource === "persona-detail"
      ? "从顾问详情进入"
      : selectionMode === "matched"
      ? "已根据你的问题匹配顾问"
      : selectionMode === "history"
        ? "继续上次对话的顾问"
        : "当前顾问";
  const advisorIntroText =
    selectionMode === "compare-handoff"
      ? "这里保留了这位顾问在多顾问咨询里的回答。你可以直接输入新的追问。"
      : entrySource === "persona-detail"
      ? "你正在和这位顾问单聊。这里不会自动代入旧问题，直接输入这次想聊的新问题就行。"
      : selectionMode === "matched"
      ? "你没有手动挑顾问，我已经先按问题方向替你匹配好了。"
      : selectionMode === "history"
        ? "这是你上次聊到一半的那位顾问，可以直接接着往下说。"
        : "如果你想换一个视角，随时可以回首页重新选择顾问。";

  useEffect(() => {
    sessionIdRef.current = sessionId;
  }, [sessionId]);

  useEffect(() => {
    setFollowUpHints(localFollowUpHints);
    const trimmedQuestion = latestUserQuestion.trim();
    if (!trimmedQuestion) {
      return;
    }

    const requestId = followUpRequestIdRef.current + 1;
    followUpRequestIdRef.current = requestId;
    void (async () => {
      const suggestions = await requestFollowUpSuggestions({
        question: trimmedQuestion,
        advisorName: personaName,
        advisorSummary: initialPersonaSummary,
        messages: messages.slice(-6).map((message) => ({
          role: message.role,
          text: message.text,
          personaSlug: message.personaSlug,
          personaName: message.personaName,
        })),
      });
      if (followUpRequestIdRef.current !== requestId || !suggestions.length) {
        return;
      }
      setFollowUpHints(suggestions);
    })();
  }, [
    initialPersonaSummary,
    latestUserQuestion,
    localFollowUpHints,
    personaName,
  ]);

  useEffect(() => {
    if (!historySessionId) {
      return;
    }

    const session = readChatSession(historySessionId);
    if (!session) {
      return;
    }

    setSessionId(session.id);
    sessionIdRef.current = session.id;
    setRouteMode(session.routeMode ?? (selectionMode === "manual" ? "locked" : "adaptive"));
    setPersonaSlug(session.personaSlug);
    setPersonaName(session.personaName);
    initialPersonaRef.current = {
      slug: session.initialPersonaSlug ?? session.personaSlug,
      name: session.initialPersonaName ?? session.personaName,
    };
    setSwitchCount(session.switchCount ?? 0);
    setIsEnded(Boolean(session.endedAt));
    isConversationClosedRef.current = Boolean(session.endedAt);
    setPersonaSuggestion(null);
    setMessages(
      session.messages.map((message) => ({
        ...message,
        displayText: message.text,
        isStreaming: false,
      })),
    );
  }, [historySessionId]);

  useEffect(() => {
    if (!compareHistorySessionId || historySessionId) {
      return;
    }

    const handoffMessages = buildCompareHandoffMessages(
      compareHistorySessionId,
      initialPersonaSlug,
      initialPersonaName,
    );
    setMessages(handoffMessages);
    setQuestion("");
    setPersonaSuggestion(null);
    setSessionId(undefined);
    sessionIdRef.current = undefined;
    setRouteMode("locked");
    setPersonaSlug(initialPersonaSlug);
    setPersonaName(initialPersonaName);
    initialPersonaRef.current = {
      slug: initialPersonaSlug,
      name: initialPersonaName,
    };
    setSwitchCount(0);
    setIsEnded(false);
    isConversationClosedRef.current = false;
  }, [
    compareHistorySessionId,
    historySessionId,
    initialPersonaName,
    initialPersonaSlug,
  ]);

  function persistSession(
    nextMessages: ChatMessage[],
    nextQuestion: string,
    nextPersonaSlug: string,
    nextPersonaName: string,
    nextSwitchCount: number,
  ) {
    const storedMessages: StoredChatMessage[] = nextMessages.map((message) => ({
      id: message.id,
      role: message.role,
      text: message.text,
      model: undefined,
      kind: message.kind,
      personaSlug: message.personaSlug,
      personaName: message.personaName,
      previousPersonaSlug: message.previousPersonaSlug,
      previousPersonaName: message.previousPersonaName,
    }));
    const nextSessionId = upsertChatSession({
      sessionId: sessionIdRef.current,
      routeMode,
      personaSlug: nextPersonaSlug,
      personaName: nextPersonaName,
      initialPersonaSlug: initialPersonaRef.current.slug,
      initialPersonaName: initialPersonaRef.current.name,
      switchCount: nextSwitchCount,
      question: nextQuestion,
      title: initialQuestion.trim() || nextQuestion,
      messages: storedMessages,
    });
    setSessionId(nextSessionId);
    sessionIdRef.current = nextSessionId;
  }

  function acceptPersonaSuggestion() {
    if (!personaSuggestion) {
      return;
    }

    const previousPersonaSlug = personaSlug;
    const previousPersonaName = buildAdvisorDisplayName(personaSlug, personaName);
    const nextPersonaSlug = personaSuggestion.targetSlug;
    const nextPersonaName = buildAdvisorDisplayName(
      personaSuggestion.targetSlug,
      personaSuggestion.targetName,
    );
    const systemMessage: ChatMessage = {
      id: `system-transfer-${Date.now()}`,
      role: "system",
      kind: "handoff",
      text: `已切换到 ${nextPersonaName}，后面由 TA 接着和你聊。`,
      personaSlug: nextPersonaSlug,
      personaName: nextPersonaName,
      previousPersonaSlug,
      previousPersonaName,
    };

    setMessages((currentMessages) => {
      const nextMessages = [...currentMessages, systemMessage];
      persistSession(
        nextMessages,
        initialQuestion.trim() || question.trim() || "继续对话",
        nextPersonaSlug,
        nextPersonaName,
        switchCount,
      );
      return nextMessages;
    });
    setPersonaSlug(nextPersonaSlug);
    setPersonaName(nextPersonaName);
    setPersonaSuggestion(null);
  }

  function revertPersonaSwitch(message: ChatMessage) {
    if (!message.previousPersonaSlug || !message.previousPersonaName) {
      return;
    }

    const nextPersonaSlug = message.previousPersonaSlug;
    const nextPersonaName = buildAdvisorDisplayName(
      message.previousPersonaSlug,
      message.previousPersonaName,
    );
    const systemMessage: ChatMessage = {
      id: `system-revert-${Date.now()}`,
      role: "system",
      kind: "handoff",
      text: `已切回 ${nextPersonaName}，继续由原顾问陪你聊。`,
      personaSlug: nextPersonaSlug,
      personaName: nextPersonaName,
    };

    setMessages((currentMessages) => {
      const nextMessages = [...currentMessages, systemMessage];
      persistSession(
        nextMessages,
        initialQuestion.trim() || question.trim() || "继续对话",
        nextPersonaSlug,
        nextPersonaName,
        switchCount,
      );
      return nextMessages;
    });
    setPersonaSlug(nextPersonaSlug);
    setPersonaName(nextPersonaName);
    setPersonaSuggestion(null);
  }

  function dismissPersonaSuggestion() {
    setPersonaSuggestion(null);
  }

  function appendAdvisorMessage(result: ChatResponse, nextQuestion: string) {
    const normalizedAnswer = normalizeAdvisorAnswer(result.answer);
    const nextPersonaSlug = result.activePersonaSlug || personaSlug;
    const nextPersonaName = result.activePersonaName || personaName;
    const didSwitch = result.personaSwitched && nextPersonaSlug !== personaSlug;
    const nextSwitchCount = didSwitch ? switchCount + 1 : switchCount;
    const nextSuggestion =
      result.suggestedPersonaSlug && result.suggestedPersonaName && result.suggestionReason
        ? {
            targetSlug: result.suggestedPersonaSlug,
            targetName: result.suggestedPersonaName,
            reason: result.suggestionReason,
          }
        : null;

    setMessages((currentMessages) => {
      const baseMessages =
        currentMessages.at(-1)?.role === "user" &&
        currentMessages.at(-1)?.text.trim() === nextQuestion.trim()
          ? currentMessages
          : [
              ...currentMessages,
              {
                id: `user-${currentMessages.length + 1}`,
                role: "user" as const,
                text: nextQuestion,
              },
            ];

      const handoffMessages = didSwitch
        ? [
            {
              id: `system-${baseMessages.length + 1}`,
              role: "system" as const,
              kind: "handoff" as const,
              text:
                result.switchReason ??
                `这个问题更适合由 ${nextPersonaName} 接着回答，我帮你切过去。`,
            },
          ]
        : [];

      const finalMessages: ChatMessage[] = [
        ...baseMessages,
        ...handoffMessages,
        {
          id: `advisor-${baseMessages.length + handoffMessages.length + 1}`,
          role: "advisor",
          text: normalizedAnswer,
          displayText: shouldAnimate ? "" : normalizedAnswer,
          isStreaming: shouldAnimate,
          personaSlug: nextPersonaSlug,
          personaName: nextPersonaName,
        },
      ];

      persistSession(finalMessages, nextQuestion, nextPersonaSlug, nextPersonaName, nextSwitchCount);
      return finalMessages;
    });
    if (didSwitch) {
      setPersonaSlug(nextPersonaSlug);
      setPersonaName(nextPersonaName);
      setSwitchCount(nextSwitchCount);
    }
    setPersonaSuggestion(nextSuggestion);
    setPendingMessage("");
  }

  useEffect(() => {
    const activeStreamingMessage = messages.find(
      (message) => message.role === "advisor" && message.isStreaming,
    );
    if (!activeStreamingMessage) {
      return;
    }

    const targetText = activeStreamingMessage.text;
    const currentText = activeStreamingMessage.displayText ?? "";
    if (currentText.length >= targetText.length) {
      setMessages((currentMessages) =>
        currentMessages.map((message) =>
          message.id === activeStreamingMessage.id
            ? {
                ...message,
                displayText: targetText,
                isStreaming: false,
              }
            : message,
        ),
      );
      return;
    }

    const remainingLength = targetText.length - currentText.length;
    const nextStep = Math.min(
      currentText.length + (remainingLength > 80 ? 8 : remainingLength > 36 ? 4 : 2),
      targetText.length,
    );
    const timeoutId = window.setTimeout(() => {
      setMessages((currentMessages) =>
        currentMessages.map((message) =>
          message.id === activeStreamingMessage.id
            ? {
                ...message,
                displayText: targetText.slice(0, nextStep),
                isStreaming: nextStep < targetText.length,
              }
            : message,
        ),
      );
    }, 18);

    return () => window.clearTimeout(timeoutId);
  }, [messages]);

  useEffect(() => {
    if (typeof messageEndRef.current?.scrollIntoView === "function") {
      messageEndRef.current.scrollIntoView({
        behavior: shouldAnimate ? "smooth" : "auto",
        block: "end",
      });
    }
  }, [messages, isSubmitting, shouldAnimate]);

  function handleSend(nextQuestion: string) {
    if (!nextQuestion || isEnded || isSubmitting) {
      return;
    }

    setErrorMessage("");
    setPersonaSuggestion(null);
    isConversationClosedRef.current = false;
    const requestId = activeRequestIdRef.current + 1;
    activeRequestIdRef.current = requestId;
    setIsSubmitting(true);
    setPendingMessage(buildPendingMessage(nextQuestion, personaName, requestId));
    setQuestion("");

    void (async () => {
      try {
        const result = await requestAdvisorAnswer({
          mode: "single_persona",
          question: nextQuestion,
          personaSlugs: [personaSlug],
          sessionContext: {
            routeMode,
            currentPersonaSlug: personaSlug,
            initialPersonaSlug: initialPersonaRef.current.slug,
            switchCount,
            messages: messages.slice(-6).map((message) => ({
              role: message.role,
              text: message.text,
              personaSlug: message.personaSlug,
              personaName: message.personaName,
            })),
          },
        });
        if (
          isConversationClosedRef.current ||
          activeRequestIdRef.current !== requestId
        ) {
          return;
        }
        appendAdvisorMessage(result, nextQuestion);
      } catch {
        if (
          isConversationClosedRef.current ||
          activeRequestIdRef.current !== requestId
        ) {
          return;
        }
        setPendingMessage("");
        setQuestion(nextQuestion);
        setErrorMessage("这次回复没有成功，你可以再试一次。");
      } finally {
        if (activeRequestIdRef.current === requestId) {
          setIsSubmitting(false);
        }
      }
    })();
  }

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    handleSend(question.trim());
  }

  useEffect(() => {
    if (compareHistorySessionId || historySessionId || initialAutoSendDoneRef.current) {
      return;
    }

    const trimmedInitialQuestion = initialQuestion.trim();
    if (!trimmedInitialQuestion) {
      return;
    }

    initialAutoSendDoneRef.current = true;
    handleSend(trimmedInitialQuestion);
  }, [compareHistorySessionId, historySessionId, initialQuestion]);

  function handleEndConversation() {
    isConversationClosedRef.current = true;
    activeRequestIdRef.current += 1;
    if (sessionId) {
      endChatSession(sessionId);
    }
    setIsEnded(true);
    router.push("/");
  }

  return (
    <section className="chat-page" aria-label="顾问对话空间">
      <header className="chat-header">
        <div className="chat-header-copy">
          <p className="eyebrow">正在陪你思考</p>
          <h2 className="page-hero-title chat-page-title">
            <span className="page-hero-title-top">这件事</span>
            <span className="page-hero-title-bottom">{title}</span>
          </h2>
          <div className="chat-advisor-banner" aria-label="当前顾问信息">
            <div className="chat-advisor-banner-head">
              <span className="chat-avatar advisor" aria-hidden="true">
                {advisorMonogram}
              </span>
              <div className="chat-advisor-banner-copy">
                <p className="chat-advisor-kicker">{advisorSelectionText}</p>
                <strong>{personaName}</strong>
              </div>
            </div>
            <p>{initialPersonaSummary || advisorIntroText}</p>
          </div>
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
        </div>
        <div className="chat-header-actions">
          {secondaryReturnHref && secondaryReturnLabel ? (
            <a href={secondaryReturnHref}>{secondaryReturnLabel}</a>
          ) : null}
          <a href="/">返回首页</a>
          <button type="button" onClick={handleEndConversation}>
            结束对话
          </button>
        </div>
      </header>

      <div className="message-stack">
        {!messages.length && !isSubmitting ? (
          <article className="chat-intro-card" aria-label="对话开始提示">
            <p className="chat-advisor-kicker">可以这样开始</p>
            <p>{advisorIntroText}</p>
          </article>
        ) : null}

        {messages.map((message) => {
          const isHandoffMessage = message.role === "system" && message.kind === "handoff";

          return (
          <article
            key={message.id}
            className={`message-bubble ${message.role}${isHandoffMessage ? " handoff" : ""}`}
            data-chat-answer={message.role === "advisor" ? "true" : undefined}
          >
            {message.role === "system" ? (
              <div className="message-system-copy">
                {isHandoffMessage ? (
                  <p className="handoff-kicker">
                    {message.text.startsWith("已切回") ? "已回到原顾问" : "顾问已切换"}
                  </p>
                ) : null}
                <p className={isHandoffMessage ? "handoff-text" : undefined}>{message.text}</p>
                {message.kind === "handoff" && message.previousPersonaName ? (
                  <div className="message-system-actions">
                    <button type="button" onClick={() => revertPersonaSwitch(message)}>
                      切回 {message.previousPersonaName}
                    </button>
                  </div>
                ) : null}
              </div>
            ) : (
              <>
            <div className="message-meta">
              {message.role === "advisor" ? (
                <span className="chat-avatar advisor" aria-hidden="true">
                  {buildAdvisorMonogram(message.personaName ?? personaName)}
                </span>
              ) : null}
              <span>{message.role === "user" ? "你" : buildShortAdvisorName(message.personaName ?? personaName)}</span>
            </div>
            <div className="message-rich-text">
              <MarkdownMessage text={message.displayText ?? message.text} />
              {message.role === "advisor" && message.isStreaming ? (
                <span className="streaming-cursor" aria-hidden="true" />
              ) : null}
            </div>
              </>
            )}
          </article>
          );
        })}

        {isSubmitting ? (
          <article className="message-bubble advisor pending" aria-live="polite">
            <div className="message-meta">
              <span className="chat-avatar advisor" aria-hidden="true">
                {advisorMonogram}
              </span>
              <span>{advisorLabel}</span>
            </div>
            <div className="message-rich-text">
              <p>{pendingMessage || "我先整理一下思路，你可以继续补充背景。"}</p>
            </div>
            <div className="typing-dots" aria-hidden="true">
              <span />
              <span />
              <span />
            </div>
          </article>
        ) : null}

        {personaSuggestion ? (
          <article className="message-bubble system suggestion" aria-live="polite">
            <div className="advisor-switch-card">
              <p className="advisor-switch-eyebrow">建议切换顾问</p>
              <div className="advisor-switch-route" aria-label="顾问切换路径">
                <p>当前顾问：{personaName}</p>
                <p>推荐顾问：{personaSuggestion.targetName}</p>
              </div>
              <p className="advisor-switch-reason">{readablePersonaSuggestionReason}</p>
            </div>
            <div className="message-system-actions">
              <button type="button" onClick={acceptPersonaSuggestion}>
                切换到 {personaSuggestion.targetName}
              </button>
              <button className="ghost" type="button" onClick={dismissPersonaSuggestion}>
                先不切
              </button>
            </div>
          </article>
        ) : null}
        <div ref={messageEndRef} />
      </div>

      <div className="follow-up-hints">
        {followUpHints.map((hint) => (
          <button key={hint} type="button" onClick={() => setQuestion(hint)}>
            {hint}
          </button>
        ))}
      </div>

      {isEnded ? (
        <p className="chat-ended-note">这段对话已经结束。你可以返回首页，重新开始一个新问题。</p>
      ) : null}

      {errorMessage ? <p role="alert">{errorMessage}</p> : null}

      <form aria-label="继续对话表单" onSubmit={handleSubmit}>
        <div className="chat-composer-shell">
          <input
            aria-label="继续说说你的情况"
            disabled={isEnded}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="继续说你的想法，或者补充一点背景"
            type="text"
            value={question}
          />
          <button disabled={isSubmitting || isEnded} type="submit">
            {isSubmitting ? "发送中" : "发送"}
          </button>
        </div>
      </form>
    </section>
  );
}
