// GridSense AI - Main Protected Dashboard Controller
import { ApiClient, getApiBaseUrl, setApiBaseUrl } from "./api.js";
import { initDashboardAuthGuard, handleLogout } from "./auth.js";
import {
  renderAnomalyChart,
  renderDailyChart,
  renderEmptyChart,
  renderForecastChart,
  renderHistoricalChart,
  renderHourlyChart
} from "./charts.js";
import { initCsvUploadHandlers } from "./csv-upload.js";
import {
  AppState,
  initOutsideClickHandlers,
  initTheme,
  showToast,
  switchView,
  toggleDropdown,
  toggleMobileNav,
  toggleTheme
} from "./dashboard-ui.js";

let buildingsCache = [];
let latestBundle = null;
let readingsOffset = 0;
const READINGS_PAGE_SIZE = 25;

function escapeHtml(val) {
  return String(val ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function setDataModeUi(mode, building, totalReadings = 0) {
  AppState.dataMode = mode;
  const emptyBanner = document.getElementById("state-a-empty-banner");
  const demoBanner = document.getElementById("state-b-demo-banner");
  const modeText = document.getElementById("data-mode-text");
  const modeDot = document.getElementById("data-mode-dot");
  const modeBadge = document.getElementById("data-mode-badge");
  const sidebarDot = document.getElementById("sidebar-status-dot");
  const sidebarStatus = document.getElementById("sidebar-status-label");
  const sidebarBuilding = document.getElementById("sidebar-building-name");
  const sidebarCount = document.getElementById("sidebar-records-count");
  const sidebarTag = document.getElementById("sidebar-data-source-tag");
  const activeLabel = document.getElementById("active-building-label");

  if (mode === "empty" || !building) {
    emptyBanner?.classList.remove("hidden");
    demoBanner?.classList.add("hidden");
    if (activeLabel) activeLabel.textContent = "No Building Selected";
    if (modeText) modeText.textContent = "NO DATA";
    if (modeDot) modeDot.className = "w-1.5 h-1.5 rounded-full bg-slate-400";
    if (modeBadge) {
      modeBadge.className =
        "hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700 text-[11px] font-mono shrink-0";
    }
    if (sidebarDot) sidebarDot.className = "w-2 h-2 rounded-full bg-slate-500";
    if (sidebarStatus) sidebarStatus.textContent = "No Dataset Loaded";
    if (sidebarBuilding) sidebarBuilding.textContent = "Building: None Selected";
    if (sidebarCount) sidebarCount.textContent = "0 readings";
    if (sidebarTag) sidebarTag.textContent = "STATE A";
    return;
  }

  emptyBanner?.classList.add("hidden");
  const isDemo = Boolean(building.isDemo);
  if (activeLabel) {
    activeLabel.textContent = isDemo ? `${building.buildingName} (DEMO DATA)` : building.buildingName;
  }
  if (sidebarBuilding) sidebarBuilding.textContent = `Building: ${building.buildingName}`;
  if (sidebarCount) sidebarCount.textContent = `${totalReadings} reading(s)`;

  if (isDemo) {
    demoBanner?.classList.remove("hidden");
    if (modeText) modeText.textContent = "DEMO DATA";
    if (modeDot) modeDot.className = "w-1.5 h-1.5 rounded-full bg-sky-500";
    if (modeBadge) {
      modeBadge.className =
        "hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-sky-50 dark:bg-sky-950/50 text-sky-700 dark:text-sky-300 border border-sky-200 dark:border-sky-800 text-[11px] font-mono font-bold shrink-0";
    }
    if (sidebarDot) sidebarDot.className = "w-2 h-2 rounded-full bg-sky-400";
    if (sidebarStatus) sidebarStatus.textContent = "Demo Dataset Active";
    if (sidebarTag) sidebarTag.textContent = "DEMO DATA";
  } else {
    demoBanner?.classList.add("hidden");
    if (modeText) modeText.textContent = "UPLOADED DATA";
    if (modeDot) modeDot.className = "w-1.5 h-1.5 rounded-full bg-teal-500 beacon-pulse";
    if (modeBadge) {
      modeBadge.className =
        "hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-teal-50 dark:bg-teal-950/50 text-teal-700 dark:text-teal-300 border border-teal-200 dark:border-teal-800 text-[11px] font-mono font-bold shrink-0";
    }
    if (sidebarDot) sidebarDot.className = "w-2 h-2 rounded-full bg-teal-400 beacon-pulse";
    if (sidebarStatus) sidebarStatus.textContent = "Firestore Dataset Active";
    if (sidebarTag) sidebarTag.textContent = "USER DATA";
  }
}

function renderBuildingDropdown() {
  const list = document.getElementById("building-dropdown-list");
  if (!list) return;

  if (!buildingsCache.length) {
    list.innerHTML =
      '<div class="px-3 py-3 text-xs font-mono text-slate-400">No buildings found. Load Demo Data or upload a CSV.</div>';
    return;
  }

  list.innerHTML = "";
  buildingsCache.forEach((b) => {
    const btn = document.createElement("button");
    const isSelected = b.buildingId === AppState.selectedBuildingId;
    btn.className =
      "w-full text-left px-3 py-2.5 text-xs hover:bg-slate-50 dark:hover:bg-slate-800 flex items-center justify-between text-slate-800 dark:text-slate-100";
    btn.innerHTML = `
      <div class="min-w-0 pr-2">
        <div class="font-semibold truncate flex items-center gap-1.5">
          <span>${escapeHtml(b.buildingName)}</span>
          ${b.isDemo ? '<span class="px-1.5 py-0.5 rounded bg-sky-100 dark:bg-sky-950 text-sky-700 dark:text-sky-300 text-[9px] font-mono font-bold">DEMO DATA</span>' : ""}
        </div>
        <div class="text-[10px] text-slate-400 font-mono truncate">${escapeHtml(b.buildingType)} &bull; ${escapeHtml(b.location)}</div>
      </div>
      ${isSelected ? '<span class="material-symbols-outlined text-teal-600 text-[18px] shrink-0">check</span>' : ""}
    `;
    btn.addEventListener("click", async () => {
      toggleDropdown("facility-dropdown-menu");
      await selectBuilding(b.buildingId);
    });
    list.appendChild(btn);
  });
}

function renderEmptyDashboard() {
  latestBundle = null;
  setDataModeUi("empty", null, 0);

  document.getElementById("kpi-total-val").textContent = "0.00";
  document.getElementById("kpi-total-meta").textContent = "Unavailable — no readings";
  document.getElementById("kpi-avg-val").textContent = "0.00";
  document.getElementById("kpi-avg-meta").textContent = "Unavailable — no readings";
  document.getElementById("kpi-peak-val").textContent = "0.00";
  document.getElementById("kpi-peak-meta").textContent = "Unavailable — no readings";
  document.getElementById("kpi-anomalies-val").textContent = "0";
  document.getElementById("kpi-anomalies-meta").textContent = "Run anomaly detection after loading data";
  document.getElementById("overview-chart-subtitle").textContent = "Waiting for building dataset";

  renderEmptyChart("chart-overview-historical", "show_chart", "No historical consumption data to display.");
  renderEmptyChart("chart-overview-daily", "bar_chart", "Daily chart unavailable until data is loaded.");
  renderEmptyChart("chart-overview-hourly", "schedule", "Hourly chart unavailable until data is loaded.");
  renderEmptyChart("chart-twin-daily", "bar_chart", "Digital twin daily profile unavailable.");
  renderEmptyChart("chart-twin-hourly", "schedule", "Digital twin hourly profile unavailable.");
  renderEmptyChart("chart-forecast-main", "trending_up", "No forecast generated yet.");
  renderEmptyChart("chart-anomaly-main", "warning", "No anomaly analysis available yet.");

  document.getElementById("twin-building-name").textContent = "No Building Loaded";
  document.getElementById("twin-building-meta").textContent = "Select a building or upload CSV readings to compute the digital twin state.";
  document.getElementById("twin-type").textContent = "--";
  document.getElementById("twin-location").textContent = "--";
  document.getElementById("twin-peak-hour").textContent = "--";
  document.getElementById("twin-trend").textContent = "--";

  document.getElementById("overview-recommendations-list").innerHTML =
    '<div class="text-xs font-mono text-slate-400 py-4 text-center">No recommendations generated yet. Load a building dataset to run analysis.</div>';
  document.getElementById("recommendations-panel-grid").innerHTML =
    '<div class="md:col-span-2 text-center font-mono text-slate-400 py-6">No recommendations available yet.</div>';
  document.getElementById("anomaly-list-container").innerHTML =
    '<div class="md:col-span-3 text-center font-mono text-slate-400 py-4">No anomaly records found.</div>';
  document.getElementById("model-metrics-container").innerHTML =
    'No model evaluation metrics recorded yet. Run forecasting to compute MAE and RMSE.';
  document.getElementById("readings-table-body").innerHTML =
    '<tr><td colspan="4" class="py-6 text-center text-slate-400">No readings available for the current selection.</td></tr>';
  document.getElementById("readings-pagination-label").textContent = "0 records loaded";
}

function renderRecommendations(recommendations) {
  const overviewList = document.getElementById("overview-recommendations-list");
  const fullGrid = document.getElementById("recommendations-panel-grid");

  if (!recommendations || recommendations.length === 0) {
    if (overviewList) {
      overviewList.innerHTML =
        '<div class="text-xs font-mono text-slate-400 py-4 text-center">No recommendations generated yet. Click "Generate Recommendations" in the Optimization tab.</div>';
    }
    if (fullGrid) {
      fullGrid.innerHTML =
        '<div class="md:col-span-2 text-center font-mono text-slate-400 py-6">No recommendations available yet. Click Generate Recommendations above.</div>';
    }
    return;
  }

  if (overviewList) {
    overviewList.className = "mt-4 grid grid-cols-1 md:grid-cols-2 gap-3";
    overviewList.innerHTML = recommendations
      .slice(0, 4)
      .map(
        (rec) => `
      <div class="p-3.5 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200/80 dark:border-slate-700 text-left">
        <div class="flex items-center justify-between gap-2">
          <span class="font-bold text-xs text-slate-900 dark:text-white">${escapeHtml(rec.title)}</span>
          <span class="px-2 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-700 dark:text-teal-300 text-[10px] font-mono uppercase">${escapeHtml(rec.recommendationType)}</span>
        </div>
        <p class="text-xs text-slate-600 dark:text-slate-300 mt-1">${escapeHtml(rec.description)}</p>
        <p class="text-[11px] font-mono text-emerald-700 dark:text-emerald-400 mt-2">${escapeHtml(rec.estimatedImpact)}</p>
      </div>
    `
      )
      .join("");
  }

  if (fullGrid) {
    fullGrid.innerHTML = recommendations
      .map(
        (rec) => `
      <div class="p-5 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 flex flex-col justify-between gap-3">
        <div class="space-y-2">
          <div class="flex items-center justify-between gap-2">
            <span class="text-xs font-mono uppercase text-teal-600 dark:text-teal-400 font-bold">${escapeHtml(rec.recommendationType)}</span>
          </div>
          <h4 class="font-bold text-sm text-slate-900 dark:text-white">${escapeHtml(rec.title)}</h4>
          <p class="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">${escapeHtml(rec.description)}</p>
          ${rec.supportingObservation ? `<div class="p-2.5 rounded bg-white dark:bg-slate-900/60 border border-slate-200/70 dark:border-slate-700 text-[11px] font-mono text-slate-600 dark:text-slate-300"><strong>Observation:</strong> ${escapeHtml(rec.supportingObservation)}</div>` : ""}
          ${rec.suggestedAction ? `<div class="text-xs text-slate-700 dark:text-slate-200"><strong>Suggested Action:</strong> ${escapeHtml(rec.suggestedAction)}</div>` : ""}
        </div>
        <div class="pt-3 border-t border-slate-200 dark:border-slate-700 text-[11px] font-mono text-emerald-700 dark:text-emerald-400">
          ${escapeHtml(rec.estimatedImpact)}
        </div>
      </div>
    `
      )
      .join("");
  }
}

function renderAnomalies(anomalies) {
  const badge = document.getElementById("sidebar-anomaly-count");
  const container = document.getElementById("anomaly-list-container");
  const count = anomalies ? anomalies.length : 0;

  if (badge) {
    badge.textContent = String(count);
    badge.classList.toggle("hidden", count === 0);
  }

  document.getElementById("kpi-anomalies-val").textContent = String(count);
  document.getElementById("kpi-anomalies-meta").textContent =
    count > 0
      ? `${anomalies.filter((a) => a.severity === "high").length} high-severity flag(s)`
      : "No unusual patterns flagged";

  if (!container) return;
  if (!anomalies || anomalies.length === 0) {
    container.innerHTML =
      '<div class="md:col-span-3 text-center font-mono text-slate-400 py-4">No anomalies flagged for this building yet.</div>';
    return;
  }

  const badgeColors = {
    high: "bg-red-100 dark:bg-red-950 text-red-700 dark:text-red-300",
    medium: "bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-300",
    low: "bg-sky-100 dark:bg-sky-950 text-sky-700 dark:text-sky-300"
  };

  container.innerHTML = anomalies
    .map(
      (a) => `
    <div class="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 space-y-2">
      <div class="flex items-center justify-between font-mono">
        <span class="px-2 py-0.5 rounded text-[10px] font-bold uppercase ${badgeColors[a.severity] || badgeColors.medium}">${escapeHtml(a.severity)} severity</span>
        <span class="text-[11px] text-slate-400">Score: ${Number(a.anomalyScore).toFixed(3)}</span>
      </div>
      <div class="font-mono text-sm font-bold text-slate-900 dark:text-white">${Number(a.observedConsumption).toFixed(2)} kWh</div>
      <div class="font-mono text-[11px] text-slate-500 dark:text-slate-400">${escapeHtml(a.timestamp)}</div>
      <p class="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">${escapeHtml(a.explanation)}</p>
    </div>
  `
    )
    .join("");
}

function renderModelMetrics(metrics) {
  const container = document.getElementById("model-metrics-container");
  if (!container) return;

  if (!metrics || metrics.length === 0) {
    container.className = "text-xs font-mono text-slate-400 py-6 text-center";
    container.textContent =
      "No model evaluation metrics recorded yet. Run forecasting to compute chronological MAE and RMSE.";
    return;
  }

  const latest = metrics[0];
  container.className = "space-y-6";
  container.innerHTML = `
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 font-mono text-xs">
      <div class="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
        <div class="text-slate-400 uppercase text-[10px] font-bold">Model MAE</div>
        <div class="text-2xl font-bold text-teal-600 dark:text-teal-400 mt-1">${Number(latest.mae).toFixed(2)} kWh</div>
        <div class="text-[11px] text-slate-500 mt-1">${escapeHtml(latest.modelName)}</div>
      </div>
      <div class="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
        <div class="text-slate-400 uppercase text-[10px] font-bold">Model RMSE</div>
        <div class="text-2xl font-bold text-teal-600 dark:text-teal-400 mt-1">${Number(latest.rmse).toFixed(2)} kWh</div>
        <div class="text-[11px] text-slate-500 mt-1">Chronological test split (${latest.testCount ?? "--"} pts)</div>
      </div>
      <div class="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
        <div class="text-slate-400 uppercase text-[10px] font-bold">Baseline MAE</div>
        <div class="text-2xl font-bold text-slate-700 dark:text-slate-200 mt-1">${latest.baselineMae != null ? Number(latest.baselineMae).toFixed(2) + " kWh" : "--"}</div>
        <div class="text-[11px] text-slate-500 mt-1">${escapeHtml(latest.baselineModel || "Persistence Baseline")}</div>
      </div>
      <div class="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
        <div class="text-slate-400 uppercase text-[10px] font-bold">Baseline RMSE</div>
        <div class="text-2xl font-bold text-slate-700 dark:text-slate-200 mt-1">${latest.baselineRmse != null ? Number(latest.baselineRmse).toFixed(2) + " kWh" : "--"}</div>
        <div class="text-[11px] text-slate-500 mt-1">Train count: ${latest.trainCount ?? "--"}</div>
      </div>
    </div>
    <div class="text-[11px] font-mono text-slate-400">Last evaluated: ${escapeHtml(latest.evaluationDate)}</div>
  `;
}

function renderDashboardBundle(bundle) {
  latestBundle = bundle;
  const b = bundle.building;
  const s = bundle.summary;
  const unit = s.unit || "kWh";

  setDataModeUi(b.isDemo ? "demo" : "uploaded", b, bundle.totalStoredReadings || s.readingCount);

  document.getElementById("kpi-total-val").textContent = Number(s.totalConsumption || 0).toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  });
  document.getElementById("kpi-total-unit").textContent = unit;
  document.getElementById("kpi-total-meta").textContent =
    s.readingCount > 0 ? `${s.readingCount} reading(s) in selected window` : "No readings in selected date range";

  document.getElementById("kpi-avg-val").textContent = Number(s.averageConsumption || 0).toFixed(2);
  document.getElementById("kpi-avg-unit").textContent = unit;
  document.getElementById("kpi-avg-meta").textContent =
    s.readingCount > 0 ? `Min: ${Number(s.minConsumption || 0).toFixed(2)} ${unit}` : "Unavailable";

  document.getElementById("kpi-peak-val").textContent = Number(s.peakConsumption || 0).toFixed(2);
  document.getElementById("kpi-peak-unit").textContent = unit;
  document.getElementById("kpi-peak-meta").textContent =
    s.peakTimestamp ? `Peak at ${String(s.peakTimestamp).slice(0, 16).replace("T", " ")} UTC` : "Unavailable";

  document.getElementById("overview-chart-subtitle").textContent = b.isDemo
    ? `DEMO DATA • ${b.buildingName} • ${s.readingCount} interval(s)`
    : `${b.buildingName} • ${s.readingCount} interval(s)`;

  // Digital Twin panel fields
  document.getElementById("twin-building-name").textContent = b.isDemo
    ? `${b.buildingName} (DEMO DATA)`
    : b.buildingName;
  document.getElementById("twin-building-meta").textContent = b.description || `${b.buildingType} • ${b.location}`;
  document.getElementById("twin-type").textContent = b.buildingType || "--";
  document.getElementById("twin-location").textContent = b.location || "--";
  document.getElementById("twin-peak-hour").textContent = s.peakHour || "--";
  const trendPct = s.trendPercentChange != null ? ` (${s.trendPercentChange > 0 ? "+" : ""}${s.trendPercentChange}%)` : "";
  document.getElementById("twin-trend").textContent = s.trendDirection ? `${s.trendDirection}${trendPct}` : "--";

  // Plotly charts
  renderHistoricalChart("chart-overview-historical", bundle.timeSeries, unit);
  renderDailyChart("chart-overview-daily", bundle.dailyPattern, unit);
  renderHourlyChart("chart-overview-hourly", bundle.hourlyPattern, unit);
  renderDailyChart("chart-twin-daily", bundle.dailyPattern, unit);
  renderHourlyChart("chart-twin-hourly", bundle.hourlyPattern, unit);
  renderForecastChart("chart-forecast-main", bundle.timeSeries, bundle.forecasts, unit);
  renderAnomalyChart("chart-anomaly-main", bundle.timeSeries, bundle.anomalies, unit);

  renderAnomalies(bundle.anomalies);
  renderRecommendations(bundle.recommendations);
  renderModelMetrics(bundle.metrics);
}

