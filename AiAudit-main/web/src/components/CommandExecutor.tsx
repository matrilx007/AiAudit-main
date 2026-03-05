import { useState } from 'react'
import type { AuditConfig } from '../api/client'
import { startAuditTask } from '../api/client'
import { useToast } from './Toast'

interface CommandExecutorProps {
  onTaskCreated: (taskId: string) => void
}

export default function CommandExecutor({ onTaskCreated }: CommandExecutorProps) {
  const { addToast } = useToast()
  const [isExecuting, setIsExecuting] = useState(false)
  const [config, setConfig] = useState<AuditConfig>({
    directory: '',
    output: '',
    workers: 2,
    architecture: 'auto',
    skip_deps: false,
    skip_remediation: false,
    skip_cross_file: false,
    enhanced_analysis: false
  })

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!config.directory.trim()) {
      addToast('请输入目标目录', 'error')
      return
    }

    setIsExecuting(true)

    try {
      const result = await startAuditTask(config)

      if (result.success && result.task_id) {
        addToast('审计任务已启动', 'success')
        onTaskCreated(result.task_id)
      } else {
        addToast(result.error || '启动任务失败', 'error')
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : '启动任务失败'
      addToast(message, 'error')
    } finally {
      setIsExecuting(false)
    }
  }

  const handleInputChange = (field: keyof AuditConfig, value: string | number | boolean) => {
    setConfig(prev => ({
      ...prev,
      [field]: value
    }))
  }

  return (
    <div className="bg-white rounded-lg shadow-sm border p-6">
      <div className="flex items-center mb-6">
        <div className="text-xl font-semibold text-gray-900">🚀 启动代码审计</div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        {/* 基本配置 */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label htmlFor="directory" className="block text-sm font-medium text-gray-700 mb-2">
              目标目录 *
            </label>
            <input
              type="text"
              id="directory"
              value={config.directory}
              onChange={(e) => handleInputChange('directory', e.target.value)}
              placeholder="例如: ./my-project"
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              required
            />
          </div>

          <div>
            <label htmlFor="output" className="block text-sm font-medium text-gray-700 mb-2">
              输出目录
            </label>
            <input
              type="text"
              id="output"
              value={config.output}
              onChange={(e) => handleInputChange('output', e.target.value)}
              placeholder="例如: ./reports (默认)"
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>
        </div>

        {/* 高级配置 */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label htmlFor="workers" className="block text-sm font-medium text-gray-700 mb-2">
              工作线程数
            </label>
            <input
              type="number"
              id="workers"
              min="1"
              max="16"
              value={config.workers}
              onChange={(e) => handleInputChange('workers', parseInt(e.target.value) || 2)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          <div>
            <label htmlFor="architecture" className="block text-sm font-medium text-gray-700 mb-2">
              架构模式
            </label>
            <select
              id="architecture"
              value={config.architecture}
              onChange={(e) => handleInputChange('architecture', e.target.value as 'auto' | 'traditional' | 'hierarchical')}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              <option value="auto">自动选择</option>
              <option value="traditional">传统架构</option>
              <option value="hierarchical">分层架构</option>
            </select>
          </div>
        </div>

        {/* 优化选项 */}
        <div className="space-y-3">
          <div className="text-sm font-medium text-gray-700">优化选项</div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <label className="flex items-center space-x-2 text-sm">
              <input
                type="checkbox"
                checked={config.skip_deps}
                onChange={(e) => handleInputChange('skip_deps', e.target.checked)}
                className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              />
              <span>跳过依赖分析（提高速度）</span>
            </label>

            <label className="flex items-center space-x-2 text-sm">
              <input
                type="checkbox"
                checked={config.skip_remediation}
                onChange={(e) => handleInputChange('skip_remediation', e.target.checked)}
                className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              />
              <span>跳过修复建议</span>
            </label>

            <label className="flex items-center space-x-2 text-sm">
              <input
                type="checkbox"
                checked={config.skip_cross_file}
                onChange={(e) => handleInputChange('skip_cross_file', e.target.checked)}
                className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              />
              <span>跳过跨文件分析</span>
            </label>

            <label className="flex items-center space-x-2 text-sm">
              <input
                type="checkbox"
                checked={config.enhanced_analysis}
                onChange={(e) => handleInputChange('enhanced_analysis', e.target.checked)}
                className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              />
              <span>启用增强分析</span>
            </label>
          </div>
        </div>

        {/* 提交按钮 */}
        <div className="pt-4 border-t">
          <button
            type="submit"
            disabled={isExecuting}
            className={`w-full px-6 py-3 rounded-lg font-medium transition-colors ${
              isExecuting
                ? 'bg-gray-400 cursor-not-allowed text-white'
                : 'bg-blue-600 hover:bg-blue-700 text-white'
            }`}
          >
            {isExecuting ? (
              <div className="flex items-center justify-center space-x-2">
                <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                <span>启动中...</span>
              </div>
            ) : (
              '开始审计'
            )}
          </button>
        </div>
      </form>

      {/* 帮助信息 */}
      <div className="mt-6 p-4 bg-blue-50 rounded-lg">
        <div className="text-sm text-blue-800">
          <div className="font-medium mb-2">💡 使用提示：</div>
          <ul className="space-y-1 text-xs">
            <li>• 目标目录可以是相对路径（如 ./my-project）或绝对路径</li>
            <li>• 自动选择架构会根据项目大小自动选择最优架构</li>
            <li>• 启用优化选项可以显著提高分析速度，适用于快速检查</li>
            <li>• 工作线程数建议设置为CPU核心数的1-2倍</li>
          </ul>
        </div>
      </div>
    </div>
  )
}