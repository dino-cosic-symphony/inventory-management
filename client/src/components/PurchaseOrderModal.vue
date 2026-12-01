<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div class="modal-container" @click.stop>
          <div class="modal-header">
            <h3 class="modal-title">
              {{ mode === "view" ? "Purchase Order" : "Create Purchase Order" }}
            </h3>
            <button class="close-button" @click="close" aria-label="Close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path
                  d="M15 5L5 15M5 5L15 15"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                />
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <div class="item-summary">
              <div class="item-name">{{ backlogItem.item_name }}</div>
              <div class="item-meta">
                SKU: {{ backlogItem.item_sku }} &middot; Order
                {{ backlogItem.order_id }} &middot; Shortage
                {{ shortage }} units
              </div>
            </div>

            <!-- Create mode -->
            <form
              v-if="mode === 'create'"
              id="po-form"
              class="po-form"
              @submit.prevent="submit"
            >
              <label class="field">
                <span class="field-label">Supplier name</span>
                <input v-model.trim="form.supplier_name" type="text" required />
              </label>

              <div class="field-row">
                <label class="field">
                  <span class="field-label">Quantity</span>
                  <input
                    v-model.number="form.quantity"
                    type="number"
                    min="1"
                    step="1"
                    required
                  />
                </label>
                <label class="field">
                  <span class="field-label">Unit cost (USD)</span>
                  <input
                    v-model.number="form.unit_cost"
                    type="number"
                    min="0"
                    step="0.01"
                    required
                  />
                </label>
              </div>

              <label class="field">
                <span class="field-label">Expected delivery date</span>
                <input
                  v-model="form.expected_delivery_date"
                  type="date"
                  required
                />
              </label>

              <label class="field">
                <span class="field-label">Notes (optional)</span>
                <textarea v-model="form.notes" rows="3"></textarea>
              </label>

              <div class="total-row">
                <span class="field-label">Total</span>
                <span class="total-value">{{ money(total) }}</span>
              </div>

              <div v-if="error" class="error-text">{{ error }}</div>
            </form>

            <!-- View mode -->
            <template v-else>
              <div v-if="loading" class="state-text">
                Loading purchase order...
              </div>
              <div v-else-if="error" class="error-text">{{ error }}</div>
              <div v-else-if="po" class="info-grid">
                <div class="info-item">
                  <div class="info-label">PO ID</div>
                  <div class="info-value mono">{{ po.id }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">Supplier</div>
                  <div class="info-value">{{ po.supplier_name }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">Quantity</div>
                  <div class="info-value">{{ po.quantity }} units</div>
                </div>
                <div class="info-item">
                  <div class="info-label">Unit cost</div>
                  <div class="info-value">{{ money(po.unit_cost) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">Total</div>
                  <div class="info-value">
                    {{ money(po.quantity * po.unit_cost) }}
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">Expected delivery</div>
                  <div class="info-value">
                    {{ formatDate(po.expected_delivery_date) }}
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">Status</div>
                  <div class="info-value">
                    <span class="badge">{{ po.status }}</span>
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">Created</div>
                  <div class="info-value">
                    {{ formatDate(po.created_date) }}
                  </div>
                </div>
                <div class="info-item full">
                  <div class="info-label">Notes</div>
                  <div class="info-value">{{ po.notes || "None" }}</div>
                </div>
              </div>
            </template>
          </div>

          <div class="modal-footer">
            <button class="btn-secondary" type="button" @click="close">
              {{ mode === "view" ? "Close" : "Cancel" }}
            </button>
            <button
              v-if="mode === 'create'"
              class="btn-primary"
              type="submit"
              form="po-form"
              :disabled="saving"
            >
              {{ saving ? "Saving..." : "Create Purchase Order" }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, reactive, computed, watch } from "vue";
import { api } from "../api";
import { formatCurrencyWithDecimals } from "../utils/currency";

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  backlogItem: { type: Object, default: null },
  mode: { type: String, default: "create" }, // 'create' | 'view'
});

const emit = defineEmits(["close", "po-created"]);

const form = reactive({
  supplier_name: "",
  quantity: 1,
  unit_cost: null,
  expected_delivery_date: "",
  notes: "",
});
const saving = ref(false);
const loading = ref(false);
const error = ref(null);
const po = ref(null);

const shortage = computed(() => {
  if (!props.backlogItem) return 0;
  return Math.max(
    0,
    props.backlogItem.quantity_needed - props.backlogItem.quantity_available,
  );
});

const total = computed(
  () => (Number(form.quantity) || 0) * (Number(form.unit_cost) || 0),
);

// Amounts are stored in USD; always show cents here since unit costs are fractional
const money = (value) =>
  formatCurrencyWithDecimals(Number(value) || 0, "USD", 2);

const formatDate = (value) => {
  if (!value) return "N/A";
  // Date-only strings (YYYY-MM-DD) parse as UTC and can display a day early in
  // western timezones; append a local time so they render as the same calendar day.
  const date = new Date(
    /^\d{4}-\d{2}-\d{2}$/.test(value) ? `${value}T00:00:00` : value,
  );
  if (isNaN(date.getTime())) return "N/A";
  return date.toLocaleDateString("en-US", {
    year: "numeric",
    month: "long",
    day: "numeric",
  });
};

const resetForm = () => {
  form.supplier_name = "";
  // Default to the shortfall, but never below 1 so the field starts valid
  form.quantity = Math.max(1, shortage.value);
  form.unit_cost = null;
  form.expected_delivery_date = "";
  form.notes = "";
  error.value = null;
  saving.value = false;
};

const loadPO = async () => {
  loading.value = true;
  error.value = null;
  po.value = null;
  const requestedId = props.backlogItem.id;
  try {
    const result = await api.getPurchaseOrderByBacklogItem(requestedId);
    // Ignore a stale response if the modal was closed or retargeted meanwhile
    if (props.isOpen && props.backlogItem?.id === requestedId)
      po.value = result;
  } catch (err) {
    error.value = err.response?.data?.detail || "Failed to load purchase order";
    console.error(err);
  } finally {
    loading.value = false;
  }
};

// Reset/load every time the modal opens (or is retargeted while open)
watch(
  () => [props.isOpen, props.mode, props.backlogItem?.id],
  ([open]) => {
    if (!open || !props.backlogItem) return;
    if (props.mode === "view") {
      loadPO();
    } else {
      resetForm();
    }
  },
  { immediate: true },
);

const submit = async () => {
  if (saving.value) return;
  saving.value = true;
  error.value = null;
  try {
    const created = await api.createPurchaseOrder({
      backlog_item_id: props.backlogItem.id,
      supplier_name: form.supplier_name,
      quantity: Number(form.quantity),
      unit_cost: Number(form.unit_cost),
      expected_delivery_date: form.expected_delivery_date,
      notes: form.notes || null,
    });
    emit("po-created", created);
  } catch (err) {
    error.value =
      err.response?.data?.detail || "Failed to create purchase order";
    console.error(err);
  } finally {
    saving.value = false;
  }
};

const close = () => emit("close");
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: 1rem;
}

.modal-container {
  background: var(--color-surface);
  border-radius: 12px;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.15);
  max-width: 560px;
  width: 100%;
  max-height: 90vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1.5rem;
  border-bottom: 1px solid var(--color-border);
}