async function loadPaginatedReadings(buildingId) {
  const tbody = document.getElementById("readings-table-body");
  const label = document.getElementById("readings-pagination-label");
  const prevBtn = document.getElementById("readings-prev-btn");
  const nextBtn = document.getElementById("readings-next-btn");

  const start = document.getElementById("date-filter-start")?.value || "";
  const end = document.getElementById("date-filter-end")?.value || "";

  try {
    const res = await ApiClient.getReadings(buildingId, {
      range: start || end ? "" : AppState.dateRange,
      start,
      end,
      limit: READINGS_PAGE_SIZE,
      offset: readingsOffset
    });

    const rows = res.readings || [];
    const total = res.totalCount || 0;
    if (label) label.textContent = `Showing ${rows.length} of ${total} record(s) (offset ${readingsOffset})`;
    if (prevBtn) prevBtn.disabled = readingsOffset <= 0;
    if (nextBtn) nextBtn.disabled = readingsOffset + READINGS_PAGE_SIZE >= total;

    if (!tbody) return;
    if (rows.length === 0) {
      tbody.innerHTML = '<tr><td colspan="4" class="py-6 text-center text-slate-400">No readings in this range.</td></tr>';
      return;
    }

    tbody.innerHTML = rows
      .map(
        (r) => `
      <tr class="hover:bg-slate-50 dark:hover:bg-slate-800/50">
        <td class="py-2.5 px-4">${escapeHtml(r.timestamp)}</td>
        <td class="py-2.5 px-4 text-right font-bold">${Number(r.electricityConsumption).toFixed(2)}</td>
        <td class="py-2.5 px-4 text-slate-400">${escapeHtml(r.unit || "kWh")}</td>
        <td class="py-2.5 px-4 text-slate-500">${escapeHtml(r.source || "firestore")}</td>
      </tr>
    `
      )
      .join("");
  } catch (err) {
    showToast("Readings Error", err.message, "error");
  }
}

