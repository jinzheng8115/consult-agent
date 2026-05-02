"use client";

import React, { useEffect, useState } from "react";

import {
  getAdvisorBuild,
  publishAdvisorBuild,
  type AdvisorBuildStatus,
  type EnhancedAdvisorProfile,
} from "../../lib/api";

const STEP_LABELS: Record<string, string> = {
  queued: "排队中",
  intake: "整理需求",
  source_collect: "读取资料",
  profile_generate: "生成画像",
  synthesize_skill: "生成顾问",
  validate: "校验结构",
  repair: "自动修复",
  ready_for_review: "等待确认",
  published: "已发布",
  failed: "生成失败",
};

const STATUS_LABELS: Record<AdvisorBuildStatus["status"], string> = {
  queued: "排队中",
  running: "生成中",
  needs_review: "等待确认",
  failed: "生成失败",
  published: "已发布",
};

function getStepLabel(step: string) {
  return STEP_LABELS[step] ?? step;
}

function getStatusLabel(status: AdvisorBuildStatus["status"]) {
  return STATUS_LABELS[status] ?? status;
}

function profileList(
  profile: EnhancedAdvisorProfile,
  key: keyof EnhancedAdvisorProfile,
) {
  const value = profile[key];
  return Array.isArray(value) ? value.filter(Boolean) : [];
}

function uniqueList(values: string[]) {
  return Array.from(new Set(values.map((item) => item.trim()).filter(Boolean)));
}

