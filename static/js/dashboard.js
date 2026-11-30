/**
 * Aegis SOC - Dashboard Chart.js & Metrics Controller
 * Fully theme-adaptive: live updates on dark/light mode toggle
 */

let eventsTimeChart = null;
let severityChart = null;
let categoriesChart = null;
let loginActivityChart = null;

function getChartColors(theme) {
  const isLight = theme === "light";
  return {
    gridColor: isLight ? "rgba(226, 232, 240, 0.85)" : "rgba(51, 65, 85, 0.4)",
    tickColor: isLight ? "#475569" : "#94a3b8",
    legendColor: isLight ? "#1e293b" : "#cbd5e1",
    doughnutBorder: isLight ? "#ffffff" : "#1e293b",
  };
}

function getActiveTheme() {
  return document.documentElement.getAttribute("data-theme") || "dark";
}

function applyThemeToChart(chart, theme) {
  if (!chart) return;
  const colors = getChartColors(theme);

  // Update Scales if present
  if (chart.options.scales) {
    if (chart.options.scales.x) {
      if (chart.options.scales.x.grid) chart.options.scales.x.grid.color = colors.gridColor;
      if (chart.options.scales.x.ticks) chart.options.scales.x.ticks.color = colors.tickColor;
    }
    if (chart.options.scales.y) {
      if (chart.options.scales.y.grid) chart.options.scales.y.grid.color = colors.gridColor;
      if (chart.options.scales.y.ticks) chart.options.scales.y.ticks.color = colors.tickColor;
    }
  }

  // Update Legend
  if (chart.options.plugins && chart.options.plugins.legend && chart.options.plugins.legend.labels) {
    chart.options.plugins.legend.labels.color = colors.legendColor;
  }

  // Update doughnut/pie dataset border colors
  if (chart.config.type === "doughnut" || chart.config.type === "pie") {
    chart.data.datasets.forEach((ds) => {
      ds.borderColor = colors.doughnutBorder;
    });
  }

  chart.update();
}

function updateAllChartsTheme(theme) {
  applyThemeToChart(eventsTimeChart, theme);
  applyThemeToChart(severityChart, theme);
  applyThemeToChart(categoriesChart, theme);
  applyThemeToChart(loginActivityChart, theme);
}

document.addEventListener("DOMContentLoaded", function () {
  loadStatistics();
  initEventsTrendChart("hourly");
  initSeverityChart();
  initCategoriesChart();
  initLoginActivityChart();

  // Hourly / Daily filter buttons for Trend Chart
  const hourlyBtn = document.getElementById("trend-hourly-btn");
  const dailyBtn = document.getElementById("trend-daily-btn");

  if (hourlyBtn && dailyBtn) {
    hourlyBtn.addEventListener("click", function () {
      hourlyBtn.classList.add("active", "btn-primary");
      hourlyBtn.classList.remove("btn-soc-outline");
      dailyBtn.classList.remove("active", "btn-primary");
      dailyBtn.classList.add("btn-soc-outline");
      updateEventsTrendChart("hourly");
    });

    dailyBtn.addEventListener("click", function () {
      dailyBtn.classList.add("active", "btn-primary");
      dailyBtn.classList.remove("btn-soc-outline");
      hourlyBtn.classList.remove("active", "btn-primary");
      hourlyBtn.classList.add("btn-soc-outline");
      updateEventsTrendChart("daily");
    });
  }

  // Listen for theme toggle events
  window.addEventListener("themeChanged", function (e) {
    const theme = (e.detail && e.detail.theme) || getActiveTheme();
    updateAllChartsTheme(theme);
  });
});

function setElText(id, val) {
  const el = document.getElementById(id);
  if (el) {
    el.innerText = val !== undefined && val !== null ? val.toLocaleString() : "0";
  }
}

// 1. Fetch & update metric cards
function loadStatistics() {
  fetch("/api/statistics")
    .then((res) => {
      if (!res.ok) throw new Error("HTTP " + res.status);
      return res.json();
    })
    .then((data) => {
      setElText("stat-total-logs", data.total_logs);
      setElText("stat-total-incidents", data.total_incidents);
      setElText("stat-critical-alerts", data.critical_alerts);
      setElText("stat-high-alerts", data.high_alerts);
      setElText("stat-suspicious-ips", data.suspicious_ips);
      setElText("stat-failed-logins", data.failed_logins);
    })
    .catch((err) => console.error("Error loading stats:", err));
}

