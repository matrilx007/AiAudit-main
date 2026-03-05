import { useState, useEffect } from 'react'
import type { Vulnerability } from '../types'
import { cn } from '../utils/cn'

interface FilterPanelProps {
  vulnerabilities: Vulnerability[]
  onFilterChange: (filtered: Vulnerability[]) => void
}

interface Filters {
  severities: Set<string>
  types: Set<string>
  searchTerm: string
}

export default function FilterPanel({ vulnerabilities, onFilterChange }: FilterPanelProps) {
  // 获取所有漏洞类型
  const allTypes = Array.from(new Set(vulnerabilities.map(v => v.vulnerability_type)))

  const [filters, setFilters] = useState<Filters>({
    severities: new Set(['critical', 'high', 'medium', 'low', 'info']),
    types: new Set(allTypes),
    searchTerm: ''
  })

  // 当漏洞数据变化时，重新初始化过滤器
  useEffect(() => {
    const newAllTypes = Array.from(new Set(vulnerabilities.map(v => v.vulnerability_type)))
    setFilters(prev => ({
      ...prev,
      types: new Set(newAllTypes)
    }))
  }, [vulnerabilities])

  // 当过滤条件变化时，应用过滤
  useEffect(() => {
    applyFilters(filters)
  }, [filters, vulnerabilities])

  const applyFilters = (currentFilters: Filters) => {
    const filtered = vulnerabilities.filter(vuln => {
      const severityMatch = currentFilters.severities.has(vuln.severity)
      const typeMatch = currentFilters.types.has(vuln.vulnerability_type)
      const searchMatch = currentFilters.searchTerm === '' ||
        vuln.title.toLowerCase().includes(currentFilters.searchTerm.toLowerCase()) ||
        vuln.description.toLowerCase().includes(currentFilters.searchTerm.toLowerCase()) ||
        vuln.file_path.toLowerCase().includes(currentFilters.searchTerm.toLowerCase())

      return severityMatch && typeMatch && searchMatch
    })

    onFilterChange(filtered)
  }

  const handleSeverityChange = (severity: string, checked: boolean) => {
    const newSeverities = new Set(filters.severities)
    if (checked) {
      newSeverities.add(severity)
    } else {
      newSeverities.delete(severity)
    }

    setFilters(prev => ({ ...prev, severities: newSeverities }))
  }

  const handleTypeChange = (type: string, checked: boolean) => {
    const newTypes = new Set(filters.types)
    if (checked) {
      newTypes.add(type)
    } else {
      newTypes.delete(type)
    }

    setFilters(prev => ({ ...prev, types: newTypes }))
  }

  const handleSearchChange = (searchTerm: string) => {
    setFilters(prev => ({ ...prev, searchTerm }))
  }

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical': return 'border-red-500 bg-red-500'
      case 'high': return 'border-orange-500 bg-orange-500'
      case 'medium': return 'border-yellow-500 bg-yellow-500'
      case 'low': return 'border-green-500 bg-green-500'
      case 'info': return 'border-blue-500 bg-blue-500'
      default: return 'border-gray-500 bg-gray-500'
    }
  }

  const getSeverityUncheckedColor = (severity: string) => {
    switch (severity) {
      case 'critical': return 'border-red-300 bg-white'
      case 'high': return 'border-orange-300 bg-white'
      case 'medium': return 'border-yellow-300 bg-white'
      case 'low': return 'border-green-300 bg-white'
      case 'info': return 'border-blue-300 bg-white'
      default: return 'border-gray-300 bg-white'
    }
  }

  const getSeverityLabel = (severity: string) => {
    switch (severity) {
      case 'critical': return '严重'
      case 'high': return '高危'
      case 'medium': return '中危'
      case 'low': return '低危'
      case 'info': return '信息'
      default: return severity
    }
  }

  return (
    <div className="bg-white rounded-lg border border-blue-500 p-6">
      <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
        🔍 漏洞过滤器
      </h3>

      {/* 搜索框 */}
      <div className="mb-6">
        <label className="block text-sm font-medium text-gray-700 mb-2">搜索</label>
        <div className="relative">
          <input
            type="text"
            placeholder="搜索标题、描述或文件路径..."
            value={filters.searchTerm}
            onChange={(e) => handleSearchChange(e.target.value)}
            className="w-full pl-10 pr-3 py-2 border border-blue-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm"
          />
          <svg
            className="absolute left-3 top-2.5 h-4 w-4 text-gray-400"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        </div>
      </div>

      {/* 严重程度过滤 */}
      <div className="mb-6">
        <label className="block text-sm font-medium text-gray-700 mb-2">严重程度</label>
        <div className="space-y-2">
          {['critical', 'high', 'medium', 'low', 'info'].map(severity => {
            const isChecked = filters.severities.has(severity);
            return (
              <label key={severity} className="flex items-center cursor-pointer">
                <div
                  className={cn(
                    'w-4 h-4 border-2 rounded mr-2 flex items-center justify-center transition-all duration-200',
                    isChecked ? getSeverityColor(severity) + ' text-white' : getSeverityUncheckedColor(severity) + ' text-transparent'
                  )}
                  onClick={() => handleSeverityChange(severity, !isChecked)}
                >
                  {isChecked && (
                    <svg className="w-3 h-3 fill-current" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                    </svg>
                  )}
                </div>
                <span className="text-sm text-gray-700 select-none">
                  {getSeverityLabel(severity)} ({vulnerabilities.filter(v => v.severity === severity).length})
                </span>
              </label>
            );
          })}
        </div>
      </div>

      {/* 漏洞类型过滤 */}
      <div className="mb-6">
        <label className="block text-sm font-medium text-gray-700 mb-2">漏洞类型</label>
        <div className="space-y-2 max-h-48 overflow-y-auto">
          {allTypes.map(type => (
            <label key={type} className="flex items-center">
              <input
                type="checkbox"
                checked={filters.types.has(type)}
                onChange={(e) => handleTypeChange(type, e.target.checked)}
                className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
              />
              <span className="ml-2 text-sm text-gray-700 truncate" title={type}>
                {type.length > 20 ? `${type.substring(0, 20)}...` : type}
              </span>
            </label>
          ))}
        </div>
      </div>

      {/* 统计信息 */}
      <div className="pt-4 border-t border-blue-500">
        <div className="text-sm text-gray-500">
          <div>总数: {vulnerabilities.length}</div>
          <div>已筛选: {vulnerabilities.filter(v =>
            filters.severities.has(v.severity) &&
            filters.types.has(v.vulnerability_type) &&
            (filters.searchTerm === '' ||
              v.title.toLowerCase().includes(filters.searchTerm.toLowerCase()) ||
              v.description.toLowerCase().includes(filters.searchTerm.toLowerCase()) ||
              v.file_path.toLowerCase().includes(filters.searchTerm.toLowerCase()))
          ).length}</div>
        </div>
      </div>
    </div>
  )
}