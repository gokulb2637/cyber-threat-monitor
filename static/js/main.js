/**
 * Aegis SOC - Main Application Controller
 * Handles Theme Switching (Dark/Light), Sidebar Responsive Collapse/Drawer, and Alerts Polling
 */

(function () {
  "use strict";

  // 1. Theme Management
  const THEME_STORAGE_KEY = "aegis_theme";

  function getSavedTheme() {
    return localStorage.getItem(THEME_STORAGE_KEY) || "dark";
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem(THEME_STORAGE_KEY, theme);

    // Update Navbar Toggle Button Icon & Text
    const icon = document.getElementById("theme-icon");
    const label = document.getElementById("theme-label");

    if (icon) {
      if (theme === "light") {
        icon.className = "bi bi-sun-fill text-warning";
      } else {
        icon.className = "bi bi-moon-stars-fill text-info";
      }
    }

    if (label) {
      label.innerText = theme === "light" ? "Light" : "Dark";
    }

    // Dispatch global event for Chart.js theme re-rendering
    window.dispatchEvent(new CustomEvent("themeChanged", { detail: { theme } }));
  }

  // 2. DOM Ready Initializations
  document.addEventListener("DOMContentLoaded", function () {
    // A. Sync Theme on load
    const currentTheme = getSavedTheme();
    applyTheme(currentTheme);

    const themeToggleBtn = document.getElementById("theme-toggle");
    if (themeToggleBtn) {
      themeToggleBtn.addEventListener("click", function () {
        const active = document.documentElement.getAttribute("data-theme") || "dark";
        const next = active === "dark" ? "light" : "dark";
        applyTheme(next);
      });
    }

    // B. Responsive Sidebar Collapsing & Drawer
    const sidebar = document.getElementById("sidebar");
    const sidebarToggleBtn = document.getElementById("sidebar-toggle");
    const backdrop = document.getElementById("sidebar-backdrop");

    // Restore desktop collapsed preference
    const isDesktop = window.innerWidth >= 992;
    if (isDesktop && localStorage.getItem("aegis_sidebar_collapsed") === "true") {
      document.body.classList.add("sidebar-collapsed");
    }

    if (sidebarToggleBtn && sidebar) {
      sidebarToggleBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        if (window.innerWidth >= 992) {
          // Desktop: toggle mini-collapsed sidebar
          document.body.classList.toggle("sidebar-collapsed");
          const isCollapsed = document.body.classList.contains("sidebar-collapsed");
          localStorage.setItem("aegis_sidebar_collapsed", isCollapsed ? "true" : "false");
        } else {
          // Mobile: toggle slideout drawer and backdrop
          sidebar.classList.toggle("show");
          if (backdrop) {
            backdrop.classList.toggle("show", sidebar.classList.contains("show"));
          }
        }
      });
    }

    // Close mobile sidebar on backdrop click
    if (backdrop) {
      backdrop.addEventListener("click", function () {
        if (sidebar) sidebar.classList.remove("show");
        backdrop.classList.remove("show");
      });
    }

    // Auto-close mobile sidebar when clicking a link
    if (sidebar) {
      sidebar.querySelectorAll(".sidebar-link").forEach((link) => {
        link.addEventListener("click", function () {
          if (window.innerWidth < 992) {
            sidebar.classList.remove("show");
            if (backdrop) backdrop.classList.remove("show");
          }
        });
      });
    }

    // C. Live unread alert count polling (every 30s)
    refreshUnreadBadge();
    setInterval(refreshUnreadBadge, 30000);
  });

  // Helper to fetch live unread count
  function refreshUnreadBadge() {
    fetch("/api/alerts/unread-count")
      .then((res) => {
        if (!res.ok) throw new Error("HTTP " + res.status);
        return res.json();
      })
      .then((data) => {
        const badge = document.getElementById("nav-unread-badge");
        if (badge) {
          if (data.unread_count > 0) {
            badge.innerText = data.unread_count;
            badge.style.display = "inline-block";
          } else {
            badge.style.display = "none";
          }
        }
      })
      .catch((err) => {
        // Silently catch background poll failures
      });
  }

  // Global helper for single alert mark-read button
  window.markAlertRead = function (alertId, btnElement) {
    fetch(`/api/alerts/${alertId}/read`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
    })
      .then((res) => res.json())
      .then((data) => {
        if (data.success) {
          const card = document.getElementById(`alert-row-${alertId}`);
          if (card) {
            card.classList.remove("unread-alert", "table-active");
            card.classList.add("read-alert");
            const statusBadge = card.querySelector(".badge.bg-danger");
            if (statusBadge) {
              statusBadge.classList.replace("bg-danger", "bg-secondary");
              statusBadge.innerText = "Read";
            }
          }
          if (btnElement) {
            btnElement.disabled = true;
            btnElement.innerHTML = '<i class="bi bi-check2"></i>';
            btnElement.classList.replace("btn-outline-success", "btn-secondary");
          }
          const navBadge = document.getElementById("nav-unread-badge");
          if (navBadge) {
            const current = parseInt(navBadge.innerText, 10) || 0;
            if (current > 1) {
              navBadge.innerText = current - 1;
            } else {
              navBadge.style.display = "none";
              navBadge.innerText = "0";
            }
          }
        }
      })
      .catch((err) => console.error("Error marking read:", err));
  };
})();
