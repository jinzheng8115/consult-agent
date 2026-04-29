import React from "react";

export type MessageCardProps = {
  advisor: string;
  message: string;
};

export function MessageCard({ advisor, message }: MessageCardProps) {
  return (
    <article aria-label={`${advisor} message`}>
      <h3>{advisor}</h3>
      <p>{message}</p>
    </article>
  );
}
