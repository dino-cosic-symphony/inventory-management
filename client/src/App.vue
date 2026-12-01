<template>
  <div
    class="app-shell"
    :class="{ 'is-collapsed': railLayout, 'is-mobile-open': mobileOpen }"
  >
    <AppSidebar />
    <div class="sidebar-overlay" @click="closeMobile"></div>
    <div class="app-main">
      <header class="app-topbar">
        <button
          class="menu-button"
          type="button"
          aria-controls="app-sidebar"
          :aria-expanded="String(mobileOpen)"
          :aria-label="t('nav.openMenu')"
          @click="openMobile"
        >
          <svg
            viewBox="0 0 24 24"
            width="20"
            height="20"
            fill="none"
            stroke="currentColor"
            stroke-width="1.75"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="M4 6h16" />
            <path d="M4 12h16" />
            <path d="M4 18h16" />
          </svg>
        </button>
        <h1 class="topbar-title">{{ pageTitle }}</h1>
        <div class="topbar-actions">
          <button
            class="theme-toggle"
            type="button"
            :aria-label="
              theme === 'dark' ? t('nav.switchToLight') : t('nav.switchToDark')
            "
            :title="
              theme === 'dark' ? t('nav.switchToLight') : t('nav.switchToDark')
            "
            @click="toggleTheme"
          >
            <!-- Shows the mode you will switch TO: sun while dark, moon while light -->
            <svg
              v-if="theme === 'dark'"
              viewBox="0 0 24 24"
              width="20"
              height="20"
              fill="none"
              stroke="currentColor"
              stroke-width="1.75"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <circle cx="12" cy="12" r="4" />
              <path
                d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"
              />
            </svg>
            <svg
              v-else
              viewBox="0 0 24 24"
              width="20"
              height="20"
              fill="none"
              stroke="currentColor"
              stroke-width="1.75"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
            </svg>
          </button>
          <LanguageSwitcher />
          <ProfileMenu
            @show-profile-details="showProfileDetails = true"
            @show-tasks="showTasks = true"
          />
        </div>
      </header>
      <FilterBar />
      <main class="main-content">
        <router-view />
      </main>
    </div>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, computed, watch } from "vue";
import { useRoute } from "vue-router";
import { api } from "./api";
import { useAuth } from "./composables/useAuth";
import { useI18n } from "./composables/useI18n";
import { useTheme } from "./composables/useTheme";
import FilterBar from "./components/FilterBar.vue";
import ProfileMenu from "./components/ProfileMenu.vue";
import ProfileDetailsModal from "./components/ProfileDetailsModal.vue";
import TasksModal from "./components/TasksModal.vue";
import LanguageSwitcher from "./components/LanguageSwitcher.vue";
import AppSidebar from "./components/AppSidebar.vue";
import { useSidebar } from "./composables/useSidebar";
import { navItems, isActivePath } from "./navigation";

