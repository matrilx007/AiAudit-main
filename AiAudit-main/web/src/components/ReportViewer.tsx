import { useState, useEffect } from 'react'
import type { ReportData, Vulnerability } from '../types'
import { fetchReportData } from '../api/client'
import { useToast } from './Toast'
import { PieChart, BarChart } from './Charts'
import FilterPanel from './FilterPanel'
import MarkdownRenderer from './MarkdownRenderer'

interface ReportViewerProps {
  filename: string
  onBack: () => void
}

type TabType = 'overview' | 'vulnerabilities'

export default function ReportViewer({ filename, onBack }: ReportViewerProps) {
  const [reportData, setReportData] = useState<ReportData | null>(null)
  const [filteredVulnerabilities, setFilteredVulnerabilities] = useState<Vulnerability[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedVuln, setSelectedVuln] = useState<Vulnerability | null>(null)
  const [activeTab, setActiveTab] = useState<TabType>('overview')
  const [showSidebar, setShowSidebar] = useState(true)
  const { addToast } = useToast()

  useEffect(() => {
    loadReportData()
  }, [filename])

  useEffect(() => {
    if (reportData) {
      setFilteredVulnerabilities(reportData.vulnerabilities)
    }
  }, [reportData])

  const loadReportData = async () => {
    try {
      setLoading(true)
      setError(null)
      const data = await fetchReportData(filename)
      setReportData(data)
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : '加载报告数据失败'
      setError(errorMessage)
      addToast(errorMessage, 'error')
    } finally {
      setLoading(false)
    }
  }

  const getSeverityColor = (severity: string) => {
    switch (severity.toLowerCase()) {
      case 'critical':
        return 'text-red-700 bg-red-100 border-red-200'
      case 'high':
        return 'text-orange-700 bg-orange-100 border-orange-200'
      case 'medium':
        return 'text-yellow-700 bg-yellow-100 border-yellow-200'
      case 'low':
        return 'text-green-700 bg-green-100 border-green-200'
      case 'info':
        return 'text-blue-700 bg-blue-100 border-blue-200'
      default:
        return 'text-gray-700 bg-gray-100 border-gray-200'
    }
  }

  const getSeverityIcon = (severity: string) => {
    switch (severity.toLowerCase()) {
      case 'critical':
        return '🚨'
      case 'high':
        return '⚠️'
      case 'medium':
        return '🔶'
      case 'low':
        return '🔵'
      case 'info':
        return 'ℹ️'
      default:
        return '❓'
    }
  }

  const preparePieChartData = () => {
    if (!reportData) return []

    const colorMap = {
      critical: '#dc2626',
      high: '#ea580c',
      medium: '#ca8a04',
      low: '#16a34a',
      info: '#2563eb'
    }

    // 按严重程度顺序排列
    const severityOrder = ['critical', 'high', 'medium', 'low', 'info']

    const result = severityOrder
      .map(severity => ({
        severity,
        count: reportData.statistics.severity_distribution[severity] || 0
      }))
      .filter(item => item.count > 0)
      .map(({ severity, count }) => ({
        name: severity.toUpperCase(),
        value: count,
        color: colorMap[severity as keyof typeof colorMap] || '#6b7280'
      }))

    // 调试输出
    console.log('Pie chart data:', result)
    console.log('Severity distribution:', reportData.statistics.severity_distribution)

    return result
  }

  const prepareBarChartData = () => {
    if (!reportData) return []

    const colors = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4', '#84cc16', '#f97316']

    return Object.entries(reportData.statistics.vulnerability_types)
      .sort(([, a], [, b]) => b - a)
      .slice(0, 8) // 只显示前8个最常见的类型
      .map(([type, count], index) => {
        // 处理长类型名称
        let displayName = type
        if (type.length > 20) {
          displayName = type.substring(0, 17) + '...'
        }

        return {
          name: displayName,
          fullName: type, // 保留完整名称用于tooltip
          value: count,
          color: colors[index % colors.length]
        }
      })
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50">
        <div className="w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="flex items-center justify-center h-64">
            <div className="text-center">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
              <p className="text-gray-600">正在加载报告数据...</p>
            </div>
          </div>
        </div>
      </div>
    )
  }

  if (error || !reportData) {
    return (
      <div className="min-h-screen bg-gray-50">
        <div className="w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="flex items-center justify-center h-64">
            <div className="text-center">
              <div className="text-red-600 text-4xl mb-4">❌</div>
              <h2 className="text-xl font-semibold text-gray-900 mb-2">加载失败</h2>
              <p className="text-gray-600 mb-4">{error}</p>
              <div className="space-x-2">
                <button
                  onClick={loadReportData}
                  className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
                >
                  重试
                </button>
                <button
                  onClick={onBack}
                  className="px-4 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300 transition-colors"
                >
                  返回
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* 头部导航 */}
      <header className="bg-gradient-to-r from-blue-600 to-blue-800 text-white shadow-lg">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center space-x-4">
              <button
                onClick={onBack}
                className="flex items-center text-blue-100 hover:text-white transition-colors"
              >
                <svg className="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 19l-7-7m0 0l7-7m-7 7h18" />
                </svg>
                返回
              </button>
              <div className="text-xl font-bold">🛡️ {reportData.scan_info.project_name} - 安全审计报告</div>
            </div>
            <div className="flex items-center space-x-6">
              <button
                onClick={() => setActiveTab('overview')}
                className={`px-4 py-2 font-medium text-sm rounded-lg transition-colors ${
                  activeTab === 'overview'
                    ? 'bg-blue-700 text-white'
                    : 'text-blue-100 hover:text-white hover:bg-blue-600'
                }`}
              >
                📊 项目概览
              </button>
              <button
                onClick={() => setActiveTab('vulnerabilities')}
                className={`px-4 py-2 font-medium text-sm rounded-lg transition-colors ${
                  activeTab === 'vulnerabilities'
                    ? 'bg-blue-700 text-white'
                    : 'text-blue-100 hover:text-white hover:bg-blue-600'
                }`}
              >
                🔍 漏洞详情 ({reportData.statistics.total_vulnerabilities})
              </button>
            </div>
            <div className="flex items-center space-x-4">
              {activeTab === 'vulnerabilities' && (
                <button
                  onClick={() => setShowSidebar(!showSidebar)}
                  className="text-blue-100 hover:text-white transition-colors text-sm"
                >
                  {showSidebar ? '隐藏过滤器' : '显示过滤器'}
                </button>
              )}
              {activeTab === 'vulnerabilities' && (
                <div className="text-sm text-blue-100">
                  {filteredVulnerabilities.length} / {reportData.statistics.total_vulnerabilities} 个漏洞
                </div>
              )}
          </div>
          </div>
        </div>
      </header>

      <div className="w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {activeTab === 'overview' ? (
          <OverviewTab reportData={reportData} preparePieChartData={preparePieChartData} prepareBarChartData={prepareBarChartData} getSeverityColor={getSeverityColor} getSeverityIcon={getSeverityIcon} />
        ) : (
          <VulnerabilitiesTab
            reportData={reportData}
            filteredVulnerabilities={filteredVulnerabilities}
            setFilteredVulnerabilities={setFilteredVulnerabilities}
            selectedVuln={selectedVuln}
            setSelectedVuln={setSelectedVuln}
            showSidebar={showSidebar}
            getSeverityColor={getSeverityColor}
            getSeverityIcon={getSeverityIcon}
          />
        )}
      </div>
    </div>
  )
}

