"use client";

import React, { useMemo, useState } from "react";

import { pickRandomAdvisors } from "../../lib/advisor-catalog";
import { PersonaCard, type PersonaCardProps } from "../persona/persona-card";

type HomePersonaDiscoveryProps = {
  browseAllHref: string;
  initialItems: PersonaCardProps[];
  items: PersonaCardProps[];
};

export function HomePersonaDiscovery({
  browseAllHref,
  initialItems,
  items,
}: HomePersonaDiscoveryProps) {
  const [visibleItems, setVisibleItems] = useState(initialItems);

  const canShuffle = useMemo(() => items.length > visibleItems.length, [items.length, visibleItems.length]);

  function handleShuffle() {
    setVisibleItems(pickRandomAdvisors(items, 6));
  }

  return (
    <section className="home-discovery" aria-labelledby="featured-personas-title">
      <div className="section-heading">
        <div className="section-heading-row">
          <div className="home-discovery-title-block">
            <h2 id="featured-personas-title">今天适合和谁聊聊</h2>
            <span className="home-discovery-count">{visibleItems.length} 位顾问</span>
          </div>
          <div className="section-heading-actions">
            {canShuffle ? (
              <button className="section-ghost-button" type="button" onClick={handleShuffle}>
                换一组
              </button>
            ) : null}
            <a className="section-link" href={browseAllHref}>
              查看全部顾问
            </a>
          </div>
        </div>
        <p>先给你几位更值得点开的顾问，也可以去全部顾问里慢慢挑。</p>
      </div>
      <div className="persona-grid">
        {visibleItems.map((persona) => (
          <PersonaCard key={persona.href} {...persona} />
        ))}
      </div>
    </section>
  );
}