export default {
  name: "App",
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher,
    AppSidebar,
  },
  setup() {
    const { currentUser } = useAuth();
    const { t } = useI18n();
    const { theme, toggleTheme } = useTheme();
    const route = useRoute();
    const {
      railLayout,
      mobileOpen,
      tabletExpanded,
      openMobile,
      closeMobile,
      closeTabletExpanded,
    } = useSidebar();

    // Top bar title comes from the same nav config as the sidebar
    const pageTitle = computed(() => {
      const item = navItems.find((i) => isActivePath(i.to, route.path));
      return item ? t(item.labelKey) : "";
    });

    // Drawer closes after navigating
    watch(
      () => route.path,
      () => {
        closeMobile();
        closeTabletExpanded();
      },
    );

    const onKeydown = (e) => {
      if (e.key !== "Escape") return;
      if (mobileOpen.value) closeMobile();
      if (tabletExpanded.value) closeTabletExpanded();
    };
    // Outside click collapses the tablet overlay (clicks inside the sidebar are ignored,
    // including the toggle itself, which handles its own state)
    const onPointerDown = (e) => {
      if (!tabletExpanded.value) return;
      const sidebarEl = document.getElementById("app-sidebar");
      if (sidebarEl && !sidebarEl.contains(e.target)) closeTabletExpanded();
    };
    onMounted(() => {
      window.addEventListener("keydown", onKeydown);
      document.addEventListener("pointerdown", onPointerDown);
    });
    onBeforeUnmount(() => {
      window.removeEventListener("keydown", onKeydown);
      document.removeEventListener("pointerdown", onPointerDown);
    });

    const showProfileDetails = ref(false);
    const showTasks = ref(false);
    const apiTasks = ref([]);

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value];
    });

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks();
      } catch (err) {
        console.error("Failed to load tasks:", err);
      }
    };

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData);
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask);
      } catch (err) {
        console.error("Failed to add task:", err);
      }
    };

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some((t) => t.id === taskId);

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(
            (t) => t.id === taskId,
          );
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1);
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId);
          apiTasks.value = apiTasks.value.filter((t) => t.id !== taskId);
        }
      } catch (err) {
        console.error("Failed to delete task:", err);
      }
    };

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find((t) => t.id === taskId);

        if (mockTask) {
          // Toggle mock task status
          mockTask.status =
            mockTask.status === "pending" ? "completed" : "pending";
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId);
          const index = apiTasks.value.findIndex((t) => t.id === taskId);
          if (index !== -1) {
            apiTasks.value[index] = updatedTask;
          }
        }
      } catch (err) {
        console.error("Failed to toggle task:", err);
      }
    };

    onMounted(loadTasks);

    return {
      t,
      theme,
      toggleTheme,
      railLayout,
      mobileOpen,
      openMobile,
      closeMobile,
      pageTitle,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask,
    };
  },
};
</script>

<style>
:root {
  /* Spacing: 4px base scale. Use these for every padding, margin and gap. */
  --space-1: 0.25rem; /* 4px */
  --space-2: 0.5rem; /* 8px */
  --space-3: 0.75rem; /* 12px */
  --space-4: 1rem; /* 16px */
  --space-5: 1.25rem; /* 20px */
  --space-6: 1.5rem; /* 24px */
  --space-8: 2rem; /* 32px */
  --space-10: 2.5rem; /* 40px */

  /* Surfaces and text (existing slate palette) */
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-surface-hover: #f1f5f9;
  --color-border: #e2e8f0;
  --color-border-strong: #cbd5e1;
  --color-text: #0f172a;
  --color-text-body: #334155;
  --color-text-muted: #64748b;
  --color-text-subtle: #94a3b8;

  /* Brand / interaction */
  --color-primary: #2563eb;
  --color-primary-soft: #eff6ff;
  --focus-ring: 0 0 0 3px rgba(37, 99, 235, 0.25);

  /* Status (text on soft background pairs already used by .badge) */
  --color-success: #059669;
  --color-warning: #ea580c;
  --color-danger: #dc2626;
  --color-info: #2563eb;

  /* Shape and depth */
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.06);

  /* Layout */
  --sidebar-width: 240px;
  --sidebar-width-collapsed: 64px;
  --topbar-height: 56px;
  --content-max-width: 1440px;
  --transition-fast: 150ms ease;
  --transition-base: 200ms ease;

  /* Typography */
  --font-size-xs: 0.75rem;
  --font-size-sm: 0.8125rem;
  --font-size-base: 0.875rem;
  --font-size-md: 0.9375rem;
  --font-size-lg: 1.125rem;
  --font-size-xl: 1.5rem;

  /* Status tints used by badges/alerts: soft background, strong foreground, border.
     Hard-coded Tailwind-100/800 shades were replaced with these so dark mode can remap them. */
  --bg-success: #d1fae5;
  --bg-success-faint: #f0fdf4;
  --fg-success: #065f46;
  --border-success: #a7f3d0;
  --bg-warning: #fed7aa;
  --bg-warning-faint: #fffbeb;
  --fg-warning: #92400e;
  --border-warning: #fcd34d;
  --bg-danger: #fecaca;
  --bg-danger-faint: #fef2f2;
  --fg-danger: #991b1b;
  --bg-info: #dbeafe;
  --fg-info: #1e40af;
  --border-info: #bfdbfe;
  --bg-indigo: #e0e7ff;
  --fg-indigo: #3730a3;
  --bg-violet-faint: #f5f3ff;
  --border-violet: #c4b5fd;
  --color-text-label: #475569; /* table headers / secondary labels */

  color-scheme: light;
}
/* Dark palette: only overrides tokens, so components need no per-theme CSS.
   color-scheme makes native controls (inputs, selects, scrollbars) render dark too. */
