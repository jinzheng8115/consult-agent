import { formatSessionDate } from "../../lib/recent-sessions";

export type RecentSession = {
  endedAt?: string;
  id: string;
  title: string;
  updatedAt: string;
  href?: string;
  mode?: "chat" | "compare";
};

export function RecentSessions({ items }: { items: RecentSession[] }) {
  return (
    <section aria-labelledby="recent-sessions-title">
      <div className="recent-sessions-header">
        <h2 id="recent-sessions-title">继续上次的思路</h2>
        <a href="/history">历史记录</a>
      </div>
      <ul aria-label="最近会话">
        {items.map((item) => (
          <li key={item.id}>
            <a href={item.href ?? `/chat?session=${item.id}`}>
              {item.mode === "compare" ? `多顾问咨询 · ${item.title}` : item.title}
            </a>
            <div className="recent-session-meta">
              <time dateTime={item.updatedAt}>{formatSessionDate(item.updatedAt)}</time>
              {item.endedAt ? <span>已结束</span> : null}
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