async function selectBuilding(buildingId) {
  if (!buildingId) {
    renderEmptyDashboard();
    return;
  }
  AppState.selectedBuildingId = buildingId;
  readingsOffset = 0;
  renderBuildingDropdown();

  const start = document.getElementById("date-filter-start")?.value || "";
  const end = document.getElementById("date-filter-end")?.value || "";

  try {
    let bundle = await ApiClient.getDashboardBundle(buildingId, {
      range: start || end ? "" : AppState.dateRange,
      start,
      end
    });

    // If relative window (e.g., 7D) has no rows on an older uploaded CSV, switch to ALL automatically
    if (!bundle.hasData && bundle.totalStoredReadings > 0 && !start && !end && AppState.dateRange !== "ALL") {
      setActiveRangeButton("ALL");
      bundle = await ApiClient.getDashboardBundle(buildingId, { range: "ALL" });
    }

    renderDashboardBundle(bundle);
    await loadPaginatedReadings(buildingId);
  } catch (err) {
    showToast("Dashboard Load Error", err.message, "error");
  }
}

function setActiveRangeButton(range) {
  AppState.dateRange = range;
  document.querySelectorAll(".time-range-btn").forEach((btn) => {
    if (btn.getAttribute("data-range") === range) {
      btn.className =
        "time-range-btn px-2.5 py-1 rounded font-medium transition-all bg-white dark:bg-slate-700 text-teal-700 dark:text-teal-300 shadow-xs";
    } else {
      btn.className =
        "time-range-btn px-2.5 py-1 rounded font-medium transition-all text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white";
    }
  });
}

