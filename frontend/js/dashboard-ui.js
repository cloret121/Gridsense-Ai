// GridSense AI - Preserved Stitch Dashboard UI Shell & Navigation Controller
// Note: All telemetry, charts, forecasts, anomalies, and recommendations start in State A (No Data)
// and will be bound to real FastAPI + Firestore endpoints in subsequent phases.

export const AppState = {
  activeView: "overview",
  selectedBuildingId: null,
  selectedBuilding: null,
  dateRange: "7D",
  isDark: false,
  dataMode: "empty" // "empty" (State A) | "demo" (State B) | "uploaded"
};

export const viewMetadata = {
  overview: {
    title: "Operational Overview",
    breadcrumb: "Overview • Collect → Clean → Represent → Predict → Detect → Optimize → Visualize",
    icon: "dashboard"
  },
  "digital-twin": {
    title: "Building Energy Digital Twin",
    breadcrumb: "Digital Twin Representation • Stored Energy Behavior Profile",
    icon: "dataset"
  },
  "energy-data": {
    title: "Energy Data & CSV Ingestion",
    breadcrumb: "CSV Validation, Cleaning & Building Telemetry Records",
    icon: "upload_file"
  },
  "demand-forecast": {
    title: "Demand Forecast",
    breadcrumb: "Scikit-learn Time-Series Forecasting & Baseline Comparison",
    icon: "trending_up"
  },
  "anomaly-detection": {
    title: "Anomaly Detection Lab",
    breadcrumb: "Isolation Forest & Statistical Deviation Analysis",
    icon: "warning"
  },
  "predictive-optimization": {
    title: "Optimization Recommendations",
    breadcrumb: "Rule-Based Energy-Saving & Load Scheduling Engine",
    icon: "tune"
  },
  "model-evaluation": {
    title: "Model Evaluation & Benchmarks",
    breadcrumb: "Chronological Split Validation • MAE & RMSE Metrics",
    icon: "analytics"
  },
  settings: {
    title: "Building & Account Settings",
    breadcrumb: "Authenticated Operator Profile & Workspace Configuration",
    icon: "settings"
  }
};

export function switchView(viewKey) {
  if (!viewMetadata[viewKey]) viewKey = "overview";
  AppState.activeView = viewKey;

  document.querySelectorAll(".view-panel").forEach((panel) => {
    panel.classList.add("hidden");
  });

  const target = document.getElementById("view-" + viewKey);
  if (target) {
    target.classList.remove("hidden");
  }

  const meta = viewMetadata[viewKey];
  const titleElem = document.getElementById("current-view-title");
  const breadcrumbElem = document.getElementById("current-view-breadcrumb");
  const iconElem = document.getElementById("current-view-icon");

  if (titleElem) titleElem.textContent = meta.title;
  if (breadcrumbElem) breadcrumbElem.textContent = meta.breadcrumb;
  if (iconElem) iconElem.textContent = meta.icon;

  document.querySelectorAll("#app-sidebar nav .nav-item").forEach((link) => {
    const v = link.getAttribute("data-view");
    if (v === viewKey) {
      link.className =
        "nav-item flex items-center justify-between gap-3 px-3 py-2 rounded-lg bg-teal-600 text-white font-medium text-xs transition-all duration-150 shadow-xs";
    } else {
      link.className =
        "nav-item flex items-center justify-between gap-3 px-3 py-2 rounded-lg text-slate-300 hover:bg-slate-800/80 hover:text-white text-xs transition-colors duration-150";
    }
  });

  // Close mobile drawer if open
  const sidebar = document.getElementById("app-sidebar");
  const backdrop = document.getElementById("mobile-nav-backdrop");
  if (sidebar && !sidebar.classList.contains("-translate-x-full") && window.innerWidth < 768) {
    sidebar.classList.add("-translate-x-full");
    if (backdrop) backdrop.classList.add("hidden");
  }

  // Trigger Plotly resize if any chart is inside the revealed tab
  if (window.Plotly) {
    document.querySelectorAll(`#view-${viewKey} .plotly-chart-box`).forEach((el) => {
      if (el.data) {
        window.Plotly.Plots.resize(el);
      }
    });
  }

  window.scrollTo({ top: 0, behavior: "smooth" });
}

export function toggleMobileNav() {
  const sidebar = document.getElementById("app-sidebar");
  const backdrop = document.getElementById("mobile-nav-backdrop");
  if (!sidebar) return;

  if (sidebar.classList.contains("-translate-x-full")) {
    sidebar.classList.remove("-translate-x-full");
    if (backdrop) backdrop.classList.remove("hidden");
  } else {
    sidebar.classList.add("-translate-x-full");
    if (backdrop) backdrop.classList.add("hidden");
  }
}

