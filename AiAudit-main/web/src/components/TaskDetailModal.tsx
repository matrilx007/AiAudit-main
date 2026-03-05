import { useState, useEffect } from 'react'
import type { TaskInfo } from '../api/client'
import { cancelTask, fetchTaskStatus } from '../api/client'
import { useToast } from './Toast'
import LogViewer from './LogViewer'

interface TaskDetailModalProps {
  isOpen: boolean
  onClose: () => void
  selectedTask: TaskInfo | null
}

export default function TaskDetailModal({ isOpen, onClose, selectedTask }: TaskDetailModalProps) {
  const { addToast } = useToast()
  const [currentTask, setCurrentTask] = useState<TaskInfo | null>(selectedTask)

  // 实时更新任务状态
  useEffect(() => {
    if (!isOpen || !selectedTask) {
      setCurrentTask(selectedTask)
      return
    }

    setCurrentTask(selectedTask)

    // 只有运行中的任务需要实时更新
    if (selectedTask.status !== 'running') {
      return
    }

    const updateTaskStatus = async () => {
      try {
        const result = await fetchTaskStatus(selectedTask.task_id)
        if (result.success) {
          setCurrentTask(result.task)
        }
      } catch (error) {
        console.error('更新任务状态失败:', error)
      }
    }

    // 立即更新一次
    updateTaskStatus()

    // 设置定时更新
    const interval = setInterval(updateTaskStatus, 2000) // 每2秒更新一次

    return () => clearInterval(interval)
  }, [isOpen, selectedTask])

  if (!isOpen || !currentTask) return null

  const handleCancelTask = async () => {
    if (!currentTask) return

    try {
      const result = await cancelTask(currentTask.task_id)

      if (result.success) {
        addToast('任务已取消', 'success')
        onClose() // 关闭弹窗
      } else {
        addToast(result.error || '取消任务失败', 'error')
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : '取消任务失败'
      addToast(message, 'error')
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

  const formatDuration = (startTime?: string, endTime?: string) => {
    if (!startTime) return 'N/A'

    const start = new Date(startTime).getTime()
    const end = endTime ? new Date(endTime).getTime() : Date.now()
    const duration = Math.floor((end - start) / 1000)

    if (duration < 60) return `${duration}秒`
    if (duration < 3600) return `${Math.floor(duration / 60)}分${duration % 60}秒`
    return `${Math.floor(duration / 3600)}时${Math.floor((duration % 3600) / 60)}分`
  }

  return (
    <div className="fixed inset-0 backdrop-blur bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg shadow-xl max-w-6xl w-full max-h-[90vh] overflow-hidden flex flex-col">
        {/* 弹窗头部 */}
        <div className="p-6 border-b bg-gray-50">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <h2 className="text-xl font-semibold text-gray-900">📊 任务详情</h2>
              <span className={`px-3 py-1 rounded-full text-sm font-medium ${getStatusColor(currentTask.status)}`}>
                {currentTask.status.toUpperCase()}
              </span>
            </div>
            <div className="flex items-center space-x-2">
              {currentTask.status === 'running' && (
                <button
                  onClick={handleCancelTask}
                  className="px-3 py-1 text-sm bg-red-600 text-white rounded hover:bg-red-700 transition-colors"
                >
                  取消任务
                </button>
              )}
              <button
                onClick={onClose}
                className="text-gray-400 hover:text-gray-600 transition-colors"
              >
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
          </div>
        </div>

        {/* 弹窗内容 */}
        <div className="flex-1 overflow-y-auto">
          {/* 任务详情部分 */}
          <div className="p-6 border-b">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {/* 基本信息 */}
              <div className="space-y-3">
                <h3 className="text-sm font-medium text-gray-700 border-b pb-1">基本信息</h3>
                <div className="space-y-2 text-sm">
                  <div>
                    <span className="text-gray-500">任务ID:</span>
                    <div className="font-mono text-xs text-gray-800 break-all">{currentTask.task_id}</div>
                  </div>
                  <div>
                    <span className="text-gray-500">创建时间:</span>
                    <div className="text-gray-800">{new Date(currentTask.created_at).toLocaleString()}</div>
                  </div>
                  {currentTask.started_at && (
                    <div>
                      <span className="text-gray-500">开始时间:</span>
                      <div className="text-gray-800">{new Date(currentTask.started_at).toLocaleString()}</div>
                    </div>
                  )}
                  {currentTask.completed_at && (
                    <div>
                      <span className="text-gray-500">完成时间:</span>
                      <div className="text-gray-800">{new Date(currentTask.completed_at).toLocaleString()}</div>
                    </div>
                  )}
                  <div>
                    <span className="text-gray-500">执行时长:</span>
                    <div className="text-gray-800">{formatDuration(currentTask.started_at, currentTask.completed_at)}</div>
                  </div>
                </div>
              </div>

              {/* 执行配置 */}
              <div className="space-y-3">
                <h3 className="text-sm font-medium text-gray-700 border-b pb-1">执行配置</h3>
                <div className="space-y-2 text-sm">
                  <div>
                    <span className="text-gray-500">目标目录:</span>
                    <div className="text-gray-800 font-mono text-xs break-all">{currentTask.args.directory}</div>
                  </div>
                  <div>
                    <span className="text-gray-500">输出目录:</span>
                    <div className="text-gray-800 font-mono text-xs">{currentTask.args.output || '默认'}</div>
                  </div>
                  <div>
                    <span className="text-gray-500">工作线程:</span>
                    <div className="text-gray-800">{currentTask.args.workers}</div>
                  </div>
                  <div>
                    <span className="text-gray-500">架构模式:</span>
                    <div className="text-gray-800">{currentTask.args.architecture}</div>
                  </div>
                </div>

                {/* 优化选项 */}
                <div className="mt-3">
                  <span className="text-gray-500 text-sm">优化选项:</span>
                  <div className="flex flex-wrap gap-1 mt-1">
                    {currentTask.args.skip_deps && (
                      <span className="px-2 py-1 bg-yellow-100 text-yellow-800 rounded text-xs">跳过依赖分析</span>
                    )}
                    {currentTask.args.skip_remediation && (
                      <span className="px-2 py-1 bg-yellow-100 text-yellow-800 rounded text-xs">跳过修复建议</span>
                    )}
                    {currentTask.args.skip_cross_file && (
                      <span className="px-2 py-1 bg-yellow-100 text-yellow-800 rounded text-xs">跳过跨文件分析</span>
                    )}
                    {currentTask.args.enhanced_analysis && (
                      <span className="px-2 py-1 bg-green-100 text-green-800 rounded text-xs">增强分析</span>
                    )}
                    {!currentTask.args.skip_deps && !currentTask.args.skip_remediation &&
                     !currentTask.args.skip_cross_file && !currentTask.args.enhanced_analysis && (
                      <span className="text-gray-400 text-xs">无特殊选项</span>
                    )}
                  </div>
                </div>
              </div>

              {/* 执行状态 */}
              <div className="space-y-3">
                <h3 className="text-sm font-medium text-gray-700 border-b pb-1">执行状态</h3>
                <div className="space-y-2 text-sm">
                  {currentTask.status === 'running' && (
                    <>
                      <div>
                        <span className="text-gray-500">进度:</span>
                        <div className="text-gray-800 font-medium">{currentTask.progress.toFixed(1)}%</div>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                          style={{ width: `${Math.max(currentTask.progress, 5)}%` }}
                        />
                      </div>
                      {currentTask.message && (
                        <div>
                          <span className="text-gray-500">当前消息:</span>
                          <div className="text-gray-800 text-xs break-all">{currentTask.message}</div>
                        </div>
                      )}
                    </>
                  )}

                  {currentTask.status === 'completed' && (
                    <>
                      <div>
                        <span className="text-gray-500">进度:</span>
                        <div className="text-green-600 font-medium">100% 已完成</div>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div className="bg-green-600 h-2 rounded-full w-full" />
                      </div>
                      {currentTask.result && (
                        <>
                          <div>
                            <span className="text-gray-500">扫描文件:</span>
                            <div className="text-gray-800">{currentTask.result.analysis_summary?.scanned_files || 0} 个</div>
                          </div>
                          <div>
                            <span className="text-gray-500">代码行数:</span>
                            <div className="text-gray-800">{currentTask.result.analysis_summary?.scanned_lines || 0} 行</div>
                          </div>
                          <div>
                            <span className="text-gray-500">发现漏洞:</span>
                            <div className={`font-medium ${
                              (currentTask.result.analysis_summary?.vulnerabilities_found || 0) > 0
                                ? 'text-red-600'
                                : 'text-green-600'
                            }`}>
                              {currentTask.result.analysis_summary?.vulnerabilities_found || 0} 个
                            </div>
                          </div>
                          {currentTask.result.data_file && (
                            <div>
                              <span className="text-gray-500">数据文件:</span>
                              <div className="text-gray-800 font-mono text-xs break-all">{currentTask.result.data_file}</div>
                            </div>
                          )}
                        </>
                      )}
                    </>
                  )}

                  {currentTask.status === 'failed' && (
                    <>
                      <div>
                        <span className="text-gray-500">进度:</span>
                        <div className="text-red-600 font-medium">{currentTask.progress.toFixed(1)}% 执行失败</div>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-red-600 h-2 rounded-full transition-all duration-300"
                          style={{ width: `${Math.max(currentTask.progress, 5)}%` }}
                        />
                      </div>
                      <div>
                        <span className="text-gray-500">错误信息:</span>
                        <div className="text-red-600 text-xs break-all bg-red-50 p-2 rounded">{currentTask.error}</div>
                      </div>
                    </>
                  )}

                  {currentTask.status === 'cancelled' && (
                    <>
                      <div>
                        <span className="text-gray-500">进度:</span>
                        <div className="text-gray-600 font-medium">{currentTask.progress.toFixed(1)}% 已取消</div>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-gray-500 h-2 rounded-full transition-all duration-300"
                          style={{ width: `${Math.max(currentTask.progress, 5)}%` }}
                        />
                      </div>
                    </>
                  )}

                  {currentTask.status === 'pending' && (
                    <>
                      <div>
                        <span className="text-gray-500">进度:</span>
                        <div className="text-yellow-600 font-medium">等待执行</div>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div className="bg-yellow-500 h-2 rounded-full w-1" />
                      </div>
                    </>
                  )}
                </div>
              </div>
            </div>
          </div>

          {/* 实时日志部分 */}
          <div className="">
            <LogViewer selectedTask={currentTask} />
          </div>
        </div>
      </div>
    </div>
  )
}