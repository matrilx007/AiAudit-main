export interface HistoryData {
  filename: string
  filepath: string
  display_name: string
  analysis_time: string
  vulnerabilities_count: number
  scanned_files: number
  project_name: string
}

export type ReportFormat = 'txt' | 'json' | 'excel' | 'html' | 'word'

export interface ReportResponse {
  success: boolean
  report_path?: string
  message?: string
  error?: string
}

export interface GeneralAdvice {
  title?: string
  description?: string
  advice?: string
}

export interface Vulnerability {
  id: string
  title: string
  vulnerability_type: string
  severity: 'critical' | 'high' | 'medium' | 'low' | 'info'
  description: string
  file_path: string
  start_line: number
  end_line: number
  snippet?: string
  cvss4_score?: number
  cvss4_vector?: string
  cvss4_severity?: string
  cwe_id?: string
  owasp_category?: string
  confidence?: number
  recommendation?: string
  specific_remediation?: string
  general_advice?: GeneralAdvice
  remediation_line_range?: string
  remediation_file_path?: string
  references?: string[]
  metadata: Record<string, any>
}

export interface ScanInfo {
  project_name: string
  scan_date: string
  scanned_files: number
  scanned_lines: number
  scan_duration: string
  project_hash?: string
  architecture_mode?: string
  actual_architecture?: string
}

export interface Statistics {
  total_vulnerabilities: number
  severity_distribution: Record<string, number>
  vulnerability_types: Record<string, number>
}

export interface DependencyInfo {
  has_dependency_graph?: boolean
  dependency_summary?: string
}

export interface RemediationInfo {
  has_remediation?: boolean
  remediation_count?: number
}

export interface ArchitectureInfo {
  requested_mode?: string
  actual_mode?: string
  performance_comparison_enabled?: boolean
  architecture_details?: Record<string, any>
}

export interface PerformanceSummary {
  current_mode?: string
  performance_stats?: Record<string, any>
  architecture_config?: Record<string, any>
}

export interface ReportData {
  scan_info: ScanInfo
  statistics: Statistics
  vulnerabilities: Vulnerability[]
  dependency_info?: DependencyInfo
  remediation_info?: RemediationInfo
  architecture_info?: ArchitectureInfo
  full_analysis_results?: Record<string, any>
  performance_summary?: PerformanceSummary
}