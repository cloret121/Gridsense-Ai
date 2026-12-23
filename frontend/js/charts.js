// GridSense AI - Interactive Plotly.js Visualization Suite

function isDarkMode() {
  return document.documentElement.classList.contains("dark");
}

function baseLayout(title, yTitle) {
  const dark = isDarkMode();
  return {
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    margin: { t: 24, r: 20, b: 48, l: 56 },
    font: {
      family: "JetBrains Mono, monospace",
      size: 11,
      color: dark ? "#cbd5e1" : "#475569"
    },
    xaxis: {
      gridcolor: dark ? "rgba(51,65,85,0.4)" : "rgba(226,232,240,0.8)",
      zeroline: false
    },
    yaxis: {
      title: yTitle || "kWh",
      gridcolor: dark ? "rgba(51,65,85,0.4)" : "rgba(226,232,240,0.8)",
      zeroline: false
    },
    hovermode: "x unified",
    legend: { orientation: "h", y: 1.12, x: 0 }
  };
}

const PLOT_CONFIG = {
  responsive: true,
  displaylogo: false,
  modeBarButtonsToRemove: ["lasso2d", "select2d"]
};

export function renderEmptyChart(containerId, icon, message) {
  const el = document.getElementById(containerId);
  if (!el) return;
  if (window.Plotly && el.data) {
    window.Plotly.purge(el);
  }
  el.className =
    "plotly-chart-box h-72 flex items-center justify-center rounded-lg bg-slate-50 dark:bg-slate-800/40 border border-dashed border-slate-200 dark:border-slate-700";
  el.innerHTML = `
    <div class="text-center p-6 space-y-2">
      <span class="material-symbols-outlined text-slate-400 text-[30px]">${icon}</span>
      <div class="text-xs font-mono text-slate-500 dark:text-slate-400">${message}</div>
    </div>
  `;
}

function prepareChartContainer(containerId, heightClass = "h-80") {
  const el = document.getElementById(containerId);
  if (!el) return null;
  el.className = `plotly-chart-box ${heightClass}`;
  el.innerHTML = "";
  return el;
}

export function renderHistoricalChart(containerId, timeSeries, unit = "kWh") {
  if (!window.Plotly || !timeSeries || timeSeries.length === 0) {
    renderEmptyChart(containerId, "show_chart", "No historical consumption data to display.");
    return;
  }
  const el = prepareChartContainer(containerId, "h-80");
  if (!el) return;

  const trace = {
    x: timeSeries.map((p) => p.timestamp),
    y: timeSeries.map((p) => p.consumption),
    type: "scatter",
    mode: "lines",
    name: `Consumption (${unit})`,
    line: { color: "#0D9488", width: 2.2 },
    fill: "tozeroy",
    fillcolor: "rgba(13, 148, 136, 0.14)"
  };

  window.Plotly.newPlot(el, [trace], baseLayout("", unit), PLOT_CONFIG);
}

export function renderDailyChart(containerId, dailyPattern, unit = "kWh") {
  if (!window.Plotly || !dailyPattern || dailyPattern.length === 0) {
    renderEmptyChart(containerId, "bar_chart", "Daily chart unavailable until data is loaded.");
    return;
  }
  const el = prepareChartContainer(containerId, "h-72");
  if (!el) return;

  const trace = {
    x: dailyPattern.map((d) => d.date),
    y: dailyPattern.map((d) => d.totalConsumption),
    type: "bar",
    name: `Daily Total (${unit})`,
    marker: { color: "#0284C7", borderRadius: 3 }
  };

  window.Plotly.newPlot(el, [trace], baseLayout("", `Daily ${unit}`), PLOT_CONFIG);
}

