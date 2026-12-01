<template>
  <aside
    id="app-sidebar"
    class="sidebar"
    :class="{
      'is-collapsed': effectiveCollapsed,
      'is-open': mobileOpen,
      'is-tablet-expanded': isTablet && tabletExpanded,
    }"
    :aria-label="t('nav.companyName')"
  >
    <div class="sidebar-brand">
      <span class="brand-mark" aria-hidden="true">{{ monogram }}</span>
      <div class="brand-text">
        <span class="brand-name">{{ t("nav.companyName") }}</span>
        <span class="brand-subtitle">{{ t("nav.subtitle") }}</span>
      </div>
      <button
        class="drawer-close"
        type="button"
        :aria-label="t('nav.closeMenu')"
        @click="closeMobile"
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
          <path d="M6 6l12 12" />
          <path d="M18 6L6 18" />
        </svg>
      </button>
    </div>

    <nav class="sidebar-nav">
      <div v-for="group in groups" :key="group.id" class="nav-group">
        <div class="group-label">{{ t(group.labelKey) }}</div>
        <router-link
          v-for="item in group.items"
          :key="item.to"
          :to="item.to"
          class="nav-link"
          :class="{ active: isActive(item.to) }"
          :aria-current="isActive(item.to) ? 'page' : null"
          :title="effectiveCollapsed ? t(item.labelKey) : null"
        >
          <svg
            class="nav-icon"
            viewBox="0 0 24 24"
            width="20"
            height="20"
            fill="none"
            stroke="currentColor"
            stroke-width="1.75"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
            v-html="item.icon"
          ></svg>
          <span class="nav-label">{{ t(item.labelKey) }}</span>
        </router-link>
      </div>
    </nav>

    <button
      class="collapse-toggle"
      type="button"
      :aria-label="effectiveCollapsed ? t('nav.expand') : t('nav.collapse')"
      :aria-expanded="String(!effectiveCollapsed)"
      :title="effectiveCollapsed ? t('nav.expand') : null"
      @click="toggleCollapsed"
    >
      <svg
        class="toggle-icon"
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
        <path d="M11 17l-5-5 5-5" />
        <path d="M18 17l-5-5 5-5" />
      </svg>
      <span class="nav-label">{{ t("nav.collapse") }}</span>
    </button>
  </aside>
</template>

<script>
import { computed } from "vue";
import { useRoute } from "vue-router";
import { useI18n } from "../composables/useI18n";
import { useSidebar } from "../composables/useSidebar";
import { navGroups, isActivePath } from "../navigation";

export default {
  name: "AppSidebar",
  setup() {
    const route = useRoute();
    const { t } = useI18n();
    const {
      effectiveCollapsed,
      isTablet,
      tabletExpanded,
      mobileOpen,
      toggleCollapsed,
      closeMobile,
    } = useSidebar();

    const monogram = computed(() =>
      (t("nav.companyName") || "").trim().charAt(0).toUpperCase(),
    );
    const isActive = (to) => isActivePath(to, route.path);

    return {
      t,
      effectiveCollapsed,
      isTablet,
      tabletExpanded,
      mobileOpen,
      toggleCollapsed,
      closeMobile,
      monogram,
      groups: navGroups,
      isActive,
    };
  },
};
</script>

<style scoped>
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  overflow: hidden;
  z-index: 120;
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: var(--topbar-height);
  padding: 0 var(--space-4);
  border-bottom: 1px solid var(--color-border);
  flex-shrink: 0;
}

.brand-mark {
  display: none;
  width: 32px;
  height: 32px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-md);
  background: var(--color-primary);
  color: var(--color-surface);
  font-weight: 700;
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1;
}

.brand-name {
  font-size: var(--font-size-md);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.01em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-subtitle {
  font-size: var(--font-size-xs);
  color: var(--color-text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.drawer-close {
  display: none;
}

.sidebar-nav {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-4) var(--space-3);
}

.nav-group + .nav-group {
  margin-top: var(--space-5);
}

.group-label {
  padding: 0 var(--space-3);
  margin-bottom: var(--space-2);
  font-size: 0.6875rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--color-text-subtle);
  white-space: nowrap;
}

.nav-link,
.collapse-toggle {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  width: 100%;
  padding: var(--space-2) var(--space-3);
  min-height: 40px;
  border: none;
  background: transparent;
  border-radius: var(--radius-md);
  color: var(--color-text-muted);
  font: inherit;
  font-size: var(--font-size-base);
  font-weight: 500;
  text-decoration: none;
  cursor: pointer;
  transition:
    background-color var(--transition-fast),
    color var(--transition-fast);
}

.nav-link + .nav-link {
  margin-top: 2px;
}

.nav-link:hover,
.collapse-toggle:hover {
  background: var(--color-surface-hover);
  color: var(--color-text);
}

.nav-link:focus-visible,
.collapse-toggle:focus-visible,
.drawer-close:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.nav-link.active {
  background: var(--color-primary-soft);
  color: var(--color-primary);
}

.nav-link.active::before {
  content: "";
  position: absolute;
  left: calc(var(--space-3) * -1);
  top: 8px;
  bottom: 8px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--color-primary);
}

.nav-icon,
.toggle-icon {
  flex-shrink: 0;
}

.nav-label {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.collapse-toggle {
  width: auto;
  margin: var(--space-3);
  flex-shrink: 0;
  border-top: none;
}

.toggle-icon {
  transition: transform var(--transition-base);
}

/* Rail (manual on desktop, automatic on tablet); phones use the drawer below */
@media (min-width: 768px) {
  .sidebar.is-collapsed .sidebar-brand {
    justify-content: center;
    padding: 0;
  }
  .sidebar.is-collapsed .brand-mark {
    display: flex;
  }
  .sidebar.is-collapsed .brand-text,
  .sidebar.is-collapsed .nav-label {
    display: none;
  }
  .sidebar.is-collapsed .group-label {
    height: 1px;
    margin: 0 var(--space-3) var(--space-3);
    padding: 0;
    overflow: hidden;
    font-size: 0;
    background: var(--color-border);
  }
  .sidebar.is-collapsed .nav-link,
  .sidebar.is-collapsed .collapse-toggle {
    justify-content: center;
    padding-left: 0;
    padding-right: 0;
  }
  .sidebar.is-collapsed .nav-link.active::before {
    left: calc(var(--space-3) * -1);
  }
  .sidebar.is-collapsed .toggle-icon {
    transform: rotate(180deg);
  }
}

@media (min-width: 768px) and (max-width: 1279px) {
  /* Temporary expansion overlays the content: the grid column stays 64px and the
     wider sidebar overflows over the main area instead of reflowing it */
  .sidebar.is-tablet-expanded {
    width: var(--sidebar-width);
    box-shadow: var(--shadow-md);
  }
}

@media (max-width: 767px) {
  .sidebar {
    position: fixed;
    top: 0;
    left: 0;
    width: var(--sidebar-width);
    transform: translateX(-100%);
    transition: transform var(--transition-base);
    box-shadow: var(--shadow-md);
  }
  .sidebar.is-open {
    transform: translateX(0);
  }
  .collapse-toggle {
    display: none;
  }
  .drawer-close {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 32px;
    height: 32px;
    border: none;
    background: transparent;
    border-radius: var(--radius-sm);
    color: var(--color-text-muted);
    cursor: pointer;
  }
}
</style>