.modal-title {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.close-button {
  background: none;
  border: none;
  color: var(--color-text-muted);
  cursor: pointer;
  padding: 0.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  transition: all 0.15s ease;
}

.close-button:hover {
  background: var(--color-surface-hover);
  color: var(--color-text);
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: 1.5rem;
}

.item-summary {
  padding-bottom: 1rem;
  margin-bottom: 1.25rem;
  border-bottom: 1px solid var(--color-border);
}

.item-name {
  font-size: 1.125rem;
  font-weight: 700;
  color: var(--color-text);
}

.item-meta {
  margin-top: 0.25rem;
  font-size: 0.813rem;
  color: var(--color-text-muted);
}

.po-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.field-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
}

.field-label,
.info-label {
  font-size: 0.813rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--color-text-muted);
}

.field input,
.field textarea {
  padding: 0.625rem 0.75rem;
  border: 1px solid var(--color-border);
  border-radius: 8px;
  font-size: 0.875rem;
  font-family: inherit;
  color: var(--color-text);
  background: var(--color-surface);
}

.field input:focus,
.field textarea:focus {
  outline: none;
  border-color: var(--color-text-muted);
  box-shadow: 0 0 0 2px var(--color-border);
}

.field textarea {
  resize: vertical;
}

.total-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.875rem 1rem;
  background: var(--color-bg);
  border: 1px solid var(--color-border);
  border-radius: 8px;
}

.total-value {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--color-text);
}

.error-text {
  color: #dc2626;
  font-size: 0.875rem;
}

.state-text {
  color: var(--color-text-muted);
  font-size: 0.875rem;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1.25rem;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
  min-width: 0;
}

.info-item.full {
  grid-column: 1 / -1;
}

.info-value {
  font-size: 0.938rem;
  color: var(--color-text);
  font-weight: 500;
  overflow-wrap: anywhere;
}

.info-value.mono {
  font-family: "Monaco", "Courier New", monospace;
  color: #2563eb;
}

.badge {
  display: inline-block;
  padding: 0.25rem 0.625rem;
  border-radius: 6px;
  background: var(--bg-info);
  color: var(--fg-info);
  font-size: 0.813rem;
  font-weight: 600;
  text-transform: capitalize;
}

.modal-footer {
  padding: 1.5rem;
  border-top: 1px solid var(--color-border);
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
}

.btn-secondary,
.btn-primary {
  padding: 0.625rem 1.25rem;
  border-radius: 8px;
  font-weight: 500;
  font-size: 0.875rem;
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.btn-secondary {
  background: var(--color-surface-hover);
  border: 1px solid var(--color-border);
  color: var(--color-text-body);
}

.btn-secondary:hover {
  background: var(--color-border);
  border-color: var(--color-border-strong);
}

.btn-primary {
  background: var(--color-text);
  border: 1px solid var(--color-text);
  color: white;
}

.btn-primary:hover:not(:disabled) {
  background: var(--color-text);
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* Modal transition animations */
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-active .modal-container,
.modal-leave-active .modal-container {
  transition: transform 0.2s ease;
}

.modal-enter-from .modal-container,
.modal-leave-to .modal-container {
  transform: scale(0.95);
}
</style>
