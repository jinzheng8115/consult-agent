"use client";

import React, { useState } from "react";

import { createAdvisorBuild } from "../../lib/api";

type AdvisorBuildFormProps = {
  onCreated?: (buildId: string) => void;
};

function parseList(value: string) {
  return value
    .split(/[\n,，、]/)
    .map((item) => item.trim())
    .filter(Boolean);
}

export function AdvisorBuildForm({ onCreated }: AdvisorBuildFormProps = {}) {
  const [name, setName] = useState("");
  const [focus, setFocus] = useState("");
  const [useCase, setUseCase] = useState("");
  const [notes, setNotes] = useState("");
  const [referenceUrls, setReferenceUrls] = useState("");
  const [bestFor, setBestFor] = useState("");
  const [notBestFor, setNotBestFor] = useState("");
  const [categories, setCategories] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [message, setMessage] = useState("");
  const [showAdvanced, setShowAdvanced] = useState(false);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedName = name.trim();
    if (!trimmedName) {
      setMessage("先输入你想创建的人物、主题或顾问能力。");
      return;
    }

    setIsSubmitting(true);
    setMessage("");
    try {
      const build = await createAdvisorBuild({
        name: trimmedName,
        focus: focus.trim() || undefined,
        use_case: useCase.trim() || undefined,
        notes: notes.trim() || undefined,
        reference_urls: parseList(referenceUrls),
        best_for: parseList(bestFor),
        not_best_for: parseList(notBestFor),
        categories: parseList(categories),
      });
      if (onCreated) {
        onCreated(build.id);
      } else {
        window.location.href = `/advisor-builds/${build.id}`;
      }
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "创建任务失败，请检查后端是否已启动。",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form className="advisor-build-form" onSubmit={handleSubmit}>
      <section className="advisor-build-stage advisor-build-stage-primary">
        <div className="advisor-build-stage-head">
          <div>
            <p className="advisor-build-stage-eyebrow">第一步</p>
            <h2>先告诉系统，你想生成谁</h2>
            <p>只填下面两项就可以开始。系统会自动判断是否适合联网研究，并在生成后给你确认。</p>
          </div>
          <div className="advisor-build-source-pills">
            <span>Tavily</span>
            <span>DuckDuckGo</span>
            <span>可选 SearXNG</span>
          </div>
        </div>

        <div className="advisor-build-intro advisor-build-intro-compact">
          <p>推荐写法：`人物名（身份说明）`、`主题名 - 场景说明`，例如 `Jeff Cavaliere（油管健身博主）`、`AI 增长顾问 - 面向 SaaS 产品`。</p>
        </div>

        <div className="advisor-build-field">
          <label htmlFor="advisor-build-name">想创建谁？</label>
          <input
            id="advisor-build-name"
            onChange={(event) => setName(event.target.value)}
            placeholder="例如：李想、Jeff Cavaliere（油管健身博主）、小红书增长顾问"
            type="text"
            value={name}
          />
        </div>

        <div className="advisor-build-field">
          <label htmlFor="advisor-build-use-case">希望 TA 主要帮你做什么？</label>
          <textarea
            id="advisor-build-use-case"
            onChange={(event) => setUseCase(event.target.value)}
            placeholder="可选。例如：帮我判断产品方向、拆解训练计划、优化内容增长。"
            rows={3}
            value={useCase}
          />
        </div>
      </section>

      <div className="advisor-build-advanced advisor-build-stage advisor-build-stage-secondary">
        <button
          aria-expanded={showAdvanced}
          className="advisor-build-advanced-toggle"
          onClick={() => setShowAdvanced((current) => !current)}
          type="button"
        >
          {showAdvanced ? "收起补充资料和高级设置" : "展开补充资料和高级设置"}
        </button>
        {showAdvanced ? (
          <div className="advisor-build-advanced-panel">
            <div className="advisor-build-stage-head advisor-build-stage-head-inline">
              <div>
                <p className="advisor-build-stage-eyebrow">第二步</p>
                <h2>补充研究线索</h2>
                <p>这部分不是必须，但会明显提升人物还原度、适用边界和路由关键词质量。</p>
              </div>
            </div>

            <div className="advisor-build-field">
              <label htmlFor="advisor-build-focus">聚焦方向</label>
              <input
                id="advisor-build-focus"
                onChange={(event) => setFocus(event.target.value)}
                placeholder="例如：产品战略、职业选择、内容增长"
                type="text"
                value={focus}
              />
            </div>

            <div className="advisor-build-field">
              <label htmlFor="advisor-build-reference-urls">参考链接</label>
              <textarea
                id="advisor-build-reference-urls"
                onChange={(event) => setReferenceUrls(event.target.value)}
                placeholder="每行一个链接，最多 5 个。参考链接能提高准确度，但不是必须。"
                rows={4}
                value={referenceUrls}
              />
              <small>系统会尽量读取链接内容；读取失败也会继续基于你的输入生成。</small>
            </div>

            <div className="advisor-build-grid">
              <div className="advisor-build-field">
                <label htmlFor="advisor-build-best-for">适合咨询的问题</label>
                <textarea
                  id="advisor-build-best-for"
                  onChange={(event) => setBestFor(event.target.value)}
                  placeholder="例如：产品取舍、增长策略、关键决策复盘"
                  rows={4}
                  value={bestFor}
                />
              </div>
              <div className="advisor-build-field">
                <label htmlFor="advisor-build-not-best-for">不适合处理的问题</label>
                <textarea
                  id="advisor-build-not-best-for"
                  onChange={(event) => setNotBestFor(event.target.value)}
                  placeholder="例如：医疗诊断、法律结论、实时投资建议"
                  rows={4}
                  value={notBestFor}
                />
              </div>
            </div>

            <div className="advisor-build-field">
              <label htmlFor="advisor-build-categories">分类或标签</label>
              <input
                id="advisor-build-categories"
                onChange={(event) => setCategories(event.target.value)}
                placeholder="例如：产品、创业、增长"
                type="text"
                value={categories}
              />
              <small>可用换行、逗号、顿号分隔多个标签。</small>
            </div>

            <div className="advisor-build-field">
              <label htmlFor="advisor-build-notes">补充说明</label>
              <textarea
                id="advisor-build-notes"
                onChange={(event) => setNotes(event.target.value)}
                placeholder="可以写这位顾问的语气、禁区、你希望他重点帮助用户处理的问题。"
                rows={5}
                value={notes}
              />
            </div>
          </div>
        ) : null}
      </div>

      <div className="advisor-build-actions">
        <a className="advisor-selection-clear" href="/advisors">
          返回顾问列表
        </a>
        <button className="advisor-selection-start" disabled={isSubmitting} type="submit">
          {isSubmitting ? "正在生成任务…" : "开始生成顾问"}
        </button>
      </div>

      {message ? (
        <p className="advisor-selection-alert" role="alert">
          {message}
        </p>
      ) : null}
    </form>
  );
}
