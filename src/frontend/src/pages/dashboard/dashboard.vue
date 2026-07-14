<template>
  <div class="dashboard-container">
    <div class="dashboard-header">
      <div class="title-wrap">
        <h2>鏁版嵁鐪嬫澘</h2>
      </div>
      <p class="sub">鏍规嵁妯″瀷/鏅鸿兘浣撲笌鏃堕棿鑼冨洿鏌ョ湅璋冪敤涓?Token 鐢ㄩ噺瓒嬪娍</p>
    </div>

    <div class="filters-container">
      <div class="filter-group">
        <label>妯″瀷</label>
        <el-select
          v-model="filters.model"
          placeholder="鍏ㄩ儴妯″瀷"
          clearable
          filterable
          size="default"
          popper-class="dashboard-select-popper"
          class="filter-select"
          @change="handleFilterChange"
          style="width: 250px"
        >
          <el-option label="鍏ㄩ儴" value="" />
          <el-option
            v-for="model in modelsList"
            :key="model"
            :label="model"
            :value="model"
          />
        </el-select>
      </div>

      <div class="filter-group">
        <label>鏅鸿兘浣?/label>
        <el-select
          v-model="filters.agent"
          placeholder="鍏ㄩ儴鏅鸿兘浣?
          clearable
          filterable
          size="default"
          popper-class="dashboard-select-popper"
          class="filter-select"
          @change="handleFilterChange"
          style="width: 250px"
        >
          <el-option label="鍏ㄩ儴" value="" />
          <el-option
            v-for="agent in agentsList"
            :key="agent"
            :label="agent"
            :value="agent"
          />
        </el-select>
      </div>

      <div class="filter-group">
        <label>鏃堕棿鑼冨洿</label>
        <el-select
          v-model="filters.delta_days"
          size="default"
          popper-class="dashboard-select-popper"
          class="filter-select"
          @change="handleFilterChange"
          style="width: 220px"
        >
          <el-option label="鍛ㄥ唴" :value="7" />
          <el-option label="鏈堝唴" :value="30" />
          <el-option label="骞村唴" :value="365" />
          <el-option label="鍏ㄩ儴" :value="10000" />
        </el-select>
      </div>

      <el-button
        type="primary"
        class="filter-action"
        :icon="RefreshRight"
        @click="handleRefresh"
        :loading="loading"
      >
        鍒锋柊鏁版嵁
      </el-button>
    </div>

    <div class="kpi-container">
      <div class="kpi-card kpi-card--primary">
        <div class="kpi-top">
          <div class="kpi-title">鎬昏皟鐢ㄦ鏁?/div>
          <div class="kpi-icon">鈽庯笍</div>
        </div>
        <div class="kpi-value">{{ totalCalls.toLocaleString() }}</div>
        <div class="kpi-desc">{{ periodText }}</div>
      </div>
      <div class="kpi-card kpi-card--warning">
        <div class="kpi-top">
          <div class="kpi-title">鎬?Token 娑堣€?/div>
          <div class="kpi-icon">危</div>
        </div>
        <div class="kpi-value">{{ totalTokens.toLocaleString() }}</div>
        <div class="kpi-desc">杈撳叆 + 杈撳嚭锛坽{ periodText }}锛?/div>
      </div>
      <div class="kpi-card kpi-card--latency">
        <div class="kpi-top">
          <div class="kpi-title">骞冲潎鑰楁椂</div>
          <div class="kpi-icon">ms</div>
        </div>
        <div class="kpi-value">{{ avgLatencyMs > 0 ? avgLatencyMs.toLocaleString() : '-' }}</div>
        <div class="kpi-desc">LLM 璋冪敤骞冲潎 latency锛坽{ periodText }}锛?/div>
      </div>
    </div>

    <div class="charts-container">
      <!-- 璋冪敤娆℃暟鎶樼嚎鍥?-->
      <div class="chart-wrapper" v-loading="loading">
        <div class="chart-title">璋冪敤娆℃暟缁熻</div>
        <div class="chart-content" ref="callCountChartRef"></div>
        <div class="empty" v-if="!hasCallCountData">鏆傛棤鏁版嵁</div>
      </div>

      <!-- Token浣跨敤閲忔煴鐘跺浘 -->
      <div class="chart-wrapper" v-loading="loading">
        <div class="chart-title">Token浣跨敤閲忕粺璁?/div>
        <div class="chart-content" ref="tokenUsageChartRef"></div>
        <div class="empty" v-if="!hasTokenUsageData">鏆傛棤鏁版嵁</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, nextTick, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { RefreshRight } from '@element-plus/icons-vue'
