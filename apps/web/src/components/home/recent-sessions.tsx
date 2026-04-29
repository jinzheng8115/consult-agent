export type RecentSession = {
  id: string;
  title: string;
  updatedAt: string;
};

export function RecentSessions({ items }: { items: RecentSession[] }) {
  return (
    <section aria-labelledby="recent-sessions-title">
      <h2 id="recent-sessions-title">继续上次的思路</h2>
      <ul aria-label="最近会话">
        {items.map((item) => (
          <li key={item.id}>
            <a href={`/chat?session=${item.id}`}>{item.title}</a>
            <time dateTime={item.updatedAt}>{item.updatedAt}</time>
          </li>
        ))}
      </ul>
    </section>
  );
}
