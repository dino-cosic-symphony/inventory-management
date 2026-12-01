<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from "vue";
import { api } from "../api";
import { useI18n } from "../composables/useI18n";
import { formatCurrency, formatCurrencyWithDecimals } from "../utils/currency";

const { t, translateProductName, currentCurrency, currentLocale } = useI18n();

const STEP = 100;
const loading = ref(true);
const error = ref(null);
const maxBudget = ref(0);
const budget = ref(0);
const lines = ref([]);
const included = ref({}); // sku -> boolean
const submitting = ref(false);
const orderError = ref(null);
const placedOrder = ref(null);

let debounceTimer = null;
let requestSeq = 0; // used to discard out-of-order responses

const fmt = (v) => formatCurrency(v, currentCurrency.value);
const fmt2 = (v) => formatCurrencyWithDecimals(v, currentCurrency.value, 2);

const selectedLines = computed(() =>
  lines.value.filter((l) => included.value[l.sku]),
);
// Selected total / remaining are derived locally so unchecking never reallocates the budget
const selectedTotal = computed(() =>
  selectedLines.value.reduce((s, l) => s + l.line_total, 0),
);
const remaining = computed(() => budget.value - selectedTotal.value);

const formatDate = (d) => {
  const date = new Date(d);
  if (isNaN(date.getTime())) return d;
  return date.toLocaleDateString(
    currentLocale.value === "ja" ? "ja-JP" : "en-US",
    {
      year: "numeric",
      month: "short",
      day: "numeric",
    },
  );
};

const loadRecommendations = async () => {
  const seq = ++requestSeq;
  try {
    const res = await api.getRestockRecommendations(budget.value);
    if (seq !== requestSeq) return; // stale response
    lines.value = res.lines;
    included.value = Object.fromEntries(res.lines.map((l) => [l.sku, true]));
    error.value = null;
  } catch (err) {
    if (seq !== requestSeq) return;
    error.value = t("restocking.loadFailed");
    console.error(err);
  }
};

const onBudgetInput = () => {
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(loadRecommendations, 250);
};

const placeOrder = async () => {
  if (submitting.value || selectedLines.value.length === 0) return;
  submitting.value = true;
  orderError.value = null;
  placedOrder.value = null;
  try {
    placedOrder.value = await api.createRestockOrder({
      budget: budget.value,
      items: selectedLines.value.map((l) => ({
        sku: l.sku,
        quantity: l.quantity,
      })),
    });
    await loadRecommendations();
  } catch (err) {
    orderError.value =
      err.response?.data?.detail || t("restocking.orderFailed");
  } finally {
    submitting.value = false;
  }
};

onMounted(async () => {
  try {
    // A huge budget returns every forecast gap; its total is the slider max
    const all = await api.getRestockRecommendations(1e9);
    maxBudget.value = Math.ceil(all.total_cost / STEP) * STEP;
    budget.value = Math.round(maxBudget.value / 2 / STEP) * STEP;
    await loadRecommendations();
  } catch (err) {
    error.value = t("restocking.loadFailed");
    console.error(err);
  } finally {
    loading.value = false;
  }
});

onBeforeUnmount(() => clearTimeout(debounceTimer));
</script>

<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t("restocking.title") }}</h2>
      <p>{{ t("restocking.subtitle") }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t("common.loading") }}</div>
    <div v-else-if="error && lines.length === 0" class="error">{{ error }}</div>
    <div v-else>
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t("restocking.budget") }}</h3>
          <strong class="budget-readout">{{ fmt(budget) }}</strong>
        </div>
        <input
          v-model.number="budget"
          type="range"
          class="budget-slider"
          min="0"
          :max="maxBudget"
          :step="STEP"
          :aria-label="t('restocking.budgetHelp')"
          @input="onBudgetInput"
        />
        <div class="slider-scale">
          <span>{{ fmt(0) }}</span><span>{{ fmt(maxBudget) }}</span>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t("restocking.budget") }}</div>
          <div class="stat-value">{{ fmt(budget) }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">{{ t("restocking.selectedTotal") }}</div>
          <div class="stat-value">{{ fmt(selectedTotal) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t("restocking.remaining") }}</div>
          <div class="stat-value">{{ fmt(remaining) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t("restocking.itemsSelected") }}</div>
          <div class="stat-value">
            {{ selectedLines.length }} / {{ lines.length }}
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t("restocking.recommendations") }}</h3>
          <button
            class="place-order-btn"
            :disabled="submitting || selectedLines.length === 0"
            @click="placeOrder"
          >
            {{
              submitting ? t("restocking.placing") : t("restocking.placeOrder")
            }}
          </button>
        </div>

        <div v-if="placedOrder" class="order-success" role="status">
          {{
            t("restocking.orderPlaced", {
              orderNumber: placedOrder.order_number,
              date: formatDate(placedOrder.expected_delivery),
            })
          }}
          <router-link to="/orders">{{
            t("restocking.viewOrders")
          }}</router-link>
        </div>
        <div v-if="orderError" class="error" role="alert">{{ orderError }}</div>

        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t("restocking.include") }}</th>
                <th>{{ t("restocking.sku") }}</th>
                <th>{{ t("restocking.item") }}</th>
                <th>{{ t("restocking.trend") }}</th>
                <th>{{ t("restocking.quantity") }}</th>
                <th>{{ t("restocking.unitCost") }}</th>
                <th>{{ t("restocking.lineTotal") }}</th>
                <th>{{ t("restocking.leadTime") }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="lines.length === 0">
                <td colspan="8">{{ t("restocking.noItems") }}</td>
              </tr>
              <tr v-for="line in lines" :key="line.sku">
                <td>
                  <input
                    v-model="included[line.sku]"
                    type="checkbox"
                    :aria-label="t('restocking.include')"
                  />
                </td>
                <td>
                  <strong>{{ line.sku }}</strong>
                </td>
                <td>{{ translateProductName(line.name) }}</td>
                <td>
                  <span :class="['badge', line.trend]">{{ line.trend }}</span>
                </td>
                <td>{{ line.quantity }}</td>
                <td>{{ fmt2(line.unit_cost) }}</td>
                <td>
                  <strong>{{ fmt(line.line_total) }}</strong>
                </td>
                <td>
                  {{ t("restocking.days", { count: line.lead_time_days }) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.budget-readout {
  font-size: 1.25rem;
  color: var(--color-text);
}

.budget-slider {
  width: 100%;
  accent-color: #3b82f6;
  cursor: pointer;
}

.slider-scale {
  display: flex;
  justify-content: space-between;
  font-size: 0.813rem;
  color: var(--color-text-muted);
}

.place-order-btn {
  background: var(--color-text);
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1.25rem;
  font-weight: 600;
  cursor: pointer;
}

.place-order-btn:hover:not(:disabled) {
  background: var(--color-text);
}

.place-order-btn:disabled {
  background: var(--color-border-strong);
  cursor: not-allowed;
}

.order-success {
  background: var(--bg-success);
  color: var(--fg-success);
  border-radius: 6px;
  padding: 0.75rem 1rem;
  margin-bottom: 1rem;
}

.order-success a {
  margin-left: 0.75rem;
  color: var(--fg-success);
  font-weight: 600;
}
</style>