// 鎸夐渶寮曞叆 ECharts锛岄伩鍏嶆墦鍖呬綋绉拰瑙ｆ瀽闂
import * as echarts from 'echarts/core'
import type { ECharts as EChartsInstance } from 'echarts/core'
import { LineChart, BarChart } from 'echarts/charts'
import { TitleComponent, TooltipComponent, LegendComponent, GridComponent, DatasetComponent, DataZoomComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
echarts.use([TitleComponent, TooltipComponent, LegendComponent, GridComponent, DatasetComponent, DataZoomComponent, LineChart, BarChart, CanvasRenderer])
import {
  getUsageStatsAPI,
  getUsageCountAPI,
  getUsageModelsAPI,
  getUsageAgentsAPI,
  type UsageStatsRequest,
  type UsageDataByDate,
  type UsageCountByDate
} from '../../apis/usage-stats'

// 绛涢€夋潯浠?
const filters = ref<UsageStatsRequest>({
  model: '',
  agent: '',
  delta_days: 10000
})

// 鏁版嵁鍒楄〃
const modelsList = ref<string[]>([])
const agentsList = ref<string[]>([])

// 鍔犺浇鐘舵€?
const loading = ref(false)

// 鍥捐〃寮曠敤
const callCountChartRef = ref<HTMLElement | null>(null)
const tokenUsageChartRef = ref<HTMLElement | null>(null)

// 鍥捐〃瀹炰緥
let callCountChart: EChartsInstance | null = null
let tokenUsageChart: EChartsInstance | null = null

// KPI 涓庣┖鏁版嵁鐘舵€?
const totalCalls = ref(0)
const totalTokens = ref(0)
const avgLatencyMs = ref(0)
const hasCallCountData = ref(true)
const hasTokenUsageData = ref(true)
const periodText = computed(() => {
  const d = Number(filters.value.delta_days || 10000)
  if (d === 7) return '杩?澶?
  if (d === 30) return '杩?0澶?
  if (d === 365) return '杩戜竴骞?
  return '鍏ㄩ儴鏃堕棿'
})

// 鑾峰彇妯″瀷鍒楄〃
const fetchModelsList = async () => {
  try {
    const res = await getUsageModelsAPI()
    if (res.data.status_code === 200) {
      modelsList.value = res.data.data || []
    }
  } catch (error) {
    console.error('鑾峰彇妯″瀷鍒楄〃澶辫触:', error)
  }
}

// 鑾峰彇鏅鸿兘浣撳垪琛?
const fetchAgentsList = async () => {
  try {
    const res = await getUsageAgentsAPI()
    if (res.data.status_code === 200) {
      agentsList.value = res.data.data || []
    }
  } catch (error) {
    console.error('鑾峰彇鏅鸿兘浣撳垪琛ㄥけ璐?', error)
  }
}

// 鍒濆鍖栬皟鐢ㄦ鏁版姌绾垮浘
const initCallCountChart = () => {
  if (!callCountChartRef.value) return
  
  if (callCountChart) {
    callCountChart.dispose()
  }
  
  callCountChart = echarts.init(callCountChartRef.value)
  
  const option = {
    color: ['#5B8FF9', '#61DDAA', '#65789B', '#F6BD16', '#7262fd', '#78D3F8'],
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross'
      }
    },
    legend: {
      data: [],
      top: 10,
      textStyle: { color: '#606266' }
    },
    grid: {
      left: '3%',
      right: '3%',
      bottom: 40,
      top: 50,
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: [],
      axisLine: { lineStyle: { color: '#dcdfe6' } },
      axisLabel: { color: '#606266' }
    },
    yAxis: {
      type: 'value',
      name: '璋冪敤娆℃暟',
      nameTextStyle: { color: '#606266' },
      splitLine: { lineStyle: { color: '#eee' } },
      axisLabel: { color: '#606266' }
    },
    dataZoom: [{ type: 'inside' }],
    series: []
  }
  
  callCountChart.setOption(option)
}

