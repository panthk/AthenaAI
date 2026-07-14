// Example prompts (PRD §14.1) — click to fill the prompt box.
const EXAMPLES = [
  "Compare LangGraph, CrewAI, and AutoGen for multi-agent workflows",
  "What are the tradeoffs between REST and GraphQL for building APIs?",
  "Summarize recent advances in underwater object detection",
  "What are the most promising humanoid robotics companies right now?",
];

export function ExamplePrompts({ onPick }: { onPick: (q: string) => void }) {
  return (
    <div className="space-y-2">
      <p className="text-sm font-medium text-gray-500">Try an example:</p>
      <div className="flex flex-wrap gap-2">
        {EXAMPLES.map((ex) => (
          <button
            key={ex}
            type="button"
            onClick={() => onPick(ex)}
            className="rounded-full border border-gray-300 bg-white px-3 py-1.5 text-sm text-gray-700 hover:border-athena hover:text-athena"
          >
            {ex}
          </button>
        ))}
      </div>
    </div>
  );
}
