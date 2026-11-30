// Dashboard Chart.js & Real-time Metrics Controller

let eventsTimeChart = null;
let severityChart = null;
let categoriesChart = null;
let loginActivityChart = null;

const darkChartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      labels: {
        color: "#cbd5e1",
        font: { family: "sans-serif", size: 12 },
      },
    },
  },
  scales: {
    x: {
      grid: { color: "rgba(51, 65, 85, 0.4)" },
      ticks: { color: "#94a3b8" },
    },
    y: {
      grid: { color: "rgba(51, 65, 85, 0.4)" },
      ticks: { color: "#94a3b8", precision: 0 },
    },
  },
};

document.addEventListener("DOMContentLoaded", function () {
  loadStatistics();
  initEventsTrendChart("hourly");
  initSeverityChart();
  initCategoriesChart();
  initLoginActivityChart();

  // Hourly / Daily filter buttons for Chart 1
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
});

function setElText(id, val) {
  const el = document.getElementById(id);
  if (el) {
    el.innerText = (val !== undefined && val !== null) ? val.toLocaleString() : "0";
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

// 2. Chart 1: Security Events Over Time
function initEventsTrendChart(interval) {
  const ctx = document.getElementById("eventsTrendChart");
  if (!ctx) return;

  fetch(`/api/event-trends?interval=${interval}`)
    .then((res) => res.json())
    .then((data) => {
      const labels = data.labels.length > 0 ? data.labels : ["No Events Recorded"];
      const counts = data.counts.length > 0 ? data.counts : [0];

      eventsTimeChart = new Chart(ctx, {
        type: "line",
        data: {
          labels: labels,
          datasets: [
            {
              label: "Log Events Volume",
              data: counts,
              borderColor: "#3b82f6",
              backgroundColor: "rgba(59, 130, 246, 0.15)",
              borderWidth: 2,
              fill: true,
              tension: 0.35,
              pointBackgroundColor: "#60a5fa",
              pointRadius: 3,
            },
          ],
        },
        options: darkChartOptions,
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

  fetch("/api/severity-distribution")
    .then((res) => res.json())
    .then((data) => {
      const total = data.counts.reduce((a, b) => a + b, 0);
      const labels = total > 0 ? data.labels : ["No Incidents"];
      const counts = total > 0 ? data.counts : [1];
      const colors = total > 0 ? data.colors : ["#334155"];

      severityChart = new Chart(ctx, {
        type: "doughnut",
        data: {
          labels: labels,
          datasets: [
            {
              data: counts,
              backgroundColor: colors,
              borderColor: "#1e293b",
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
              labels: { color: "#cbd5e1", boxWidth: 12, padding: 15 },
            },
          },
          cutout: "68%",
        },
      });
    });
}

// 4. Chart 3: Attack/Event Categories (Bar Chart)
function initCategoriesChart() {
  const ctx = document.getElementById("categoriesChart");
  if (!ctx) return;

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
                "rgba(239, 68, 68, 0.75)",   // Brute force
                "rgba(249, 115, 22, 0.75)",  // Suspicious IP
                "rgba(234, 179, 8, 0.75)",   // Unauthorized
                "rgba(59, 130, 246, 0.75)",  // Unusual Access
                "rgba(147, 51, 234, 0.75)",  // ML Anomalies
              ],
              borderColor: [
                "#ef4444",
                "#f97316",
                "#eab308",
                "#3b82f6",
                "#9333ea",
              ],
              borderWidth: 1,
              borderRadius: 4,
            },
          ],
        },
        options: {
          ...darkChartOptions,
          plugins: {
            legend: { display: false },
          },
        },
      });
    });
}

// 5. Chart 4: Login Activity (Successful vs Failed)
function initLoginActivityChart() {
  const ctx = document.getElementById("loginActivityChart");
  if (!ctx) return;

  fetch("/api/login-activity")
    .then((res) => res.json())
    .then((data) => {
      const total = data.counts.reduce((a, b) => a + b, 0);
      loginActivityChart = new Chart(ctx, {
        type: "doughnut",
        data: {
          labels: data.labels,
          datasets: [
            {
              data: total > 0 ? data.counts : [1, 0],
              backgroundColor: data.colors,
              borderColor: "#1e293b",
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
              labels: { color: "#cbd5e1", boxWidth: 12, padding: 15 },
            },
          },
          cutout: "65%",
        },
      });
    });
}