// 鍒濆鍖朤oken浣跨敤閲忔煴鐘跺浘
const initTokenUsageChart = () => {
  if (!tokenUsageChartRef.value) return
  
  if (tokenUsageChart) {
    tokenUsageChart.dispose()
  }
  
  tokenUsageChart = echarts.init(tokenUsageChartRef.value)
  
  const option = {
    color: ['#5AD8A6', '#5B8FF9'],
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'shadow'
      },
      formatter: (params: any) => {
        const list = Array.isArray(params) ? params : []
        const input = list.find((p: any) => p?.seriesName === '杈撳叆Token')?.value || 0
        const output = list.find((p: any) => p?.seriesName === '杈撳嚭Token')?.value || 0
        const total = Number(input || 0) + Number(output || 0)
        const date = list[0]?.axisValueLabel || ''
        return `${date}<br/>杈撳叆Token锛?{input}<br/>杈撳嚭Token锛?{output}<br/><b>鎬籘oken锛?{total}</b>`
      }
    },
    legend: {
      data: ['杈撳叆Token', '杈撳嚭Token'],
      top: 10,
      textStyle: { color: '#606266' }
    },
    grid: {
      left: '3%',
      right: '3%',
      bottom: 40,
      top: 50,
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: [],
      axisLine: { lineStyle: { color: '#dcdfe6' } },
      axisLabel: { color: '#606266' }
    },
    yAxis: {
      type: 'value',
      name: 'Token鏁伴噺',
      nameTextStyle: { color: '#606266' },
      splitLine: { lineStyle: { color: '#eee' } },
      axisLabel: { color: '#606266' }
    },
    series: [
      {
        name: '杈撳叆Token',
        type: 'bar',
        stack: 'tokens',
        data: [],
        barMaxWidth: 20,
        itemStyle: {}
      },
      {
        name: '杈撳嚭Token',
        type: 'bar',
        stack: 'tokens',
        data: [],
        barMaxWidth: 20,
        itemStyle: {},
        label: {
          show: true,
          position: 'top',
          color: '#606266',
          fontWeight: 600,
          formatter: (p: any) => {
            const idx = p.dataIndex
            // 杈撳嚭鏌遍《绔樉绀?鎬籘oken = 杈撳叆 + 杈撳嚭
            const inputVal = (tokenUsageChart?.getOption()?.series?.[0] as any)?.data?.[idx] || 0
            const outputVal = (tokenUsageChart?.getOption()?.series?.[1] as any)?.data?.[idx] || 0
            return `${Number(inputVal || 0) + Number(outputVal || 0)}`
          }
        }
      }
    ]
  }
  
  tokenUsageChart.setOption(option)
}

