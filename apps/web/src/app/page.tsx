import { renderHomeShell } from "../components/home/home-shell";
import { renderPersonaCard } from "../components/persona/persona-card";

export default function HomePage(): string {
  const featuredPersonasMarkup = [
    {
      href: "/personas/steve-jobs",
      name: "Steve Jobs",
      summary: "Sharp product judgment and narrative clarity for big bets.",
    },
    {
      href: "/personas/naval-ravikant",
      name: "Naval Ravikant",
      summary: "Leverage-first thinking for wealth, learning, and decision quality.",
    },
    {
      href: "/personas/paul-graham",
      name: "Paul Graham",
      summary: "Startup pattern recognition and honest advice for builders.",
    },
  ]
    .map((persona) => renderPersonaCard(persona))
    .join("\n");

  return renderHomeShell({
    ctas: [
      { href: "/chat", label: "Ask one advisor" },
      { href: "/compare", label: "Compare advisors" },
    ],
    featuredPersonasMarkup,
    title: "Advisor Chat",
  });
}
