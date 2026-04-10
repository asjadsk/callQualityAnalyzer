export type AnalysisSummary = {
  analysis_id: string;
  timestamp: string;
  input_type: string;
  score: number;
  issue_type?: string | null;
  customer_sentiment?: string | null;
  call_context_detected?: boolean | null;
};

export type ScoreItem = {
  rule: string;
  points: number;
  reason: string;
};

export type ScoreBreakdown = {
  total: number;
  items: ScoreItem[];
};

export type AnalysisDetail = {
  analysis_id: string;
  timestamp: string;
  input_type: string;
  score: number;
  score_note?: string | null;
  issue_type?: string | null;
  customer_sentiment?: string | null;
  call_context_detected?: boolean | null;
  raw_audio_path?: string | null;
  raw_transcript_path?: string | null;
  clean_transcript_path?: string | null;
  transcript?: string | null;
  transcript_clean?: string | null;
  analysis?: {
    issue_type?: string | null;
    customer_sentiment?: string | null;
    call_context_detected?: boolean | null;
  };
  score_breakdown?: ScoreBreakdown;
};

export type FetchAnalysesParams = {
  issue_type?: string;
  customer_sentiment?: string;
  call_context_detected?: boolean;
  min_score?: number;
  limit?: number;
  offset?: number;
};