// 鏇存柊璋冪敤娆℃暟鎶樼嚎鍥?
const updateCallCountChart = (data: UsageCountByDate) => {
  if (!callCountChart) return
  
  const dates = Object.keys(data).sort()
  const seriesMap = new Map<string, number[]>()
  
  // 鏍规嵁绛涢€夋潯浠剁‘瀹氭暟鎹潵婧愶紙agent鎴杕odel锛?
  const dataKey = filters.value.agent ? 'agent' : 'model'
  
  // 鏀堕泦鎵€鏈夌郴鍒楁暟鎹?
  dates.forEach(date => {
    const dayData = data[date][dataKey]
    Object.entries(dayData).forEach(([name, count]) => {
      if (!seriesMap.has(name)) {
        seriesMap.set(name, new Array(dates.length).fill(0))
      }
      const index = dates.indexOf(date)
      seriesMap.get(name)![index] = count
    })
  })
  
  // 鏋勫缓鍥捐〃閰嶇疆
  const series = Array.from(seriesMap.entries()).map(([name, data]) => ({
    name,
    type: 'line',
    data,
    smooth: true,
    symbol: 'circle',
    symbolSize: 6,
    lineStyle: { width: 2 },
    areaStyle: {
      opacity: 0.08
    }
  }))
  
  callCountChart.setOption({
    xAxis: {
      data: dates
    },
    legend: {
      data: Array.from(seriesMap.keys())
    },
    series
  })

  hasCallCountData.value = dates.length > 0 && series.length > 0 && series.some(s => (s.data as number[]).some(v => v > 0))
}

// 鏇存柊Token浣跨敤閲忔煴鐘跺浘
const updateTokenUsageChart = (data: UsageDataByDate) => {
  if (!tokenUsageChart) return
  
  const dates = Object.keys(data).sort()
  
  // 鏍规嵁绛涢€夋潯浠剁‘瀹氭暟鎹潵婧愶紙agent鎴杕odel锛?
  const dataKey = filters.value.agent ? 'agent' : 'model'
  
  const inputTokens: number[] = []
  const outputTokens: number[] = []
  const totalTokens: number[] = []
  
  // 鑱氬悎姣忓ぉ鐨凾oken鏁版嵁
  dates.forEach(date => {
    const dayData = data[date][dataKey]
    let dayInputTotal = 0
    let dayOutputTotal = 0
    let dayTotal = 0
    
    Object.values(dayData).forEach((tokenData: any) => {
      dayInputTotal += tokenData.input_tokens || 0
      dayOutputTotal += tokenData.output_tokens || 0
      dayTotal += tokenData.total_tokens || 0
    })
    
    inputTokens.push(dayInputTotal)
    outputTokens.push(dayOutputTotal)
    totalTokens.push(dayTotal)
  })
  
  tokenUsageChart.setOption({
    xAxis: {
      data: dates
    },
    series: [
      {
        name: '杈撳叆Token',
        data: inputTokens
      },
      {
        name: '杈撳嚭Token',
        data: outputTokens
      }
    ]
  })

  hasTokenUsageData.value = dates.length > 0 && (inputTokens.some(v => v > 0) || outputTokens.some(v => v > 0))
}

// 鑾峰彇浣跨敤缁熻鏁版嵁
const fetchUsageData = async () => {
  loading.value = true
  
  try {
    const params: UsageStatsRequest = {
      agent: filters.value.agent || undefined,
      model: filters.value.model || undefined,
      delta_days: filters.value.delta_days
    }
    
    // 鑾峰彇璋冪敤娆℃暟鏁版嵁
    const countRes = await getUsageCountAPI(params)
    if (countRes.data.status_code === 200) {
      updateCallCountChart(countRes.data.data)
      // 绱璋冪敤娆℃暟锛堜娇鐢ㄦ樉寮忛亶鍘嗛伩鍏?unknown 绫诲瀷闂锛?
      const dk: 'agent' | 'model' = (filters.value.agent ? 'agent' : 'model')
      let calls = 0
      const dayList = Object.values(countRes.data.data || {}) as Array<any>
      for (const day of dayList) {
        const map = (day?.[dk] || {}) as Record<string, number>
        for (const v of Object.values(map)) calls += Number(v || 0)
      }
      totalCalls.value = calls
    }
    
    // 鑾峰彇Token浣跨敤閲忔暟鎹?
    const statsRes = await getUsageStatsAPI(params)
    if (statsRes.data.status_code === 200) {
      updateTokenUsageChart(statsRes.data.data)
      // 绱Token锛堜娇鐢ㄦ樉寮忛亶鍘嗛伩鍏?unknown 绫诲瀷闂锛?
      const dk: 'agent' | 'model' = (filters.value.agent ? 'agent' : 'model')
      let tokens = 0
      const dayList = Object.values(statsRes.data.data || {}) as Array<any>
      let latencySum = 0
      let latencyCount = 0
      for (const day of dayList) {
        const map = (day?.[dk] || {}) as Record<string, {
          total_tokens?: number
          latency_sum_ms?: number
          latency_count?: number
          avg_latency_ms?: number
        }>
        for (const obj of Object.values(map)) {
          tokens += Number(obj?.total_tokens || 0)
          latencySum += Number(obj?.latency_sum_ms || 0)
          latencyCount += Number(obj?.latency_count || 0)
        }
      }
      totalTokens.value = tokens
      avgLatencyMs.value = latencyCount > 0 ? Math.round(latencySum / latencyCount) : 0
    }
    
    ElMessage.success('鏁版嵁鍒锋柊鎴愬姛')
  } catch (error) {
    console.error('鑾峰彇浣跨敤缁熻鏁版嵁澶辫触:', error)
    ElMessage.error('鑾峰彇鏁版嵁澶辫触')
  } finally {
    loading.value = false
  }
}