export function applyTheme(isDark, announce = false) {
  AppState.isDark = isDark;
  const html = document.documentElement;
  const themeIcon = document.getElementById("theme-toggle-icon");
  const mobileIcon = document.getElementById("mobile-theme-icon");

  if (isDark) {
    html.classList.add("dark");
    html.classList.remove("light");
    if (themeIcon) themeIcon.textContent = "light_mode";
    if (mobileIcon) mobileIcon.textContent = "light_mode";
  } else {
    html.classList.remove("dark");
    html.classList.add("light");
    if (themeIcon) themeIcon.textContent = "dark_mode";
    if (mobileIcon) mobileIcon.textContent = "dark_mode";
  }

  try {
    localStorage.setItem("gridsense_theme", isDark ? "dark" : "light");
  } catch (_) {}

  if (announce) {
    showToast(
      "Theme Updated",
      isDark ? "Dark SCADA theme enabled." : "Light control room theme enabled.",
      "info"
    );
  }
}

export function toggleTheme() {
  applyTheme(!AppState.isDark, true);
}

export function initTheme() {
  let saved = null;
  try {
    saved = localStorage.getItem("gridsense_theme");
  } catch (_) {}
  applyTheme(saved === "dark", false);
}

export function toggleDropdown(menuId) {
  const menu = document.getElementById(menuId);
  if (menu) menu.classList.toggle("hidden");
}

export function showToast(title, message, type = "info") {
  const container = document.getElementById("toast-container");
  if (!container) return;

  const toast = document.createElement("div");
  toast.className =
    "toast-animate-in pointer-events-auto flex items-start gap-3 p-3.5 rounded-xl shadow-xl border text-xs max-w-sm backdrop-blur-md transition-all";

  let icon = "info";
  if (type === "success") {
    toast.className +=
      " bg-emerald-50/95 dark:bg-[#062419]/95 text-emerald-950 dark:text-emerald-100 border-emerald-200 dark:border-emerald-800";
    icon = "check_circle";
  } else if (type === "warning") {
    toast.className +=
      " bg-amber-50/95 dark:bg-[#2B1B05]/95 text-amber-950 dark:text-amber-100 border-amber-200 dark:border-amber-800";
    icon = "warning";
  } else if (type === "error") {
    toast.className +=
      " bg-red-50/95 dark:bg-[#2B0E0E]/95 text-red-950 dark:text-red-100 border-red-200 dark:border-red-800";
    icon = "error";
  } else {
    toast.className += " bg-slate-900/95 text-white border-slate-700";
    icon = "info";
  }

  const iconSpan = document.createElement("span");
  iconSpan.className = "material-symbols-outlined text-[18px] shrink-0 mt-0.5";
  iconSpan.textContent = icon;

  const bodyDiv = document.createElement("div");
  bodyDiv.className = "flex-1";

  const titleDiv = document.createElement("div");
  titleDiv.className = "font-bold";
  titleDiv.textContent = title;

  const msgDiv = document.createElement("div");
  msgDiv.className = "mt-0.5 opacity-90";
  msgDiv.textContent = message;

  bodyDiv.appendChild(titleDiv);
  bodyDiv.appendChild(msgDiv);

  const closeBtn = document.createElement("button");
  closeBtn.className = "p-1 opacity-70 hover:opacity-100";
  closeBtn.innerHTML = '<span class="material-symbols-outlined text-[14px]">close</span>';
  closeBtn.addEventListener("click", () => toast.remove());

  toast.appendChild(iconSpan);
  toast.appendChild(bodyDiv);
  toast.appendChild(closeBtn);
  container.appendChild(toast);

  setTimeout(() => {
    toast.classList.remove("toast-animate-in");
    toast.classList.add("toast-animate-out");
    setTimeout(() => toast.remove(), 250);
  }, 4200);
}

export function initOutsideClickHandlers() {
  document.addEventListener("click", (e) => {
    const facilityBtn = document.getElementById("facility-selector-btn");
    const facilityMenu = document.getElementById("facility-dropdown-menu");
    if (
      facilityMenu &&
      facilityBtn &&
      !facilityMenu.contains(e.target) &&
      !facilityBtn.contains(e.target)
    ) {
      facilityMenu.classList.add("hidden");
    }

    const profBtn = document.getElementById("profile-menu-btn");
    const profMenu = document.getElementById("profile-menu");
    if (
      profMenu &&
      profBtn &&
      !profMenu.contains(e.target) &&
      !profBtn.contains(e.target)
    ) {
      profMenu.classList.add("hidden");
    }
  });
}

// Expose showToast globally for cross-module convenience
window.showToast = showToast;
