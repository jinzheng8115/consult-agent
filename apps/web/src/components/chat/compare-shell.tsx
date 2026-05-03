import React from "react";

import { MessageCard, type CompareMessageItem } from "./message-card";

type CompareAdvisorSummary = {
  slug: string;
  displayName: string;
  summary: string;
};

type CompareShellProps = {
  advisors: CompareAdvisorSummary[];
  compareSessionId?: string;
  isRevealComplete: boolean;
  rounds: Array<{
    id: string;
    items: CompareMessageItem[];
    question: string;
  }>;
  listLabel: string;
  recommendedAdvisor: CompareAdvisorSummary | null;
  question?: string;
  summary: string;
  title: string;
};

export function CompareShell({
  advisors,
  compareSessionId,
  isRevealComplete,
  rounds,
  listLabel,
  recommendedAdvisor,
  question,
  summary,
  title,
}: CompareShellProps) {
  return (
    <section
      aria-labelledby="compare-shell-title"
      className="compare-results"
    >
      <div className="section-heading">
        <h2 id="compare-shell-title">{title}</h2>
        {question ? <p className="question-strip">你正在讨论：{question}</p> : null}
      </div>
      <section aria-label="咨询摘要" className="compare-summary-card">
        <p className="persona-kicker">咨询摘要</p>
        <p className="compare-summary-intro">{summary}</p>
        <div aria-label="参会顾问" className="compare-chip-row">
          {advisors.map((advisor, index) => (
            <span
              className="compare-chip"
              data-primary={index === 0 ? "true" : "false"}
              key={advisor.slug}
            >
              {index === 0 ? "主顾问" : "补充视角"} · {advisor.displayName}
            </span>
          ))}
        </div>
        <div className="compare-summary-grid">
          <article className="compare-summary-panel">
            <h3>接下来怎么继续</h3>
            {recommendedAdvisor && isRevealComplete ? (
              <>
                <p className="compare-summary-lead">可以继续保持多顾问咨询</p>
                <p>如果你想把同一个问题继续追深，直接在下面追问就行；这几位顾问会继续一起回应。</p>
                <p>{recommendedAdvisor.displayName} 也适合在你想单独深聊时继续展开。</p>
                {question ? (
                  <a
                    className="compare-summary-link"
                    href={
                      compareSessionId
                        ? `/chat?persona=${recommendedAdvisor.slug}&compareHistory=${encodeURIComponent(compareSessionId)}&source=compare`
                        : `/chat?persona=${recommendedAdvisor.slug}&q=${encodeURIComponent(question)}&source=compare`
                    }
                  >
                    如果想单独深聊，转到 {recommendedAdvisor.displayName}
                  </a>
                ) : null}
              </>
            ) : (
              <p>等几位顾问都说完后，你可以继续多顾问追问，也可以再决定是否切到单聊。</p>
            )}
          </article>
          <article className="compare-summary-panel">
            <h3>这几位分别在意什么</h3>
            <ul className="compare-summary-list">
              {advisors.map((advisor) => (
                <li key={advisor.slug}>
                  <strong>{advisor.displayName}</strong>
                  <span>{advisor.summary}</span>
                </li>
              ))}
            </ul>
          </article>
        </div>
      </section>
      <div aria-label={listLabel} className="compare-round-stack">
        {rounds.map((round, roundIndex) => (
          <section className="compare-round" key={round.id}>
            <div className="compare-round-head">
              <p className="persona-kicker">第 {roundIndex + 1} 轮咨询</p>
              <p className="question-strip">你追问的是：{round.question}</p>
            </div>
            <ul
              className="compare-list"
              data-compare-count={round.items.length}
            >
              {round.items.map((item) => (
                <li key={item.id}>
                  <MessageCard
                    compareSessionId={compareSessionId}
                    item={item}
                    question={round.question}
                  />
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </section>
  );
}
