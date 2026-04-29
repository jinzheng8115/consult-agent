export type PersonaExpressionDna = {
  tone: string;
  rhythm?: string;
  vocabulary?: string[];
};

export type PersonaProfile = {
  name: string;
  slug: string;
  summary: string;
  mental_models: string[];
  decision_heuristics: string[];
  expression_dna: PersonaExpressionDna;
  boundaries: string[];
};
