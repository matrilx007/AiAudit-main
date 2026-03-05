import { useState } from 'react'
import type { HistoryData, ReportFormat } from '../types'

interface ReportGeneratorProps {
  selectedData: HistoryData | null
  onGenerateReport: (format: ReportFormat) => Promise<void>
  isInModal?: boolean
}

const reportFormats: { format: ReportFormat; label: string; icon: string; description: string }[] = [
  { format: 'html', label: 'HTML 报告', icon: '🌐', description: '适合在线查看的网页格式' },
  { format: 'excel', label: 'Excel 报告', icon: '📊', description: '适合数据分析的表格格式' },
  { format: 'word', label: 'Word 报告', icon: '📝', description: '适合打印的文档格式' },
  { format: 'json', label: 'JSON 数据', icon: '📋', description: '适合程序处理的数据格式' },
  { format: 'txt', label: 'TXT 文本', icon: '📄', description: '纯文本格式' },
]

export default function ReportGenerator({ selectedData, onGenerateReport, isInModal = false }: ReportGeneratorProps) {
  const [generatingFormat, setGeneratingFormat] = useState<ReportFormat | null>(null)

  const handleGenerate = async (format: ReportFormat) => {
    if (!selectedData || generatingFormat) return

    setGeneratingFormat(format)
    try {
      await onGenerateReport(format)
    } finally {
      setGeneratingFormat(null)
    }
  }

  return (
    <div className={isInModal ? '' : 'bg-white rounded-lg shadow-sm border border-gray-200'}>
      {!isInModal && (
        <div className="p-6 border-b border-gray-200">
          <h2 className="text-lg font-semibold text-gray-900">📄 报告生成</h2>
        </div>
      )}

      <div className={isInModal ? '' : 'p-6'}>
        {!selectedData ? (
          <div className="text-center py-8">
            <div className="text-gray-400 text-4xl mb-4">📋</div>
            <p className="text-gray-500 mb-2">请先选择分析数据</p>
            <p className="text-sm text-gray-400">
              从左侧列表中选择要生成报告的分析数据
            </p>
          </div>
        ) : (
          <>
            <div className="bg-blue-50 rounded-lg p-4 mb-6 border border-blue-200">
              <h3 className="font-medium text-blue-900 mb-2">已选择数据</h3>
              <div className="text-sm text-blue-800">
                <div className="grid grid-cols-1 gap-2">
                  <div>
                    <span className="font-medium">项目：</span>
                    {selectedData.project_name}
                  </div>
                  <div>
                    <span className="font-medium">分析时间：</span>
                    {selectedData.analysis_time}
                  </div>
                  <div>
                    <span className="font-medium">漏洞数量：</span>
                    <span className={selectedData.vulnerabilities_count > 0 ? 'text-red-700' : 'text-green-700'}>
                      {selectedData.vulnerabilities_count} 个
                    </span>
                  </div>
                  <div>
                    <span className="font-medium">扫描文件：</span>
                    {selectedData.scanned_files} 个
                  </div>
                </div>
              </div>
            </div>

            <div className="space-y-3">
              <h4 className="text-sm font-medium text-gray-700 mb-3">选择报告格式：</h4>

              {reportFormats.map((item) => (
                <button
                  key={item.format}
                  onClick={() => handleGenerate(item.format)}
                  disabled={generatingFormat !== null}
                  className={`w-full flex items-center justify-between p-4 rounded-lg border transition-all ${
                    generatingFormat === item.format
                      ? 'border-blue-500 bg-blue-50'
                      : 'border-gray-200 hover:border-gray-300 hover:shadow-sm'
                  } ${generatingFormat && generatingFormat !== item.format ? 'opacity-50' : ''}`}
                >
                  <div className="flex items-center space-x-3">
                    <span className="text-2xl">{item.icon}</span>
                    <div className="text-left">
                      <div className="font-medium text-gray-900">{item.label}</div>
                      <div className="text-sm text-gray-500">{item.description}</div>
                    </div>
                  </div>

                  <div className="flex items-center">
                    {generatingFormat === item.format ? (
                      <div className="flex items-center space-x-2">
                        <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>
                        <span className="text-sm text-blue-600">生成中...</span>
                      </div>
                    ) : (
                      <svg className="w-5 h-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                      </svg>
                    )}
                  </div>
                </button>
              ))}
            </div>

            <div className="mt-6 p-4 bg-gray-50 rounded-lg">
              <div className="flex items-start space-x-2">
                <svg className="w-5 h-5 text-blue-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <div className="text-sm text-gray-600">
                  <p className="font-medium mb-1">提示：</p>
                  <ul className="space-y-1 text-xs">
                    <li>• 报告将保存在项目的 reports/ 目录中</li>
                    <li>• HTML 报告包含交互式图表和详细信息</li>
                    <li>• Excel 报告便于进一步分析和筛选</li>
                  </ul>
                </div>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  )
}