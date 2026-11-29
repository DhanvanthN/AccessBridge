export type ScanStatus = "pending" | "running" | "completed" | "failed";

export interface UserPublic {
  id: string;
  email: string;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface ViolationNode {
  id: string;
  html: string;
  target_selector: string;
  failure_summary: string;
  remediation_guidance: string;
}

export interface Violation {
  id: string;
  rule_id: string;
  impact: string;
  description: string;
  help: string;
  help_url: string;
  wcag_tags: string[];
  affected_node_count: number;
  nodes: ViolationNode[];
}

export interface ScanSummary {
  id: string;
  target_url: string;
  status: ScanStatus;
  started_at: string;
  completed_at: string | null;
  scanner_version: string | null;
  error_message: string | null;
  passes_count: number;
  incomplete_count: number;
  inapplicable_count: number;
  violation_count: number | null;
}

export interface ScanDetail extends ScanSummary {
  violations: Violation[];
}

export interface ScanCreateResponse {
  scan: ScanSummary;
  message: string;
}

export interface ScanListResponse {
  items: ScanSummary[];
  total: number;
  limit: number;
  offset: number;
}

export interface DashboardStats {
  total_scans: number;
  distinct_urls: number;
  total_violations: number;
  passes_count: number;
  automated_pass_ratio: number | null;
  by_status: Record<string, number>;
  impacts: Record<string, number>;
  latest: ScanSummary | null;
  recent: ScanSummary[];
}

export interface ComparedRule {
  rule_id: string;
  status: "new" | "resolved" | "persistent";
  baseline_impact: string | null;
  current_impact: string | null;
  impact_change: "increased" | "decreased" | "unchanged" | "n/a";
  baseline_node_count: number;
  current_node_count: number;
  help: string;
  description: string;
  wcag_tags: string[];
}

export interface ScanComparison {
  baseline: ScanSummary;
  current: ScanSummary;
  same_url: boolean;
  disclaimer: string;
  new_count: number;
  resolved_count: number;
  persistent_count: number;
  severity_changed_count: number;
  violation_delta: number;
  items: ComparedRule[];
}

export interface ApiErrorBody {
  detail?: string | Array<{ msg?: string; loc?: unknown[] }>;
}