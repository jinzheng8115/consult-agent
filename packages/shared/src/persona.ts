export type PersonaExpressionDna = {
  tone: string;
  rhythm?: string;
  vocabulary?: string[];
};

export type PersonaProfile = {
  name: string;
  slug: string;
  summary: string;
  mentalModels: string[];
  decisionHeuristics: string[];
  expressionDna: PersonaExpressionDna;
  boundaries: string[];
};
