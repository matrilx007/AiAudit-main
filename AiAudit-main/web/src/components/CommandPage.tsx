import { useState } from 'react'
import type { TaskInfo } from '../api/client'
import CommandExecutor from './CommandExecutor'
import TaskMonitor from './TaskMonitor'
import TaskDetailModal from './TaskDetailModal'

export default function CommandPage() {
  const [selectedTask, setSelectedTask] = useState<TaskInfo | null>(null)
  const [activeTaskId, setActiveTaskId] = useState<string>()
  const [showTaskModal, setShowTaskModal] = useState(false)

  const handleTaskCreated = (taskId: string) => {
    setActiveTaskId(taskId)
    // 将在TaskMonitor的下一次刷新中自动选择这个任务
  }

  const handleTaskSelect = (task: TaskInfo) => {
    setSelectedTask(task)
    setActiveTaskId(task.task_id)
    setShowTaskModal(true)
  }

  return (
    <div className="flex relative w-full gap-4">
      {/* 左侧：命令执行区域 */}
      <div className='flex-1'>
        <CommandExecutor onTaskCreated={handleTaskCreated} />
      </div>

      {/* 右侧：任务监控列表 */}
      <div className='w-80'>
        <TaskMonitor
          activeTaskId={activeTaskId}
          onTaskSelect={handleTaskSelect}
        />
      </div>

      {/* 任务详情弹窗 */}
      <TaskDetailModal
        isOpen={showTaskModal}
        onClose={() => setShowTaskModal(false)}
        selectedTask={selectedTask}
      />
    </div>
  )
}