import { useState, useEffect } from 'react'
import type { HistoryData, ReportFormat } from '../types'
import HistoryList from '../components/HistoryList'
import ReportGeneratorModal from '../components/ReportGeneratorModal'
import { useToast } from '../components/Toast'
import { fetchHistory, generateReport } from '../api/client'
import { useNavigate } from 'react-router-dom'

function DashboardPage() {
  const [historyData, setHistoryData] = useState<HistoryData[]>([])
  const [selectedData, setSelectedData] = useState<HistoryData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [showReportModal, setShowReportModal] = useState(false)
  const { addToast } = useToast()
  const navigate = useNavigate()

  useEffect(() => {
    loadHistoryData()
  }, [])

  const loadHistoryData = async () => {
    try {
      setLoading(true)
      setError(null)
      const data = await fetchHistory()
      setHistoryData(data)
      if (data.length > 0) {
        addToast('历史数据加载成功', 'success')
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : '加载历史数据失败'
      setError(errorMessage)
      addToast(errorMessage, 'error')
    } finally {
      setLoading(false)
    }
  }

  const handleGenerateReport = async (format: ReportFormat) => {
    if (!selectedData) return

    try {
      const result = await generateReport(selectedData.filename, format)
      if (result.success) {
        addToast(result.message || `${format.toUpperCase()} 报告生成成功`, 'success')
        setShowReportModal(false)
      } else {
        addToast(result.error || '报告生成失败', 'error')
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : '生成报告失败'
      addToast(errorMessage, 'error')
    }
  }

  const handleOpenReportModal = (data: HistoryData) => {
    setSelectedData(data)
    setShowReportModal(true)
  }

  const handleViewReport = (filename: string) => {
    navigate(`/report/${encodeURIComponent(filename)}`)
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">正在加载历史数据...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="text-red-600 text-4xl mb-4">❌</div>
          <h2 className="text-xl font-semibold text-gray-900 mb-2">加载失败</h2>
          <p className="text-gray-600 mb-4">{error}</p>
          <button
            onClick={loadHistoryData}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
          >
            重试
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="w-full">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900 mb-2">📊 报告仪表板</h1>
        <p className="text-gray-600">查看和管理历史分析数据，生成各类安全审计报告</p>
      </div>

      <HistoryList
        data={historyData}
        selectedData={selectedData}
        onSelect={setSelectedData}
        onRefresh={loadHistoryData}
        onViewReport={handleViewReport}
        onGenerateReport={handleOpenReportModal}
      />

      {/* 报告生成弹窗 */}
      <ReportGeneratorModal
        isOpen={showReportModal}
        onClose={() => setShowReportModal(false)}
        selectedData={selectedData}
        onGenerateReport={handleGenerateReport}
      />
    </div>
  )
}

export default DashboardPage