import React from 'react'

interface MarkdownRendererProps {
  content: string
  className?: string
}

export default function MarkdownRenderer({ content, className = '' }: MarkdownRendererProps) {
  // 简单的 markdown 解析函数
  const parseMarkdown = (text: string): string => {
    let html = text

    // 转义 HTML 特殊字符
    html = html
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')

    // 代码块 ```
    html = html.replace(/```(\w+)?\n([\s\S]*?)```/g, '<pre class="bg-gray-900 text-gray-100 p-4 rounded-lg overflow-x-auto my-4"><code class="language-$1">$2</code></pre>')

    // 行内代码 `code`
    html = html.replace(/`([^`]+)`/g, '<code class="bg-gray-200 text-gray-800 px-2 py-1 rounded text-sm">$1</code>')

    // 标题 ##
    html = html.replace(/^## (.+)$/gm, '<h2 class="text-lg font-semibold text-gray-900 mt-6 mb-3">$1</h2>')
    html = html.replace(/^# (.+)$/gm, '<h1 class="text-xl font-bold text-gray-900 mt-6 mb-4">$1</h1>')
    html = html.replace(/^### (.+)$/gm, '<h3 class="text-base font-medium text-gray-900 mt-4 mb-2">$3</h3>')

    // 粗体 **text**
    html = html.replace(/\*\*([^*]+)\*\*/g, '<strong class="font-semibold">$1</strong>')

    // 斜体 *text*
    html = html.replace(/\*([^*]+)\*/g, '<em class="italic">$1</em>')

    // 列表项 - item 或 1. item
    html = html.replace(/^[\s]*[-*+]\s+(.+)$/gm, '<li class="ml-4 mb-1">• $1</li>')
    html = html.replace(/^[\s]*\d+\.\s+(.+)$/gm, '<li class="ml-4 mb-1 list-decimal">$1</li>')

    // 包装连续的 li 标签为 ul
    html = html.replace(/(<li[^>]*>.*<\/li>\s*)+/gs, '<ul class="space-y-1 my-3">$&</ul>')

    // 链接 [text](url)
    html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" class="text-blue-600 hover:text-blue-800 underline" target="_blank" rel="noopener noreferrer">$1</a>')

    // 换行
    html = html.replace(/\n\n/g, '</p><p class="mb-3">')
    html = html.replace(/\n/g, '<br>')

    // 包装段落
    if (html && !html.startsWith('<')) {
      html = '<p class="mb-3">' + html + '</p>'
    }

    return html
  }

  const htmlContent = parseMarkdown(content)

  return (
    <div
      className={`prose prose-sm max-w-none ${className}`}
      dangerouslySetInnerHTML={{ __html: htmlContent }}
    />
  )
}