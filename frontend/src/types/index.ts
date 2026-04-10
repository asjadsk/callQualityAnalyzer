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
  source_analysis_id?: string | null;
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
  insights?: {
    summary?: string;
    coaching_feedback?: string[];
    risk_flag?: { level: string; reason: string };
  } | null;
};

export type FetchAnalysesParams = {
  issue_type?: string;
  customer_sentiment?: string;
  call_context_detected?: boolean;
  min_score?: number;
  limit?: number;
  offset?: number;
};

export type BatchItem = {
  analysis_id: string;
  score: number;
  issue_type?: string | null;
  customer_sentiment?: string | null;
  risk_level?: string | null;
};

export type BatchReport = {
  total_calls: number;
  avg_score: number;
  high_risk_calls: number;
  issue_type_distribution: Record<string, number>;
  sentiment_distribution: Record<string, number>;
  items: BatchItem[];
};
