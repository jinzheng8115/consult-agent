import React from "react";

import { ChatExperience } from "../../components/chat/chat-experience";

type ChatPageProps = {
  searchParams?: Promise<{
    persona?: string;
    q?: string;
  }>;
};

export default async function ChatPage({
  searchParams,
}: ChatPageProps) {
  const resolvedSearchParams = searchParams ? await searchParams : {};
  const personaSlug = resolvedSearchParams.persona ?? "steve-jobs";
  const initialQuestion = resolvedSearchParams.q ?? "我现在最该先梳理什么？";

  return (
    <main>
      <ChatExperience
        initialPersonaSlug={personaSlug}
        initialQuestion={initialQuestion}
        title="继续把你的情况告诉我"
      />
    </main>
  );
}
