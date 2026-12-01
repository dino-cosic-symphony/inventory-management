// Single source of truth for navigation: used by the sidebar and the top bar title.
// Icon strings are static constants (never user data), so v-html is safe.
export const navGroups = [
  {
    id: "operations",
    labelKey: "nav.groups.operations",
    items: [
      {
        to: "/",
        labelKey: "nav.overview",
        icon: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
      },
      {
        to: "/inventory",
        labelKey: "nav.inventory",
        icon: '<path d="M21 8l-9-5-9 5 9 5 9-5z"/><path d="M3 8v8l9 5 9-5V8"/><path d="M12 13v8"/>',
      },
      {
        to: "/orders",
        labelKey: "nav.orders",
        icon: '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V3h6v1"/><path d="M9 10h6M9 14h6M9 18h4"/>',
      },
      {
        to: "/restocking",
        labelKey: "nav.restocking",
        icon: '<path d="M3 6h11v10H3z"/><path d="M14 10h4l3 3v3h-7"/><circle cx="7" cy="18" r="2"/><circle cx="17" cy="18" r="2"/>',
      },
    ],
  },
  {
    id: "insights",
    labelKey: "nav.groups.insights",
    items: [
      {
        to: "/spending",
        labelKey: "nav.finance",
        icon: '<circle cx="12" cy="12" r="9"/><path d="M15 9.5c0-1.4-1.3-2.5-3-2.5s-3 1-3 2.3c0 3 6 1.7 6 4.7 0 1.3-1.3 2.5-3 2.5s-3-1.1-3-2.5"/><path d="M12 5.5v13"/>',
      },
      {
        to: "/demand",
        labelKey: "nav.demandForecast",
        icon: '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
      },
      {
        to: "/reports",
        labelKey: "nav.reports",
        icon: '<path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20v-7"/><path d="M2 20h20"/>',
      },
    ],
  },
];

export const navItems = navGroups.flatMap((g) => g.items);

// "/" only matches exactly (otherwise it would be active everywhere);
// other items match themselves and any nested path.
export const isActivePath = (itemTo, path) =>
  itemTo === "/"
    ? path === "/"
    : path === itemTo || path.startsWith(itemTo + "/");