// 2. Chart 1: Security Events Over Time (Line Chart)
function initEventsTrendChart(interval) {
  const ctx = document.getElementById("eventsTrendChart");
  if (!ctx) return;

  const currentTheme = getActiveTheme();
  const colors = getChartColors(currentTheme);

  fetch(`/api/event-trends?interval=${interval}`)
    .then((res) => res.json())
    .then((data) => {
      const labels = data.labels && data.labels.length > 0 ? data.labels : ["No Events Recorded"];
      const counts = data.counts && data.counts.length > 0 ? data.counts : [0];

      eventsTimeChart = new Chart(ctx, {
        type: "line",
        data: {
          labels: labels,
          datasets: [
            {
              label: "Log Events Volume",
              data: counts,
              borderColor: "#3b82f6",
              backgroundColor: "rgba(59, 130, 246, 0.12)",
              borderWidth: 2,
              fill: true,
              tension: 0.35,
              pointBackgroundColor: "#60a5fa",
              pointRadius: 3,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: {
              labels: {
                color: colors.legendColor,
                font: { family: "sans-serif", size: 12 },
              },
            },
          },
          scales: {
            x: {
              grid: { color: colors.gridColor },
              ticks: { color: colors.tickColor },
            },
            y: {
              grid: { color: colors.gridColor },
              ticks: { color: colors.tickColor, precision: 0 },
            },
          },
        },
      });
    })
    .catch((err) => console.error("Error loading events trend:", err));
}

function updateEventsTrendChart(interval) {
  if (!eventsTimeChart) return;
  fetch(`/api/event-trends?interval=${interval}`)
    .then((res) => res.json())
    .then((data) => {
      eventsTimeChart.data.labels = data.labels.length > 0 ? data.labels : ["No Data"];
      eventsTimeChart.data.datasets[0].data = data.counts.length > 0 ? data.counts : [0];
      eventsTimeChart.update();
    });
}

// 3. Chart 2: Incident Severity Distribution (Doughnut)
function initSeverityChart() {
  const ctx = document.getElementById("severityChart");
  if (!ctx) return;

  const currentTheme = getActiveTheme();
  const colors = getChartColors(currentTheme);

  fetch("/api/severity-distribution")
    .then((res) => res.json())
    .then((data) => {
      const total = data.counts ? data.counts.reduce((a, b) => a + b, 0) : 0;
      const labels = total > 0 ? data.labels : ["No Incidents"];
      const counts = total > 0 ? data.counts : [1];
      const sliceColors = total > 0 ? data.colors : ["#94a3b8"];

      severityChart = new Chart(ctx, {
        type: "doughnut",
        data: {
          labels: labels,
          datasets: [
            {
              data: counts,
              backgroundColor: sliceColors,
              borderColor: colors.doughnutBorder,
              borderWidth: 2,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: {
              position: "bottom",
              labels: { color: colors.legendColor, boxWidth: 12, padding: 12 },
            },
          },
          cutout: "68%",
        },
      });
    });
}

// 4. Chart 3: Threat & Attack Categories (Bar Chart)
function initCategoriesChart() {
  const ctx = document.getElementById("categoriesChart");
  if (!ctx) return;

  const currentTheme = getActiveTheme();
  const colors = getChartColors(currentTheme);

  fetch("/api/event-categories")
    .then((res) => res.json())
    .then((data) => {
      categoriesChart = new Chart(ctx, {
        type: "bar",
        data: {
          labels: data.labels,
          datasets: [
            {
              label: "Detected Incidents",
              data: data.counts,
              backgroundColor: [
                "rgba(239, 68, 68, 0.8)",   // Brute force
                "rgba(249, 115, 22, 0.8)",  // Blacklisted IP
                "rgba(234, 179, 8, 0.8)",   // Unauthorized Access
                "rgba(59, 130, 246, 0.8)",  // Unusual Access
                "rgba(168, 85, 247, 0.8)",  // ML Anomalies
              ],
              borderColor: [
                "#ef4444",
                "#f97316",
                "#eab308",
                "#3b82f6",
                "#a855f7",
              ],
              borderWidth: 1,
              borderRadius: 4,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
          },
          scales: {
            x: {
              grid: { color: colors.gridColor },
              ticks: { color: colors.tickColor },
            },
            y: {
              grid: { color: colors.gridColor },
              ticks: { color: colors.tickColor, precision: 0 },
            },
          },
        },
      });
    });
}

// 5. Chart 4: Authentication Activity (Doughnut)
function initLoginActivityChart() {
  const ctx = document.getElementById("loginActivityChart");
  if (!ctx) return;

  const currentTheme = getActiveTheme();
  const colors = getChartColors(currentTheme);

  fetch("/api/login-activity")
    .then((res) => res.json())
    .then((data) => {
      const total = data.counts ? data.counts.reduce((a, b) => a + b, 0) : 0;
      loginActivityChart = new Chart(ctx, {
        type: "doughnut",
        data: {
          labels: data.labels,
          datasets: [
            {
              data: total > 0 ? data.counts : [1, 0],
              backgroundColor: data.colors,
              borderColor: colors.doughnutBorder,
              borderWidth: 2,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: {
              position: "bottom",
              labels: { color: colors.legendColor, boxWidth: 12, padding: 12 },
            },
          },
          cutout: "65%",
        },
      });
    });
}