// 绛涢€夋潯浠跺彉鍖?
const handleFilterChange = () => {
  fetchUsageData()
}

// 鍒锋柊鏁版嵁
const handleRefresh = () => {
  fetchUsageData()
}

// 绐楀彛澶у皬鍙樺寲澶勭悊
const handleResize = () => {
  callCountChart?.resize()
  tokenUsageChart?.resize()
}

// 鍒濆鍖?
onMounted(async () => {
  await nextTick()
  
  // 鑾峰彇绛涢€夊垪琛?
  await Promise.all([
    fetchModelsList(),
    fetchAgentsList()
  ])
  
  // 鍒濆鍖栧浘琛?
  initCallCountChart()
  initTokenUsageChart()
  
  // 鍔犺浇鏁版嵁
  await fetchUsageData()
  
  // 鐩戝惉绐楀彛澶у皬鍙樺寲
  window.addEventListener('resize', handleResize)
})

// 娓呯悊
onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  
  if (callCountChart) {
    callCountChart.dispose()
    callCountChart = null
  }
  
  if (tokenUsageChart) {
    tokenUsageChart.dispose()
    tokenUsageChart = null
  }
})
</script>

<style scoped lang="scss">
.dashboard-container {
  padding: 24px;
  background-color: #f5f7fa;
  min-height: calc(100vh - 60px);
}

.dashboard-header {
  margin-bottom: 24px;
  .title-wrap {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .badge {
    font-size: 12px;
    padding: 2px 8px;
    border-radius: 999px;
    background: #eef2ff;
    color: #4f46e5;
    border: 1px solid #c7d2fe;
  }
  .sub {
    margin-top: 6px;
    color: #7a8395;
    font-size: 13px;
    font-weight: 500;
    letter-spacing: .2px;
    -webkit-font-smoothing: antialiased;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', 'Noto Sans CJK SC', 'Source Han Sans CN', sans-serif;
  }
  
  h2 {
    font-size: 24px;
    font-weight: 600;
    color: #303133;
    margin: 0;
  }
}

.filters-container {
  display: flex;
  align-items: flex-end;
  gap: 16px;
  padding: 16px 20px;
  background: linear-gradient(180deg, #ffffff 0%, #f9fbff 100%);
  border-radius: 14px;
  box-shadow: 0 12px 32px rgba(15, 23, 42, 0.08);
  margin-bottom: 28px;
  flex-wrap: wrap;
  border: 1px solid #e4e8f1;
}

.filter-group {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
  min-width: 220px;
  
  label {
    font-size: 12px;
    color: #4f5d75;
    white-space: nowrap;
    padding-left: 4px;
    font-weight: 600;
    letter-spacing: .3px;
    -webkit-font-smoothing: antialiased;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', 'Noto Sans CJK SC', 'Source Han Sans CN', sans-serif;
  }
}

/* Select 缇庡寲 */
.filter-select :deep(.el-input__wrapper) {
  border-radius: 12px;
  box-shadow: 0 0 0 1px #dbe1ed inset;
  transition: all .2s ease;
  background: #fff;
  padding: 2px 14px;
}
.filter-select :deep(.el-input__inner::placeholder) {
  color: #a0a6b5;
}
.filter-select :deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px #9eb6ff inset;
}
.filter-select :deep(.is-focus .el-input__wrapper),
.filter-select :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 2px #9aa8ff inset, 0 8px 18px rgba(99,102,241,.16);
}
.filter-select :deep(.el-select__caret) {
  color: #6975ff;
}
.filter-select :deep(.el-input__suffix-inner) {
  transition: transform .2s ease;
}
.filter-select :deep(.is-focus .el-input__suffix-inner) {
  transform: rotate(-180deg);
}