async function handleLoadDemoData() {
  const btns = [
    document.getElementById("header-load-demo-btn"),
    document.getElementById("empty-load-demo-btn")
  ].filter(Boolean);
  btns.forEach((b) => (b.disabled = true));

  try {
    const res = await ApiClient.loadDemoBuilding();
    const demoBuilding = res.building;
    const listRes = await ApiClient.listBuildings(true);
    buildingsCache = listRes.buildings || [];
    renderBuildingDropdown();

    setActiveRangeButton("7D");
    await selectBuilding(demoBuilding.buildingId);

    // Ensure forecast, anomalies, and recommendations exist on demo building
    if (!latestBundle?.forecasts?.length) {
      await ApiClient.runForecast(demoBuilding.buildingId, 24);
    }
    if (!latestBundle?.anomalies?.length) {
      await ApiClient.runAnomalyDetection(demoBuilding.buildingId);
    }
    if (!latestBundle?.recommendations?.length) {
      await ApiClient.runRecommendations(demoBuilding.buildingId);
    }
    await selectBuilding(demoBuilding.buildingId);

    showToast("Demo Data Loaded", "Loaded GridSense Demo Building (DEMO DATA) from Firestore.", "success");
  } catch (err) {
    showToast("Demo Load Failed", err.message, "error");
  } finally {
    btns.forEach((b) => (b.disabled = false));
  }
}

