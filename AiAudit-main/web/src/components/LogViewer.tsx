import { useState, useEffect, useRef } from 'react'
import type { TaskInfo } from '../api/client'
import { fetchTaskLogs } from '../api/client'

interface LogViewerProps {
  selectedTask: TaskInfo | null
}

export default function LogViewer({ selectedTask }: LogViewerProps) {
  const [logs, setLogs] = useState<string[]>([])
  const [loading, setLoading] = useState(false)
  const [isConnected, setIsConnected] = useState(false)
  const [autoScroll, setAutoScroll] = useState(true)
  const logsEndRef = useRef<HTMLDivElement>(null)
  const wsRef = useRef<WebSocket | null>(null)
  const lastLogLineRef = useRef(0)

  // 自动滚动到底部
  useEffect(() => {
    if (autoScroll && logsEndRef.current) {
      logsEndRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [logs, autoScroll])

  // WebSocket连接管理
  useEffect(() => {
    if (!selectedTask || selectedTask.status === 'completed' || selectedTask.status === 'failed') {
      disconnectWebSocket()
      return
    }

    connectWebSocket()
    return () => disconnectWebSocket()
  }, [selectedTask])

  // 定期轮询日志（作为WebSocket的备用方案）
  useEffect(() => {
    if (!selectedTask) {
      setLogs([])
      return
    }

    // 首次加载日志
    loadTaskLogs()

    // 如果WebSocket未连接，使用轮询
    const interval = setInterval(() => {
      if (!isConnected) {
        loadTaskLogs()
      }
    }, 2000)

    return () => clearInterval(interval)
  }, [selectedTask, isConnected])

  const connectWebSocket = () => {
    if (!selectedTask || wsRef.current) return

    try {
      const wsUrl = `ws://localhost:5000`
      const ws = new WebSocket(wsUrl)

      ws.onopen = () => {
        setIsConnected(true)
        console.log('WebSocket连接成功')

        // 加入任务房间监听日志
        ws.send(JSON.stringify({
          type: 'join_task',
          task_id: selectedTask.task_id
        }))
      }

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data)

          if (data.type === 'task_log' && data.task_id === selectedTask.task_id) {
            setLogs(prev => [...prev, data.message])
          } else if (data.type === 'task_status' && data.task_id === selectedTask.task_id) {
            // 处理状态更新
            console.log('任务状态更新:', data.status)
          }
        } catch (e) {
          console.error('解析WebSocket消息失败:', e)
        }
      }

      ws.onclose = () => {
        setIsConnected(false)
        wsRef.current = null
        console.log('WebSocket连接关闭')
      }

      ws.onerror = (error) => {
        console.error('WebSocket错误:', error)
        setIsConnected(false)
      }

      wsRef.current = ws
    } catch (error) {
      console.error('创建WebSocket连接失败:', error)
      setIsConnected(false)
    }
  }

  const disconnectWebSocket = () => {
    if (wsRef.current) {
      wsRef.current.close()
      wsRef.current = null
    }
    setIsConnected(false)
  }

  const loadTaskLogs = async () => {
    if (!selectedTask || loading) return

    setLoading(true)
    try {
      const result = await fetchTaskLogs(selectedTask.task_id, lastLogLineRef.current)

      if (result.success) {
        const newLogs = result.logs || []
        if (newLogs.length > 0) {
          setLogs(prev => [...prev, ...newLogs])
          lastLogLineRef.current = result.next_line || lastLogLineRef.current + newLogs.length
        }
      }
    } catch (error) {
      console.error('加载任务日志失败:', error)
    } finally {
      setLoading(false)
    }
  }

  const clearLogs = () => {
    setLogs([])
    lastLogLineRef.current = 0
  }

  const formatLogMessage = (log: string) => {
    // 尝试解析日志等级和内容
    const patterns = [
      /^\[(.*?)\]\s*(ERROR|WARN|INFO|DEBUG)\s*:\s*(.*)$/,
      /^(ERROR|WARN|INFO|DEBUG)\s*:\s*(.*)$/,
      /^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\s+\|\s+(\w+)\s+\|\s+(.*)$/
    ]

    for (const pattern of patterns) {
      const match = log.match(pattern)
      if (match) {
        const level = match[1] || match[2]
        const message = match[2] || match[3] || match[1]
        return { level: level?.toUpperCase(), message }
      }
    }

    return { level: 'INFO', message: log }
  }

  const getLogLevelColor = (level: string) => {
    switch (level?.toUpperCase()) {
      case 'ERROR':
        return 'text-red-600'
      case 'WARN':
        return 'text-yellow-600'
      case 'INFO':
        return 'text-blue-600'
      case 'DEBUG':
        return 'text-gray-500'
      default:
        return 'text-gray-700'
    }
  }

  if (!selectedTask) {
    return (
      <div className="bg-white rounded-lg shadow-sm border">
        <div className="p-4 border-b">
          <div className="text-lg font-semibold text-gray-900">📜 实时日志</div>
        </div>
        <div className="p-8 text-center text-gray-500">
          <div className="text-4xl mb-2">📋</div>
          <p>请选择一个任务查看日志</p>
        </div>
      </div>
    )
  }

  return (
    <div className="bg-white">
      <div className="p-4 border-b">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <span className="text-lg font-semibold text-gray-900">📜 实时日志</span>
            <div className="flex items-center space-x-2">
              <div className={`w-2 h-2 rounded-full ${
                isConnected ? 'bg-green-500' : 'bg-gray-400'
              }`}></div>
              <span className="text-xs text-gray-500">
                {isConnected ? 'WebSocket已连接' : '使用轮询模式'}
              </span>
            </div>
          </div>

          <div className="flex items-center space-x-2">
            <label className="flex items-center space-x-1 text-sm">
              <input
                type="checkbox"
                checked={autoScroll}
                onChange={(e) => setAutoScroll(e.target.checked)}
                className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              />
              <span>自动滚动</span>
            </label>

            <button
              onClick={clearLogs}
              className="px-3 py-1 text-sm bg-gray-100 text-gray-700 rounded hover:bg-gray-200 transition-colors"
            >
              清空
            </button>
          </div>
        </div>

        <div className="text-sm text-gray-600 mt-1">
          任务: {selectedTask.task_id.slice(0, 8)}... | 状态: {selectedTask.status}
        </div>
      </div>

      <div className="h-80 overflow-y-auto bg-gray-900 font-mono text-sm">
        {logs.length === 0 ? (
          <div className="p-4 text-center text-gray-500">
            {loading ? '加载日志中...' : '暂无日志'}
          </div>
        ) : (
          <div className="p-2 space-y-1">
            {logs.map((log, index) => {
              const { level, message } = formatLogMessage(log)
              return (
                <div
                  key={index}
                  className="flex items-start space-x-2 text-xs leading-relaxed"
                >
                  <span className="text-gray-400 flex-shrink-0 w-12">
                    {String(index + 1).padStart(3, '0')}
                  </span>
                  <span className={`flex-shrink-0 w-12 font-medium ${getLogLevelColor(level)}`}>
                    {level}
                  </span>
                  <span className="text-gray-300 break-all">
                    {message}
                  </span>
                </div>
              )
            })}
            <div ref={logsEndRef} />
          </div>
        )}

        {loading && (
          <div className="absolute bottom-2 right-2">
            <div className="w-4 h-4 border-2 border-blue-500 border-t-transparent rounded-full animate-spin"></div>
          </div>
        )}
      </div>
    </div>
  )
}