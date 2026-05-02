"use client";

import React, { useEffect, useState } from "react";

import {
  CHAT_HISTORY_UPDATED_EVENT,
  clearChatHistory,
  formatSessionDate,
  readChatHistory,
  removeChatSession,
  type ChatHistoryRecord,
} from "../../lib/recent-sessions";

export function HistoryList() {
  const [items, setItems] = useState<ChatHistoryRecord[]>([]);

  function buildAdvisorMeta(item: ChatHistoryRecord) {
    if (item.mode === "compare") {
      return item.comparePersonaSlugs?.length ? `共 ${item.comparePersonaSlugs.length} 位顾问` : "多位顾问参与";
    }

    if (item.switchCount) {
      return `${item.personaName} · 切换过 ${item.switchCount} 次顾问`;
    }

    return item.personaName;
  }

  useEffect(() => {
    function refreshHistory() {
      setItems(readChatHistory());
    }

    refreshHistory();
    window.addEventListener("focus", refreshHistory);
    window.addEventListener("storage", refreshHistory);
    window.addEventListener(CHAT_HISTORY_UPDATED_EVENT, refreshHistory);
    document.addEventListener("visibilitychange", refreshHistory);

    return () => {
      window.removeEventListener("focus", refreshHistory);
      window.removeEventListener("storage", refreshHistory);
      window.removeEventListener(CHAT_HISTORY_UPDATED_EVENT, refreshHistory);
      document.removeEventListener("visibilitychange", refreshHistory);
    };
  }, []);

  function handleDeleteSession(sessionId: string) {
    if (typeof window !== "undefined" && !window.confirm("要删除这条历史记录吗？")) {
      return;
    }

    removeChatSession(sessionId);
    setItems(readChatHistory());
  }

  function handleClearAll() {
    if (typeof window !== "undefined" && !window.confirm("要清空全部历史记录吗？")) {
      return;
    }

    clearChatHistory();
    setItems([]);
  }

  return (
    <main className="page-shell history-page">
      <section className="hero-card history-shell" aria-labelledby="history-title">
        <div className="history-header-row">
          <div className="section-heading">
            <p className="eyebrow">历史记录</p>
            <h1 id="history-title" className="page-hero-title history-page-title">
              <span className="page-hero-title-top">之前聊过的</span>
              <span className="page-hero-title-bottom">都在这里</span>
            </h1>
            <p className="page-hero-intro">这里保留了你和顾问聊过的问题，可以随时回来看，继续聊。</p>
          </div>
          <div className="history-toolbar">
            {items.length ? (
              <button className="history-clear-button" type="button" onClick={handleClearAll}>
                清空记录
              </button>
            ) : null}
            <a className="history-back-link" href="/">
              返回首页
            </a>
          </div>
        </div>

        {items.length ? (
          <ul className="history-list" aria-label="全部历史会话">
            {items.map((item) => (
              <li key={item.id}>
                <div className="history-item-row">
                  <a
                    className="history-item"
                    data-ended={item.endedAt ? "true" : "false"}
                    data-mode={item.mode ?? "chat"}
                    href={item.href}
                  >
                    <div className="history-item-copy">
                      <div className="history-item-badges">
                        <span className="history-item-badge">{item.mode === "compare" ? "多顾问咨询" : "单聊记录"}</span>
                        {item.endedAt ? (
                          <span className="history-item-badge history-item-badge-muted">已结束</span>
                        ) : null}
                      </div>
                      <strong>{item.title}</strong>
                      <p>{buildAdvisorMeta(item)}</p>
                    </div>
                    <div className="history-item-side">
                      <time dateTime={item.updatedAt}>{formatSessionDate(item.updatedAt)}</time>
                      <span className="history-item-cta">继续查看</span>
                    </div>
                  </a>
                  <button
                    className="history-delete-button"
                    type="button"
                    onClick={() => handleDeleteSession(item.id)}
                  >
                    删除
                  </button>
                </div>
              </li>
            ))}
          </ul>
        ) : (
          <div className="history-empty">
            <p>你还没有历史对话。先去首页提一个问题吧。</p>
            <a href="/">去首页开始</a>
          </div>
        )}
      </section>
    </main>
  );
}
