type RecentSession = {
  id: string;
  title: string;
};

export function RecentSessions({ items }: { items: RecentSession[] }) {
  return (
    <section>
      <h2>Continue conversations</h2>
      {items.map((item) => (
        <a key={item.id} href={`/chat?session=${item.id}`}>
          {item.title}
        </a>
      ))}
    </section>
  );
}