export function AdvisorBuildDetail({ buildId }: { buildId: string }) {
  const [build, setBuild] = useState<AdvisorBuildStatus | null>(null);
  const [message, setMessage] = useState("");
  const [isPublishing, setIsPublishing] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | null = null;

    async function load() {
      try {
        const nextBuild = await getAdvisorBuild(buildId);
        if (cancelled) {
          return;
        }
        setBuild(nextBuild);
        if (nextBuild.status === "queued" || nextBuild.status === "running") {
          timer = setTimeout(load, 1400);
        }
      } catch (error) {
        if (!cancelled) {
          setMessage(error instanceof Error ? error.message : "读取任务失败。");
        }
      }
    }

    load();
    return () => {
      cancelled = true;
      if (timer) {
        clearTimeout(timer);
      }
    };
  }, [buildId]);

  async function handlePublish() {
    if (!build || isPublishing) {
      return;
    }

    setIsPublishing(true);
    setMessage("");
    try {
      const result = await publishAdvisorBuild(build.id);
      window.location.href = result.detail_url;
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "发布失败，请稍后再试。");
    } finally {
      setIsPublishing(false);
    }
  }

  if (!build) {
    return (
      <section className="advisor-build-status-card">
        <p className="eyebrow">创建中</p>
        <h2>正在读取任务</h2>
        <p>我在确认这次顾问创建任务的状态。</p>
      </section>
    );
  }

  const canPublish = build.status === "needs_review" && build.validation?.ok;
  const publishHelp =
    build.status === "failed"
      ? "这次生成没有完成。你可以返回顾问列表重新创建，或调整资料后再试。"
      : build.status === "published"
        ? "这位顾问已经发布，可以直接进入详情页。"
        : build.status !== "needs_review"
          ? "顾问还在生成中，完成校验后才能发布。"
          : build.validation?.ok
            ? "确认预览内容没问题后，就可以发布到顾问列表。"
            : `暂时不能发布：${build.validation?.errors.join("；") || "结构校验还没有通过。"}`;
  const profile = build.profile_preview ?? {};
  const expertise = profileList(profile, "expertise");
  const questions = profileList(profile, "exampleQuestions");
  const categories = profileList(profile, "categories");
  const bestFor = profileList(profile, "bestFor");
  const notBestFor = profileList(profile, "notBestFor");
  const routingKeywords = profileList(profile, "routingKeywords");
  const conversationStarters = profileList(profile, "conversationStarters");
  const qualityWarnings = uniqueList([
    ...profileList(profile, "qualityWarnings"),
    ...(build.validation?.warnings ?? []),
  ]);

  return (
    <section className="advisor-build-detail">
      <div className="advisor-build-status-card">
        <p className="eyebrow">创建进度</p>
        <div className="advisor-build-status-head">
          <div>
            <h2>{build.name}</h2>
            <p>
              当前步骤：<strong>{getStepLabel(build.current_step)}</strong>
            </p>
          </div>
          <span data-status={build.status}>{getStatusLabel(build.status)}</span>
        </div>
        <div className="advisor-build-progress" data-status={build.status}>
          <i />
        </div>
        {build.error ? <p className="advisor-selection-alert">{build.error}</p> : null}
      </div>

      <div className="advisor-build-panel-grid">
        <article className="advisor-build-panel">
          <h3>路由画像</h3>
          <p>{String(profile.routerSummary ?? "画像生成后会显示在这里。")}</p>
          {[...categories, ...expertise].length ? (
            <div className="advisor-build-chip-row">
              {categories.map((item) => (
                <span key={`category-${item}`}>{String(item)}</span>
              ))}
              {expertise.map((item) => (
                <span key={`expertise-${item}`}>{String(item)}</span>
              ))}
            </div>
          ) : null}
          {questions.length ? (
            <ul className="advisor-build-question-list">
              {questions.map((item) => (
                <li key={String(item)}>{String(item)}</li>
              ))}
            </ul>
          ) : null}
          {bestFor.length ? (
            <>
              <h4>适合咨询的问题</h4>
              <ul className="advisor-build-question-list">
                {bestFor.map((item) => (
                  <li key={`best-for-${item}`}>{String(item)}</li>
                ))}
              </ul>
            </>
          ) : null}
          {notBestFor.length ? (
            <>
              <h4>不适合处理的问题</h4>
              <ul className="advisor-build-question-list">
                {notBestFor.map((item) => (
                  <li key={`not-best-for-${item}`}>{String(item)}</li>
                ))}
              </ul>
            </>
          ) : null}
          {routingKeywords.length ? (
            <>
              <h4>路由关键词</h4>
              <div className="advisor-build-chip-row">
                {routingKeywords.map((item) => (
                  <span key={`routing-keyword-${item}`}>{String(item)}</span>
                ))}
              </div>
            </>
          ) : null}
          {conversationStarters.length ? (
            <>
              <h4>开场问题</h4>
              <ul className="advisor-build-question-list">
                {conversationStarters.map((item) => (
                  <li key={`conversation-starter-${item}`}>{String(item)}</li>
                ))}
              </ul>
            </>
          ) : null}
        </article>

        <article className="advisor-build-panel">
          <h3>资料读取</h3>
          {build.sources.length ? (
            <ul className="advisor-build-source-list">
              {build.sources.map((source) => (
                <li key={source.url}>
                  <strong>{source.title || source.url}</strong>
                  <span>{source.status === "ok" ? "已读取" : "读取失败"}</span>
                  <p>{source.summary}</p>
                </li>
              ))}
            </ul>
          ) : (
            <p>没有提供参考链接，系统会基于你填写的信息生成。</p>
          )}
        </article>
      </div>

      <article className="advisor-build-panel">
        <h3>生成日志</h3>
        <ol className="advisor-build-event-list">
          {build.events.map((event) => (
            <li key={`${event.at}-${event.step}`}>
              <time>{new Date(event.at).toLocaleString("zh-CN")}</time>
              <span>{getStepLabel(event.step)}</span>
              <p>{event.message}</p>
            </li>
          ))}
        </ol>
      </article>

      <article className="advisor-build-panel">
        <h3>Skill 预览</h3>
        {qualityWarnings.length ? (
          <div className="advisor-selection-alert">
            <strong>质量提醒</strong>
            <ul className="advisor-build-question-list">
              {qualityWarnings.map((warning) => (
                <li key={warning}>{warning}</li>
              ))}
            </ul>
          </div>
        ) : null}
        {build.validation ? (
          <p className={build.validation.ok ? "advisor-build-ok" : "advisor-selection-alert"}>
            {build.validation.ok
              ? "结构校验已通过，可以发布。"
              : `仍需处理：${build.validation.errors.join("；")}`}
          </p>
        ) : null}
        <pre className="advisor-build-preview">
          {build.artifact_preview ?? "顾问内容生成后会显示在这里。"}
        </pre>
      </article>

      <div className="advisor-build-actions">
        <a className="advisor-selection-clear" href="/advisors">
          返回顾问列表
        </a>
        {build.status === "published" ? (
          <a className="advisor-selection-start" href={`/personas/${build.slug}`}>
            查看已发布顾问
          </a>
        ) : (
          <button
            className="advisor-selection-start"
            disabled={!canPublish || isPublishing}
            onClick={handlePublish}
            type="button"
          >
            {isPublishing ? "正在发布…" : "发布这位顾问"}
          </button>
        )}
      </div>
      <p className={canPublish ? "advisor-build-ok" : "advisor-selection-alert"}>
        {publishHelp}
      </p>

      {message ? (
        <p className="advisor-selection-alert" role="alert">
          {message}
        </p>
      ) : null}
    </section>
  );
}
