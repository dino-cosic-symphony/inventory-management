import {
  ref,
  computed,
  getCurrentInstance,
  onMounted,
  onBeforeUnmount,
} from "vue";

const STORAGE_KEY = "sidebar-collapsed";

// Breakpoints shared with CSS (AppSidebar, App, FilterBar): keep these in sync.
//   < 768 phone (drawer), 768-1279 tablet (auto rail), >= 1280 desktop
export const PHONE_MAX = 767;
export const TABLET_MAX = 1279;

// localStorage can throw (private mode, blocked storage); the app must still render.
const readCollapsed = () => {
  try {
    return localStorage.getItem(STORAGE_KEY) === "true";
  } catch (err) {
    return false;
  }
};

// matchMedia is missing in some test/SSR environments; fall back to desktop
const hasMatchMedia =
  typeof window !== "undefined" && typeof window.matchMedia === "function";
const phoneQuery = hasMatchMedia
  ? window.matchMedia(`(max-width: ${PHONE_MAX}px)`)
  : null;
const tabletQuery = hasMatchMedia
  ? window.matchMedia(
      `(min-width: ${PHONE_MAX + 1}px) and (max-width: ${TABLET_MAX}px)`,
    )
  : null;

// Module-level refs so App, sidebar and top bar share one state (same pattern as useFilters)
const collapsed = ref(readCollapsed()); // persisted desktop preference
const mobileOpen = ref(false);
const tabletExpanded = ref(false); // temporary, never persisted
const isMobile = ref(phoneQuery ? phoneQuery.matches : false);
const isTablet = ref(tabletQuery ? tabletQuery.matches : false);

// Crossing a breakpoint resets transient states so nothing stays stuck open
const onViewportChange = () => {
  isMobile.value = phoneQuery.matches;
  isTablet.value = tabletQuery.matches;
  mobileOpen.value = false;
  tabletExpanded.value = false;
};

// Listeners are ref-counted across consumers and removed when the last one unmounts
let subscribers = 0;
const subscribe = () => {
  if (!hasMatchMedia) return;
  if (subscribers++ === 0) {
    // Re-sync in case the viewport changed while nobody was listening
    onViewportChange();
    phoneQuery.addEventListener("change", onViewportChange);
    tabletQuery.addEventListener("change", onViewportChange);
  }
};
const unsubscribe = () => {
  if (!hasMatchMedia) return;
  if (--subscribers === 0) {
    phoneQuery.removeEventListener("change", onViewportChange);
    tabletQuery.removeEventListener("change", onViewportChange);
  }
};

// Rail look applies on desktop when collapsed, and on tablet unless temporarily expanded.
// Phones use the drawer, which is always full width.
const effectiveCollapsed = computed(() => {
  if (isMobile.value) return false;
  if (isTablet.value) return !tabletExpanded.value;
  return collapsed.value;
});

// Grid column stays 64px while on tablet even when temporarily expanded, so the
// expanded sidebar overlays the content instead of reflowing it
const railLayout = computed(
  () => !isMobile.value && (isTablet.value || collapsed.value),
);

export function useSidebar() {
  if (getCurrentInstance()) {
    onMounted(subscribe);
    onBeforeUnmount(unsubscribe);
  }

  const toggleCollapsed = () => {
    // On tablet the expansion is temporary so the desktop preference isn't overwritten
    if (isTablet.value) {
      tabletExpanded.value = !tabletExpanded.value;
      return;
    }
    collapsed.value = !collapsed.value;
    try {
      localStorage.setItem(STORAGE_KEY, String(collapsed.value));
    } catch (err) {
      // Ignore: preference simply won't persist
    }
  };
  const openMobile = () => {
    mobileOpen.value = true;
  };
  const closeMobile = () => {
    mobileOpen.value = false;
  };
  const closeTabletExpanded = () => {
    tabletExpanded.value = false;
  };

  return {
    collapsed,
    mobileOpen,
    tabletExpanded,
    isMobile,
    isTablet,
    effectiveCollapsed,
    railLayout,
    toggleCollapsed,
    openMobile,
    closeMobile,
    closeTabletExpanded,
  };
}
