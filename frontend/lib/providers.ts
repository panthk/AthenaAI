// LLM provider options shown in the UI. Only `available` ones are selectable;
// Anthropic is shown but disabled ("coming soon"). The `id` of a selectable
// provider is what gets sent to the backend, which validates it too.

export type ProviderId = "ollama" | "gemini" | "anthropic";

export interface ProviderOption {
  id: ProviderId;
  label: string;
  blurb: string;
  available: boolean;
}

export const PROVIDERS: ProviderOption[] = [
  {
    id: "ollama",
    label: "Ollama",
    blurb: "Free local model — needs Ollama running",
    available: true,
  },
  {
    id: "gemini",
    label: "Google Gemini",
    blurb: "Free hosted API — needs a Gemini key",
    available: true,
  },
  {
    id: "anthropic",
    label: "Anthropic Claude",
    blurb: "Coming soon",
    available: false,
  },
];

// The provider selected by default (first available).
export const DEFAULT_PROVIDER: ProviderId =
  PROVIDERS.find((p) => p.available)?.id ?? "ollama";