export function renderHourlyChart(containerId, hourlyPattern, unit = "kWh") {
  if (!window.Plotly || !hourlyPattern || hourlyPattern.length === 0) {
    renderEmptyChart(containerId, "schedule", "Hourly chart unavailable until data is loaded.");
    return;
  }
  const el = prepareChartContainer(containerId, "h-72");
  if (!el) return;

  const avgTrace = {
    x: hourlyPattern.map((h) => h.hourLabel),
    y: hourlyPattern.map((h) => h.averageConsumption),
    type: "scatter",
    mode: "lines+markers",
    name: `Hourly Mean (${unit})`,
    line: { color: "#0D9488", width: 2.5 },
    marker: { size: 5 }
  };

  const peakTrace = {
    x: hourlyPattern.map((h) => h.hourLabel),
    y: hourlyPattern.map((h) => h.peakConsumption),
    type: "scatter",
    mode: "lines",
    name: `Hourly Peak (${unit})`,
    line: { color: "#F59E0B", width: 1.5, dash: "dot" }
  };

  window.Plotly.newPlot(el, [avgTrace, peakTrace], baseLayout("", unit), PLOT_CONFIG);
}

export function renderForecastChart(containerId, timeSeries, forecasts, unit = "kWh") {
  if (!window.Plotly || !forecasts || forecasts.length === 0) {
    renderEmptyChart(containerId, "trending_up", "No forecast generated yet. Click Generate Forecast.");
    return;
  }
  const el = prepareChartContainer(containerId, "h-80");
  if (!el) return;

  const tail = (timeSeries || []).slice(-72);
  const traces = [];

  if (tail.length > 0) {
    traces.push({
      x: tail.map((p) => p.timestamp),
      y: tail.map((p) => p.consumption),
      type: "scatter",
      mode: "lines",
      name: `Recent Historical (${unit})`,
      line: { color: "#0D9488", width: 2 }
    });
  }

  const fcX = forecasts.map((f) => f.timestamp);
  const fcY = forecasts.map((f) => f.predictedConsumption);
  if (tail.length > 0) {
    fcX.unshift(tail[tail.length - 1].timestamp);
    fcY.unshift(tail[tail.length - 1].consumption);
  }

  traces.push({
    x: fcX,
    y: fcY,
    type: "scatter",
    mode: "lines+markers",
    name: `Predicted Demand (${unit})`,
    line: { color: "#0284C7", width: 2.5, dash: "dash" },
    marker: { size: 5 }
  });

  window.Plotly.newPlot(el, traces, baseLayout("", unit), PLOT_CONFIG);
}

export function renderAnomalyChart(containerId, timeSeries, anomalies, unit = "kWh") {
  if (!window.Plotly || !timeSeries || timeSeries.length === 0) {
    renderEmptyChart(containerId, "warning", "No anomaly analysis available yet.");
    return;
  }
  const el = prepareChartContainer(containerId, "h-80");
  if (!el) return;

  const baseTrace = {
    x: timeSeries.map((p) => p.timestamp),
    y: timeSeries.map((p) => p.consumption),
    type: "scatter",
    mode: "lines",
    name: `Observed (${unit})`,
    line: { color: "#0D9488", width: 2 }
  };

  const traces = [baseTrace];

  if (anomalies && anomalies.length > 0) {
    const colorMap = { high: "#EF4444", medium: "#F59E0B", low: "#0284C7" };
    traces.push({
      x: anomalies.map((a) => a.timestamp),
      y: anomalies.map((a) => a.observedConsumption),
      text: anomalies.map((a) => `[${String(a.severity).toUpperCase()}] ${a.explanation}`),
      hoverinfo: "text+x+y",
      type: "scatter",
      mode: "markers",
      name: "Flagged Anomalies",
      marker: {
        size: 10,
        color: anomalies.map((a) => colorMap[a.severity] || "#EF4444"),
        line: { color: "#ffffff", width: 1.5 }
      }
    });
  }

  const layout = baseLayout("", unit);
  layout.hovermode = "closest";
  window.Plotly.newPlot(el, traces, layout, PLOT_CONFIG);
}