async function runForecastAction() {
  if (!AppState.selectedBuildingId) {
    showToast("No Building Selected", "Load Demo Data or upload a CSV first.", "warning");
    return;
  }
  const btn = document.getElementById("run-forecast-btn");
  const statusBox = document.getElementById("forecast-status-message");
  btn.disabled = true;

  try {
    const res = await ApiClient.runForecast(AppState.selectedBuildingId, 24);
    if (!res.sufficientData) {
      statusBox.textContent = res.message;
      statusBox.classList.remove("hidden");
      showToast("Insufficient Data", res.message, "warning");
    } else {
      statusBox.classList.add("hidden");
      showToast("Forecast Complete", res.message, "success");
      await selectBuilding(AppState.selectedBuildingId);
    }
  } catch (err) {
    showToast("Forecast Error", err.message, "error");
  } finally {
    btn.disabled = false;
  }
}

async function runAnomaliesAction() {
  if (!AppState.selectedBuildingId) {
    showToast("No Building Selected", "Load Demo Data or upload a CSV first.", "warning");
    return;
  }
  const btn = document.getElementById("run-anomalies-btn");
  btn.disabled = true;
  try {
    const res = await ApiClient.runAnomalyDetection(AppState.selectedBuildingId);
    if (!res.sufficientData) {
      showToast("Insufficient Data", res.message, "warning");
    } else {
      showToast("Anomaly Detection Complete", res.message, "success");
      await selectBuilding(AppState.selectedBuildingId);
    }
  } catch (err) {
    showToast("Anomaly Detection Error", err.message, "error");
  } finally {
    btn.disabled = false;
  }
}

