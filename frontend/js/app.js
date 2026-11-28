(() => {
  const state = {
    user: null,
    activeView: null,
    charts: [],
    classes: [],
    sections: [],
    subjects: [],
  };

  // ==================== HELPERS ====================
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  function esc(val) {
    if (val === null || val === undefined) return "";
    return String(val)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function clearToasts() {
    const container = $("#toast-container");
    if (container) container.innerHTML = "";
  }

  function showToast(message, type = "info") {
    const container = $("#toast-container");
    if (!container) return;
    Array.from(container.children).forEach((child) => {
      if (child.textContent === message) child.remove();
    });
    while (container.children.length >= 3) {
      container.firstElementChild.remove();
    }
    const el = document.createElement("div");
    el.className = `toast toast-${type}`;
    el.textContent = message;
    container.appendChild(el);
    setTimeout(() => el.remove(), 3500);
  }

  function destroyCharts() {
    state.charts.forEach((c) => {
      try { c.destroy(); } catch {}
    });
    state.charts = [];
  }

  function openModal(title, htmlContent) {
    $("#modal-title").textContent = title;
    $("#modal-body").innerHTML = htmlContent;
    $("#modal-overlay").classList.remove("hidden");
  }

  function closeModal() {
    $("#modal-overlay").classList.add("hidden");
    $("#modal-body").innerHTML = "";
  }

  function statusBadge(status) {
    const s = (status || "").toLowerCase();
    return `<span class="badge badge-${esc(s)}">${esc(s)}</span>`;
  }

  function todayISO() {
    const d = new Date();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return `${d.getFullYear()}-${m}-${day}`;
  }

  // ==================== NAVIGATION CONFIG ====================
  const ICONS = {
    dashboard: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" width="16" height="16"><rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/></svg>`,
    mark: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" width="16" height="16"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>`,
    history: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" width="16" height="16"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>`,
    reports: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" width="16" height="16"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>`,
    students: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" width="16" height="16"><path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/></svg>`,
    teachers: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" width="16" height="16"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>`,
    classes: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" width="16" height="16"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>`,
    subjects: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" width="16" height="16"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>`,
    alerts: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" width="16" height="16"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>`,
    audit: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" width="16" height="16"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>`,
    settings: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" width="16" height="16"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>`,
  };

  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  if (window.Chart) {
    Chart.defaults.color = "#A3ACBA";
    Chart.defaults.borderColor = "rgba(255, 255, 255, 0.06)";
    Chart.defaults.font.family = "'Inter', -apple-system, BlinkMacSystemFont, sans-serif";
    Chart.defaults.font.size = 11;
    Chart.defaults.animation = prefersReducedMotion ? false : { duration: 500, easing: "easeOutQuart" };
  }

  function animateKpiCounters(root = document) {
    if (prefersReducedMotion) return;
    $$(".kpi-value", root).forEach((el) => {
      const raw = el.textContent.trim();
      const match = raw.match(/^(\d+(?:\.\d+)?)(%?)$/);
      if (!match) return;
      const target = parseFloat(match[1]);
      const suffix = match[2] || "";
      const decimals = match[1].includes(".") ? match[1].split(".")[1].length : 0;
      if (target === 0) return;
      const duration = 360;
      const start = performance.now();
      function step(now) {
        const progress = Math.min((now - start) / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        const val = target * eased;
        el.textContent = `${decimals ? val.toFixed(decimals) : Math.round(val)}${suffix}`;
        if (progress < 1) requestAnimationFrame(step);
      }
      requestAnimationFrame(step);
    });
  }

  function renderSkeletonLoader() {
    return `
      <div class="kpi-grid">
        <div class="skeleton skeleton-kpi"></div>
        <div class="skeleton skeleton-kpi"></div>
        <div class="skeleton skeleton-kpi"></div>
        <div class="skeleton skeleton-kpi"></div>
      </div>
      <div class="skeleton skeleton-card"></div>
    `;
  }

  const NAV_BY_ROLE = {
    admin: [
      { section: "Overview" },
      { id: "dashboard", label: "Dashboard", icon: ICONS.dashboard, subtitle: "Institution-wide attendance analytics" },
      { section: "Attendance" },
      { id: "mark-attendance", label: "Mark Attendance", icon: ICONS.mark, subtitle: "Record or update daily class attendance" },
      { id: "history", label: "Attendance History", icon: ICONS.history, subtitle: "Search, filter, paginate, and inspect audit logs" },
      { id: "alerts", label: "Low Attendance Alerts", icon: ICONS.alerts, subtitle: "Monitor threshold alerts and notification records" },
      { id: "audit", label: "Audit Trail", icon: ICONS.audit, subtitle: "Immutable log of attendance status modifications" },
      { id: "reports", label: "Reports & Export", icon: ICONS.reports, subtitle: "Generate printable & CSV attendance reports" },
      { section: "Administration" },
      { id: "students", label: "Students", icon: ICONS.students, subtitle: "Manage enrolled students and sections" },
      { id: "teachers", label: "Teachers", icon: ICONS.teachers, subtitle: "Manage faculty accounts" },
      { id: "classes", label: "Classes & Sections", icon: ICONS.classes, subtitle: "Configure classes and sections" },
      { id: "subjects", label: "Subjects & Assignments", icon: ICONS.subjects, subtitle: "Manage subjects and teacher assignments" },
      { id: "settings", label: "System Settings", icon: ICONS.settings, subtitle: "Configure attendance threshold and academic defaults" },
    ],
    teacher: [
      { section: "Overview" },
      { id: "dashboard", label: "Dashboard", icon: ICONS.dashboard, subtitle: "Assigned classes & attendance insights" },
      { section: "Attendance" },
      { id: "mark-attendance", label: "Mark Attendance", icon: ICONS.mark, subtitle: "Mark Present, Absent, or Late for your classes" },
      { id: "history", label: "Attendance History", icon: ICONS.history, subtitle: "View, paginate, and edit recorded attendance" },
      { id: "alerts", label: "Low Attendance Alerts", icon: ICONS.alerts, subtitle: "Track and notify students below threshold" },
      { id: "audit", label: "Audit Trail", icon: ICONS.audit, subtitle: "Read-only modification history for your classes" },
      { id: "reports", label: "Class Reports", icon: ICONS.reports, subtitle: "Generate & export class attendance reports" },
    ],
    student: [
      { section: "Student Portal" },
      { id: "student-portal", label: "My Attendance", icon: ICONS.students, subtitle: "Personal attendance summary & subject breakdown" },
      { id: "history", label: "Attendance History", icon: ICONS.history, subtitle: "Detailed day-by-day attendance log" },
      { id: "alerts", label: "My Alerts", icon: ICONS.alerts, subtitle: "View and acknowledge attendance notices" },
    ],
  };

  // ==================== AUTH & BOOTSTRAP ====================
  async function loadAcademicMetadata() {
    try {
      const [classes, sections, subjects] = await Promise.all([
        Api.get("/api/academic/classes"),
        Api.get("/api/academic/sections"),
        Api.get("/api/academic/subjects"),
      ]);
      state.classes = classes;
      state.sections = sections;
      state.subjects = subjects;
    } catch {
      // Non-fatal
    }
  }

  function showLogin() {
    destroyCharts();
    $("#app-shell").classList.add("hidden");
    $("#login-view").classList.remove("hidden");
    $("#login-error").classList.add("hidden");
  }

  async function enterApp(user) {
    state.user = user;
    $("#login-view").classList.add("hidden");
    $("#app-shell").classList.remove("hidden");

    $("#user-fullname").textContent = user.full_name;
    $("#user-role-badge").textContent = user.role;
    $("#user-avatar").textContent = (user.full_name || "U").charAt(0).toUpperCase();

    renderSidebar();
    await loadAcademicMetadata();

    const defaultView = user.role === "student" ? "student-portal" : "dashboard";
    navigateTo(defaultView);
  }

  function renderSidebar() {
    const items = NAV_BY_ROLE[state.user.role] || [];
    const nav = $("#sidebar-nav");
    nav.innerHTML = items
      .map((item) => {
        if (item.section) {
          return `<div class="nav-section-label">${esc(item.section)}</div>`;
        }
        return `
          <button class="nav-item" data-view="${esc(item.id)}">
            <span class="nav-icon">${item.icon}</span>
            <span>${esc(item.label)}</span>
          </button>
        `;
      })
      .join("");

    $$(".nav-item[data-view]", nav).forEach((btn) => {
      btn.addEventListener("click", () => {
        navigateTo(btn.dataset.view);
        closeMobileSidebar();
      });
    });
  }

  function navigateTo(viewId) {
    state.activeView = viewId;
    destroyCharts();

    const items = NAV_BY_ROLE[state.user.role] || [];
    const meta = items.find((i) => i.id === viewId);
    $("#page-title").textContent = meta ? meta.label : "Dashboard";
    $("#page-subtitle").textContent = meta ? meta.subtitle : "";

    $$(".nav-item[data-view]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.view === viewId);
    });

    const content = $("#main-content");
    content.classList.remove("view-enter");
    void content.offsetWidth;
    content.classList.add("view-enter");
    content.innerHTML = renderSkeletonLoader();

    switch (viewId) {
      case "dashboard":
        renderDashboardView();
        break;
      case "student-portal":
        renderStudentPortalView();
        break;
      case "mark-attendance":
        renderMarkAttendanceView();
        break;
      case "history":
        renderHistoryView();
        break;
      case "alerts":
        renderAlertsView();
        break;
      case "audit":
        renderAuditView();
        break;
      case "reports":
        renderReportsView();
        break;
      case "students":
        renderStudentsAdminView();
        break;
      case "teachers":
        renderTeachersAdminView();
        break;
      case "classes":
        renderClassesAdminView();
        break;
      case "subjects":
        renderSubjectsAdminView();
        break;
      case "settings":
        renderSettingsAdminView();
        break;
      default:
        content.innerHTML = `<div class="empty-state">View not found.</div>`;
    }
  }

  // ==================== DASHBOARD VIEW (ADMIN / TEACHER) ====================
  async function renderDashboardView() {
    const content = $("#main-content");
    const isAdmin = state.user.role === "admin";

    // Scope filter dropdowns for Teacher to assigned classes/sections/subjects
    let availClasses = state.classes;
    let availSections = state.sections;
    let availSubjects = state.subjects;

    if (!isAdmin) {
      try {
        const assigns = await Api.get("/api/teacher/assignments");
        const cIds = new Set(assigns.map((a) => a.class_id));
        const sIds = new Set(assigns.map((a) => a.subject_id));
        const secIds = new Set(assigns.filter((a) => a.section_id !== null).map((a) => a.section_id));
        availClasses = state.classes.filter((c) => cIds.has(c.id));
        availSubjects = state.subjects.filter((s) => sIds.has(s.id));
        if (secIds.size > 0) {
          availSections = state.sections.filter((sec) => secIds.has(sec.id) || assigns.some((a) => a.class_id === sec.class_id && a.section_id === null));
        } else {
          availSections = state.sections.filter((sec) => cIds.has(sec.class_id));
        }
      } catch {}
    }

    const semesters = [...new Set(availClasses.map((c) => c.semester).filter(Boolean))];
    let currentGranularity = "daily";

    content.innerHTML = `
      <div class="filter-toolbar">
        <div class="form-group">
          <label for="dash-from">From Date</label>
          <input id="dash-from" type="date" />
        </div>
        <div class="form-group">
          <label for="dash-to">To Date</label>
          <input id="dash-to" type="date" />
        </div>
        <div class="form-group">
          <label for="dash-class">Class</label>
          <select id="dash-class">
            <option value="">${isAdmin ? "All Classes" : "All Assigned Classes"}</option>
            ${availClasses.map((c) => `<option value="${c.id}">${esc(c.name)}</option>`).join("")}
          </select>
        </div>
        <div class="form-group">
          <label for="dash-section">Section</label>
          <select id="dash-section">
            <option value="">All Sections</option>
            ${availSections.map((s) => `<option value="${s.id}">${esc(s.class_name)} — Sec ${esc(s.name)}</option>`).join("")}
          </select>
        </div>
        <div class="form-group">
          <label for="dash-subject">Subject</label>
          <select id="dash-subject">
            <option value="">${isAdmin ? "All Subjects" : "All Assigned Subjects"}</option>
            ${availSubjects.map((s) => `<option value="${s.id}">${esc(s.code)} — ${esc(s.name)}</option>`).join("")}
          </select>
        </div>
        <div class="form-group">
          <label for="dash-semester">Semester</label>
          <select id="dash-semester">
            <option value="">All Semesters</option>
            ${semesters.map((sem) => `<option value="${esc(sem)}">${esc(sem)}</option>`).join("")}
          </select>
        </div>
        <div class="filter-toolbar-actions">
          <button id="dash-apply-btn" class="btn btn-primary btn-sm">Apply</button>
          <button id="dash-reset-btn" class="btn btn-outline btn-sm">Reset</button>
        </div>
      </div>

      <div id="dash-body">
        ${renderSkeletonLoader()}
      </div>
    `;

    function syncSectionOptions() {
      const cid = $("#dash-class").value;
      const filteredSecs = cid ? availSections.filter((s) => String(s.class_id) === cid) : availSections;
      $("#dash-section").innerHTML = `<option value="">All Sections</option>` +
        filteredSecs.map((s) => `<option value="${s.id}">${esc(s.class_name)} — Sec ${esc(s.name)}</option>`).join("");
    }

    async function loadDashboardData() {
      const dashBody = $("#dash-body");
      dashBody.innerHTML = renderSkeletonLoader();
      destroyCharts();

      const params = new URLSearchParams();
      if ($("#dash-from").value) params.set("date_from", $("#dash-from").value);
      if ($("#dash-to").value) params.set("date_to", $("#dash-to").value);
      if ($("#dash-class").value) params.set("class_id", $("#dash-class").value);
      if ($("#dash-section").value) params.set("section_id", $("#dash-section").value);
      if ($("#dash-subject").value) params.set("subject_id", $("#dash-subject").value);
      if ($("#dash-semester").value) params.set("semester", $("#dash-semester").value);
      params.set("granularity", currentGranularity);

      try {
        const data = await Api.get(`/api/dashboard/overview?${params.toString()}`);
        const k = data.kpis;
        const trendTitleMap = {
          daily: "Daily Attendance Trend",
          weekly: "Weekly Attendance Trend",
          monthly: "Monthly Attendance Trend",
        };

        dashBody.innerHTML = `
          <div class="kpi-strip">
            ${isAdmin ? `
              <div class="kpi-cell">
                <div class="kpi-label">Total Students</div>
                <div class="kpi-value">${k.total_students}</div>
                <div class="kpi-sub">Active enrolled learners</div>
              </div>
              <div class="kpi-cell">
                <div class="kpi-label">Total Teachers</div>
                <div class="kpi-value">${k.total_teachers}</div>
                <div class="kpi-sub">Faculty members</div>
              </div>
              <div class="kpi-cell">
                <div class="kpi-label">Classes &amp; Sections</div>
                <div class="kpi-value">${k.total_classes}</div>
                <div class="kpi-sub">${k.total_sections} active sections</div>
              </div>
            ` : `
              <div class="kpi-cell">
                <div class="kpi-label">Assigned Classes</div>
                <div class="kpi-value">${k.assigned_classes_count}</div>
                <div class="kpi-sub">${k.assigned_subjects_count} assigned subject(s)</div>
              </div>
            `}
            <div class="kpi-cell">
              <div class="kpi-label">Today's Attendance</div>
              <div class="kpi-value accent">${k.today_percentage.toFixed(1)}%</div>
              <div class="kpi-sub">${k.today_present} present &middot; ${k.today_absent} absent &middot; ${k.today_late} late</div>
            </div>
            <div class="kpi-cell">
              <div class="kpi-label">Today's Present</div>
              <div class="kpi-value success">${k.today_present}</div>
              <div class="kpi-sub">${k.today_late} marked late today</div>
            </div>
            <div class="kpi-cell">
              <div class="kpi-label">Overall Rate</div>
              <div class="kpi-value ${k.overall_percentage < k.threshold ? "warning" : "success"}">${k.overall_percentage.toFixed(1)}%</div>
              <div class="kpi-sub">${k.low_attendance_count} below ${k.threshold}% threshold</div>
            </div>
          </div>

          <div class="grid-2">
            <div class="card">
              <div class="card-header">
                <h3 class="card-title">${trendTitleMap[currentGranularity]}</h3>
                <div class="tab-bar" style="margin-bottom:0;">
                  <button class="tab-btn ${currentGranularity === "daily" ? "active" : ""}" data-gran="daily">Daily</button>
                  <button class="tab-btn ${currentGranularity === "weekly" ? "active" : ""}" data-gran="weekly">Weekly</button>
                  <button class="tab-btn ${currentGranularity === "monthly" ? "active" : ""}" data-gran="monthly">Monthly</button>
                </div>
              </div>
              <div class="card-body">
                ${data.trends.length
                  ? `<div class="chart-container"><canvas id="trend-chart"></canvas></div>`
                  : `<div class="empty-state">No attendance records found for this date range.</div>`}
              </div>
            </div>
            <div class="card">
              <div class="card-header">
                <h3 class="card-title">Today's Distribution</h3>
              </div>
              <div class="card-body">
                <div class="chart-container"><canvas id="today-chart"></canvas></div>
              </div>
            </div>
          </div>

          <div class="grid-equal">
            <div class="card">
              <div class="card-header">
                <h3 class="card-title">${isAdmin ? "Class-wise Attendance Comparison" : "Assigned Class Summaries"}</h3>
              </div>
              <div class="card-body">
                ${data.class_comparison.length
                  ? `<div class="chart-container"><canvas id="class-comp-chart"></canvas></div>`
                  : `<div class="empty-state">No class attendance data for selected filters.</div>`}
              </div>
            </div>
            <div class="card">
              <div class="card-header">
                <h3 class="card-title">Subject-wise Attendance Insights</h3>
              </div>
              <div class="card-body">
                ${data.subject_insights.length
                  ? `<div class="chart-container"><canvas id="subj-insight-chart"></canvas></div>`
                  : `<div class="empty-state">No subject attendance data for selected filters.</div>`}
              </div>
            </div>
          </div>

          <div class="grid-equal">
            <div class="card">
              <div class="card-header">
                <h3 class="card-title">${isAdmin ? `Students Below ${k.threshold}%` : `Attention Needed (&lt; ${k.threshold}%)`}</h3>
                <span class="kpi-sub">${data.low_attendance_students.length} student(s)</span>
              </div>
              <div class="table-responsive">
                ${data.low_attendance_students.length ? `
                  <table>
                    <thead>
                      <tr>
                        <th>Student</th>
                        <th>Class</th>
                        <th>Present / Total</th>
                        <th>Rate</th>
                      </tr>
                    </thead>
                    <tbody>
                      ${data.low_attendance_students.map((s) => `
                        <tr>
                          <td><strong>${esc(s.student_name)}</strong><br><small class="kpi-sub">${esc(s.student_code)}</small></td>
                          <td>${esc(s.class_name)} (${esc(s.section_name)})</td>
                          <td>${s.present_count} / ${s.total_days} <small>(Late: ${s.late_count})</small></td>
                          <td><span class="badge badge-absent">${s.attendance_percentage.toFixed(1)}%</span></td>
                        </tr>
                      `).join("")}
                    </tbody>
                  </table>
                ` : `<div class="empty-state">All students in this scope meet the ${k.threshold}% threshold.</div>`}
              </div>
            </div>

            <div class="card">
              <div class="card-header">
                <h3 class="card-title">Recent Attendance Activity</h3>
              </div>
              <div class="table-responsive">
                ${data.recent_activity.length ? `
                  <table>
                    <thead>
                      <tr>
                        <th>Student</th>
                        <th>Subject</th>
                        <th>Date</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      ${data.recent_activity.map((r) => `
                        <tr>
                          <td><strong>${esc(r.student_name)}</strong><br><small class="kpi-sub">${esc(r.class_name)}</small></td>
                          <td>${esc(r.subject_code)}</td>
                          <td>${esc(r.date)}</td>
                          <td>${statusBadge(r.status)}</td>
                        </tr>
                      `).join("")}
                    </tbody>
                  </table>
                ` : `<div class="empty-state">No recent attendance records found.</div>`}
              </div>
            </div>
          </div>
        `;

        animateKpiCounters(dashBody);

        // Granularity toggle buttons
        $$("[data-gran]", dashBody).forEach((btn) => {
          btn.addEventListener("click", () => {
            currentGranularity = btn.dataset.gran;
            loadDashboardData();
          });
        });

        // 1. Trend Chart
        if (data.trends.length && $("#trend-chart")) {
          const trendCtx = $("#trend-chart").getContext("2d");
          const trendGrad = trendCtx.createLinearGradient(0, 0, 0, 260);
          trendGrad.addColorStop(0, "rgba(59, 130, 246, 0.25)");
          trendGrad.addColorStop(1, "rgba(59, 130, 246, 0.0)");

          state.charts.push(new Chart(trendCtx, {
            type: "line",
            data: {
              labels: data.trends.map((t) => t.label),
              datasets: [{
                label: "Attendance %",
                data: data.trends.map((t) => t.percentage),
                borderColor: "#3B82F6",
                backgroundColor: trendGrad,
                borderWidth: 2,
                fill: true,
                tension: 0.35,
                pointRadius: 3,
                pointBackgroundColor: "#3B82F6",
                pointBorderColor: "#0B0F17",
                pointBorderWidth: 1.5,
                pointHoverRadius: 5,
              }],
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              scales: {
                x: { grid: { display: false } },
                y: { beginAtZero: true, max: 100, ticks: { callback: (v) => `${v}%` } },
              },
              plugins: { legend: { display: false } },
            },
          }));
        }

        // 2. Today Doughnut
        const todayCtx = $("#today-chart").getContext("2d");
        const hasToday = k.today_present + k.today_absent + k.today_late > 0;
        state.charts.push(new Chart(todayCtx, {
          type: "doughnut",
          data: {
            labels: hasToday ? ["Present", "Absent", "Late"] : ["No Records Today"],
            datasets: [{
              data: hasToday ? [k.today_present, k.today_absent, k.today_late] : [1],
              backgroundColor: hasToday ? ["#10B981", "#F43F5E", "#F59E0B"] : ["rgba(255, 255, 255, 0.08)"],
              borderWidth: 0,
              hoverOffset: 4,
            }],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: "68%",
            plugins: {
              legend: {
                position: "bottom",
                labels: { padding: 16, usePointStyle: true, pointStyle: "circle" },
              },
            },
          },
        }));

        // 3. Class-wise Comparison Chart
        if (data.class_comparison.length && $("#class-comp-chart")) {
          const classCtx = $("#class-comp-chart").getContext("2d");
          state.charts.push(new Chart(classCtx, {
            type: "bar",
            data: {
              labels: data.class_comparison.map((c) => c.class_name),
              datasets: [{
                label: "Attendance %",
                data: data.class_comparison.map((c) => c.percentage),
                backgroundColor: data.class_comparison.map((c) => c.percentage < k.threshold ? "#F43F5E" : "#3B82F6"),
                borderRadius: 6,
                maxBarThickness: 44,
              }],
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              scales: {
                x: { grid: { display: false } },
                y: { beginAtZero: true, max: 100, ticks: { callback: (v) => `${v}%` } },
              },
              plugins: { legend: { display: false } },
            },
          }));
        }

        // 4. Subject-wise Insights Chart
        if (data.subject_insights.length && $("#subj-insight-chart")) {
          const subjCtx = $("#subj-insight-chart").getContext("2d");
          state.charts.push(new Chart(subjCtx, {
            type: "bar",
            data: {
              labels: data.subject_insights.map((s) => s.subject_code),
              datasets: [{
                label: "Attendance %",
                data: data.subject_insights.map((s) => s.percentage),
                backgroundColor: data.subject_insights.map((s) => s.percentage < k.threshold ? "#F59E0B" : "#10B981"),
                borderRadius: 6,
                maxBarThickness: 44,
              }],
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              scales: {
                x: { grid: { display: false } },
                y: { beginAtZero: true, max: 100, ticks: { callback: (v) => `${v}%` } },
              },
              plugins: { legend: { display: false } },
            },
          }));
        }
      } catch (err) {
        dashBody.innerHTML = `<div class="form-error">${esc(err.message)}</div>`;
      }
    }

    $("#dash-class").addEventListener("change", () => { syncSectionOptions(); loadDashboardData(); });
    $("#dash-apply-btn").addEventListener("click", loadDashboardData);
    $("#dash-reset-btn").addEventListener("click", () => {
      $("#dash-from").value = "";
      $("#dash-to").value = "";
      $("#dash-class").value = "";
      syncSectionOptions();
      $("#dash-subject").value = "";
      $("#dash-semester").value = "";
      currentGranularity = "daily";
      loadDashboardData();
    });

    loadDashboardData();
  }

  // ==================== STUDENT PORTAL VIEW ====================
  async function renderStudentPortalView() {
    const content = $("#main-content");
    try {
      const data = await Api.get("/api/student/overview");
      const p = data.profile;
      const s = data.summary;

      content.innerHTML = `
        <div class="policy-banner">
          <strong>${esc(p.full_name)}</strong> &bull; ID: <strong>${esc(p.student_code)}</strong> &bull;
          Class: <strong>${esc(p.class_name)} (Section ${esc(p.section_name)})</strong> &bull;
          Roll No: <strong>${esc(p.roll_number)}</strong>
        </div>

        <div class="kpi-strip">
          <div class="kpi-cell">
            <div class="kpi-label">Attendance Rate</div>
            <div class="kpi-value ${s.is_low_attendance ? "danger" : "success"}">${s.attendance_percentage.toFixed(1)}%</div>
            <div class="kpi-sub">${s.is_low_attendance ? `Below ${s.threshold}% threshold` : `Meets ${s.threshold}% requirement`}</div>
          </div>
          <div class="kpi-cell">
            <div class="kpi-label">Present Days</div>
            <div class="kpi-value success">${s.present_count}</div>
            <div class="kpi-sub">Out of ${s.total_days} recorded</div>
          </div>
          <div class="kpi-cell">
            <div class="kpi-label">Absent Days</div>
            <div class="kpi-value danger">${s.absent_count}</div>
            <div class="kpi-sub">Total absences</div>
          </div>
          <div class="kpi-cell">
            <div class="kpi-label">Late Arrivals</div>
            <div class="kpi-value warning">${s.late_count}</div>
            <div class="kpi-sub">Tracked separately</div>
          </div>
        </div>

        <div class="grid-2">
          <div class="card">
            <div class="card-header"><h3 class="card-title">Subject-wise Attendance</h3></div>
            <div class="table-responsive">
              <table>
                <thead>
                  <tr>
                    <th>Subject</th>
                    <th>Total</th>
                    <th>Present</th>
                    <th>Absent</th>
                    <th>Late</th>
                    <th>Percentage</th>
                  </tr>
                </thead>
                <tbody>
                  ${data.subject_breakdown.map((sub) => `
                    <tr>
                      <td><strong>${esc(sub.subject_code)}</strong> — ${esc(sub.subject_name)}</td>
                      <td>${sub.total_days}</td>
                      <td>${sub.present_count}</td>
                      <td>${sub.absent_count}</td>
                      <td>${sub.late_count}</td>
                      <td>
                        <span class="badge ${sub.attendance_percentage < s.threshold ? "badge-absent" : "badge-present"}">
                          ${sub.attendance_percentage.toFixed(1)}%
                        </span>
                      </td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
            </div>
          </div>

          <div class="card">
            <div class="card-header"><h3 class="card-title">Subject Performance</h3></div>
            <div class="card-body">
              <div class="chart-container"><canvas id="student-subj-chart"></canvas></div>
            </div>
          </div>
        </div>

        <div class="card">
          <div class="card-header"><h3 class="card-title">Recent Attendance Log</h3></div>
          <div class="table-responsive">
            ${data.recent_history.length ? `
              <table>
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Subject</th>
                    <th>Teacher</th>
                    <th>Status</th>
                    <th>Remarks</th>
                  </tr>
                </thead>
                <tbody>
                  ${data.recent_history.map((r) => `
                    <tr>
                      <td>${esc(r.date)}</td>
                      <td><strong>${esc(r.subject_code)}</strong> — ${esc(r.subject_name)}</td>
                      <td>${esc(r.teacher_name || "-")}</td>
                      <td>${statusBadge(r.status)}</td>
                      <td>${esc(r.remarks || "-")}</td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
            ` : `<div class="empty-state">No attendance records found.</div>`}
          </div>
        </div>
      `;

      animateKpiCounters(content);
      const ctx = $("#student-subj-chart").getContext("2d");
      state.charts.push(new Chart(ctx, {
        type: "bar",
        data: {
          labels: data.subject_breakdown.map((b) => b.subject_code),
          datasets: [{
            label: "Attendance %",
            data: data.subject_breakdown.map((b) => b.attendance_percentage),
            backgroundColor: data.subject_breakdown.map((b) => b.attendance_percentage < s.threshold ? "#F43F5E" : "#3B82F6"),
            borderRadius: 6,
            maxBarThickness: 48,
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            x: { grid: { display: false } },
            y: { beginAtZero: true, max: 100, ticks: { callback: (v) => `${v}%` } },
          },
          plugins: { legend: { display: false } },
        },
      }));
    } catch (err) {
      content.innerHTML = `<div class="form-error">${esc(err.message)}</div>`;
    }
  }

  // ==================== MARK ATTENDANCE VIEW ====================
  async function renderMarkAttendanceView() {
    const content = $("#main-content");
    let assignments = [];
    try {
      assignments = await Api.get("/api/teacher/assignments");
    } catch (err) {
      content.innerHTML = `<div class="form-error">${esc(err.message)}</div>`;
      return;
    }

    if (!assignments.length) {
      content.innerHTML = `
        <div class="card"><div class="card-body empty-state">
          No class/subject assignments found. Please ask an Admin to assign subjects to your account.
        </div></div>
      `;
      return;
    }

    content.innerHTML = `
      <div class="card">
        <div class="card-header"><h3 class="card-title">Select Class, Subject &amp; Date</h3></div>
        <div class="card-body">
          <div class="form-grid">
            <div class="form-group">
              <label for="mark-assignment">Assigned Class &amp; Subject</label>
              <select id="mark-assignment">
                ${assignments.map((a, idx) => `
                  <option value="${idx}">
                    ${esc(a.class_name)} (${esc(a.section_name)}) — ${esc(a.subject_code)}: ${esc(a.subject_name)}
                  </option>
                `).join("")}
              </select>
            </div>
            <div class="form-group">
              <label for="mark-date">Date</label>
              <input id="mark-date" type="date" value="${todayISO()}" max="${todayISO()}" />
            </div>
            <div class="form-group">
              <button id="load-roster-btn" class="btn btn-navy">Load Student Roster</button>
            </div>
          </div>
        </div>
      </div>

      <div id="roster-card" class="card hidden">
        <div class="card-header">
          <div>
            <h3 class="card-title" id="roster-title">Student Roster</h3>
            <small class="kpi-sub" id="roster-subtitle"></small>
          </div>
          <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
            <label style="display:inline-flex; align-items:center; gap:6px; font-size:0.84rem; cursor:pointer;">
              <input type="checkbox" id="overwrite-toggle" style="width:auto;" />
              Allow update if already marked
            </label>
            <button type="button" id="mark-all-present-btn" class="btn btn-outline btn-sm">Mark All Present</button>
            <button type="button" id="save-attendance-btn" class="btn btn-primary">Save Attendance</button>
          </div>
        </div>
        <div class="table-responsive" id="roster-table-wrap"></div>
      </div>
    `;

    let currentRoster = [];
    let currentAssignment = null;
    let currentDate = null;

    async function loadRoster() {
      const idx = Number($("#mark-assignment").value);
      currentAssignment = assignments[idx];
      currentDate = $("#mark-date").value;
      if (!currentDate) {
        showToast("Please select a date", "error");
        return;
      }
      if (currentDate > todayISO()) {
        showToast("Attendance cannot be marked for a future date", "error");
        return;
      }

      const params = new URLSearchParams({
        class_id: currentAssignment.class_id,
        subject_id: currentAssignment.subject_id,
        date: currentDate,
      });
      if (currentAssignment.section_id) {
        params.set("section_id", currentAssignment.section_id);
      }

      try {
        currentRoster = await Api.get(`/api/teacher/roster?${params.toString()}`);
        const alreadyMarked = currentRoster.some((r) => r.existing_record_id !== null);
        $("#overwrite-toggle").checked = alreadyMarked;
        $("#roster-title").textContent = `${currentAssignment.class_name} — ${currentAssignment.subject_code} (${currentDate})`;
        $("#roster-subtitle").textContent = alreadyMarked
          ? "Existing attendance found for this date. Edit statuses and save to update."
          : "No attendance recorded yet for this date.";

        if (!currentRoster.length) {
          $("#roster-table-wrap").innerHTML = `<div class="empty-state">No students enrolled in this class/section.</div>`;
        } else {
          // Initialize status map on roster items
          currentRoster.forEach((s) => {
            s._status = s.existing_status || "present";
            s._remarks = s.existing_remarks || "";
          });
          renderRosterTable();
        }
        $("#roster-card").classList.remove("hidden");
      } catch (err) {
        showToast(err.message, "error");
      }
    }

    function renderRosterTable() {
      $("#roster-table-wrap").innerHTML = `
        <table>
          <thead>
            <tr>
              <th>Roll #</th>
              <th>Student ID</th>
              <th>Student Name</th>
              <th>Section</th>
              <th>Status</th>
              <th>Remarks</th>
            </tr>
          </thead>
          <tbody>
            ${currentRoster.map((s, idx) => `
              <tr>
                <td><strong>${esc(s.roll_number)}</strong></td>
                <td>${esc(s.student_code)}</td>
                <td>${esc(s.full_name)}</td>
                <td>${esc(s.section_name)}</td>
                <td>
                  <div class="status-toggle" data-idx="${idx}">
                    <button type="button" class="status-pill ${s._status === "present" ? "active-present" : ""}" data-status="present">Present</button>
                    <button type="button" class="status-pill ${s._status === "absent" ? "active-absent" : ""}" data-status="absent">Absent</button>
                    <button type="button" class="status-pill ${s._status === "late" ? "active-late" : ""}" data-status="late">Late</button>
                  </div>
                </td>
                <td>
                  <input type="text" class="remarks-input" data-idx="${idx}" value="${esc(s._remarks)}" placeholder="Optional note" />
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      `;

      $$(".status-toggle", $("#roster-table-wrap")).forEach((group) => {
        const idx = Number(group.dataset.idx);
        $$(".status-pill", group).forEach((btn) => {
          btn.addEventListener("click", () => {
            currentRoster[idx]._status = btn.dataset.status;
            renderRosterTable();
          });
        });
      });

      $$(".remarks-input", $("#roster-table-wrap")).forEach((inp) => {
        inp.addEventListener("input", () => {
          currentRoster[Number(inp.dataset.idx)]._remarks = inp.value;
        });
      });
    }

    $("#load-roster-btn").addEventListener("click", loadRoster);
    $("#mark-all-present-btn").addEventListener("click", () => {
      if (!currentRoster.length) return;
      const existingCount = currentRoster.filter((s) => s.existing_record_id).length;
      openModal("Confirm Mark All Present", `
        <p style="margin:0 0 12px; color:var(--text-secondary);">
          You are about to mark all <strong>${currentRoster.length}</strong> students in
          <strong>${esc(currentAssignment.class_name)} (${esc(currentAssignment.section_name)})</strong> as <strong>Present</strong>.
        </p>
        ${existingCount ? `
          <div class="warning-banner">
            ${existingCount} student(s) already have recorded attendance for ${esc(currentDate)}.
          </div>
        ` : ""}
        <div class="modal-actions">
          <button type="button" class="btn btn-outline" id="confirm-map-cancel">Cancel</button>
          <button type="button" class="btn btn-primary" id="confirm-map-ok">Confirm Mark All Present</button>
        </div>
      `);
      $("#confirm-map-cancel").addEventListener("click", closeModal);
      $("#confirm-map-ok").addEventListener("click", () => {
        currentRoster.forEach((s) => { s._status = "present"; });
        closeModal();
        renderRosterTable();
        showToast("All students set to Present (click Save Attendance to commit)", "info");
      });
    });

    async function executeSaveAttendance() {
      const btn = $("#save-attendance-btn");
      btn.disabled = true;
      btn.textContent = "Saving...";
      try {
        const res = await Api.post("/api/attendance/mark", {
          class_id: currentAssignment.class_id,
          subject_id: currentAssignment.subject_id,
          date: currentDate,
          overwrite_existing: $("#overwrite-toggle").checked,
          records: currentRoster.map((s) => ({
            student_id: s.student_id,
            status: s._status,
            remarks: s._remarks || null,
          })),
        });
        showToast(`Saved! Created: ${res.created}, Updated: ${res.updated}`, "success");
        loadRoster();
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        btn.disabled = false;
        btn.textContent = "Save Attendance";
      }
    }

    $("#save-attendance-btn").addEventListener("click", () => {
      if (!currentRoster.length) return;
      const allowOverwrite = $("#overwrite-toggle").checked;
      const existingRows = currentRoster.filter((s) => s.existing_record_id);
      if (allowOverwrite && existingRows.length > 0) {
        const changedRows = existingRows.filter((s) => s._status !== s.existing_status);
        openModal("Confirm Attendance Overwrite", `
          <div class="warning-banner">
            <strong>${existingRows.length}</strong> existing attendance record(s) for <strong>${esc(currentDate)}</strong> will be overwritten
            (${changedRows.length} status change(s) will be logged to the audit trail).
          </div>
          <div class="table-responsive" style="max-height:200px; overflow-y:auto; margin-bottom:12px;">
            <table>
              <thead><tr><th>Student</th><th>Current</th><th>New</th></tr></thead>
              <tbody>
                ${existingRows.map((s) => `
                  <tr>
                    <td>${esc(s.full_name)} <small class="kpi-sub">(${esc(s.roll_number)})</small></td>
                    <td>${statusBadge(s.existing_status)}</td>
                    <td>${statusBadge(s._status)}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
          <div class="modal-actions">
            <button type="button" class="btn btn-outline" id="confirm-ow-cancel">Cancel</button>
            <button type="button" class="btn btn-primary" id="confirm-ow-ok">Confirm Overwrite &amp; Save</button>
          </div>
        `);
        $("#confirm-ow-cancel").addEventListener("click", closeModal);
        $("#confirm-ow-ok").addEventListener("click", () => {
          closeModal();
          executeSaveAttendance();
        });
        return;
      }
      executeSaveAttendance();
    });

    loadRoster();
  }

  // ==================== ATTENDANCE HISTORY VIEW ====================
  async function openRecordAuditModal(recordId) {
    openModal("Attendance Record Audit Trail", `<div class="empty-state">Loading audit history...</div>`);
    try {
      const logs = await Api.get(`/api/attendance/${recordId}/audit`);
      if (!logs.length) {
        $("#modal-body").innerHTML = `<div class="empty-state">No status modifications have been recorded for this entry.</div>`;
        return;
      }
      $("#modal-body").innerHTML = `
        <div class="table-responsive">
          <table>
            <thead>
              <tr>
                <th>Changed At</th>
                <th>Changed By</th>
                <th>From</th>
                <th>To</th>
                <th>Reason</th>
              </tr>
            </thead>
            <tbody>
              ${logs.map((l) => `
                <tr>
                  <td>${esc(new Date(l.changed_at).toLocaleString())}</td>
                  <td>${esc(l.changed_by_name || "System")}</td>
                  <td>${statusBadge(l.previous_status)}</td>
                  <td>${statusBadge(l.new_status)}</td>
                  <td>${esc(l.reason || "-")}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      `;
    } catch (err) {
      $("#modal-body").innerHTML = `<div class="form-error">${esc(err.message)}</div>`;
    }
  }

  async function renderHistoryView() {
    const content = $("#main-content");
    const canEdit = state.user.role === "admin" || state.user.role === "teacher";
    let currentPage = 1;

    content.innerHTML = `
      <div class="filter-toolbar">
        ${state.user.role !== "student" ? `
          <div class="form-group">
            <label>Search Student</label>
            <input id="hist-search" type="text" placeholder="Name, roll #, or ID" />
          </div>
          <div class="form-group">
            <label>Class</label>
            <select id="hist-class">
              <option value="">All Classes</option>
              ${state.classes.map((c) => `<option value="${c.id}">${esc(c.name)}</option>`).join("")}
            </select>
          </div>
        ` : ""}
        <div class="form-group">
          <label>Subject</label>
          <select id="hist-subject">
            <option value="">All Subjects</option>
            ${state.subjects.map((s) => `<option value="${s.id}">${esc(s.code)} — ${esc(s.name)}</option>`).join("")}
          </select>
        </div>
        <div class="form-group">
          <label>Status</label>
          <select id="hist-status">
            <option value="">All Statuses</option>
            <option value="present">Present</option>
            <option value="absent">Absent</option>
            <option value="late">Late</option>
          </select>
        </div>
        <div class="form-group">
          <label>From Date</label>
          <input id="hist-from" type="date" />
        </div>
        <div class="form-group">
          <label>To Date</label>
          <input id="hist-to" type="date" />
        </div>
        <div class="form-group">
          <label>Sort By</label>
          <select id="hist-sort-by">
            <option value="date">Date</option>
            <option value="student_name">Student Name</option>
            <option value="status">Status</option>
            <option value="updated_at">Last Updated</option>
          </select>
        </div>
        <div class="form-group">
          <label>Order</label>
          <select id="hist-sort-order">
            <option value="desc">Newest / Desc</option>
            <option value="asc">Oldest / Asc</option>
          </select>
        </div>
        <div class="form-group">
          <label>Page Size</label>
          <select id="hist-page-size">
            <option value="10">10 / page</option>
            <option value="25" selected>25 / page</option>
            <option value="50">50 / page</option>
            <option value="100">100 / page</option>
          </select>
        </div>
        <div class="filter-toolbar-actions">
          <button id="hist-apply-btn" class="btn btn-primary btn-sm">Apply</button>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Attendance Records</h3>
          <span id="hist-count" class="kpi-sub"></span>
        </div>
        <div class="table-responsive" id="hist-table-wrap"></div>
        <div id="hist-pagination" class="pagination-bar hidden"></div>
      </div>
    `;

    async function fetchHistory() {
      const params = new URLSearchParams();
      const searchEl = $("#hist-search");
      const classEl = $("#hist-class");
      if (searchEl && searchEl.value.trim()) params.set("search", searchEl.value.trim());
      if (classEl && classEl.value) params.set("class_id", classEl.value);
      if ($("#hist-subject").value) params.set("subject_id", $("#hist-subject").value);
      if ($("#hist-status").value) params.set("status", $("#hist-status").value);
      if ($("#hist-from").value) params.set("date_from", $("#hist-from").value);
      if ($("#hist-to").value) params.set("date_to", $("#hist-to").value);
      params.set("sort_by", $("#hist-sort-by").value);
      params.set("sort_order", $("#hist-sort-order").value);
      params.set("page", String(currentPage));
      params.set("page_size", $("#hist-page-size").value);

      try {
        const res = await Api.get(`/api/attendance/history?${params.toString()}`);
        const rows = Array.isArray(res) ? res : (res.items || []);
        const total = Array.isArray(res) ? rows.length : (res.total ?? rows.length);
        const page = Array.isArray(res) ? 1 : (res.page || 1);
        const totalPages = Array.isArray(res) ? 1 : (res.total_pages || 1);

        $("#hist-count").textContent = `${total} total record(s)`;
        if (!rows.length) {
          $("#hist-table-wrap").innerHTML = `<div class="empty-state">No attendance records match your filters.</div>`;
          $("#hist-pagination").classList.add("hidden");
          return;
        }
        $("#hist-table-wrap").innerHTML = `
          <div class="history-desktop-table">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Student</th>
                  <th>Class</th>
                  <th>Subject</th>
                  <th>Status</th>
                  <th>Remarks</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                ${rows.map((r) => `
                  <tr>
                    <td>${esc(r.date)}</td>
                    <td><strong>${esc(r.student_name)}</strong><br><small class="kpi-sub">${esc(r.student_code)} (Roll ${esc(r.roll_number)})</small></td>
                    <td>${esc(r.class_name)} (${esc(r.section_name)})</td>
                    <td>${esc(r.subject_code)} — ${esc(r.subject_name)}</td>
                    <td>${statusBadge(r.status)}</td>
                    <td>${esc(r.remarks || "-")}</td>
                    <td>
                      <div style="display:flex; gap:6px; flex-wrap:wrap;">
                        ${canEdit ? `<button class="btn btn-outline btn-sm edit-rec-btn" data-id="${r.id}" data-status="${esc(r.status)}" data-remarks="${esc(r.remarks || "")}">Edit</button>` : ""}
                        <button class="btn btn-outline btn-sm audit-rec-btn" data-id="${r.id}">Audit</button>
                      </div>
                    </td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
          <div class="history-mobile-cards">
            ${rows.map((r) => `
              <div class="history-record-card">
                <div class="history-card-top">
                  <div>
                    <div class="history-card-student">${esc(r.student_name)}</div>
                    <div class="history-card-sub">${esc(r.student_code)} &middot; Roll ${esc(r.roll_number)}</div>
                  </div>
                  ${statusBadge(r.status)}
                </div>
                <div class="history-card-meta">
                  <span>${esc(r.date)}</span>
                  <span>&middot;</span>
                  <span>${esc(r.class_name)} (${esc(r.section_name)})</span>
                </div>
                <div class="history-card-subject">${esc(r.subject_code)} &mdash; ${esc(r.subject_name)}</div>
                ${r.remarks ? `<div class="history-card-remarks">Remarks: ${esc(r.remarks)}</div>` : ""}
                <div class="history-card-actions">
                  ${canEdit ? `<button class="btn btn-outline btn-sm edit-rec-btn" data-id="${r.id}" data-status="${esc(r.status)}" data-remarks="${esc(r.remarks || "")}">Edit</button>` : ""}
                  <button class="btn btn-outline btn-sm audit-rec-btn" data-id="${r.id}">Audit</button>
                </div>
              </div>
            `).join("")}
          </div>
        `;

        const pagEl = $("#hist-pagination");
        pagEl.classList.remove("hidden");
        pagEl.innerHTML = `
          <span class="pagination-info">Page <strong>${page}</strong> of <strong>${Math.max(1, totalPages)}</strong> &middot; ${total} record(s)</span>
          <div class="pagination-controls">
            <button id="hist-prev-btn" class="btn btn-outline btn-sm" ${page <= 1 ? "disabled" : ""}>Previous</button>
            <button id="hist-next-btn" class="btn btn-outline btn-sm" ${page >= totalPages ? "disabled" : ""}>Next</button>
          </div>
        `;
        $("#hist-prev-btn").addEventListener("click", () => {
          if (currentPage > 1) { currentPage--; fetchHistory(); }
        });
        $("#hist-next-btn").addEventListener("click", () => {
          if (currentPage < totalPages) { currentPage++; fetchHistory(); }
        });

        $$(".audit-rec-btn", $("#hist-table-wrap")).forEach((btn) => {
          btn.addEventListener("click", () => openRecordAuditModal(btn.dataset.id));
        });

        if (canEdit) {
          $$(".edit-rec-btn", $("#hist-table-wrap")).forEach((btn) => {
            btn.addEventListener("click", () => {
              openModal("Correct Attendance Record", `
                <form id="edit-rec-form">
                  <div class="form-group" style="margin-bottom:14px;">
                    <label>Status</label>
                    <select id="edit-rec-status">
                      <option value="present" ${btn.dataset.status === "present" ? "selected" : ""}>Present</option>
                      <option value="absent" ${btn.dataset.status === "absent" ? "selected" : ""}>Absent</option>
                      <option value="late" ${btn.dataset.status === "late" ? "selected" : ""}>Late</option>
                    </select>
                  </div>
                  <div class="form-group" style="margin-bottom:14px;">
                    <label>Remarks</label>
                    <input id="edit-rec-remarks" type="text" value="${esc(btn.dataset.remarks)}" placeholder="Optional remarks" />
                  </div>
                  <div class="form-group">
                    <label>Audit Reason (Optional)</label>
                    <input id="edit-rec-reason" type="text" placeholder="Why was this status changed?" />
                  </div>
                  <div class="modal-actions">
                    <button type="button" class="btn btn-outline" id="cancel-modal-btn">Cancel</button>
                    <button type="submit" class="btn btn-primary">Save Correction</button>
                  </div>
                </form>
              `);
              $("#cancel-modal-btn").addEventListener("click", closeModal);
              $("#edit-rec-form").addEventListener("submit", async (e) => {
                e.preventDefault();
                try {
                  await Api.put(`/api/attendance/${btn.dataset.id}`, {
                    status: $("#edit-rec-status").value,
                    remarks: $("#edit-rec-remarks").value.trim() || null,
                    reason: $("#edit-rec-reason").value.trim() || null,
                  });
                  closeModal();
                  showToast("Attendance record updated", "success");
                  fetchHistory();
                } catch (err) {
                  showToast(err.message, "error");
                }
              });
            });
          });
        }
      } catch (err) {
        showToast(err.message, "error");
      }
    }

    $("#hist-apply-btn").addEventListener("click", () => { currentPage = 1; fetchHistory(); });
    $("#hist-page-size").addEventListener("change", () => { currentPage = 1; fetchHistory(); });
    $("#hist-sort-by").addEventListener("change", () => { currentPage = 1; fetchHistory(); });
    $("#hist-sort-order").addEventListener("change", () => { currentPage = 1; fetchHistory(); });
    fetchHistory();
  }

  // ==================== LOW ATTENDANCE ALERTS VIEW ====================
  async function renderAlertsView() {
    const content = $("#main-content");
    const isStaff = state.user.role === "admin" || state.user.role === "teacher";
    let activeTab = isStaff ? "flagged" : "history";

    async function loadAndRender() {
      try {
        const [flagged, history] = await Promise.all([
          isStaff ? Api.get("/api/alerts/low-attendance") : Promise.resolve([]),
          Api.get("/api/alerts/history"),
        ]);

        content.innerHTML = `
          ${isStaff ? `
            <div class="tab-bar">
              <button class="tab-btn ${activeTab === "flagged" ? "active" : ""}" data-tab="flagged">
                Students Below Threshold (${flagged.length})
              </button>
              <button class="tab-btn ${activeTab === "history" ? "active" : ""}" data-tab="history">
                Notification History (${history.length})
              </button>
            </div>
          ` : ""}

          ${activeTab === "flagged" && isStaff ? `
            <div class="card">
              <div class="card-header">
                <h3 class="card-title">Create Tracked Notification Records</h3>
              </div>
              <div class="card-body">
                <div class="policy-banner">
                  Notifications are logged and tracked in EduTrack (status: <strong>Pending</strong>) for institutional follow-up. External email/SMS providers are not connected.
                </div>
                <div class="form-grid" style="margin-bottom:16px;">
                  <div class="form-group">
                    <label>Notification Channel</label>
                    <select id="alert-channel">
                      <option value="in_app">In-App Notice</option>
                      <option value="email_queued">Email Queue (Tracked)</option>
                      <option value="sms_queued">SMS Queue (Tracked)</option>
                    </select>
                  </div>
                  <div class="form-group" style="grid-column: span 2;">
                    <label>Custom Message (Optional)</label>
                    <input id="alert-msg" type="text" placeholder="Leave blank for automatic threshold warning message" />
                  </div>
                  <div class="form-group">
                    <button id="send-alerts-btn" class="btn btn-primary">Create Notification Record(s)</button>
                  </div>
                </div>
                <div class="table-responsive">
                  ${flagged.length ? `
                    <table>
                      <thead>
                        <tr>
                          <th style="width:40px;"><input type="checkbox" id="select-all-alerts" style="width:auto;" /></th>
                          <th>Student</th>
                          <th>Class / Section</th>
                          <th>Email / Guardian</th>
                          <th>Attendance</th>
                          <th>Latest Alert</th>
                        </tr>
                      </thead>
                      <tbody>
                        ${flagged.map((st) => `
                          <tr>
                            <td><input type="checkbox" class="alert-stu-cb" value="${st.student_id}" style="width:auto;" /></td>
                            <td><strong>${esc(st.student_name)}</strong><br><small class="kpi-sub">${esc(st.student_code)}</small></td>
                            <td>${esc(st.class_name)} (${esc(st.section_name)})</td>
                            <td>${esc(st.email)}<br><small class="kpi-sub">${esc(st.guardian_contact || "No guardian contact")}</small></td>
                            <td><span class="badge badge-absent">${st.attendance_percentage}%</span><br><small class="kpi-sub">${st.present_count}/${st.total_days} days</small></td>
                            <td>${st.latest_alert_status ? `<span class="badge badge-${esc(st.latest_alert_status)}">${esc(st.latest_alert_status)}</span>` : `<span class="kpi-sub">None</span>`}</td>
                          </tr>
                        `).join("")}
                      </tbody>
                    </table>
                  ` : `<div class="empty-state">All students meet the current attendance threshold.</div>`}
                </div>
              </div>
            </div>
          ` : `
            <div class="card">
              <div class="card-header">
                <h3 class="card-title">Notification History</h3>
                <span class="kpi-sub">${history.length} record(s)</span>
              </div>
              <div class="table-responsive">
                ${history.length ? `
                  <table>
                    <thead>
                      <tr>
                        <th>Date</th>
                        <th>Student</th>
                        <th>Recipient</th>
                        <th>Channel</th>
                        <th>Message</th>
                        <th>Status</th>
                        <th>Action</th>
                      </tr>
                    </thead>
                    <tbody>
                      ${history.map((a) => `
                        <tr>
                          <td>${esc(new Date(a.created_at).toLocaleString())}</td>
                          <td><strong>${esc(a.student_name)}</strong><br><small class="kpi-sub">${esc(a.class_name)} (${esc(a.section_name)})</small></td>
                          <td>${esc(a.recipient)}</td>
                          <td><span class="badge badge-info">${esc(a.channel)}</span></td>
                          <td style="max-width:280px;">${esc(a.message)}</td>
                          <td><span class="badge badge-${esc(a.status)}">${esc(a.status)}</span></td>
                          <td>
                            ${a.status !== "acknowledged"
                              ? `<button class="btn btn-outline btn-sm ack-alert-btn" data-id="${a.id}">Acknowledge</button>`
                              : `<small class="kpi-sub">By ${esc(a.acknowledged_by_name || "User")}</small>`}
                          </td>
                        </tr>
                      `).join("")}
                    </tbody>
                  </table>
                ` : `<div class="empty-state">No attendance alerts recorded yet.</div>`}
              </div>
            </div>
          `}
        `;

        $$(".tab-btn", content).forEach((btn) => {
          btn.addEventListener("click", () => {
            activeTab = btn.dataset.tab;
            window.scrollTo({ top: 0, behavior: "auto" });
            loadAndRender();
          });
        });

        const selectAll = $("#select-all-alerts");
        if (selectAll) {
          selectAll.addEventListener("change", () => {
            $$(".alert-stu-cb").forEach((cb) => { cb.checked = selectAll.checked; });
          });
        }

        const sendBtn = $("#send-alerts-btn");
        if (sendBtn) {
          sendBtn.addEventListener("click", async () => {
            const selected = $$(".alert-stu-cb:checked").map((cb) => Number(cb.value));
            if (!selected.length) {
              showToast("Select at least one student to notify", "error");
              return;
            }
            try {
              const res = await Api.post("/api/alerts/notify", {
                student_ids: selected,
                channel: $("#alert-channel").value,
                custom_message: $("#alert-msg").value.trim() || null,
              });
              showToast(`Created ${res.length} notification record(s)`, "success");
              activeTab = "history";
              window.scrollTo({ top: 0, behavior: "auto" });
              loadAndRender();
            } catch (err) {
              showToast(err.message, "error");
            }
          });
        }

        $$(".ack-alert-btn", content).forEach((btn) => {
          btn.addEventListener("click", async () => {
            try {
              await Api.put(`/api/alerts/${btn.dataset.id}/acknowledge`, {});
              showToast("Alert acknowledged", "success");
              loadAndRender();
            } catch (err) {
              showToast(err.message, "error");
            }
          });
        });
      } catch (err) {
        content.innerHTML = `<div class="form-error">${esc(err.message)}</div>`;
      }
    }

    loadAndRender();
  }

  // ==================== AUDIT TRAIL VIEW (ADMIN / TEACHER) ====================
  async function renderAuditView() {
    const content = $("#main-content");
    try {
      const logs = await Api.get("/api/attendance/audit");
      content.innerHTML = `
        <div class="card">
          <div class="card-header">
            <h3 class="card-title">Attendance Modification Audit Trail</h3>
            <span class="kpi-sub">Read-only immutable log &middot; ${logs.length} entry(s)</span>
          </div>
          <div class="table-responsive">
            ${logs.length ? `
              <table>
                <thead>
                  <tr>
                    <th>Timestamp</th>
                    <th>Record ID</th>
                    <th>Modified By</th>
                    <th>Previous Status</th>
                    <th>New Status</th>
                    <th>Reason</th>
                  </tr>
                </thead>
                <tbody>
                  ${logs.map((l) => `
                    <tr>
                      <td>${esc(new Date(l.changed_at).toLocaleString())}</td>
                      <td>#${l.attendance_record_id}</td>
                      <td>${esc(l.changed_by_name || "System")}</td>
                      <td>${statusBadge(l.previous_status)}</td>
                      <td>${statusBadge(l.new_status)}</td>
                      <td>${esc(l.reason || "-")}</td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
            ` : `<div class="empty-state">No attendance status modifications have been recorded yet.</div>`}
          </div>
        </div>
      `;
    } catch (err) {
      content.innerHTML = `<div class="form-error">${esc(err.message)}</div>`;
    }
  }

  // ==================== SYSTEM SETTINGS VIEW (ADMIN) ====================
  async function renderSettingsAdminView() {
    const content = $("#main-content");
    try {
      const s = await Api.get("/api/settings");
      content.innerHTML = `
        <div class="card" style="max-width: 680px;">
          <div class="card-header">
            <h3 class="card-title">Institutional Configuration</h3>
            <span class="kpi-sub">Admin Only</span>
          </div>
          <div class="card-body">
            <form id="settings-form">
              <div class="form-group" style="margin-bottom:14px;">
                <label>Institution Name</label>
                <input id="set-inst" type="text" value="${esc(s.institution_name)}" required minlength="2" maxlength="120" />
              </div>
              <div class="form-grid" style="margin-bottom:14px;">
                <div class="form-group">
                  <label>Low Attendance Threshold (%)</label>
                  <input id="set-thresh" type="number" step="0.1" min="0" max="100" value="${esc(s.low_attendance_threshold)}" required />
                </div>
                <div class="form-group">
                  <label>Default Semester</label>
                  <input id="set-sem" type="text" value="${esc(s.default_semester)}" required minlength="2" maxlength="32" />
                </div>
                <div class="form-group">
                  <label>Default Academic Year</label>
                  <input id="set-year" type="text" value="${esc(s.default_academic_year)}" required minlength="4" maxlength="32" />
                </div>
              </div>
              <div id="settings-error" class="form-error hidden"></div>
              <div style="display:flex; justify-content:flex-end;">
                <button type="submit" class="btn btn-primary">Save Settings</button>
              </div>
            </form>
          </div>
        </div>
      `;

      $("#settings-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const errEl = $("#settings-error");
        errEl.classList.add("hidden");
        try {
          const updated = await Api.put("/api/settings", {
            institution_name: $("#set-inst").value.trim(),
            low_attendance_threshold: Number($("#set-thresh").value),
            default_semester: $("#set-sem").value.trim(),
            default_academic_year: $("#set-year").value.trim(),
          });
          showToast(`Settings saved (Threshold: ${updated.low_attendance_threshold}%)`, "success");
        } catch (err) {
          errEl.textContent = err.message;
          errEl.classList.remove("hidden");
        }
      });
    } catch (err) {
      content.innerHTML = `<div class="form-error">${esc(err.message)}</div>`;
    }
  }

  // ==================== REPORTS & EXPORT VIEW ====================
  async function renderReportsView() {
    const content = $("#main-content");
    let studentsList = [];
    if (state.user.role === "admin") {
      try {
        studentsList = await Api.get("/api/admin/students");
      } catch {}
    }

    content.innerHTML = `
      <div class="card no-print">
        <div class="card-header">
          <h3 class="card-title">Report Filters</h3>
          <div style="display:flex; gap:8px;">
            <button id="rep-print-btn" class="btn btn-outline btn-sm">Print Report</button>
            <button id="rep-csv-btn" class="btn btn-navy btn-sm">Export CSV</button>
          </div>
        </div>
        <div class="card-body">
          <div class="form-grid">
            ${state.user.role === "admin" ? `
              <div class="form-group">
                <label>Individual Student</label>
                <select id="rep-student">
                  <option value="">All Students</option>
                  ${studentsList.map((s) => `<option value="${s.id}">${esc(s.full_name)} (${esc(s.student_code)})</option>`).join("")}
                </select>
              </div>
            ` : ""}
            <div class="form-group">
              <label>Class</label>
              <select id="rep-class">
                <option value="">All Classes</option>
                ${state.classes.map((c) => `<option value="${c.id}">${esc(c.name)}</option>`).join("")}
              </select>
            </div>
            <div class="form-group">
              <label>Subject</label>
              <select id="rep-subject">
                <option value="">All Subjects</option>
                ${state.subjects.map((s) => `<option value="${s.id}">${esc(s.code)} — ${esc(s.name)}</option>`).join("")}
              </select>
            </div>
            <div class="form-group">
              <label>Specific Date</label>
              <input id="rep-date" type="date" />
            </div>
            <div class="form-group">
              <label>Month</label>
              <input id="rep-month" type="month" />
            </div>
            <div class="form-group">
              <label>Semester</label>
              <input id="rep-semester" type="text" placeholder="e.g. Fall 2026" />
            </div>
            <div class="form-group">
              <button id="rep-generate-btn" class="btn btn-primary">Generate Report</button>
            </div>
          </div>
        </div>
      </div>

      <div id="report-output"></div>
    `;

    function buildQuery() {
      const p = new URLSearchParams();
      const st = $("#rep-student");
      if (st && st.value) p.set("student_id", st.value);
      if ($("#rep-class").value) p.set("class_id", $("#rep-class").value);
      if ($("#rep-subject").value) p.set("subject_id", $("#rep-subject").value);
      if ($("#rep-date").value) p.set("date", $("#rep-date").value);
      if ($("#rep-month").value) p.set("month", $("#rep-month").value);
      if ($("#rep-semester").value.trim()) p.set("semester", $("#rep-semester").value.trim());
      return p.toString();
    }

    async function loadReport() {
      try {
        const data = await Api.get(`/api/reports/attendance?${buildQuery()}`);
        const s = data.summary;
        $("#report-output").innerHTML = `
          <div class="policy-banner">${esc(s.policy_note)}</div>

          <div class="kpi-grid">
            <div class="kpi-card">
              <div class="kpi-label">Total Recorded Days</div>
              <div class="kpi-value">${s.total_recorded_days}</div>
            </div>
            <div class="kpi-card">
              <div class="kpi-label">Present Count</div>
              <div class="kpi-value success">${s.present_count}</div>
            </div>
            <div class="kpi-card">
              <div class="kpi-label">Absent Count</div>
              <div class="kpi-value danger">${s.absent_count}</div>
            </div>
            <div class="kpi-card">
              <div class="kpi-label">Late Count</div>
              <div class="kpi-value warning">${s.late_count}</div>
            </div>
            <div class="kpi-card">
              <div class="kpi-label">Attendance %</div>
              <div class="kpi-value accent">${s.attendance_percentage.toFixed(2)}%</div>
            </div>
          </div>

          <div class="card">
            <div class="card-header"><h3 class="card-title">Student Attendance Breakdown</h3></div>
            <div class="table-responsive">
              ${data.students.length ? `
                <table>
                  <thead>
                    <tr>
                      <th>Student ID</th>
                      <th>Roll #</th>
                      <th>Name</th>
                      <th>Class</th>
                      <th>Total</th>
                      <th>Present</th>
                      <th>Absent</th>
                      <th>Late</th>
                      <th>Attendance %</th>
                      <th>Standing</th>
                    </tr>
                  </thead>
                  <tbody>
                    ${data.students.map((r) => `
                      <tr>
                        <td>${esc(r.student_code)}</td>
                        <td>${esc(r.roll_number)}</td>
                        <td><strong>${esc(r.student_name)}</strong></td>
                        <td>${esc(r.class_name)} (${esc(r.section_name)})</td>
                        <td>${r.total_days}</td>
                        <td>${r.present_count}</td>
                        <td>${r.absent_count}</td>
                        <td>${r.late_count}</td>
                        <td><strong>${r.attendance_percentage.toFixed(2)}%</strong></td>
                        <td>${r.is_low_attendance ? `<span class="badge badge-absent">Low (&lt;${s.threshold}%)</span>` : `<span class="badge badge-present">Good</span>`}</td>
                      </tr>
                    `).join("")}
                  </tbody>
                </table>
              ` : `<div class="empty-state">No records match the selected filters.</div>`}
            </div>
          </div>
        `;
      } catch (err) {
        showToast(err.message, "error");
      }
    }

    $("#rep-generate-btn").addEventListener("click", loadReport);
    $("#rep-print-btn").addEventListener("click", () => window.print());
    $("#rep-csv-btn").addEventListener("click", async () => {
      try {
        await Api.downloadCsv(`/api/reports/attendance/export?${buildQuery()}`);
        showToast("CSV report downloaded", "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    loadReport();
  }

  // ==================== ADMIN: STUDENTS ====================
  async function renderStudentsAdminView() {
    const content = $("#main-content");
    content.innerHTML = `
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Student Directory</h3>
          <button id="add-student-btn" class="btn btn-primary btn-sm">+ Add Student</button>
        </div>
        <div class="card-body">
          <div class="form-grid" style="margin-bottom:16px;">
            <div class="form-group">
              <label>Search</label>
              <input id="stu-search" type="text" placeholder="Name, ID, roll #, or email" />
            </div>
            <div class="form-group">
              <label>Class</label>
              <select id="stu-filter-class">
                <option value="">All Classes</option>
                ${state.classes.map((c) => `<option value="${c.id}">${esc(c.name)}</option>`).join("")}
              </select>
            </div>
            <div class="form-group">
              <button id="stu-filter-btn" class="btn btn-navy">Search</button>
            </div>
          </div>
          <div class="table-responsive" id="students-table-wrap"></div>
        </div>
      </div>
    `;

    async function loadStudents() {
      const p = new URLSearchParams();
      if ($("#stu-search").value.trim()) p.set("search", $("#stu-search").value.trim());
      if ($("#stu-filter-class").value) p.set("class_id", $("#stu-filter-class").value);
      try {
        const list = await Api.get(`/api/admin/students?${p.toString()}`);
        if (!list.length) {
          $("#students-table-wrap").innerHTML = `<div class="empty-state">No students found.</div>`;
          return;
        }
        $("#students-table-wrap").innerHTML = `
          <table>
            <thead>
              <tr>
                <th>Student ID</th>
                <th>Roll #</th>
                <th>Full Name</th>
                <th>Class &amp; Section</th>
                <th>Email / Contact</th>
                <th>Attendance %</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              ${list.map((s) => `
                <tr>
                  <td><strong>${esc(s.student_code)}</strong></td>
                  <td>${esc(s.roll_number)}</td>
                  <td>${esc(s.full_name)}<br><small class="kpi-sub">@${esc(s.username)}</small></td>
                  <td>${esc(s.class_name)} — Sec ${esc(s.section_name)}</td>
                  <td>${esc(s.email)}<br><small class="kpi-sub">${esc(s.contact || "-")}</small></td>
                  <td><span class="badge ${s.attendance_percentage < 75 ? "badge-absent" : "badge-present"}">${s.attendance_percentage.toFixed(1)}%</span></td>
                  <td>
                    <button class="btn btn-outline btn-sm edit-stu-btn" data-id="${s.id}">Edit</button>
                    <button class="btn btn-danger btn-sm del-stu-btn" data-id="${s.id}" data-name="${esc(s.full_name)}">Delete</button>
                  </td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        `;

        $$(".edit-stu-btn").forEach((btn) => {
          btn.addEventListener("click", () => {
            const stu = list.find((x) => x.id === Number(btn.dataset.id));
            openStudentModal(stu);
          });
        });

        $$(".del-stu-btn").forEach((btn) => {
          btn.addEventListener("click", async () => {
            if (!confirm(`Delete student ${btn.dataset.name}? This will also remove their attendance records.`)) return;
            try {
              await Api.delete(`/api/admin/students/${btn.dataset.id}`);
              showToast("Student deleted", "success");
              loadStudents();
            } catch (err) {
              showToast(err.message, "error");
            }
          });
        });
      } catch (err) {
        showToast(err.message, "error");
      }
    }

    function openStudentModal(existing = null) {
      const isEdit = Boolean(existing);
      const selectedClassId = existing ? existing.class_id : (state.classes[0]?.id || "");
      const renderSectionsForClass = (cid, selectedSecId) => {
        const secs = state.sections.filter((sec) => sec.class_id === Number(cid));
        return secs.map((sec) => `<option value="${sec.id}" ${Number(selectedSecId) === sec.id ? "selected" : ""}>Section ${esc(sec.name)}</option>`).join("");
      };

      openModal(isEdit ? "Edit Student" : "Add New Student", `
        <form id="student-modal-form">
          <div class="form-grid">
            ${!isEdit ? `
              <div class="form-group">
                <label>Username</label>
                <input id="sm-username" required minlength="3" />
              </div>
            ` : ""}
            <div class="form-group">
              <label>Full Name</label>
              <input id="sm-fullname" required value="${esc(existing?.full_name || "")}" />
            </div>
            <div class="form-group">
              <label>Email</label>
              <input id="sm-email" type="email" required value="${esc(existing?.email || "")}" />
            </div>
            <div class="form-group">
              <label>Student Code</label>
              <input id="sm-code" required value="${esc(existing?.student_code || "")}" placeholder="e.g. STU-1011" />
            </div>
            <div class="form-group">
              <label>Roll Number</label>
              <input id="sm-roll" required value="${esc(existing?.roll_number || "")}" placeholder="e.g. 07" />
            </div>
            <div class="form-group">
              <label>Class</label>
              <select id="sm-class" required>
                ${state.classes.map((c) => `<option value="${c.id}" ${Number(selectedClassId) === c.id ? "selected" : ""}>${esc(c.name)}</option>`).join("")}
              </select>
            </div>
            <div class="form-group">
              <label>Section</label>
              <select id="sm-section" required>
                ${renderSectionsForClass(selectedClassId, existing?.section_id)}
              </select>
            </div>
            <div class="form-group">
              <label>Contact</label>
              <input id="sm-contact" value="${esc(existing?.contact || "")}" />
            </div>
            <div class="form-group">
              <label>${isEdit ? "New Password (optional)" : "Password"}</label>
              <input id="sm-password" type="password" ${isEdit ? "" : 'value="Student@123" required'} minlength="6" />
            </div>
          </div>
          <div class="modal-actions">
            <button type="button" class="btn btn-outline" id="sm-cancel">Cancel</button>
            <button type="submit" class="btn btn-primary">${isEdit ? "Save Changes" : "Create Student"}</button>
          </div>
        </form>
      `);

      $("#sm-cancel").addEventListener("click", closeModal);
      $("#sm-class").addEventListener("change", (e) => {
        $("#sm-section").innerHTML = renderSectionsForClass(e.target.value, null);
      });

      $("#student-modal-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          const payload = {
            full_name: $("#sm-fullname").value.trim(),
            email: $("#sm-email").value.trim(),
            student_code: $("#sm-code").value.trim(),
            roll_number: $("#sm-roll").value.trim(),
            class_id: Number($("#sm-class").value),
            section_id: Number($("#sm-section").value),
            contact: $("#sm-contact").value.trim() || null,
          };
          const pw = $("#sm-password").value;
          if (pw) payload.password = pw;

          if (isEdit) {
            await Api.put(`/api/admin/students/${existing.id}`, payload);
            showToast("Student updated", "success");
          } else {
            payload.username = $("#sm-username").value.trim();
            await Api.post("/api/admin/students", payload);
            showToast("Student created", "success");
          }
          closeModal();
          loadStudents();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    }

    $("#add-student-btn").addEventListener("click", () => openStudentModal(null));
    $("#stu-filter-btn").addEventListener("click", loadStudents);
    loadStudents();
  }

  // ==================== ADMIN: TEACHERS ====================
  async function renderTeachersAdminView() {
    const content = $("#main-content");
    content.innerHTML = `
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Faculty &amp; Teachers</h3>
          <button id="add-teacher-btn" class="btn btn-primary btn-sm">+ Add Teacher</button>
        </div>
        <div class="card-body">
          <div class="form-grid" style="margin-bottom:16px;">
            <div class="form-group">
              <label>Search</label>
              <input id="tch-search" type="text" placeholder="Name, employee code, or department" />
            </div>
            <div class="form-group">
              <button id="tch-filter-btn" class="btn btn-navy">Search</button>
            </div>
          </div>
          <div class="table-responsive" id="teachers-table-wrap"></div>
        </div>
      </div>
    `;

    async function loadTeachers() {
      const q = $("#tch-search").value.trim();
      const url = q ? `/api/admin/teachers?search=${encodeURIComponent(q)}` : "/api/admin/teachers";
      try {
        const list = await Api.get(url);
        $("#teachers-table-wrap").innerHTML = list.length ? `
          <table>
            <thead>
              <tr>
                <th>Employee Code</th>
                <th>Name</th>
                <th>Department</th>
                <th>Email / Contact</th>
                <th>Assigned Subjects</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              ${list.map((t) => `
                <tr>
                  <td><strong>${esc(t.employee_code)}</strong></td>
                  <td>${esc(t.full_name)}<br><small class="kpi-sub">@${esc(t.username)}</small></td>
                  <td>${esc(t.department)}</td>
                  <td>${esc(t.email)}<br><small class="kpi-sub">${esc(t.contact || "-")}</small></td>
                  <td><span class="badge badge-info">${t.assigned_subjects_count}</span></td>
                  <td>
                    <button class="btn btn-outline btn-sm edit-tch-btn" data-id="${t.id}">Edit</button>
                    <button class="btn btn-danger btn-sm del-tch-btn" data-id="${t.id}" data-name="${esc(t.full_name)}">Delete</button>
                  </td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        ` : `<div class="empty-state">No teachers found.</div>`;

        $$(".edit-tch-btn").forEach((btn) => {
          btn.addEventListener("click", () => openTeacherModal(list.find((x) => x.id === Number(btn.dataset.id))));
        });
        $$(".del-tch-btn").forEach((btn) => {
          btn.addEventListener("click", async () => {
            if (!confirm(`Delete teacher ${btn.dataset.name}?`)) return;
            try {
              await Api.delete(`/api/admin/teachers/${btn.dataset.id}`);
              showToast("Teacher deleted", "success");
              loadTeachers();
            } catch (err) {
              showToast(err.message, "error");
            }
          });
        });
      } catch (err) {
        showToast(err.message, "error");
      }
    }

    function openTeacherModal(existing = null) {
      const isEdit = Boolean(existing);
      openModal(isEdit ? "Edit Teacher" : "Add New Teacher", `
        <form id="teacher-modal-form">
          <div class="form-grid">
            ${!isEdit ? `<div class="form-group"><label>Username</label><input id="tm-username" required minlength="3" /></div>` : ""}
            <div class="form-group"><label>Full Name</label><input id="tm-fullname" required value="${esc(existing?.full_name || "")}" /></div>
            <div class="form-group"><label>Email</label><input id="tm-email" type="email" required value="${esc(existing?.email || "")}" /></div>
            <div class="form-group"><label>Employee Code</label><input id="tm-code" required value="${esc(existing?.employee_code || "")}" placeholder="TCH-104" /></div>
            <div class="form-group"><label>Department</label><input id="tm-dept" required value="${esc(existing?.department || "Computer Science")}" /></div>
            <div class="form-group"><label>Contact</label><input id="tm-contact" value="${esc(existing?.contact || "")}" /></div>
            <div class="form-group">
              <label>${isEdit ? "New Password (optional)" : "Password"}</label>
              <input id="tm-password" type="password" ${isEdit ? "" : 'value="Teacher@123" required'} minlength="6" />
            </div>
          </div>
          <div class="modal-actions">
            <button type="button" class="btn btn-outline" id="tm-cancel">Cancel</button>
            <button type="submit" class="btn btn-primary">${isEdit ? "Save Changes" : "Create Teacher"}</button>
          </div>
        </form>
      `);
      $("#tm-cancel").addEventListener("click", closeModal);
      $("#teacher-modal-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          const payload = {
            full_name: $("#tm-fullname").value.trim(),
            email: $("#tm-email").value.trim(),
            employee_code: $("#tm-code").value.trim(),
            department: $("#tm-dept").value.trim(),
            contact: $("#tm-contact").value.trim() || null,
          };
          const pw = $("#tm-password").value;
          if (pw) payload.password = pw;
          if (isEdit) {
            await Api.put(`/api/admin/teachers/${existing.id}`, payload);
            showToast("Teacher updated", "success");
          } else {
            payload.username = $("#tm-username").value.trim();
            await Api.post("/api/admin/teachers", payload);
            showToast("Teacher created", "success");
          }
          closeModal();
          loadTeachers();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    }

    $("#add-teacher-btn").addEventListener("click", () => openTeacherModal(null));
    $("#tch-filter-btn").addEventListener("click", loadTeachers);
    loadTeachers();
  }

  // ==================== ADMIN: CLASSES & SECTIONS ====================
  async function renderClassesAdminView() {
    const content = $("#main-content");
    content.innerHTML = `
      <div class="grid-equal">
        <div class="card">
          <div class="card-header">
            <h3 class="card-title">Classes</h3>
            <button id="add-class-btn" class="btn btn-primary btn-sm">+ Add Class</button>
          </div>
          <div class="table-responsive" id="classes-table-wrap"></div>
        </div>
        <div class="card">
          <div class="card-header">
            <h3 class="card-title">Sections</h3>
            <button id="add-section-btn" class="btn btn-primary btn-sm">+ Add Section</button>
          </div>
          <div class="table-responsive" id="sections-table-wrap"></div>
        </div>
      </div>
    `;

    async function refresh() {
      await loadAcademicMetadata();
      const [classes, sections] = await Promise.all([
        Api.get("/api/admin/classes"),
        Api.get("/api/admin/sections"),
      ]);

      $("#classes-table-wrap").innerHTML = classes.length ? `
        <table>
          <thead><tr><th>Name</th><th>Year / Semester</th><th>Students</th><th>Action</th></tr></thead>
          <tbody>
            ${classes.map((c) => `
              <tr>
                <td><strong>${esc(c.name)}</strong></td>
                <td>${esc(c.academic_year)} &bull; ${esc(c.semester)}</td>
                <td>${c.student_count}</td>
                <td><button class="btn btn-danger btn-sm del-cls-btn" data-id="${c.id}">Delete</button></td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      ` : `<div class="empty-state">No classes created.</div>`;

      $("#sections-table-wrap").innerHTML = sections.length ? `
        <table>
          <thead><tr><th>Class</th><th>Section</th><th>Capacity</th><th>Students</th><th>Action</th></tr></thead>
          <tbody>
            ${sections.map((s) => `
              <tr>
                <td>${esc(s.class_name)}</td>
                <td><strong>${esc(s.name)}</strong></td>
                <td>${s.capacity}</td>
                <td>${s.student_count}</td>
                <td><button class="btn btn-danger btn-sm del-sec-btn" data-id="${s.id}">Delete</button></td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      ` : `<div class="empty-state">No sections created.</div>`;

      $$(".del-cls-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await Api.delete(`/api/admin/classes/${btn.dataset.id}`);
            showToast("Class deleted", "success");
            refresh();
          } catch (err) { showToast(err.message, "error"); }
        });
      });

      $$(".del-sec-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await Api.delete(`/api/admin/sections/${btn.dataset.id}`);
            showToast("Section deleted", "success");
            refresh();
          } catch (err) { showToast(err.message, "error"); }
        });
      });
    }

    $("#add-class-btn").addEventListener("click", () => {
      openModal("Create Class", `
        <form id="cls-form">
          <div class="form-group" style="margin-bottom:12px;"><label>Class Name</label><input id="cf-name" required placeholder="e.g. BSCS-6" /></div>
          <div class="form-group" style="margin-bottom:12px;"><label>Academic Year</label><input id="cf-year" value="2026-2027" required /></div>
          <div class="form-group" style="margin-bottom:12px;"><label>Semester</label><input id="cf-sem" value="Fall 2026" required /></div>
          <div class="modal-actions">
            <button type="button" class="btn btn-outline" id="cf-cancel">Cancel</button>
            <button type="submit" class="btn btn-primary">Create</button>
          </div>
        </form>
      `);
      $("#cf-cancel").addEventListener("click", closeModal);
      $("#cls-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          await Api.post("/api/admin/classes", {
            name: $("#cf-name").value.trim(),
            academic_year: $("#cf-year").value.trim(),
            semester: $("#cf-sem").value.trim(),
          });
          closeModal();
          showToast("Class created", "success");
          refresh();
        } catch (err) { showToast(err.message, "error"); }
      });
    });

    $("#add-section-btn").addEventListener("click", () => {
      openModal("Create Section", `
        <form id="sec-form">
          <div class="form-group" style="margin-bottom:12px;">
            <label>Class</label>
            <select id="sf-class" required>
              ${state.classes.map((c) => `<option value="${c.id}">${esc(c.name)}</option>`).join("")}
            </select>
          </div>
          <div class="form-group" style="margin-bottom:12px;"><label>Section Name</label><input id="sf-name" required placeholder="e.g. C" /></div>
          <div class="form-group" style="margin-bottom:12px;"><label>Capacity</label><input id="sf-cap" type="number" value="45" min="1" required /></div>
          <div class="modal-actions">
            <button type="button" class="btn btn-outline" id="sf-cancel">Cancel</button>
            <button type="submit" class="btn btn-primary">Create</button>
          </div>
        </form>
      `);
      $("#sf-cancel").addEventListener("click", closeModal);
      $("#sec-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          await Api.post("/api/admin/sections", {
            class_id: Number($("#sf-class").value),
            name: $("#sf-name").value.trim(),
            capacity: Number($("#sf-cap").value),
          });
          closeModal();
          showToast("Section created", "success");
          refresh();
        } catch (err) { showToast(err.message, "error"); }
      });
    });

    refresh();
  }

  // ==================== ADMIN: SUBJECTS & ASSIGNMENTS ====================
  async function renderSubjectsAdminView() {
    const content = $("#main-content");
    content.innerHTML = `
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Subjects</h3>
          <button id="add-subj-btn" class="btn btn-primary btn-sm">+ Add Subject</button>
        </div>
        <div class="table-responsive" id="subjects-table-wrap"></div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Teacher-Class-Subject Assignments</h3>
          <button id="add-assign-btn" class="btn btn-navy btn-sm">+ Assign Teacher</button>
        </div>
        <div class="table-responsive" id="assignments-table-wrap"></div>
      </div>
    `;

    let teachersList = [];
    async function refresh() {
      await loadAcademicMetadata();
      const [subjects, assignments, teachers] = await Promise.all([
        Api.get("/api/admin/subjects"),
        Api.get("/api/admin/assignments"),
        Api.get("/api/admin/teachers"),
      ]);
      teachersList = teachers;

      $("#subjects-table-wrap").innerHTML = subjects.length ? `
        <table>
          <thead><tr><th>Code</th><th>Subject Name</th><th>Class</th><th>Semester</th><th>Credits</th><th>Action</th></tr></thead>
          <tbody>
            ${subjects.map((s) => `
              <tr>
                <td><strong>${esc(s.code)}</strong></td>
                <td>${esc(s.name)}</td>
                <td>${esc(s.class_name)}</td>
                <td>${esc(s.semester)}</td>
                <td>${s.credits}</td>
                <td><button class="btn btn-danger btn-sm del-sub-btn" data-id="${s.id}">Delete</button></td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      ` : `<div class="empty-state">No subjects found.</div>`;

      $("#assignments-table-wrap").innerHTML = assignments.length ? `
        <table>
          <thead><tr><th>Teacher</th><th>Class</th><th>Section</th><th>Subject</th><th>Action</th></tr></thead>
          <tbody>
            ${assignments.map((a) => `
              <tr>
                <td><strong>${esc(a.teacher_name)}</strong> (${esc(a.employee_code)})</td>
                <td>${esc(a.class_name)}</td>
                <td>${esc(a.section_name || "All Sections")}</td>
                <td>${esc(a.subject_code)} — ${esc(a.subject_name)}</td>
                <td><button class="btn btn-danger btn-sm del-asg-btn" data-id="${a.id}">Remove</button></td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      ` : `<div class="empty-state">No teacher assignments yet.</div>`;

      $$(".del-sub-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await Api.delete(`/api/admin/subjects/${btn.dataset.id}`);
            showToast("Subject deleted", "success");
            refresh();
          } catch (err) { showToast(err.message, "error"); }
        });
      });

      $$(".del-asg-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await Api.delete(`/api/admin/assignments/${btn.dataset.id}`);
            showToast("Assignment removed", "success");
            refresh();
          } catch (err) { showToast(err.message, "error"); }
        });
      });
    }

    $("#add-subj-btn").addEventListener("click", () => {
      openModal("Add Subject", `
        <form id="sub-form">
          <div class="form-group" style="margin-bottom:12px;"><label>Subject Code</label><input id="subf-code" required placeholder="CS-405" /></div>
          <div class="form-group" style="margin-bottom:12px;"><label>Subject Name</label><input id="subf-name" required placeholder="Operating Systems" /></div>
          <div class="form-group" style="margin-bottom:12px;">
            <label>Class</label>
            <select id="subf-class" required>
              ${state.classes.map((c) => `<option value="${c.id}">${esc(c.name)}</option>`).join("")}
            </select>
          </div>
          <div class="form-group" style="margin-bottom:12px;"><label>Semester</label><input id="subf-sem" value="Fall 2026" required /></div>
          <div class="form-group" style="margin-bottom:12px;"><label>Credits</label><input id="subf-cred" type="number" value="3" min="1" max="10" required /></div>
          <div class="modal-actions">
            <button type="button" class="btn btn-outline" id="subf-cancel">Cancel</button>
            <button type="submit" class="btn btn-primary">Create</button>
          </div>
        </form>
      `);
      $("#subf-cancel").addEventListener("click", closeModal);
      $("#sub-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          await Api.post("/api/admin/subjects", {
            code: $("#subf-code").value.trim(),
            name: $("#subf-name").value.trim(),
            class_id: Number($("#subf-class").value),
            semester: $("#subf-sem").value.trim(),
            credits: Number($("#subf-cred").value),
          });
          closeModal();
          showToast("Subject created", "success");
          refresh();
        } catch (err) { showToast(err.message, "error"); }
      });
    });

    $("#add-assign-btn").addEventListener("click", () => {
      const firstClassId = state.classes[0]?.id || "";
      const filterOpts = (cid) => {
        const secs = state.sections.filter((s) => s.class_id === Number(cid));
        const subs = state.subjects.filter((s) => s.class_id === Number(cid));
        return {
          secHtml: `<option value="">All Sections</option>` + secs.map((s) => `<option value="${s.id}">Section ${esc(s.name)}</option>`).join(""),
          subHtml: subs.map((s) => `<option value="${s.id}">${esc(s.code)} — ${esc(s.name)}</option>`).join(""),
        };
      };
      const initOpts = filterOpts(firstClassId);

      openModal("Assign Teacher to Class & Subject", `
        <form id="asg-form">
          <div class="form-group" style="margin-bottom:12px;">
            <label>Teacher</label>
            <select id="af-teacher" required>
              ${teachersList.map((t) => `<option value="${t.id}">${esc(t.full_name)} (${esc(t.employee_code)})</option>`).join("")}
            </select>
          </div>
          <div class="form-group" style="margin-bottom:12px;">
            <label>Class</label>
            <select id="af-class" required>
              ${state.classes.map((c) => `<option value="${c.id}">${esc(c.name)}</option>`).join("")}
            </select>
          </div>
          <div class="form-group" style="margin-bottom:12px;">
            <label>Section (Optional)</label>
            <select id="af-section">${initOpts.secHtml}</select>
          </div>
          <div class="form-group" style="margin-bottom:12px;">
            <label>Subject</label>
            <select id="af-subject" required>${initOpts.subHtml}</select>
          </div>
          <div class="modal-actions">
            <button type="button" class="btn btn-outline" id="af-cancel">Cancel</button>
            <button type="submit" class="btn btn-primary">Assign</button>
          </div>
        </form>
      `);

      $("#af-cancel").addEventListener("click", closeModal);
      $("#af-class").addEventListener("change", (e) => {
        const opts = filterOpts(e.target.value);
        $("#af-section").innerHTML = opts.secHtml;
        $("#af-subject").innerHTML = opts.subHtml;
      });
      $("#asg-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          await Api.post("/api/admin/assignments", {
            teacher_id: Number($("#af-teacher").value),
            class_id: Number($("#af-class").value),
            section_id: $("#af-section").value ? Number($("#af-section").value) : null,
            subject_id: Number($("#af-subject").value),
          });
          closeModal();
          showToast("Teacher assigned", "success");
          refresh();
        } catch (err) { showToast(err.message, "error"); }
      });
    });

    refresh();
  }

  // ==================== MOBILE SIDEBAR & GLOBAL EVENTS ====================
  function openMobileSidebar() {
    $("#sidebar").classList.add("open");
    $("#sidebar-backdrop").classList.remove("hidden");
  }

  function closeMobileSidebar() {
    $("#sidebar").classList.remove("open");
    $("#sidebar-backdrop").classList.add("hidden");
  }

  $("#menu-toggle-btn").addEventListener("click", openMobileSidebar);
  $("#sidebar-close-btn").addEventListener("click", closeMobileSidebar);
  $("#sidebar-backdrop").addEventListener("click", closeMobileSidebar);
  $("#modal-close-btn").addEventListener("click", closeModal);
  $("#modal-overlay").addEventListener("click", (e) => {
    if (e.target === $("#modal-overlay")) closeModal();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !$("#modal-overlay").classList.contains("hidden")) {
      closeModal();
    }
  });

  const togglePwBtn = $("#toggle-password-btn");
  if (togglePwBtn) {
    togglePwBtn.addEventListener("click", () => {
      const pwInput = $("#login-password");
      const isHidden = pwInput.type === "password";
      pwInput.type = isHidden ? "text" : "password";
      togglePwBtn.setAttribute("aria-label", isHidden ? "Hide password" : "Show password");
      togglePwBtn.setAttribute("title", isHidden ? "Hide password" : "Show password");
    });
  }

  $("#change-pw-btn").addEventListener("click", () => {
    openModal("Change Password", `
      <form id="cpw-form">
        <div class="form-group" style="margin-bottom:12px;"><label>Current Password</label><input id="cpw-old" type="password" required /></div>
        <div class="form-group" style="margin-bottom:12px;"><label>New Password</label><input id="cpw-new" type="password" required minlength="6" /></div>
        <div class="modal-actions">
          <button type="button" class="btn btn-outline" id="cpw-cancel">Cancel</button>
          <button type="submit" class="btn btn-primary">Update Password</button>
        </div>
      </form>
    `);
    $("#cpw-cancel").addEventListener("click", closeModal);
    $("#cpw-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await Api.post("/api/auth/change-password", {
          current_password: $("#cpw-old").value,
          new_password: $("#cpw-new").value,
        });
        closeModal();
        showToast("Password updated successfully", "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  $("#logout-btn").addEventListener("click", () => {
    Api.clearSession();
    showLogin();
    clearToasts();
    showToast("Signed out", "info");
  });

  window.addEventListener("sams:unauthorized", () => {
    showLogin();
    clearToasts();
    showToast("Session expired. Please sign in again.", "error");
  });

  // Login Form
  $("#login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errEl = $("#login-error");
    errEl.classList.add("hidden");
    const btn = $("#login-submit-btn");
    btn.disabled = true;
    btn.textContent = "Signing in...";

    try {
      const data = await Api.post("/api/auth/login", {
        username: $("#login-username").value.trim(),
        password: $("#login-password").value,
      });
      Api.setSession(data.access_token, data.user);
      await enterApp(data.user);
      clearToasts();
      showToast(`Welcome, ${data.user.full_name}`, "success");
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    } finally {
      btn.disabled = false;
      btn.textContent = "Sign In";
    }
  });

  // Auto-restore session
  (async function init() {
    const token = Api.getToken();
    if (!token) {
      showLogin();
      return;
    }
    try {
      const user = await Api.get("/api/auth/me");
      await enterApp(user);
    } catch {
      Api.clearSession();
      showLogin();
    }
  })();
})();
