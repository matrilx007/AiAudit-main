import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import type { TaskInfo } from '../api/client'
import { fetchAllTasks, getTaskReportFilename } from '../api/client'
import { useToast } from './Toast'

interface TaskMonitorProps {
  activeTaskId?: string
  onTaskSelect: (task: TaskInfo) => void
}

export default function TaskMonitor({ activeTaskId, onTaskSelect }: TaskMonitorProps) {
  const { addToast } = useToast()
  const navigate = useNavigate()
  const [tasks, setTasks] = useState<TaskInfo[]>([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)

  useEffect(() => {
    loadTasks()
    // 设置自动刷新
    const interval = setInterval(loadTasks, 3000)
    return () => clearInterval(interval)
  }, [])

  const loadTasks = async () => {
    try {
      if (!loading) setRefreshing(true)
      const result = await fetchAllTasks()

      if (result.success) {
        setTasks(result.tasks.sort((a, b) =>
          new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
        ))
      } else {
        addToast(result.error || '获取任务列表失败', 'error')
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : '获取任务列表失败'
      addToast(message, 'error')
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }

  const getStatusColor = (status: TaskInfo['status']) => {
    switch (status) {
      case 'running':
        return 'bg-blue-100 text-blue-800'
      case 'completed':
        return 'bg-green-100 text-green-800'
      case 'failed':
        return 'bg-red-100 text-red-800'
      case 'cancelled':
        return 'bg-gray-100 text-gray-800'
      default:
        return 'bg-yellow-100 text-yellow-800'
    }
  }

  const getStatusIcon = (status: TaskInfo['status']) => {
    switch (status) {
      case 'running':
        return '🔄'
      case 'completed':
        return '✅'
      case 'failed':
        return '❌'
      case 'cancelled':
        return '⏹️'
      default:
        return '⏳'
    }
  }

  const formatDuration = (startTime?: string, endTime?: string) => {
    if (!startTime) return 'N/A'

    const start = new Date(startTime).getTime()
    const end = endTime ? new Date(endTime).getTime() : Date.now()
    const duration = Math.floor((end - start) / 1000)

    if (duration < 60) return `${duration}秒`
    if (duration < 3600) return `${Math.floor(duration / 60)}分${duration % 60}秒`
    return `${Math.floor(duration / 3600)}时${Math.floor((duration % 3600) / 60)}分`
  }

  const handleViewReport = async (task: TaskInfo) => {
    try {
      const result = await getTaskReportFilename(task.task_id)
      if (result.success && result.has_report && result.filename) {
        // 导航到报告详情页面
        navigate(`/report/${encodeURIComponent(result.filename)}`)
      } else {
        addToast('该任务还没有生成报告文件', 'info')
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : '获取报告文件失败'
      addToast(message, 'error')
    }
  }

  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow-sm border p-6">
        <div className="flex items-center justify-center h-32">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
          <span className="ml-3 text-gray-600">加载任务列表...</span>
        </div>
      </div>
    )
  }

  return (
    <div className="bg-white rounded-lg shadow-sm border">
      <div className="p-4 border-b">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <span className="text-lg font-semibold text-gray-900">📋 任务监控</span>
            {refreshing && (
              <div className="w-4 h-4 border-2 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
            )}
          </div>
          <div className="text-sm text-gray-500">
            {tasks.length} 个任务
          </div>
        </div>
      </div>

      <div className="max-h-96 overflow-y-auto">
        {tasks.length === 0 ? (
          <div className="p-8 text-center text-gray-500">
            <div className="text-4xl mb-2">📝</div>
            <p>暂无任务记录</p>
            <p className="text-sm">启动第一个代码审计任务吧</p>
          </div>
        ) : (
          <div className="divide-y">
            {tasks.map((task) => (
              <div
                key={task.task_id}
                className={`p-3 hover:bg-gray-50 cursor-pointer transition-colors border-l-4 ${
                  activeTaskId === task.task_id ? 'border-blue-500 bg-blue-50' : 'border-transparent'
                }`}
                onClick={() => onTaskSelect(task)}
              >
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center space-x-2">
                    <span className="text-lg">{getStatusIcon(task.status)}</span>
                    <span
                      className={`px-2 py-1 rounded-full text-xs font-medium ${getStatusColor(task.status)}`}
                    >
                      {task.status.toUpperCase()}
                    </span>
                  </div>
                  <span className="text-xs text-gray-500">
                    {new Date(task.created_at).toLocaleString('zh-CN', {
                      month: 'short',
                      day: 'numeric',
                      hour: '2-digit',
                      minute: '2-digit'
                    })}
                  </span>
                </div>

                <div className="text-sm text-gray-900 font-medium truncate mb-1">
                  任务 {task.task_id.slice(0, 8)}...
                </div>

                <div className="text-xs text-gray-600 truncate mb-2">
                  📁 {task.args.directory}
                </div>

                {task.status === 'running' && (
                  <div className="mb-2">
                    <div className="flex items-center justify-between text-xs text-gray-600 mb-1">
                      <span>{task.progress.toFixed(1)}%</span>
                      <span>{formatDuration(task.started_at)}</span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-1.5">
                      <div
                        className="bg-blue-600 h-1.5 rounded-full transition-all duration-300"
                        style={{ width: `${Math.max(task.progress, 5)}%` }}
                      ></div>
                    </div>
                  </div>
                )}

                {task.status === 'completed' && task.result && (
                  <div className="space-y-2">
                    <div className="text-xs text-gray-600">
                      <span className="text-green-600">✓</span> 完成 -
                      {task.result.analysis_summary?.scanned_files || 0} 文件,
                      {task.result.analysis_summary?.vulnerabilities_found || 0} 漏洞
                    </div>
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                        handleViewReport(task)
                      }}
                      className="w-full text-xs bg-green-100 text-green-700 hover:bg-green-200 px-2 py-1 rounded-md transition-colors flex items-center justify-center space-x-1"
                    >
                      <span>📄</span>
                      <span>查看报告</span>
                    </button>
                  </div>
                )}

                {task.status === 'failed' && (
                  <div className="text-xs text-red-600 truncate">
                    ❌ 失败: {task.error}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}