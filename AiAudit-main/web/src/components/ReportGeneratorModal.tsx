import { useState } from 'react'
import type { HistoryData, ReportFormat } from '../types'
import ReportGenerator from './ReportGenerator'

interface ReportGeneratorModalProps {
  isOpen: boolean
  onClose: () => void
  selectedData: HistoryData | null
  onGenerateReport: (format: ReportFormat) => Promise<void>
}

export default function ReportGeneratorModal({
  isOpen,
  onClose,
  selectedData,
  onGenerateReport
}: ReportGeneratorModalProps) {
  if (!isOpen) return null

  return (
    <div className="fixed inset-0 backdrop-blur bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl max-w-5xl w-full mx-4 max-h-[80vh] overflow-y-auto">
        <div className="p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-semibold text-gray-900">生成报告</h2>
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-gray-600 transition-colors"
            >
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          <ReportGenerator
            selectedData={selectedData}
            onGenerateReport={onGenerateReport}
            isInModal={true}
          />
        </div>
      </div>
    </div>
  )
}