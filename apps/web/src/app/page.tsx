import React from "react";

import { HomeShell } from "../components/home/home-shell";

const featuredPersonas = [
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
  ];

export default function HomePage() {
  return (
    <HomeShell
      ctas={[
        { href: "/chat", label: "Ask one advisor" },
        { href: "/compare", label: "Compare advisors" },
      ]}
      featuredPersonas={featuredPersonas}
      title="Advisor Chat"
    />
  );
}
