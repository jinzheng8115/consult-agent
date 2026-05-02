"use client";

import React, { useState } from "react";

import { createAdvisorBuild } from "../../lib/api";

function parseReferenceUrls(value: string) {
  return value
    .split(/[\n,，]/)
    .map((item) => item.trim())
    .filter(Boolean);
}

export function AdvisorBuildForm() {
  const [name, setName] = useState("");
  const [focus, setFocus] = useState("");
  const [useCase, setUseCase] = useState("");
  const [notes, setNotes] = useState("");
  const [referenceUrls, setReferenceUrls] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [message, setMessage] = useState("");

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedName = name.trim();
    if (!trimmedName) {
      setMessage("先给这位顾问一个名字或主题。");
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
        reference_urls: parseReferenceUrls(referenceUrls),
      });
      window.location.href = `/advisor-builds/${build.id}`;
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
      <div className="advisor-build-field">
        <label htmlFor="advisor-build-name">顾问名称或主题</label>
        <input
          id="advisor-build-name"
          onChange={(event) => setName(event.target.value)}
          placeholder="例如：李想、AI 产品增长顾问、留学申请教练"
          type="text"
          value={name}
        />
      </div>

      <div className="advisor-build-grid">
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
          <label htmlFor="advisor-build-use-case">主要用途</label>
          <input
            id="advisor-build-use-case"
            onChange={(event) => setUseCase(event.target.value)}
            placeholder="例如：帮我做决策复盘，或陪用户拆创业问题"
            type="text"
            value={useCase}
          />
        </div>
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

      <div className="advisor-build-field">
        <label htmlFor="advisor-build-reference-urls">参考链接</label>
        <textarea
          id="advisor-build-reference-urls"
          onChange={(event) => setReferenceUrls(event.target.value)}
          placeholder="每行一个链接，最多 5 个。没有也可以先创建。"
          rows={4}
          value={referenceUrls}
        />
        <small>系统会尽量读取链接内容；读取失败也会继续基于你的输入生成。</small>
      </div>

      <div className="advisor-build-actions">
        <a className="advisor-selection-clear" href="/advisors">
          返回顾问列表
        </a>
        <button className="advisor-selection-start" disabled={isSubmitting} type="submit">
          {isSubmitting ? "正在创建任务…" : "开始创建顾问"}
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