/* 涓嬫媺椤圭編鍖?*/
.dashboard-select-popper {
  border-radius: 12px !important;
  box-shadow: 0 12px 32px rgba(0,0,0,.08) !important;
  border: 1px solid #eef0f4 !important;
}
.dashboard-select-popper :deep(.el-select-dropdown__item) {
  padding: 8px 12px;
  border-radius: 8px;
  margin: 4px 8px;
}
.dashboard-select-popper :deep(.el-select-dropdown__item.hover) {
  background: #f5f7ff;
}
.dashboard-select-popper :deep(.el-select-dropdown__item.selected) {
  background: linear-gradient(180deg, #eef2ff, #f5f7ff);
  color: #4f46e5;
  font-weight: 600;
}

.filter-action {
  align-self: center;
  margin-left: auto;
  padding: 0 20px;
  border-radius: 12px;
  font-weight: 600;
  letter-spacing: .3px;
  box-shadow: 0 8px 20px rgba(99,102,241,0.2);
}
.filter-action :deep(.el-icon) {
  font-size: 16px;
}
.filter-action:hover:not(.is-disabled) {
  transform: translateY(-1px);
  box-shadow: 0 12px 24px rgba(99,102,241,0.25);
}
.filter-action:active:not(.is-disabled) {
  transform: translateY(0);
  box-shadow: 0 6px 18px rgba(99,102,241,0.22);
}

.kpi-container {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 16px;
  margin-bottom: 24px;
}

.kpi-card {
  background: linear-gradient(180deg, #ffffff 0%, #f8fbff 100%);
  border: 1px solid #eef0f4;
  border-radius: 12px;
  padding: 16px 18px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.05);
  position: relative;

  .kpi-title {
    font-size: 12px;
    color: #909399;
    margin-bottom: 6px;
  }
  .kpi-value {
    font-size: 28px;
    font-weight: 700;
    color: #303133;
    line-height: 1.2;
  }
  .kpi-desc {
    margin-top: 8px;
    font-size: 12px;
    color: #a0a3ad;
  }
  .kpi-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 8px;
  }
  .kpi-icon {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background: #eef2ff;
    color: #4f46e5;
    font-weight: 800;
    box-shadow: inset 0 0 0 1px #c7d2fe;
  }
}

.kpi-card--primary {
  background: linear-gradient(180deg, #ffffff 0%, #f6f9ff 100%);
}
.kpi-card--warning {
  background: linear-gradient(180deg, #ffffff 0%, #fff9f3 100%);
}

.charts-container {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(600px, 1fr));
  gap: 24px;
}

.chart-wrapper {
  background-color: #fff;
  border-radius: 8px;
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.06);
  padding: 20px;
  min-height: 400px;
  position: relative;
}

.chart-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid #ebeef5;
}

.chart-content {
  width: 100%;
  height: 350px;
}

.empty {
  position: absolute;
  left: 0;
  right: 0;
  top: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #a8abb2;
  font-size: 13px;
  pointer-events: none;
}

@media (max-width: 1400px) {
  .charts-container {
    grid-template-columns: 1fr;
  }
}

.kpi-card--latency {
  border-left: 4px solid #909399;
}

</style>

