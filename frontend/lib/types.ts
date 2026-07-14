// TypeScript mirrors of the backend Pydantic contracts (CLAUDE.md "Data
// contracts"). Kept in sync by hand; if the backend shape changes, change here.

export type OutputMode = "brief" | "standard" | "deep" | "comparison";
export type Confidence = "High" | "Medium" | "Low";
export type SectionType = "text" | "comparison_table" | "list";

export interface Plan {
  title: string;
  output_mode: OutputMode;
  objectives: string[];
  subquestions: string[];
  source_preferences: string[];
}

export interface MergedSource {
  id: string; // "S1", "S2", ...
  title: string;
  url: string;
  domain: string;
  source_type: string;
  published_date: string | null;
  snippet: string;
  quality: number; // 1-5
}

export interface ComparisonTable {
  columns: string[];
  rows: string[][];
}

export interface ReportSection {
  heading: string;
  type: SectionType;
  confidence: Confidence;
  body: string | null;
  list_items: string[] | null;
  table: ComparisonTable | null;
}

export interface Report {
  title: string;
  executive_summary: string;
  sections: ReportSection[];
  risks_limitations: string[];
  next_steps: string[];
}

export interface SessionSummary {
  id: string;
  query: string;
  status: string;
  created_at: string;
}

export interface SessionDetail {
  id: string;
  query: string;
  status: string;
  created_at: string;
  plan: Plan | null;
  summary: string | null;
  report: Report | null;
  sources: MergedSource[];
}

export interface CreatedResponse {
  id: string;
  status: string;
}

export interface ProgressEvent {
  seq: number;
  phase: string;
  message: string;
  created_at: string;
}

export interface ProgressFeedResponse {
  id: string;
  status: string;
  events: ProgressEvent[];
}

export interface SessionMetrics {
  id: string;
  sources_retrieved: number;
  sources_used: number;
  high_quality_sources: number;
  citation_coverage: number;
  contradictions_flagged: number;
  time_to_final_seconds: number | null;
  refine_count: number;
}

export interface Benchmark {
  name: string;
  passed: boolean;
  detail: string;
}

export interface Evaluation {
  id: string;
  passed: boolean;
  benchmarks: Benchmark[];
}