async function runRecommendationsAction() {
  if (!AppState.selectedBuildingId) {
    showToast("No Building Selected", "Load Demo Data or upload a CSV first.", "warning");
    return;
  }
  const btn = document.getElementById("run-recommendations-btn");
  btn.disabled = true;
  try {
    const res = await ApiClient.runRecommendations(AppState.selectedBuildingId);
    showToast(
      "Recommendations Generated",
      `Generated ${res.count || 0} rule-based recommendation(s).`,
      "success"
    );
    await selectBuilding(AppState.selectedBuildingId);
  } catch (err) {
    showToast("Optimization Error", err.message, "error");
  } finally {
    btn.disabled = false;
  }
}

async function initializeAuthenticatedDashboard(user) {
  const apiInput = document.getElementById("api-base-url-input");
  if (apiInput) apiInput.value = getApiBaseUrl();

  try {
    await ApiClient.syncUser();
    const listRes = await ApiClient.listBuildings(true);
    buildingsCache = listRes.buildings || [];
    renderBuildingDropdown();

    // If user owns uploaded buildings, auto-select the most recent one;
    // otherwise start cleanly in State A (No Data) with Demo & Upload options ready.
    const userOwned = buildingsCache.filter((b) => !b.isDemo);
    if (userOwned.length > 0) {
      await selectBuilding(userOwned[0].buildingId);
    } else {
      renderEmptyDashboard();
    }
    showToast("Signed In", `Welcome, ${user.displayName || user.email}`, "success");
  } catch (err) {
    renderEmptyDashboard();
    showToast("Backend Notice", err.message, "warning");
  }
}

