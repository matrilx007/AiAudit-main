import type { HistoryData, ReportFormat, ReportResponse, ReportData } from '../types'

const BASE_URL = 'http://localhost:5000'

// ===== 报告相关API =====

export async function fetchHistory(): Promise<HistoryData[]> {
  const response = await fetch(`${BASE_URL}/api/reports/history`)
  if (!response.ok) {
    throw new Error('获取历史数据失败')
  }
  return response.json()
}

export async function generateReport(filename: string, format: ReportFormat): Promise<ReportResponse> {
  const response = await fetch(`${BASE_URL}/api/reports/generate-report`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      data_file: filename,
      format,
    }),
  })

  if (!response.ok) {
    throw new Error('生成报告失败')
  }

  return response.json()
}

export async function fetchReportData(filename: string): Promise<ReportData> {
  const response = await fetch(`${BASE_URL}/api/reports/render-report/${encodeURIComponent(filename)}`)
  if (!response.ok) {
    throw new Error('获取报告数据失败')
  }
  return response.json()
}

// ===== 命令执行API =====

export interface AuditConfig {
  directory: string
  output?: string
  workers?: number
  architecture?: 'auto' | 'traditional' | 'hierarchical'
  skip_deps?: boolean
  skip_remediation?: boolean
  skip_cross_file?: boolean
  enhanced_analysis?: boolean
}

export interface TaskInfo {
  task_id: string
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'
  command: string
  args: AuditConfig
  created_at: string
  started_at?: string
  completed_at?: string
  progress: number
  message: string
  result?: any
  error?: string
}

export interface TaskListResponse {
  success: boolean
  tasks: TaskInfo[]
  error?: string
}

export interface TaskResponse {
  success: boolean
  task: TaskInfo
  error?: string
}

export interface LogsResponse {
  success: boolean
  logs: string[]
  next_line: number
  error?: string
}

export async function startAuditTask(config: AuditConfig): Promise<{ success: boolean; task_id?: string; message?: string; error?: string }> {
  const response = await fetch(`${BASE_URL}/api/command/audit`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(config),
  })

  if (!response.ok) {
    throw new Error('启动审计任务失败')
  }

  return response.json()
}

export async function fetchAllTasks(): Promise<TaskListResponse> {
  const response = await fetch(`${BASE_URL}/api/command/tasks`)
  if (!response.ok) {
    throw new Error('获取任务列表失败')
  }
  return response.json()
}

export async function fetchTaskStatus(taskId: string): Promise<TaskResponse> {
  const response = await fetch(`${BASE_URL}/api/command/tasks/${taskId}`)
  if (!response.ok) {
    throw new Error('获取任务状态失败')
  }
  return response.json()
}

export async function fetchTaskLogs(taskId: string, sinceLine = 0): Promise<LogsResponse> {
  const response = await fetch(`${BASE_URL}/api/command/tasks/${taskId}/logs?since=${sinceLine}`)
  if (!response.ok) {
    throw new Error('获取任务日志失败')
  }
  return response.json()
}

export async function cancelTask(taskId: string): Promise<{ success: boolean; message?: string; error?: string }> {
  const response = await fetch(`${BASE_URL}/api/command/tasks/${taskId}/cancel`, {
    method: 'POST',
  })

  if (!response.ok) {
    throw new Error('取消任务失败')
  }

  return response.json()
}

export async function getTaskReportFilename(taskId: string): Promise<{ success: boolean; filename?: string; has_report?: boolean; error?: string }> {
  const response = await fetch(`${BASE_URL}/api/command/tasks/${taskId}/report`)

  if (!response.ok) {
    throw new Error('获取任务报告文件名失败')
  }

  return response.json()
}