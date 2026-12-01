<template>
  <div class="reports">
    <div class="page-header">
      <h2>{{ t("reports.title") }}</h2>
      <p>{{ t("reports.description") }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t("reports.loading") }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <!-- Quarterly Performance -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t("reports.quarterlyPerformance") }}</h3>
        </div>
        <div class="table-container">
          <table class="reports-table">
            <thead>
              <tr>
                <th>{{ t("reports.table.quarter") }}</th>
                <th>{{ t("reports.table.totalOrders") }}</th>
                <th>{{ t("reports.table.totalRevenue") }}</th>
                <th>{{ t("reports.table.avgOrderValue") }}</th>
                <th>{{ t("reports.table.fulfillmentRate") }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="quarterlyData.length === 0">
                <td colspan="5">{{ t("common.noData") }}</td>
              </tr>
              <tr v-for="q in quarterlyData" :key="q.quarter">
                <td>
                  <strong>{{ q.quarter }}</strong>
                </td>
                <td>{{ toNumber(q.total_orders) }}</td>
                <td>
                  {{
                    formatCurrencyWithDecimals(
                      toNumber(q.total_revenue),
                      currentCurrency,
                      2,
                    )
                  }}
                </td>
                <td>
                  {{
                    formatCurrencyWithDecimals(
                      toNumber(q.avg_order_value),
                      currentCurrency,
                      2,
                    )
                  }}
                </td>
                <td>
                  <span :class="getFulfillmentClass(q.fulfillment_rate)">
                    {{ formatFulfillment(q.fulfillment_rate) }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Monthly Trends Chart -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t("reports.monthlyRevenueTrend") }}</h3>
        </div>
        <div class="chart-container">
          <div v-if="monthlyRows.length === 0" class="loading">
            {{ t("common.noData") }}
          </div>
          <div v-else class="bar-chart">
            <div
              v-for="row in monthlyRows"
              :key="row.month"
              class="bar-wrapper"
            >
              <div class="bar-container">
                <div
                  class="bar"
                  :style="{ height: getBarHeight(row.revenue) + 'px' }"
                  :title="
                    formatCurrencyWithDecimals(row.revenue, currentCurrency, 2)
                  "
                ></div>
              </div>
              <div class="bar-label">{{ formatMonth(row.month) }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Month-over-Month Comparison -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t("reports.monthOverMonth") }}</h3>
        </div>
        <div class="table-container">
          <table class="reports-table">
            <thead>
              <tr>
                <th>{{ t("reports.table.month") }}</th>
                <th>{{ t("reports.table.orders") }}</th>
                <th>{{ t("reports.table.revenue") }}</th>
                <th>{{ t("reports.table.change") }}</th>
                <th>{{ t("reports.table.growthRate") }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="monthlyRows.length === 0">
                <td colspan="5">{{ t("common.noData") }}</td>
              </tr>
              <tr v-for="(row, index) in monthlyRows" :key="row.month">
                <td>
                  <strong>{{ formatMonth(row.month) }}</strong>
                </td>
                <td>{{ row.order_count }}</td>
                <td>
                  {{
                    formatCurrencyWithDecimals(row.revenue, currentCurrency, 2)
                  }}
                </td>
                <td>
                  <span
                    v-if="index > 0"
                    :class="
                      getChangeClass(
                        row.revenue,
                        monthlyRows[index - 1].revenue,
                      )
                    "
                  >
                    {{
                      getChangeValue(
                        row.revenue,
                        monthlyRows[index - 1].revenue,
                      )
                    }}
                  </span>
                  <span v-else>-</span>
                </td>
                <td>
                  <span
                    v-if="index > 0"
                    :class="
                      getChangeClass(
                        row.revenue,
                        monthlyRows[index - 1].revenue,
                      )
                    "
                  >
                    {{
                      getGrowthRate(row.revenue, monthlyRows[index - 1].revenue)
                    }}
                  </span>
                  <span v-else>-</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Summary Stats -->
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t("reports.stats.totalRevenue") }}</div>
          <div class="stat-value">
            {{ formatCurrencyWithDecimals(totalRevenue, currentCurrency, 2) }}
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-label">
            {{ t("reports.stats.avgMonthlyRevenue") }}
          </div>
          <div class="stat-value">
            {{
              formatCurrencyWithDecimals(avgMonthlyRevenue, currentCurrency, 2)
            }}
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t("reports.stats.totalOrders") }}</div>
          <div class="stat-value">{{ totalOrders }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t("reports.stats.bestQuarter") }}</div>
          <div class="stat-value">
            {{ bestQuarter || t("reports.notAvailable") }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from "vue";
import { api } from "../api";
import { useFilters } from "../composables/useFilters";
import { useI18n } from "../composables/useI18n";
import { formatCurrencyWithDecimals } from "../utils/currency";

// Coerce API values to finite numbers so missing/NaN fields never break formatting
const toNumber = (value) => {
  const n = Number(value);
  return Number.isFinite(n) ? n : 0;
};

export default {
  name: "Reports",
  setup() {
    const { t, currentCurrency, currentLocale } = useI18n();
    const {
      selectedPeriod,
      selectedLocation,
      selectedCategory,
      selectedStatus,
      getCurrentFilters,
    } = useFilters();

    const loading = ref(true);
    const error = ref(null);
    const quarterlyData = ref([]);
    const monthlyData = ref([]);

    // Incremented per request; lets us drop responses that arrive out of order
    let latestRequestId = 0;

    const loadData = async () => {
      const requestId = ++latestRequestId;
      loading.value = true;
      error.value = null;
      try {
        const filters = getCurrentFilters();
        const [quarterly, monthly] = await Promise.all([
          api.getQuarterlyReports(filters),
          api.getMonthlyTrends(filters),
        ]);
        if (requestId !== latestRequestId) return;
        quarterlyData.value = Array.isArray(quarterly) ? quarterly : [];
        monthlyData.value = Array.isArray(monthly) ? monthly : [];
      } catch (err) {
        if (requestId !== latestRequestId) return;
        console.error("Error loading reports:", err);
        error.value = t("reports.loadError") + ": " + err.message;
      } finally {
        // Only the newest request controls the loading flag
        if (requestId === latestRequestId) loading.value = false;
      }
    };

    watch(
      [selectedPeriod, selectedLocation, selectedCategory, selectedStatus],
      () => {
        loadData();
      },
    );

    onMounted(() => {
      loadData();
    });

    // Normalized monthly rows with guaranteed numeric fields
    const monthlyRows = computed(() =>
      monthlyData.value.map((m) => ({
        month: m.month,
        revenue: toNumber(m.revenue),
        order_count: toNumber(m.order_count),
      })),
    );

    const totalRevenue = computed(() =>
      monthlyRows.value.reduce((sum, m) => sum + m.revenue, 0),
    );

    const avgMonthlyRevenue = computed(() =>
      monthlyRows.value.length > 0
        ? totalRevenue.value / monthlyRows.value.length
        : 0,
    );

    const totalOrders = computed(() =>
      monthlyRows.value.reduce((sum, m) => sum + m.order_count, 0),
    );

    // Quarter with the highest revenue; empty string when none has revenue
    const bestQuarter = computed(() => {
      let best = "";
      let bestRevenue = 0;
      for (const q of quarterlyData.value) {
        const revenue = toNumber(q.total_revenue);
        if (revenue > bestRevenue) {
          bestRevenue = revenue;
          best = q.quarter;
        }
      }
      return best;
    });

    // Computed once instead of per bar
    const maxRevenue = computed(() =>
      monthlyRows.value.reduce((max, m) => Math.max(max, m.revenue), 0),
    );

    // Bars scale to a 200px max height
    const getBarHeight = (revenue) => {
      if (maxRevenue.value <= 0) return 0;
      return (revenue / maxRevenue.value) * 200;
    };

    // Month keys are "YYYY-MM"; format in UTC so the timezone cannot shift the month
    const formatMonth = (monthStr) => {
      const [year, month] = String(monthStr).split("-").map(Number);
      const date = new Date(Date.UTC(year, month - 1, 1));
      if (isNaN(date.getTime())) return String(monthStr);
      const locale = currentLocale.value === "ja" ? "ja-JP" : "en-US";
      return date.toLocaleDateString(locale, {
        year: "numeric",
        month: "short",
        timeZone: "UTC",
      });
    };

    const formatFulfillment = (rate) => {
      const n = Number(rate);
      return rate === null || rate === undefined || !Number.isFinite(n)
        ? t("reports.notAvailable")
        : n + "%";
    };

    const getFulfillmentClass = (rate) => {
      const n = Number(rate);
      if (rate === null || rate === undefined || !Number.isFinite(n)) {
        return "badge";
      }
      if (n >= 90) return "badge success";
      if (n >= 75) return "badge warning";
      return "badge danger";
    };

    // Signed currency delta; sign is added explicitly because the formatter
    // only handles absolute amounts
    const getChangeValue = (current, previous) => {
      const change = current - previous;
      const formatted = formatCurrencyWithDecimals(
        Math.abs(change),
        currentCurrency.value,
        2,
      );
      if (change > 0) return "+" + formatted;
      if (change < 0) return "-" + formatted;
      return formatted;
    };

    const getChangeClass = (current, previous) => {
      const change = current - previous;
      if (change > 0) return "positive-change";
      if (change < 0) return "negative-change";
      return "";
    };

    const getGrowthRate = (current, previous) => {
      // Growth from a zero base is undefined
      if (previous === 0) return t("reports.notAvailable");
      const rate = ((current - previous) / previous) * 100;
      return (rate > 0 ? "+" : "") + rate.toFixed(1) + "%";
    };

    return {
      t,
      loading,
      error,
      quarterlyData,
      monthlyRows,
      currentCurrency,
      formatCurrencyWithDecimals,
      toNumber,
      totalRevenue,
      avgMonthlyRevenue,
      totalOrders,
      bestQuarter,
      getBarHeight,
      formatMonth,
      formatFulfillment,
      getFulfillmentClass,
      getChangeValue,
      getChangeClass,
      getGrowthRate,
    };
  },
};
</script>

<style scoped>
.reports {
  padding: 0;
}

.card {
  background: var(--color-surface);
  border-radius: 12px;
  padding: 1.5rem;
  margin-bottom: 1.5rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.card-header {
  margin-bottom: 1.5rem;
}

.card-title {
  font-size: 1.25rem;
  font-weight: 600;
  color: var(--color-text);
  margin: 0;
}

.reports-table {
  width: 100%;
  border-collapse: collapse;
}

.reports-table th {
  background: var(--color-bg);
  padding: 0.75rem;
  text-align: left;
  font-weight: 600;
  color: var(--color-text-muted);
  border-bottom: 2px solid var(--color-border);
}

.reports-table td {
  padding: 0.75rem;
  border-bottom: 1px solid var(--color-border);
}

.reports-table tr:hover {
  background: var(--color-bg);
}

.chart-container {
  padding: 2rem 1rem;
  min-height: 300px;
}

.bar-chart {
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  height: 250px;
  gap: 0.5rem;
}

.bar-wrapper {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  max-width: 80px;
}

.bar-container {
  height: 200px;
  display: flex;
  align-items: flex-end;
  width: 100%;
}

.bar {
  width: 100%;
  background: linear-gradient(to top, #3b82f6, #60a5fa);
  border-radius: 4px 4px 0 0;
  transition: all 0.3s;
  cursor: pointer;
}

.bar:hover {
  background: linear-gradient(to top, #2563eb, #3b82f6);
}

.bar-label {
  margin-top: 0.5rem;
  font-size: 0.75rem;
  color: var(--color-text-muted);
  text-align: center;
  transform: rotate(-45deg);
  white-space: nowrap;
  margin-top: 1.5rem;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 1rem;
  margin-top: 1.5rem;
}

.stat-card {
  background: var(--color-surface);
  border-radius: 12px;
  padding: 1.5rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  border-left: 4px solid #3b82f6;
}

.stat-label {
  font-size: 0.875rem;
  color: var(--color-text-muted);
  margin-bottom: 0.5rem;
}

.stat-value {
  font-size: 1.875rem;
  font-weight: 700;
  color: var(--color-text);
}

.badge {
  padding: 0.25rem 0.75rem;
  border-radius: 9999px;
  font-size: 0.875rem;
  font-weight: 500;
}

.badge.success {
  background: var(--bg-success);
  color: var(--fg-success);
}

.badge.warning {
  background: var(--bg-warning);
  color: var(--fg-warning);
}

.badge.danger {
  background: var(--bg-danger);
  color: var(--fg-danger);
}

.positive-change {
  color: #16a34a;
  font-weight: 600;
}

.negative-change {
  color: #dc2626;
  font-weight: 600;
}

.loading {
  text-align: center;
  padding: 3rem;
  color: var(--color-text-muted);
}

.error {
  background: var(--bg-danger);
  color: var(--fg-danger);
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
}
</style>