:root[data-theme="dark"] {
  color-scheme: dark;

  --color-bg: #0f172a;
  --color-surface: #1e293b;
  --color-surface-hover: #273449;
  --color-border: #334155;
  --color-border-strong: #475569;
  --color-text: #f1f5f9;
  --color-text-body: #cbd5e1;
  --color-text-label: #94a3b8;
  --color-text-muted: #94a3b8;
  --color-text-subtle: #64748b;

  /* Brighter blue keeps contrast on dark surfaces; soft tint becomes a translucent blue */
  --color-primary: #3b82f6;
  --color-primary-soft: rgba(59, 130, 246, 0.15);
  --focus-ring: 0 0 0 3px rgba(96, 165, 250, 0.4);
  --color-success: #34d399;
  --color-warning: #fb923c;
  --color-danger: #f87171;
  --color-info: #60a5fa;

  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.4);
  --shadow-md: 0 4px 12px rgba(0, 0, 0, 0.5);

  /* Status tints: translucent backgrounds over the dark surface with light foregrounds,
     so pairs stay legible regardless of what they sit on */
  --bg-success: rgba(16, 185, 129, 0.2);
  --bg-success-faint: rgba(16, 185, 129, 0.1);
  --fg-success: #6ee7b7;
  --border-success: rgba(16, 185, 129, 0.4);
  --bg-warning: rgba(245, 158, 11, 0.2);
  --bg-warning-faint: rgba(245, 158, 11, 0.1);
  --fg-warning: #fdba74;
  --border-warning: rgba(245, 158, 11, 0.4);
  --bg-danger: rgba(239, 68, 68, 0.2);
  --bg-danger-faint: rgba(239, 68, 68, 0.1);
  --fg-danger: #fca5a5;
  --bg-info: rgba(59, 130, 246, 0.2);
  --fg-info: #93c5fd;
  --border-info: rgba(59, 130, 246, 0.4);
  --bg-indigo: rgba(99, 102, 241, 0.2);
  --fg-indigo: #a5b4fc;
  --bg-violet-faint: rgba(139, 92, 246, 0.1);
  --border-violet: rgba(139, 92, 246, 0.4);
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family:
    "Inter",
    -apple-system,
    BlinkMacSystemFont,
    "Segoe UI",
    Roboto,
    Oxygen,
    Ubuntu,
    Cantarell,
    sans-serif;
  background: var(--color-bg);
  color: var(--color-text);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* App shell: sidebar column + main column */
.app-shell {
  display: grid;
  grid-template-columns: var(--sidebar-width) minmax(0, 1fr);
  min-height: 100vh;
  transition: grid-template-columns var(--transition-base);
}

.app-shell.is-collapsed {
  grid-template-columns: var(--sidebar-width-collapsed) minmax(0, 1fr);
}

.app-main {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.app-topbar {
  position: sticky;
  top: 0;
  z-index: 100;
  display: flex;
  align-items: center;
  gap: var(--space-4);
  height: var(--topbar-height);
  padding: 0 var(--space-8);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}

.topbar-title {
  font-size: var(--font-size-lg);
  font-weight: 600;
  color: var(--color-text);
  letter-spacing: -0.01em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  min-width: 0;
}

.topbar-actions {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  margin-left: auto;
}

.menu-button {
  display: none;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface);
  color: var(--color-text-muted);
  cursor: pointer;
}

.menu-button:hover {
  background: var(--color-surface-hover);
  color: var(--color-text);
}

.menu-button:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.theme-toggle {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface);
  color: var(--color-text-muted);
  cursor: pointer;
  transition:
    background-color var(--transition-fast),
    color var(--transition-fast);
}

.theme-toggle:hover {
  background: var(--color-surface-hover);
  color: var(--color-text);
}

.sidebar-overlay {
  display: none;
}

.main-content {
  flex: 1;
  width: 100%;
  max-width: var(--content-max-width);
  margin: 0 auto;
  padding: var(--space-6) var(--space-8);
}

/* Below 768px the sidebar is an off-canvas drawer; it ignores the collapsed state.
   768-1279px is an automatic 64px rail (see useSidebar.js, keep breakpoints in sync) */
