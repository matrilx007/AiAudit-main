import { cn } from '../utils/cn'

interface ChartData {
  name: string
  value: number
  color: string
  fullName?: string // 用于显示完整名称
}

interface PieChartProps {
  data: ChartData[]
  title?: string
  width?: number
  height?: number
}

export function PieChart({ data, title, width = 200, height = 200 }: PieChartProps) {
  const total = data.reduce((sum, item) => sum + item.value, 0)

  // 调试输出
  console.log('PieChart received data:', data)
  console.log('Total value:', total)

  // 如果没有数据或总值为0，显示空状态
  if (!data.length || total === 0) {
    return (
      <div className="flex flex-col">
        {title && <h3 className="text-lg font-semibold mb-6 text-center text-gray-900">{title}</h3>}
        <div className="flex items-center justify-center" style={{ width, height }}>
          <div className="text-center text-gray-500">
            <div className="text-3xl mb-2">📊</div>
            <div className="text-sm">暂无数据</div>
          </div>
        </div>
      </div>
    )
  }

  const radius = Math.min(width, height) / 2 - 20 // 增加边距
  const centerX = width / 2
  const centerY = height / 2

  console.log('Chart dimensions:', { width, height, radius, centerX, centerY })

  let currentAngle = -90 // 从顶部开始

  const slices = data.map((item, index) => {
    const percentage = item.value / total
    const angle = percentage * 360
    const startAngle = currentAngle
    const endAngle = currentAngle + angle

    // 计算路径
    const startAngleRad = (startAngle * Math.PI) / 180
    const endAngleRad = (endAngle * Math.PI) / 180

    const largeArcFlag = angle > 180 ? 1 : 0

    const x1 = centerX + radius * Math.cos(startAngleRad)
    const y1 = centerY + radius * Math.sin(startAngleRad)
    const x2 = centerX + radius * Math.cos(endAngleRad)
    const y2 = centerY + radius * Math.sin(endAngleRad)

    let pathData
    if (angle >= 360) {
      // 完整圆形
      pathData = `M ${centerX} ${centerY - radius} A ${radius} ${radius} 0 1 1 ${centerX} ${centerY + radius} A ${radius} ${radius} 0 1 1 ${centerX} ${centerY - radius} Z`
    } else if (angle < 1) {
      // 角度太小，显示为一条线
      pathData = `M ${centerX} ${centerY} L ${x1} ${y1} L ${x2} ${y2} Z`
    } else {
      // 正常扇形
      pathData = `M ${centerX} ${centerY} L ${x1} ${y1} A ${radius} ${radius} 0 ${largeArcFlag} 1 ${x2} ${y2} Z`
    }

    // 调试输出
    console.log(`Slice ${index}:`, {
      item: item.name,
      value: item.value,
      percentage: percentage,
      angle: angle,
      startAngle: startAngle,
      endAngle: endAngle,
      x1: x1,
      y1: y1,
      x2: x2,
      y2: y2,
      pathData: pathData
    })

    currentAngle += angle

    return {
      path: pathData,
      color: item.color,
      percentage: (percentage * 100).toFixed(1),
      name: item.name,
      value: item.value
    }
  })

  return (
    <div className="flex flex-col">
      {title && <h3 className="text-lg font-semibold mb-6 text-center text-gray-900">{title}</h3>}

      <div className="flex flex-col lg:flex-row items-center justify-center gap-8">
        <svg width={width} height={height} className="transform">
          {slices.map((slice, index) => (
            <g key={index}>
              <path
                d={slice.path}
                fill={slice.color}
                stroke="white"
                strokeWidth="2"
                className="transition-all duration-200 hover:opacity-80 cursor-pointer"
                title={`${slice.name}: ${slice.value} (${slice.percentage}%)`}
              />
            </g>
          ))}
        </svg>

        <div className="space-y-3">
          {slices.map((slice, index) => (
            <div key={index} className="flex items-center gap-3 text-sm">
              <div
                className="w-4 h-4 rounded-full flex-shrink-0"
                style={{ backgroundColor: slice.color }}
              />
              <span className="text-gray-700 font-medium min-w-[60px]">{slice.name}</span>
              <span className="text-gray-500">({slice.value})</span>
              <span className="text-gray-400 text-xs">{slice.percentage}%</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

interface BarChartProps {
  data: ChartData[]
  title?: string
  width?: number
  height?: number
}

export function BarChart({ data, title, width = 400, height = 280 }: BarChartProps) {
  const maxValue = Math.max(...data.map(item => item.value))
  const barWidth = Math.min(50, (width - 80) / data.length - 10)
  const chartHeight = height - 80

  return (
    <div className="flex flex-col w-full">
      {title && <h3 className="text-lg font-semibold mb-6 text-center text-gray-900">{title}</h3>}

      <div className="flex gap-6">
        {/* 左侧图表 */}
        <div className="flex-1 overflow-x-auto">
          <svg
            width="100%"
            height={height}
            viewBox={`0 0 ${Math.max(400, data.length * 60)} ${height}`}
            className="border border-gray-200 rounded-lg bg-gray-50"
            preserveAspectRatio="xMidYMid meet"
          >
            {/* Y轴线 */}
            <line x1="50" y1="20" x2="50" y2={height - 40} stroke="#d1d5db" strokeWidth="1"/>
            {/* X轴线 */}
            <line x1="50" y1={height - 40} x2={Math.max(400, data.length * 60) - 20} y2={height - 40} stroke="#d1d5db" strokeWidth="1"/>

            {/* Y轴标题 */}
            <text
              x="20"
              y={(height - 40) / 2}
              textAnchor="middle"
              className="text-xs fill-gray-600 font-medium"
              transform={`rotate(-90, 20, ${(height - 40) / 2})`}
            >
              漏洞数量 (个)
            </text>

            {/* Y轴刻度 */}
            {[0, Math.ceil(maxValue / 4), Math.ceil(maxValue / 2), Math.ceil(maxValue * 3 / 4), maxValue].map((value, index) => {
              const y = height - 40 - (value / maxValue) * (chartHeight + 20)
              return (
                <g key={index}>
                  <line x1="45" y1={y} x2="50" y2={y} stroke="#9ca3af" strokeWidth="1"/>
                  <text x="40" y={y + 3} textAnchor="end" className="text-xs fill-gray-500">
                    {value}
                  </text>
                </g>
              )
            })}

            {data.map((item, index) => {
              const barHeight = (item.value / maxValue) * (chartHeight + 20)
              const x = 60 + index * 55
              const y = height - 40 - barHeight

              return (
                <g key={index}>
                  {/* 柱状图 */}
                  <rect
                    x={x}
                    y={y}
                    width={45}
                    height={barHeight}
                    fill={item.color}
                    className="transition-all duration-200 hover:opacity-80 cursor-pointer"
                    title={`${item.fullName || item.name}: ${item.value}`}
                  />

                  {/* 数值标签 */}
                  <text
                    x={x + 22.5}
                    y={y - 5}
                    textAnchor="middle"
                    className="text-xs fill-gray-600 font-medium"
                  >
                    {item.value}
                  </text>

                  {/* X轴标签 - 显示编号 */}
                  <text
                    x={x + 22.5}
                    y={height - 25}
                    textAnchor="middle"
                    className="text-xs fill-gray-500"
                  >
                    #{index + 1}
                  </text>
                </g>
              )
            })}

            {/* X轴标题 */}
            <text
              x={Math.max(400, data.length * 60) / 2}
              y={height - 5}
              textAnchor="middle"
              className="text-xs fill-gray-600 font-medium"
            >
              漏洞类型编号
            </text>
          </svg>
        </div>

        {/* 右侧图例 */}
        <div className="flex-shrink-0 w-52">
          <h4 className="text-sm font-medium text-gray-700 mb-3">漏洞类型说明</h4>
          <div className="space-y-2">
            {data.map((item, index) => (
              <div key={index} className="flex items-center gap-3 text-sm">
                <div className="flex items-center gap-2 flex-shrink-0">
                  <span className="text-xs text-gray-500 font-mono w-6">#{index + 1}</span>
                  <div
                    className="w-4 h-4 rounded-sm"
                    style={{ backgroundColor: item.color }}
                  />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="font-medium text-gray-700 truncate" title={item.fullName || item.name}>
                    {item.fullName || item.name}
                  </div>
                  <div className="text-gray-500 text-xs">
                    {item.value} 个漏洞
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}