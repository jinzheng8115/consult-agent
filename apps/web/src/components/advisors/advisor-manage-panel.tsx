"use client";

import React, { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";

import { archivePersona, rebuildPersona, updatePersona } from "../../lib/api";
import type { EnhancedAdvisorProfile } from "../../lib/api";
import { markPersonaArchivedInHistory } from "../../lib/recent-sessions";

type AdvisorManagePanelProps = {
  slug: string;
  name: string;
  summary: string;
  categories: string[];
  bestFor: string[];
  notBestFor: string[];
  notes: string;
  editable: boolean;
  lifecycleState?: EnhancedAdvisorProfile["lifecycleState"];
  archivedAt?: string | null;
};

function parseListDraft(value: string, limit: number) {
  return value
    .split(/[\n,，]/)
    .map((item) => item.trim())
    .filter(Boolean)
    .slice(0, limit);
}

function buildDraftState(input: {
  name: string;
  summary: string;
  categories: string[];
  bestFor: string[];
  notBestFor: string[];
  notes: string;
}) {
  return {
    nameDraft: input.name,
    summaryDraft: input.summary,
    categoriesDraft: input.categories.join("，"),
    bestForDraft: input.bestFor.join("\n"),
    notBestForDraft: input.notBestFor.join("\n"),
    notesDraft: input.notes,
  };
}

export function AdvisorManagePanel({
  slug,
  name,
  summary,
  categories,
  bestFor,
  notBestFor,
  notes,
  editable,
  lifecycleState,
  archivedAt,
}: AdvisorManagePanelProps) {
  const router = useRouter();
  const [isEditing, setIsEditing] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [isRebuilding, setIsRebuilding] = useState(false);
  const [isArchiving, setIsArchiving] = useState(false);
  const [isConfirmingArchive, setIsConfirmingArchive] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [rebuildHref, setRebuildHref] = useState("");
  const initialDraftState = useMemo(
    () =>
      buildDraftState({
        name,
        summary,
        categories,
        bestFor,
        notBestFor,
        notes,
      }),
    [bestFor, categories, name, notBestFor, notes, summary],
  );
  const [nameDraft, setNameDraft] = useState(initialDraftState.nameDraft);
  const [summaryDraft, setSummaryDraft] = useState(initialDraftState.summaryDraft);
  const [categoriesDraft, setCategoriesDraft] = useState(initialDraftState.categoriesDraft);
  const [bestForDraft, setBestForDraft] = useState(initialDraftState.bestForDraft);
  const [notBestForDraft, setNotBestForDraft] = useState(initialDraftState.notBestForDraft);
  const [notesDraft, setNotesDraft] = useState(initialDraftState.notesDraft);
  const [currentLifecycleState, setCurrentLifecycleState] = useState(lifecycleState ?? "active");
  const [currentArchivedAt, setCurrentArchivedAt] = useState(archivedAt ?? null);

  const archivedLabel = useMemo(() => {
    if (!currentArchivedAt) {
      return "已归档";
    }

    const date = new Date(currentArchivedAt);
    if (Number.isNaN(date.getTime())) {
      return "已归档";
    }

    return `已归档 · ${date.toLocaleDateString("zh-CN")}`;
  }, [currentArchivedAt]);

  const isArchived = currentLifecycleState === "archived";
  const isBusy = isSaving || isRebuilding || isArchiving;

  useEffect(() => {
    setNameDraft(initialDraftState.nameDraft);
    setSummaryDraft(initialDraftState.summaryDraft);
    setCategoriesDraft(initialDraftState.categoriesDraft);
    setBestForDraft(initialDraftState.bestForDraft);
    setNotBestForDraft(initialDraftState.notBestForDraft);
    setNotesDraft(initialDraftState.notesDraft);
  }, [initialDraftState]);

  useEffect(() => {
    setCurrentLifecycleState(lifecycleState ?? "active");
    setCurrentArchivedAt(archivedAt ?? null);
  }, [archivedAt, lifecycleState]);

  function resetDrafts() {
    setNameDraft(initialDraftState.nameDraft);
    setSummaryDraft(initialDraftState.summaryDraft);
    setCategoriesDraft(initialDraftState.categoriesDraft);
    setBestForDraft(initialDraftState.bestForDraft);
    setNotBestForDraft(initialDraftState.notBestForDraft);
    setNotesDraft(initialDraftState.notesDraft);
  }

  async function handleSave() {
    if (!editable || isArchived || isBusy) {
      return;
    }

    setError("");
    setSuccess("");
    setRebuildHref("");
    setIsSaving(true);

    try {
      await updatePersona(slug, {
        name: nameDraft.trim() || name,
        summary: summaryDraft.trim() || summary,
        categories: parseListDraft(categoriesDraft, 5),
        bestFor: parseListDraft(bestForDraft, 8),
        notBestFor: parseListDraft(notBestForDraft, 8),
        notes: notesDraft.trim(),
      });
      setSuccess("顾问信息已更新。");
      setIsEditing(false);
      router.refresh();
    } catch (saveError) {
      setError(saveError instanceof Error ? saveError.message : "更新顾问失败，请稍后重试。");
    } finally {
      setIsSaving(false);
    }
  }

  async function handleRebuild() {
    if (!editable || isArchived || isBusy) {
      return;
    }

    setError("");
    setSuccess("");
    setRebuildHref("");
    setIsRebuilding(true);

    try {
      const build = await rebuildPersona(slug);
      setSuccess("已开始重新调研并重建这位顾问。");
      setRebuildHref(`/advisor-builds/${build.id}`);
    } catch (rebuildError) {
      setError(
        rebuildError instanceof Error ? rebuildError.message : "重建顾问失败，请稍后重试。",
      );
    } finally {
      setIsRebuilding(false);
    }
  }

  async function handleArchive() {
    if (!editable || isArchived || isBusy) {
      return;
    }

    setError("");
    setSuccess("");
    setRebuildHref("");
    setIsArchiving(true);

    try {
      const archived = await archivePersona(slug);
      const nextProfile =
        archived.profile && typeof archived.profile === "object"
          ? (archived.profile as EnhancedAdvisorProfile)
          : null;
      markPersonaArchivedInHistory(slug, archived.name ?? (nameDraft.trim() || name));
      setCurrentLifecycleState(nextProfile?.lifecycleState ?? "archived");
      setCurrentArchivedAt(nextProfile?.archivedAt ?? new Date().toISOString());
      setSuccess("顾问已归档，历史详情仍然可访问。");
      setIsEditing(false);
      setIsConfirmingArchive(false);
      router.refresh();
    } catch (archiveError) {
      setError(archiveError instanceof Error ? archiveError.message : "删除顾问失败，请稍后重试。");
    } finally {
      setIsArchiving(false);
    }
  }

  return (
    <section className="advisor-manage-panel" id="manage" aria-labelledby="advisor-manage-title">
      <div className="advisor-manage-head">
        <div>
          <p className="persona-kicker">顾问生命周期</p>
          <h2 id="advisor-manage-title">这里就是这位顾问的管理入口</h2>
        </div>
        <span className="advisor-manage-state" data-state={currentLifecycleState}>
          {isArchived ? archivedLabel : editable ? "可继续使用" : "系统预置"}
        </span>
      </div>

      <p className="advisor-manage-copy">
        {editable
          ? "你可以先快速修一下简介和标签，或重新调研重建；如果这位顾问不再需要，也可以先归档。"
          : "这位顾问属于系统内置顾问，目前支持查看和对话，不支持在这里直接编辑、重建或删除。"}
      </p>

      {editable ? (
        <>
          <div className="advisor-manage-actions">
            <button
              disabled={isArchived || isBusy}
              onClick={() => {
                setError("");
                setSuccess("");
                setIsConfirmingArchive(false);
                if (isEditing) {
                  resetDrafts();
                }
                setIsEditing((value) => !value);
              }}
              type="button"
            >
              {isArchived ? "已归档" : "快速编辑"}
            </button>
            <button
              className="advisor-manage-secondary"
              disabled={isBusy || isArchived}
              onClick={handleRebuild}
              type="button"
            >
              {isRebuilding ? "正在重建…" : "重新调研并重建"}
            </button>
            <button
              className="advisor-manage-danger"
              disabled={isBusy || isArchived}
              onClick={() => {
                setError("");
                setSuccess("");
                setRebuildHref("");
                setIsEditing(false);
                resetDrafts();
                setIsConfirmingArchive(true);
              }}
              type="button"
            >
              {isArchived ? "已删除" : "删除顾问"}
            </button>
          </div>

          {isConfirmingArchive ? (
            <div className="advisor-manage-confirm" role="alert">
              <p>确认归档后，这位顾问会从顾问列表中移除。</p>
              <p>已有历史记录会继续保留，但不能再和这位顾问发起新对话。</p>
              <div className="advisor-manage-form-actions">
                <button
                  className="advisor-manage-danger"
                  disabled={isBusy}
                  onClick={handleArchive}
                  type="button"
                >
                  {isArchiving ? "删除中…" : "确认删除"}
                </button>
                <button
                  className="advisor-manage-secondary"
                  disabled={isBusy}
                  onClick={() => setIsConfirmingArchive(false)}
                  type="button"
                >
                  取消
                </button>
              </div>
            </div>
          ) : null}

          {isEditing ? (
            <div className="advisor-manage-form">
              <label className="advisor-manage-field">
                <span>顾问名称</span>
                <input onChange={(event) => setNameDraft(event.target.value)} value={nameDraft} />
              </label>
              <label className="advisor-manage-field">
                <span>顾问简介</span>
                <textarea
                  onChange={(event) => setSummaryDraft(event.target.value)}
                  rows={3}
                  value={summaryDraft}
                />
              </label>
              <label className="advisor-manage-field">
                <span>分类标签</span>
                <input
                  onChange={(event) => setCategoriesDraft(event.target.value)}
                  placeholder="用逗号分隔，例如：产品，战略，增长"
                  value={categoriesDraft}
                />
              </label>
              <label className="advisor-manage-field">
                <span>适合咨询</span>
                <textarea
                  onChange={(event) => setBestForDraft(event.target.value)}
                  placeholder="每行一条，也可以用逗号分隔"
                  rows={3}
                  value={bestForDraft}
                />
              </label>
              <label className="advisor-manage-field">
                <span>不适合处理</span>
                <textarea
                  onChange={(event) => setNotBestForDraft(event.target.value)}
                  placeholder="每行一条，也可以用逗号分隔"
                  rows={3}
                  value={notBestForDraft}
                />
              </label>
              <label className="advisor-manage-field">
                <span>补充备注</span>
                <textarea
                  onChange={(event) => setNotesDraft(event.target.value)}
                  placeholder="例如：希望强化的风格、重点领域或边界提醒"
                  rows={4}
                  value={notesDraft}
                />
              </label>
              <div className="advisor-manage-form-actions">
                <button disabled={isSaving} onClick={handleSave} type="button">
                  {isSaving ? "保存中…" : "保存更新"}
                </button>
                <button
                  className="advisor-manage-secondary"
                  onClick={() => {
                    resetDrafts();
                    setIsEditing(false);
                    setError("");
                  }}
                  disabled={isBusy}
                  type="button"
                >
                  取消
                </button>
              </div>
            </div>
          ) : null}
        </>
      ) : null}

      {success ? (
        <p className="advisor-manage-feedback advisor-manage-feedback-success" role="status">
          {success}
          {rebuildHref ? (
            <>
              {" "}
              <a href={rebuildHref}>查看重建任务</a>
            </>
          ) : null}
        </p>
      ) : null}
      {error ? (
        <p className="advisor-manage-feedback advisor-manage-feedback-error" role="alert">
          {error}
        </p>
      ) : null}
    </section>
  );
}
