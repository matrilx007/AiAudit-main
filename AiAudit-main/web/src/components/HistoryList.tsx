import type { HistoryData } from '../types'

interface HistoryListProps {
  data: HistoryData[]
  selectedData: HistoryData | null
  onSelect: (data: HistoryData) => void
  onRefresh: () => void
  onViewReport: (filename: string) => void
  onGenerateReport: (data: HistoryData) => void
}

export default function HistoryList({ data, selectedData, onSelect, onRefresh, onViewReport, onGenerateReport }: HistoryListProps) {
  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-200">
      <div className="p-6 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-900">📊 历史分析数据</h2>
          <button
            onClick={onRefresh}
            className="flex items-center px-3 py-1.5 text-sm bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 transition-colors"
          >
            🔄 刷新
          </button>
        </div>
      </div>

      <div className="p-6">
        {data.length === 0 ? (
          <div className="text-center py-8">
            <div className="text-gray-400 text-4xl mb-4">📂</div>
            <p className="text-gray-500">暂无历史分析数据</p>
            <p className="text-sm text-gray-400 mt-2">
              请先运行代码审计生成分析数据
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {data.map((item) => (
              <div
                key={item.filename}
                onClick={() => onSelect(item)}
                className={`p-4 rounded-lg border transition-all cursor-pointer ${
                  selectedData?.filename === item.filename
                    ? 'border-blue-500 bg-blue-50 ring-2 ring-blue-200'
                    : 'border-gray-200 hover:border-gray-300 hover:shadow-sm hover:bg-gray-50'
                }`}
              >
                <div className="flex items-center justify-between mb-2">
                  <h3
                    className="font-medium text-gray-900 truncate"
                    title={item.display_name}
                  >
                    {item.display_name}
                  </h3>
                  <div className="flex items-center space-x-2">
                    <span
                      className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${
                        item.vulnerabilities_count > 0
                          ? 'bg-red-100 text-red-800'
                          : 'bg-green-100 text-green-800'
                      }`}
                    >
                      {item.vulnerabilities_count > 0
                        ? `${item.vulnerabilities_count} 个漏洞`
                        : '无漏洞'}
                    </span>
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-2 text-sm text-gray-600 mb-3">
                  <div>
                    <span className="text-gray-400">项目：</span>
                    <span className="truncate">{item.project_name}</span>
                  </div>
                  <div>
                    <span className="text-gray-400">文件数：</span>
                    {item.scanned_files}
                  </div>
                  <div>
                    <span className="text-gray-400">分析时间：</span>
                    <span className="truncate">{item.analysis_time}</span>
                  </div>
                </div>

                {/* 操作按钮 */}
                <div className="flex items-center justify-between pt-3 border-t border-gray-100">
                  <div className="flex items-center space-x-2">
                    <button
                      onClick={(e) => {
                        e.stopPropagation() // 防止触发父级的选择事件
                        onGenerateReport(item)
                      }}
                      className="text-sm bg-blue-600 text-white hover:bg-blue-700 px-3 py-1 rounded-md transition-colors"
                    >
                      📄 生成报告
                    </button>

                    <button
                      onClick={(e) => {
                        e.stopPropagation() // 防止触发父级的选择事件
                        onViewReport(item.filename)
                      }}
                      className="text-sm text-green-600 hover:text-green-700 hover:bg-green-50 px-3 py-1 rounded-md transition-colors"
                    >
                      🌐 查看报告
                    </button>
                  </div>

                  {selectedData?.filename === item.filename && (
                    <div className="flex items-center text-sm text-blue-600">
                      <svg className="w-4 h-4 mr-1" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                      </svg>
                      已选中
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}