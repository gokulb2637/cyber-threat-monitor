document.addEventListener("DOMContentLoaded", function () {
  // Sidebar toggle for mobile/small screens
  const sidebarToggleBtn = document.getElementById("sidebar-toggle");
  const sidebar = document.getElementById("sidebar");

  if (sidebarToggleBtn && sidebar) {
    sidebarToggleBtn.addEventListener("click", function () {
      sidebar.classList.toggle("show");
    });
  }

  // Update unread alert count badge periodically (every 30s)
  function refreshUnreadBadge() {
    fetch("/api/alerts/unread-count")
      .then((res) => res.json())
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
      .catch((err) => console.debug("Error checking alerts:", err));
  }

  // Initial check and interval
  refreshUnreadBadge();
  setInterval(refreshUnreadBadge, 30000);
});

// Helper for alert dismissal or single mark-read
function markAlertRead(alertId, btnElement) {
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
        // Immediately decrement navigation badge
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
}