// 项目概览Tab组件
function OverviewTab({ reportData, preparePieChartData, prepareBarChartData, getSeverityColor, getSeverityIcon }: {
  reportData: ReportData
  preparePieChartData: () => any[]
  prepareBarChartData: () => any[]
  getSeverityColor: (severity: string) => string
  getSeverityIcon: (severity: string) => string
}) {
  return (
    <div className="space-y-6">
      {/* 项目概览 */}
      <div className="bg-white rounded-lg shadow-sm border border-blue-500">
        <div className="p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-6 flex items-center">
            📊 项目概览
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
            <div className="text-center p-4 bg-blue-50 rounded-lg">
              <div className="text-2xl mb-2">📁</div>
              <div className="text-2xl font-bold text-blue-600">{reportData.scan_info.scanned_files}</div>
              <div className="text-sm text-gray-500">扫描文件</div>
            </div>
            <div className="text-center p-4 bg-green-50 rounded-lg">
              <div className="text-2xl mb-2">📝</div>
              <div className="text-2xl font-bold text-green-600">{reportData.scan_info.scanned_lines}</div>
              <div className="text-sm text-gray-500">代码行数</div>
            </div>
            <div className="text-center p-4 bg-orange-50 rounded-lg">
              <div className="text-2xl mb-2">🔍</div>
              <div className="text-2xl font-bold text-orange-600">{reportData.statistics.total_vulnerabilities}</div>
              <div className="text-sm text-gray-500">发现漏洞</div>
            </div>
            <div className="text-center p-4 bg-purple-50 rounded-lg">
              <div className="text-2xl mb-2">⏱️</div>
              <div className="text-2xl font-bold text-purple-600">{reportData.scan_info.scan_duration}</div>
              <div className="text-sm text-gray-500">扫描耗时</div>
            </div>
          </div>

          {/* 严重程度分布 */}
          <div className="border-t border-blue-500 pt-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">严重程度分布</h3>
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
              {['critical', 'high', 'medium', 'low', 'info'].map((severity) => {
                const count = reportData.statistics.severity_distribution[severity] || 0;
                return (
                  <div
                    key={severity}
                    className={`px-4 py-3 rounded-lg border border-blue-500 text-center ${getSeverityColor(severity)}`}
                  >
                    <div className="flex flex-col items-center space-y-1">
                      <span className="text-2xl">{getSeverityIcon(severity)}</span>
                      <span className="font-medium text-sm">{severity.toUpperCase()}</span>
                      <span className="font-bold text-lg">{count}</span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>

      {/* 统计图表 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <div className="bg-white rounded-lg shadow-sm border border-blue-500">
          <div className="p-6">
            <PieChart
              data={preparePieChartData()}
              title="严重程度分布图"
              width={350}
              height={280}
            />
          </div>
        </div>
        <div className="bg-white rounded-lg shadow-sm border border-blue-500">
          <div className="p-6">
            <BarChart
              data={prepareBarChartData()}
              title="漏洞类型分布图"
              height={280}
            />
          </div>
        </div>
      </div>

      {/* 项目信息详情 */}
      <div className="bg-white rounded-lg shadow-sm border border-blue-500">
        <div className="p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">扫描详情</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <div className="space-y-3">
                <div className="flex justify-between">
                  <span className="text-gray-500">项目名称：</span>
                  <span className="font-medium">{reportData.scan_info.project_name}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">扫描时间：</span>
                  <span className="font-medium">{reportData.scan_info.scan_date}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">扫描文件数：</span>
                  <span className="font-medium">{reportData.scan_info.scanned_files} 个</span>
                </div>
                {reportData.scan_info.project_hash && (
                  <div className="flex justify-between">
                    <span className="text-gray-500">项目哈希：</span>
                    <span className="font-mono text-xs">{reportData.scan_info.project_hash.substring(0, 12)}...</span>
                  </div>
                )}
              </div>
            </div>
            <div>
              <div className="space-y-3">
                <div className="flex justify-between">
                  <span className="text-gray-500">代码行数：</span>
                  <span className="font-medium">{reportData.scan_info.scanned_lines.toLocaleString()} 行</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">扫描耗时：</span>
                  <span className="font-medium">{reportData.scan_info.scan_duration}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">发现漏洞：</span>
                  <span className="font-medium">{reportData.statistics.total_vulnerabilities} 个</span>
                </div>
                {reportData.scan_info.architecture_mode && (
                  <div className="flex justify-between">
                    <span className="text-gray-500">扫描架构：</span>
                    <span className="font-medium">{reportData.scan_info.actual_architecture || reportData.scan_info.architecture_mode}</span>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* 系统信息和依赖关系 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* 依赖关系信息 */}
        {reportData.dependency_info && (
          <div className="bg-white rounded-lg shadow-sm border border-blue-500 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
              🔗 依赖关系
            </h3>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-500">依赖图：</span>
                <span className={`font-medium ${reportData.dependency_info.has_dependency_graph ? 'text-green-600' : 'text-gray-600'}`}>
                  {reportData.dependency_info.has_dependency_graph ? '已生成' : '未生成'}
                </span>
              </div>
              {reportData.dependency_info.dependency_summary && (
                <div className="text-gray-600">
                  {reportData.dependency_info.dependency_summary}
                </div>
              )}
            </div>
          </div>
        )}

        {/* 修复信息 */}
        {reportData.remediation_info && (
          <div className="bg-white rounded-lg shadow-sm border border-blue-500 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
              🔧 修复信息
            </h3>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-500">修复建议：</span>
                <span className={`font-medium ${reportData.remediation_info.has_remediation ? 'text-green-600' : 'text-gray-600'}`}>
                  {reportData.remediation_info.has_remediation ? '可用' : '不可用'}
                </span>
              </div>
              {reportData.remediation_info.remediation_count !== undefined && (
                <div className="flex justify-between">
                  <span className="text-gray-500">修复项目：</span>
                  <span className="font-medium">{reportData.remediation_info.remediation_count} 个</span>
                </div>
              )}
            </div>
          </div>
        )}

        {/* 架构信息 */}
        {reportData.architecture_info && (
          <div className="bg-white rounded-lg shadow-sm border border-blue-500 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
              ⚙️ 系统架构
            </h3>
            <div className="space-y-2 text-sm">
              {reportData.architecture_info.requested_mode && (
                <div className="flex justify-between">
                  <span className="text-gray-500">请求模式：</span>
                  <span className="font-medium">{reportData.architecture_info.requested_mode}</span>
                </div>
              )}
              {reportData.architecture_info.actual_mode && (
                <div className="flex justify-between">
                  <span className="text-gray-500">实际模式：</span>
                  <span className="font-medium">{reportData.architecture_info.actual_mode}</span>
                </div>
              )}
              {reportData.architecture_info.performance_comparison_enabled !== undefined && (
                <div className="flex justify-between">
                  <span className="text-gray-500">性能比较：</span>
                  <span className={`font-medium ${reportData.architecture_info.performance_comparison_enabled ? 'text-green-600' : 'text-gray-600'}`}>
                    {reportData.architecture_info.performance_comparison_enabled ? '已启用' : '已禁用'}
                  </span>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* 性能统计 */}
      {reportData.performance_summary && reportData.performance_summary.performance_stats && (
        <div className="bg-white rounded-lg shadow-sm border border-blue-500">
          <div className="p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">⚡ 性能统计</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {Object.entries(reportData.performance_summary.performance_stats).map(([mode, stats]: [string, any]) => (
                <div key={mode} className="bg-gray-50 rounded p-4">
                  <h4 className="font-medium text-gray-900 mb-3 capitalize">{mode} 模式</h4>
                  <div className="space-y-2 text-sm">
                    <div className="flex justify-between">
                      <span className="text-gray-500">调用次数：</span>
                      <span className="font-medium">{stats.calls || 0}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">总耗时：</span>
                      <span className="font-medium">{(stats.total_time || 0).toFixed(2)}秒</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">平均耗时：</span>
                      <span className="font-medium">{(stats.avg_time || 0).toFixed(2)}秒</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

// 漏洞详情Tab组件 - 过滤器左+详情中+列表右布局
function VulnerabilitiesTab({
  reportData,
  filteredVulnerabilities,
  setFilteredVulnerabilities,
  selectedVuln,
  setSelectedVuln,
  showSidebar,
  getSeverityColor,
  getSeverityIcon
}: {
  reportData: ReportData
  filteredVulnerabilities: Vulnerability[]
  setFilteredVulnerabilities: (vulns: Vulnerability[]) => void
  selectedVuln: Vulnerability | null
  setSelectedVuln: (vuln: Vulnerability | null) => void
  showSidebar: boolean
  getSeverityColor: (severity: string) => string
  getSeverityIcon: (severity: string) => string
}) {
  return (
    <div className="flex relative w-full gap-4 h-[calc(100vh-160px)]">
      {/* 左侧过滤器 */}
      {showSidebar && (
        <div className="w-72 flex-shrink-0 border border-blue-500 rounded-lg">
          <FilterPanel
            vulnerabilities={reportData.vulnerabilities}
            onFilterChange={setFilteredVulnerabilities}
          />
        </div>
      )}

      {/* 中间详情面板 - 增大区域 */}
      <div className="flex-1 bg-white border border-blue-500 rounded-lg overflow-hidden">
        {selectedVuln ? (
          <div className="h-full flex flex-col">
            {/* 详情头部 */}
            <div className="p-4 border-b border-blue-500 bg-gray-50">
              <div className="flex items-start justify-between">
                <div className="flex items-start space-x-3">
                  <span className="text-2xl">{getSeverityIcon(selectedVuln.severity)}</span>
                  <div>
                    <h2 className="text-lg font-semibold text-gray-900 leading-tight">{selectedVuln.title}</h2>
                    <div className="flex items-center space-x-3 mt-2">
                      <span className={`px-3 py-1 rounded text-sm font-medium border border-blue-500 ${getSeverityColor(selectedVuln.severity)}`}>
                        {selectedVuln.severity.toUpperCase()}
                      </span>
                      {selectedVuln.cvss4_score && (
                        <span className="px-3 py-1 bg-blue-100 text-blue-800 rounded text-sm font-medium">
                          CVSS {selectedVuln.cvss4_score}
                        </span>
                      )}
                      <span className="text-sm text-gray-500">{selectedVuln.vulnerability_type}</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* 详情内容 - 单栏布局 */}
            <div className="flex-1 overflow-y-auto p-6">
              <div className="space-y-8">
                {/* 基本信息 */}
                <div>
                  <h3 className="text-lg font-semibold text-gray-900 mb-4 border-b border-blue-500 pb-2">📝 基本信息</h3>
                  <div className="space-y-4">
                    <div>
                      <div className="text-sm font-medium text-gray-500 mb-2">漏洞描述</div>
                      <p className="text-sm text-gray-900 leading-relaxed bg-gray-50 p-3 rounded">
                        {selectedVuln.description}
                      </p>
                    </div>
                    <div className="grid grid-cols-2 gap-6">
                      <div>
                        <div className="text-sm font-medium text-gray-500 mb-2">文件路径</div>
                        <div className="text-sm font-mono text-gray-900 break-all bg-gray-50 p-3 rounded">
                          {selectedVuln.file_path}
                        </div>
                      </div>
                      <div>
                        <div className="text-sm font-medium text-gray-500 mb-2">代码行号</div>
                        <div className="text-sm font-mono text-gray-900 bg-gray-50 p-3 rounded">
                          第 {selectedVuln.start_line} - {selectedVuln.end_line} 行
                        </div>
                      </div>
                    </div>
                    <div>
                      <div className="text-sm font-medium text-gray-500 mb-2">漏洞类型</div>
                      <div className="text-sm text-gray-900 bg-gray-50 p-3 rounded">
                        {selectedVuln.vulnerability_type}
                      </div>
                    </div>
                  </div>
                </div>

                {/* 安全分类与评分 */}
                <div>
                  <h3 className="text-lg font-semibold text-gray-900 mb-4 border-b border-blue-500 pb-2">🏷️ 安全分类与评分</h3>
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    {/* 左栏：安全分类 */}
                    <div className="space-y-4">
                      {selectedVuln.cwe_id && (
                        <div>
                          <div className="text-sm font-medium text-gray-500 mb-2">CWE编号</div>
                          <span className="inline-block font-mono bg-orange-100 text-orange-800 px-3 py-2 rounded">
                            {selectedVuln.cwe_id}
                          </span>
                        </div>
                      )}
                      {selectedVuln.owasp_category && (
                        <div>
                          <div className="text-sm font-medium text-gray-500 mb-2">OWASP分类</div>
                          <div className="text-sm text-gray-900 bg-gray-50 p-3 rounded">
                            {selectedVuln.owasp_category}
                          </div>
                        </div>
                      )}
                      {selectedVuln.confidence !== undefined && (
                        <div>
                          <div className="text-sm font-medium text-gray-500 mb-2">检测置信度</div>
                          <div className="flex items-center space-x-3 bg-gray-50 p-3 rounded">
                            <div className="flex-1 bg-gray-200 rounded-full h-3">
                              <div
                                className="bg-blue-600 h-3 rounded-full transition-all"
                                style={{ width: `${selectedVuln.confidence * 100}%` }}
                              ></div>
                            </div>
                            <span className="text-sm font-medium text-gray-900 min-w-[3rem]">
                              {Math.round(selectedVuln.confidence * 100)}%
                            </span>
                          </div>
                        </div>
                      )}
                    </div>

                    {/* 右栏：CVSS评分 */}
                    {selectedVuln.cvss4_score && (
                      <div>
                        <div className="text-sm font-medium text-gray-500 mb-2">CVSS 4.0 评分</div>
                        <div className="bg-blue-50 border border-blue-500 rounded-lg p-4">
                          <div className="grid grid-cols-2 gap-4 mb-4">
                            <div className="text-center">
                              <div className="text-3xl font-bold text-blue-900">{selectedVuln.cvss4_score}</div>
                              <div className="text-sm text-blue-600">评分 (满分10)</div>
                            </div>
                            <div className="text-center">
                              <div className="text-xl font-bold text-blue-900">{selectedVuln.cvss4_severity}</div>
                              <div className="text-sm text-blue-600">风险等级</div>
                            </div>
                          </div>
                          {selectedVuln.cvss4_vector && (
                            <div>
                              <div className="text-sm font-medium text-blue-600 mb-2">CVSS向量字符串</div>
                              <div className="font-mono text-xs text-blue-900 bg-blue-100 p-3 rounded break-all">
                                {selectedVuln.cvss4_vector}
                              </div>
                            </div>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                </div>

                {/* 具体修复方案 - 使用 Markdown 渲染 */}
                {selectedVuln.specific_remediation && selectedVuln.specific_remediation !== '无具体修复方案' && (
                  <div>
                    <h3 className="text-lg font-semibold text-gray-900 mb-4 border-b border-blue-500 pb-2">⚙️ 修复方案</h3>
                    <div className="bg-blue-50 border-l-4 border-blue-400 p-4 rounded-r">
                      <MarkdownRenderer
                        content={selectedVuln.specific_remediation}
                        className="text-blue-800"
                      />
                    </div>
                    {/* 显示修复范围信息 */}
                    {(selectedVuln.remediation_line_range || selectedVuln.remediation_file_path) && (
                      <div className="mt-3 p-3 bg-blue-100 rounded border border-blue-500">
                        <div className="text-sm text-blue-700">
                          <strong>修复范围:</strong>
                          {selectedVuln.remediation_file_path && (
                            <div className="font-mono text-xs mt-1">
                              文件: {selectedVuln.remediation_file_path}
                            </div>
                          )}
                          {selectedVuln.remediation_line_range && (
                            <div className="font-mono text-xs mt-1">
                              行范围: {selectedVuln.remediation_line_range}
                            </div>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {/* 代码片段 */}
                {selectedVuln.snippet && (
                  <div>
                    <h3 className="text-lg font-semibold text-gray-900 mb-4 border-b border-blue-500 pb-2">💻 相关代码</h3>
                    <div className="bg-gray-900 text-gray-100 rounded-lg overflow-hidden">
                      <div className="px-4 py-3 bg-gray-800 text-sm text-gray-300 border-b border-gray-700 flex items-center justify-between">
                        <span>{selectedVuln.file_path.split('/').pop()} (第{selectedVuln.start_line}-{selectedVuln.end_line}行)</span>
                        <span className="text-xs text-gray-400">源代码片段</span>
                      </div>
                      <pre className="p-4 text-sm overflow-x-auto max-h-96 leading-relaxed">
                        <code>{selectedVuln.snippet}</code>
                      </pre>
                    </div>
                  </div>
                )}

                {/* 依赖关系信息 */}
                {selectedVuln.metadata?.dependency_info && (
                  <div>
                    <h3 className="text-lg font-semibold text-gray-900 mb-4 border-b border-blue-500 pb-2">🔗 依赖关系</h3>
                    <div className="bg-gray-50 border border-blue-500 rounded-lg p-4">
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                          <div className="text-sm font-medium text-gray-500 mb-2">依赖项</div>
                          <div className="text-sm text-gray-900">
                            {selectedVuln.metadata.dependency_info.dependencies?.length > 0
                              ? selectedVuln.metadata.dependency_info.dependencies.join(', ')
                              : '无依赖项'
                            }
                          </div>
                        </div>
                        <div>
                          <div className="text-sm font-medium text-gray-500 mb-2">被依赖项</div>
                          <div className="text-sm text-gray-900">
                            {selectedVuln.metadata.dependency_info.dependents?.length > 0
                              ? selectedVuln.metadata.dependency_info.dependents.join(', ')
                              : '无被依赖项'
                            }
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                )}

                {/* 参考链接 */}
                {selectedVuln.references && selectedVuln.references.length > 0 && (
                  <div>
                    <h3 className="text-lg font-semibold text-gray-900 mb-4 border-b border-blue-500 pb-2">🔗 参考资料</h3>
                    <div className="space-y-2">
                      {selectedVuln.references.map((ref, idx) => (
                        <a
                          key={idx}
                          href={ref}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="block text-blue-600 hover:text-blue-800 text-sm underline break-all hover:bg-blue-50 p-3 rounded transition-colors"
                        >
                          🌐 {ref}
                        </a>
                      ))}
                    </div>
                  </div>
                )}

                {/* 技术详情与元数据 */}
                {selectedVuln.metadata && Object.keys(selectedVuln.metadata).length > 0 && (
                  <div>
                    <h3 className="text-lg font-semibold text-gray-900 mb-4 border-b border-blue-500 pb-2">📋 技术详情</h3>
                    <div className="bg-gray-50 border border-blue-500 rounded-lg p-4">
                      <details>
                        <summary className="cursor-pointer text-sm font-medium text-gray-700 hover:text-gray-900">
                          点击查看完整元数据
                        </summary>
                        <pre className="mt-3 text-xs text-gray-600 whitespace-pre-wrap overflow-x-auto bg-white p-3 rounded border border-blue-500">
                          {JSON.stringify(selectedVuln.metadata, null, 2)}
                        </pre>
                      </details>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        ) : (
          <div className="h-full flex items-center justify-center text-gray-500">
            <div className="text-center">
              <div className="text-6xl mb-4">🔍</div>
              <h3 className="text-lg font-medium mb-2">选择漏洞查看详情</h3>
              <p className="text-sm">从右侧列表中点击任意漏洞项目</p>
            </div>
          </div>
        )}
      </div>

      {/* 右侧漏洞列表 - 紧凑布局 */}
      <div className="w-80 flex-shrink-0 bg-white border border-blue-500 rounded-lg overflow-hidden">
        <div className="p-3 border-b border-blue-500 bg-gray-50">
          <h2 className="font-semibold text-gray-900 text-sm">
            漏洞列表 ({filteredVulnerabilities.length})
          </h2>
        </div>

        <div className="overflow-y-auto h-full">
          {filteredVulnerabilities.length === 0 ? (
            <div className="text-center py-8">
              <div className="text-gray-400 text-3xl mb-2">🔍</div>
              <p className="text-sm text-gray-600">没有匹配的漏洞</p>
            </div>
          ) : (
            <div className="divide-y divide-blue-300">
              {filteredVulnerabilities.map((vuln, index) => (
                <div
                  key={vuln.id || index}
                  className={`p-3 cursor-pointer transition-colors hover:bg-gray-50 ${
                    selectedVuln?.id === vuln.id ? 'bg-blue-50 border-r-4' : ''
                  }`}
                  onClick={() => setSelectedVuln(vuln)}
                >
                  <div className="flex items-start space-x-2">
                    <span className="text-lg mt-0.5 flex-shrink-0">{getSeverityIcon(vuln.severity)}</span>
                    <div className="flex-1 min-w-0">
                      <h3 className="font-medium text-gray-900 text-sm truncate leading-tight">
                        {vuln.title}
                      </h3>
                      <p className="text-xs text-gray-500 mt-1 line-clamp-2 leading-relaxed">
                        {vuln.description}
                      </p>
                      <div className="flex items-center justify-between mt-2">
                        <span className={`px-2 py-0.5 rounded text-xs font-medium ${getSeverityColor(vuln.severity)}`}>
                          {vuln.severity.toUpperCase()}
                        </span>
                        {vuln.cvss4_score && (
                          <span className="text-xs text-blue-600 font-medium">
                            {vuln.cvss4_score}
                          </span>
                        )}
                      </div>
                      <div className="text-xs text-gray-400 mt-1 font-mono truncate">
                        {vuln.file_path.split('/').pop()}:{vuln.start_line}
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}