function bindDashboardEvents() {
  initTheme();
  initOutsideClickHandlers();

  document.querySelectorAll("#app-sidebar nav .nav-item").forEach((link) => {
    link.addEventListener("click", (e) => {
      e.preventDefault();
      switchView(link.getAttribute("data-view"));
    });
  });

  document.querySelectorAll("[data-nav-target]").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.getAttribute("data-nav-target")));
  });

  document.getElementById("mobile-nav-open-btn")?.addEventListener("click", toggleMobileNav);
  document.getElementById("mobile-nav-close-btn")?.addEventListener("click", toggleMobileNav);
  document.getElementById("mobile-nav-backdrop")?.addEventListener("click", toggleMobileNav);

  const handleThemeSwitch = () => {
    toggleTheme();
    if (latestBundle) {
      renderDashboardBundle(latestBundle);
    }
  };
  document.getElementById("theme-toggle-btn")?.addEventListener("click", handleThemeSwitch);
  document.getElementById("mobile-theme-toggle-btn")?.addEventListener("click", handleThemeSwitch);

  document.getElementById("facility-selector-btn")?.addEventListener("click", () =>
    toggleDropdown("facility-dropdown-menu")
  );
  document.getElementById("profile-menu-btn")?.addEventListener("click", () =>
    toggleDropdown("profile-menu")
  );

  document.getElementById("profile-settings-link")?.addEventListener("click", () => {
    toggleDropdown("profile-menu");
    switchView("settings");
  });

  ["sidebar-upload-btn", "header-upload-csv-btn", "empty-upload-csv-btn"].forEach((id) => {
    document.getElementById(id)?.addEventListener("click", () => switchView("energy-data"));
  });

  ["sidebar-logout-btn", "profile-logout-btn", "mobile-logout-btn", "settings-logout-btn"].forEach((id) => {
    document.getElementById(id)?.addEventListener("click", handleLogout);
  });

  document.getElementById("header-load-demo-btn")?.addEventListener("click", handleLoadDemoData);
  document.getElementById("empty-load-demo-btn")?.addEventListener("click", handleLoadDemoData);

  document.getElementById("refresh-dashboard-btn")?.addEventListener("click", async () => {
    const icon = document.getElementById("refresh-icon");
    if (icon) {
      icon.classList.add("spinning");
      setTimeout(() => icon.classList.remove("spinning"), 600);
    }
    if (AppState.selectedBuildingId) {
      await selectBuilding(AppState.selectedBuildingId);
      showToast("Refreshed", "Reloaded building telemetry and analytics from Firestore.", "success");
    } else {
      const listRes = await ApiClient.listBuildings(true);
      buildingsCache = listRes.buildings || [];
      renderBuildingDropdown();
    }
  });

  document.getElementById("twin-refresh-btn")?.addEventListener("click", async () => {
    if (AppState.selectedBuildingId) {
      await selectBuilding(AppState.selectedBuildingId);
      showToast("Digital Twin Updated", "Recomputed digital twin behavior from stored readings.", "success");
    }
  });

  document.querySelectorAll(".time-range-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const range = btn.getAttribute("data-range");
      document.getElementById("date-filter-start").value = "";
      document.getElementById("date-filter-end").value = "";
      setActiveRangeButton(range);
      if (AppState.selectedBuildingId) {
        await selectBuilding(AppState.selectedBuildingId);
      }
    });
  });

  document.getElementById("apply-date-range-btn")?.addEventListener("click", async () => {
    if (AppState.selectedBuildingId) {
      await selectBuilding(AppState.selectedBuildingId);
    }
  });

  document.getElementById("readings-prev-btn")?.addEventListener("click", async () => {
    readingsOffset = Math.max(0, readingsOffset - READINGS_PAGE_SIZE);
    if (AppState.selectedBuildingId) await loadPaginatedReadings(AppState.selectedBuildingId);
  });

  document.getElementById("readings-next-btn")?.addEventListener("click", async () => {
    readingsOffset += READINGS_PAGE_SIZE;
    if (AppState.selectedBuildingId) await loadPaginatedReadings(AppState.selectedBuildingId);
  });

  document.getElementById("run-forecast-btn")?.addEventListener("click", runForecastAction);
  document.getElementById("run-anomalies-btn")?.addEventListener("click", runAnomaliesAction);
  document.getElementById("run-recommendations-btn")?.addEventListener("click", runRecommendationsAction);

  document.getElementById("save-api-url-btn")?.addEventListener("click", () => {
    const val = (document.getElementById("api-base-url-input")?.value || "").trim();
    if (/^https?:\/\/(localhost|127\.0\.0\.1):5500\/?$/i.test(val)) {
      showToast(
        "Invalid Backend Port",
        "Port 5500 is the Go Live frontend server. Use http://localhost:8000 for FastAPI.",
        "warning"
      );
      return;
    }
    const saved = setApiBaseUrl(val);
    showToast("API URL Saved", `Backend URL set to ${saved}`, "success");
  });

  document.getElementById("reset-api-url-btn")?.addEventListener("click", () => {
    const resetUrl = setApiBaseUrl("http://localhost:8000");
    const input = document.getElementById("api-base-url-input");
    if (input) input.value = resetUrl;
    showToast("API URL Reset", `Backend URL restored to ${resetUrl}`, "info");
  });

  initCsvUploadHandlers(async (newBuilding) => {
    const listRes = await ApiClient.listBuildings(true);
    buildingsCache = listRes.buildings || [];
    setActiveRangeButton("ALL");
    await selectBuilding(newBuilding.buildingId);

    // Run ML pipeline on newly uploaded dataset
    try {
      await ApiClient.runForecast(newBuilding.buildingId, 24);
    } catch (_) {}
    try {
      await ApiClient.runAnomalyDetection(newBuilding.buildingId);
    } catch (_) {}
    try {
      await ApiClient.runRecommendations(newBuilding.buildingId);
    } catch (_) {}

    await selectBuilding(newBuilding.buildingId);
    switchView("overview");
  });
}

bindDashboardEvents();
initDashboardAuthGuard(initializeAuthenticatedDashboard);
