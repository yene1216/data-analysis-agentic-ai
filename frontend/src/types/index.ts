export interface User {
  id: string; email: string; username: string; full_name?: string; role: string; is_active: boolean; created_at: string;
}
export interface Workspace {
  id: string; name: string; description?: string; owner_id: string; created_at: string; updated_at: string;
}
export interface Dataset {
  id: string; workspace_id: string; name: string; original_filename?: string; source_type: string;
  status: 'uploading' | 'processing' | 'ready' | 'error'; row_count?: number; column_count?: number;
  file_size_bytes?: number; quality_score?: number; version: number; schema_info?: SchemaInfo;
  profile?: DatasetProfile; created_at: string; error_message?: string;
}
export interface SchemaInfo {
  columns: ColumnInfo[]; row_count: number; column_count: number;
}
export interface ColumnInfo {
  name: string; dtype: string; nullable: boolean; unique_count: number; sample_values: string[];
}
export interface DatasetProfile {
  summary: { row_count: number; column_count: number; duplicate_rows: number; total_missing: number; missing_pct: number; memory_bytes: number; memory_human: string; };
  column_types: { numeric: string[]; categorical: string[]; datetime: string[]; potential_ids: string[]; };
  columns: ColumnProfile[];
  quality: { score: number; issues: QualityIssue[]; };
}
export interface ColumnProfile {
  name: string; dtype: string; missing_count: number; missing_pct: number; unique_count: number;
  is_numeric: boolean; is_datetime: boolean; min?: number; max?: number; mean?: number; median?: number; std?: number; outlier_count?: number;
  top_values?: Record<string, number>;
}
export interface QualityIssue { column?: string; issue: string; detail: string; severity: 'low' | 'medium' | 'high'; }

export interface Conversation {
  id: string; workspace_id: string; title?: string; active_dataset_id?: string; created_at: string;
}
export interface Message {
  id: string; conversation_id: string; role: 'user' | 'assistant' | 'system'; content: string;
  metadata?: { artifacts?: Artifact[]; run_id?: string; }; created_at: string;
}
export interface AgentRun {
  id: string; conversation_id: string; workspace_id: string; user_prompt: string; status: string;
  plan?: object; final_response?: string; total_tool_calls: number; total_iterations: number;
  execution_time_ms?: number; error_message?: string; created_at: string;
}
export interface Artifact {
  artifact_type: 'chart' | 'table' | 'csv' | 'excel' | 'parquet' | 'sql' | 'report' | 'dataset';
  chart_type?: 'bar' | 'line' | 'scatter' | 'histogram' | 'heatmap' | 'boxplot' | 'pie';
  title?: string; name?: string; data?: unknown[]; x_column?: string; y_column?: string;
  color_column?: string; filename?: string; download_key?: string; columns?: string[];
}

export interface StreamEvent {
  event: 'thinking' | 'tool_start' | 'tool_end' | 'message' | 'error' | 'done';
  data: {
    message?: string; tool?: string; args?: Record<string, unknown>; success?: boolean;
    elapsed_ms?: number; result_preview?: string; error?: string; response?: string;
    artifacts?: Artifact[]; tool_calls?: number; iterations?: number;
  };
}
export interface ToolStep { tool: string; status: 'running' | 'done' | 'error'; elapsed_ms?: number; error?: string; }

export interface TokenResponse { access_token: string; refresh_token: string; token_type: string; }
