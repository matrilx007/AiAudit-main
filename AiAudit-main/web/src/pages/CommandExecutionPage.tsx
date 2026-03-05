import CommandPage from '../components/CommandPage'

function CommandExecutionPage() {
  return (
    <div className="w-full">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900 mb-2">🚀 命令执行中心</h1>
        <p className="text-gray-600">启动新的代码安全审计任务，实时监控执行状态</p>
      </div>

      <CommandPage />
    </div>
  )
}

export default CommandExecutionPage