@media (max-width: 767px) {
  .app-shell,
  .app-shell.is-collapsed {
    grid-template-columns: minmax(0, 1fr);
  }

  .menu-button {
    display: flex;
  }

  .app-topbar {
    padding: 0 var(--space-4);
    gap: var(--space-3);
  }

  .topbar-actions {
    gap: var(--space-2);
    flex-shrink: 0;
  }

  /* Keep the top bar on one line on phones: avatar only, no wrapping language label */
  .app-topbar .topbar-actions .profile-name {
    display: none;
  }

  .app-topbar .topbar-actions .language-label {
    white-space: nowrap;
  }

  .main-content {
    padding: var(--space-4);
    /* Some views have fixed-width tables/charts wider than a phone; scroll them
       inside the content area instead of making the whole page scroll sideways */
    overflow-x: auto;
  }

  .sidebar-overlay {
    display: block;
    position: fixed;
    inset: 0;
    z-index: 110;
    background: rgba(15, 23, 42, 0.4);
    opacity: 0;
    pointer-events: none;
    transition: opacity var(--transition-base);
  }

  .app-shell.is-mobile-open .sidebar-overlay {
    opacity: 1;
    pointer-events: auto;
  }
}

.page-header {
  margin-bottom: var(--space-6);
}

.page-header h2 {
  font-size: var(--font-size-xl);
  font-weight: 600;
  color: var(--color-text);
  margin-bottom: var(--space-1);
  letter-spacing: -0.02em;
}

.page-header p {
  color: var(--color-text-muted);
  font-size: var(--font-size-md);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: var(--space-5);
  margin-bottom: var(--space-6);
}

.stat-card {
  background: var(--color-surface);
  padding: var(--space-5);
  border-radius: var(--radius-lg);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  transition:
    border-color var(--transition-base),
    box-shadow var(--transition-base);
}

.stat-card:hover {
  border-color: var(--color-border-strong);
  box-shadow: var(--shadow-md);
}

.stat-label {
  color: var(--color-text-muted);
  font-size: var(--font-size-base);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: 2.25rem;
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.stat-card.warning .stat-value {
  color: var(--color-warning);
}

.stat-card.success .stat-value {
  color: var(--color-success);
}

.stat-card.danger .stat-value {
  color: var(--color-danger);
}

.stat-card.info .stat-value {
  color: var(--color-info);
}

.card {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  padding: var(--space-5);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  margin-bottom: var(--space-5);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--color-border);
}

.card-title {
  font-size: var(--font-size-lg);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--color-bg);
  border-top: 1px solid var(--color-border);
  border-bottom: 1px solid var(--color-border);
}

th {
  text-align: left;
  padding: var(--space-3) var(--space-4);
  font-weight: 600;
  color: var(--color-text-label);
  font-size: var(--font-size-xs);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

td {
  padding: var(--space-3) var(--space-4);
  border-top: 1px solid var(--color-surface-hover);
  color: var(--color-text-body);
  font-size: var(--font-size-base);
}

tbody tr {
  transition: background-color var(--transition-fast);
}

tbody tr:hover {
  background: var(--color-bg);
}

.badge {
  display: inline-block;
  white-space: nowrap;
  padding: var(--space-1) var(--space-3);
  border-radius: var(--radius-sm);
  font-size: var(--font-size-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

button:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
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

.badge.info {
  background: var(--bg-info);
  color: var(--fg-info);
}

.badge.increasing {
  background: var(--bg-success);
  color: var(--fg-success);
}

.badge.decreasing {
  background: var(--bg-danger);
  color: var(--fg-danger);
}

.badge.stable {
  background: var(--bg-indigo);
  color: var(--fg-indigo);
}

.badge.high {
  background: var(--bg-danger);
  color: var(--fg-danger);
}

.badge.medium {
  background: var(--bg-warning);
  color: var(--fg-warning);
}

.badge.low {
  background: var(--bg-info);
  color: var(--fg-info);
}

.loading {
  text-align: center;
  padding: 3rem;
  color: var(--color-text-muted);
  font-size: 0.938rem;
}

.error {
  background: var(--bg-danger-faint);
  border: 1px solid var(--bg-danger);
  color: var(--fg-danger);
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
  font-size: 0.938rem;
}
</style>
