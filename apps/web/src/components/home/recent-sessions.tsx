export type RecentSession = {
  id: string;
  title: string;
  updatedAt: string;
};

export function RecentSessions({ items }: { items: RecentSession[] }) {
  return (
    <section>
      <h2>Continue conversations</h2>
      <ul aria-label="Recent sessions">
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
