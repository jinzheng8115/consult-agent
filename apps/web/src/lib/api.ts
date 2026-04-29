export type ChatPayload = {
  mode: "single_persona" | "multi_persona";
  question: string;
  personaSlugs: string[];
};

export function buildChatPayload(payload: ChatPayload): ChatPayload {
  return payload;
}
