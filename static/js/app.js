/* OpsPilot AI - Frontend application logic (no build step, vanilla JS) */

const state = {
  page: 'dashboard',
  provider: 'automatic',
  notifications: [],
  charts: {},
  cache: {},
};

// ============================================================= API helper
async function api(method, path, body) {
  const opts = { method, headers: {} };
  if (body !== undefined) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(body);
  }
  let resp;
  try {
    resp = await fetch(path, opts);
  } catch (e) {
    throw new Error('Network error: could not reach the OpsPilot AI server.');
  }
  let data = null;
  try { data = await resp.json(); } catch (e) { /* no body */ }
  if (!resp.ok) {
    const detail = (data && (data.detail || data.message)) || `Request failed (${resp.status}).`;
    const msg = typeof detail === 'string' ? detail : JSON.stringify(detail);
    throw new Error(msg);
  }
  return data;
}

function withProvider(payload) {
  return Object.assign({ provider: state.provider }, payload || {});
}

// ============================================================= Utilities
function escapeHtml(str) {
  if (str === null || str === undefined) return '';
  return String(str).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}
function nl2br(str) { return escapeHtml(str).replace(/\n/g, '<br>'); }
function fmtDate(str) {
  if (!str) return '-';
  try {
    const d = new Date(str);
    if (isNaN(d.getTime())) return str;
    return d.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' });
  } catch (e) { return str; }
}
function fmtDateTime(str) {
  if (!str) return '-';
  try {
    const d = new Date(str);
    if (isNaN(d.getTime())) return str;
    return d.toLocaleString(undefined, { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
  } catch (e) { return str; }
}
function badgeClass(value) {
  return 'badge-' + String(value || '').toLowerCase().replace(/\s+/g, '');
}
function badge(value) {
  if (!value) return '';
  return `<span class="badge ${badgeClass(value)}">${escapeHtml(value)}</span>`;
}
function progressBar(pct, colorClass) {
  const p = Math.max(0, Math.min(100, pct || 0));
  return `<div class="progress-track"><div class="progress-fill ${colorClass || ''}" style="width:${p}%"></div></div>`;
}
function progressColor(pct) {
  if (pct >= 75) return 'green';
  if (pct >= 40) return '';
  return 'orange';
}

// ============================================================= Toasts
function toast(message, type) {
  const container = document.getElementById('toastContainer');
  const el = document.createElement('div');
  el.className = 'toast' + (type ? ' ' + type : '');
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => el.remove(), 6000);
}

// ============================================================= Modal
function openModal(title, bodyHtml, opts) {
  opts = opts || {};
  const root = document.getElementById('modalRoot');
  root.innerHTML = `
    <div class="modal-overlay" id="modalOverlay">
      <div class="modal ${opts.wide ? 'modal-wide' : ''}">
        <div class="modal-header">
          <h3>${escapeHtml(title)}</h3>
          <button class="modal-close" id="modalCloseBtn">&times;</button>
        </div>
        <div id="modalBody">${bodyHtml}</div>
      </div>
    </div>`;
  document.getElementById('modalCloseBtn').onclick = closeModal;
  document.getElementById('modalOverlay').addEventListener('click', (e) => {
    if (e.target.id === 'modalOverlay') closeModal();
  });
}
function closeModal() {
  document.getElementById('modalRoot').innerHTML = '';
}
function setModalBody(html) {
  const b = document.getElementById('modalBody');
  if (b) b.innerHTML = html;
}

// ============================================================= AI result rendering
function providerPillHtml(result) {
  if (!result) return '';
  const label = result.provider_label || result.provider || 'AI';
  if (result.fallback_used) {
    return `<span class="provider-pill fallback">&#8635; Fallback used: ${escapeHtml(label)} (originally tried ${escapeHtml(result.original_provider_label || result.original_provider || '-')})</span>`;
  }
  return `<span class="provider-pill">&#9679; Provider: ${escapeHtml(label)}</span>`;
}

// ============================================================= Navigation
const PAGE_TITLES = {
  dashboard: 'Dashboard', tasks: 'Tasks', projects: 'Projects', team: 'Team',
  meetings: 'Meetings', goals: 'Goals & KPIs', risks: 'Risks', ideas: 'Ideas',
  'ai-ops': 'AI Operations Center', automations: 'Automation Engine',
  analytics: 'Analytics', settings: 'Settings',
};

function navigate(page) {
  state.page = page;
  document.querySelectorAll('.nav-link').forEach(el => {
    el.classList.toggle('active', el.dataset.page === page);
  });
  document.getElementById('pageTitle').textContent = PAGE_TITLES[page] || page;
  document.getElementById('sidebar').classList.remove('open');
  renderPage(page);
}

function renderPage(page) {
  const renderers = {
    dashboard: renderDashboard, tasks: renderTasks, projects: renderProjects,
    team: renderTeam, meetings: renderMeetings, goals: renderGoals, risks: renderRisks,
    ideas: renderIdeas, 'ai-ops': renderAIOps, automations: renderAutomations,
    analytics: renderAnalytics, settings: renderSettings,
  };
  const fn = renderers[page];
  const content = document.getElementById('content');
  content.innerHTML = '<div class="empty-state">Loading...</div>';
  if (fn) fn().catch(err => {
    content.innerHTML = `<div class="panel"><strong>Something specific went wrong:</strong><br><span class="text-dim">${escapeHtml(err.message)}</span></div>`;
  });
}

// ============================================================= Dashboard
async function renderDashboard() {
  const [summary, analytics] = await Promise.all([api('GET', '/api/dashboard'), api('GET', '/api/analytics')]);
  const content = document.getElementById('content');
  content.innerHTML = `
    <div class="cards-grid">
      ${statCard('Total Tasks', summary.total_tasks)}
      ${statCard('Completed Tasks', summary.completed_tasks, `${summary.task_completion_rate}% completion`)}
      ${statCard('Active Projects', summary.active_projects, `${summary.total_projects} total`)}
      ${statCard('Team Members', summary.team_members)}
      ${statCard('Upcoming Meetings', summary.upcoming_meetings)}
      ${statCard('Open Risks', summary.open_risks)}
      ${statCard('Current Goals', summary.current_goals)}
      ${statCard('Automation Runs', summary.automation_runs)}
    </div>
    <div class="two-col">
      <div class="panel">
        <div class="panel-header"><h3>Tasks by Status</h3></div>
        <div class="chart-wrap"><canvas id="chartTasksStatus"></canvas></div>
      </div>
      <div class="panel">
        <div class="panel-header"><h3>Project Progress</h3></div>
        <div class="chart-wrap"><canvas id="chartProjectProgress"></canvas></div>
      </div>
    </div>
    <div class="panel">
      <div class="panel-header"><h3>Task Completion Rate</h3></div>
      ${progressBar(summary.task_completion_rate, progressColor(summary.task_completion_rate))}
      <div class="text-faint mt-8">${summary.completed_tasks} of ${summary.total_tasks} tasks completed</div>
    </div>
  `;
  drawDoughnut('chartTasksStatus', Object.keys(analytics.tasks_by_status), Object.values(analytics.tasks_by_status));
  drawBar('chartProjectProgress', analytics.project_progress.map(p => p.name), analytics.project_progress.map(p => p.progress), 'Progress %');
}
function statCard(label, value, sub) {
  return `<div class="stat-card"><div class="stat-label">${escapeHtml(label)}</div><div class="stat-value">${value ?? 0}</div>${sub ? `<div class="stat-sub">${escapeHtml(sub)}</div>` : ''}</div>`;
}

// ============================================================= Charts
function chartColors() { return ['#5b8cff', '#7c5cff', '#34d399', '#fbbf24', '#fb923c', '#f87171']; }
function destroyChart(id) { if (state.charts[id]) { state.charts[id].destroy(); delete state.charts[id]; } }
function drawDoughnut(id, labels, data) {
  destroyChart(id);
  const ctx = document.getElementById(id);
  if (!ctx) return;
  state.charts[id] = new Chart(ctx, {
    type: 'doughnut',
    data: { labels, datasets: [{ data, backgroundColor: chartColors(), borderWidth: 0 }] },
    options: { plugins: { legend: { position: 'bottom', labels: { color: '#9aa5bd', boxWidth: 12, padding: 12 } } } },
  });
}
function drawBar(id, labels, data, label) {
  destroyChart(id);
  const ctx = document.getElementById(id);
  if (!ctx) return;
  state.charts[id] = new Chart(ctx, {
    type: 'bar',
    data: { labels, datasets: [{ label, data, backgroundColor: '#5b8cff', borderRadius: 4 }] },
    options: {
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: '#9aa5bd' }, grid: { color: '#2a3348' } },
        y: { ticks: { color: '#9aa5bd' }, grid: { color: '#2a3348' }, beginAtZero: true },
      },
    },
  });
}

// ============================================================= Tasks
async function renderTasks() {
  const [tasks, projects, team] = await Promise.all([api('GET', '/api/tasks'), api('GET', '/api/projects'), api('GET', '/api/team')]);
  state.cache.projects = projects; state.cache.team = team;
  const content = document.getElementById('content');
  content.innerHTML = `
    <div class="panel">
      <div class="flex-between mb-8">
        <div class="chip-row" id="taskFilters" style="margin-bottom:0;">
          ${['All', 'Todo', 'In Progress', 'Blocked', 'Completed'].map(s => `<div class="chip-btn ${s==='All'?'active':''}" data-filter="${s}">${s}</div>`).join('')}
        </div>
        <button class="btn btn-primary" id="newTaskBtn">+ New Task</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th></th><th>Title</th><th>Project</th><th>Assignee</th><th>Priority</th><th>Status</th><th>Due</th><th>AI</th><th></th></tr></thead>
          <tbody id="tasksTbody"></tbody>
        </table>
      </div>
    </div>`;
  function renderRows(filter) {
    const rows = tasks.filter(t => filter === 'All' || t.status === filter);
    document.getElementById('tasksTbody').innerHTML = rows.length ? rows.map(taskRow).join('') :
      `<tr><td colspan="9"><div class="empty-state">No tasks in this view.</div></td></tr>`;
    bindTaskRowEvents(tasks);
  }
  document.querySelectorAll('#taskFilters .chip-btn').forEach(chip => {
    chip.onclick = () => {
      document.querySelectorAll('#taskFilters .chip-btn').forEach(c => c.classList.remove('active'));
      chip.classList.add('active');
      renderRows(chip.dataset.filter);
    };
  });
  renderRows('All');
  document.getElementById('newTaskBtn').onclick = () => openTaskModal(null, projects, team);
}
function taskRow(t) {
  const overdue = t.due_date && t.status !== 'Completed' && new Date(t.due_date) < new Date(new Date().toDateString());
  return `<tr data-id="${t.id}">
    <td><input type="checkbox" class="task-complete-cb" data-id="${t.id}" ${t.status === 'Completed' ? 'checked' : ''}></td>
    <td><strong>${escapeHtml(t.title)}</strong>${t.tags.length ? '<br>' + t.tags.map(tag => `<span class="tag-chip">${escapeHtml(tag)}</span>`).join('') : ''}</td>
    <td class="text-dim">${escapeHtml(t.project_name || '-')}</td>
    <td class="text-dim">${escapeHtml(t.assignee_name || 'Unassigned')}</td>
    <td>${badge(t.priority)}</td>
    <td>${badge(t.status)}${overdue ? ' <span class="text-faint" style="color:#f87171">overdue</span>' : ''}</td>
    <td class="text-dim">${fmtDate(t.due_date)}</td>
    <td>${t.ai_recommendation_status === 'pending' ? '<span class="provider-pill">Suggestion ready</span>' : ''}</td>
    <td class="flex-gap">
      <button class="btn btn-sm btn-ai" data-action="prioritize" data-id="${t.id}">AI Prioritize</button>
      <button class="btn btn-sm" data-action="edit" data-id="${t.id}">Edit</button>
      <button class="btn btn-sm btn-danger" data-action="delete" data-id="${t.id}">Delete</button>
    </td>
  </tr>`;
}
function bindTaskRowEvents(tasks) {
  document.querySelectorAll('.task-complete-cb').forEach(cb => {
    cb.onchange = async () => {
      const id = parseInt(cb.dataset.id);
      try {
        await api('PUT', `/api/tasks/${id}`, { status: cb.checked ? 'Completed' : 'Todo' });
        toast('Task updated.', 'success');
        renderPage('tasks');
      } catch (e) { toast(e.message, 'error'); }
    };
  });
  document.querySelectorAll('[data-action="edit"]').forEach(btn => btn.onclick = () => {
    const task = tasks.find(t => t.id === parseInt(btn.dataset.id));
    openTaskModal(task, state.cache.projects, state.cache.team);
  });
  document.querySelectorAll('[data-action="delete"]').forEach(btn => btn.onclick = async () => {
    if (!confirm('Delete this task?')) return;
    try { await api('DELETE', `/api/tasks/${btn.dataset.id}`); toast('Task deleted.', 'success'); renderPage('tasks'); }
    catch (e) { toast(e.message, 'error'); }
  });
  document.querySelectorAll('[data-action="prioritize"]').forEach(btn => btn.onclick = () => runAIPrioritize(parseInt(btn.dataset.id)));
}
function openTaskModal(task, projects, team) {
  const isEdit = !!task;
  const projOpts = projects.map(p => `<option value="${p.id}" ${task && task.project_id === p.id ? 'selected' : ''}>${escapeHtml(p.name)}</option>`).join('');
  const teamOpts = team.map(m => `<option value="${m.id}" ${task && task.assignee_id === m.id ? 'selected' : ''}>${escapeHtml(m.name)}</option>`).join('');
  openModal(isEdit ? 'Edit Task' : 'New Task', `
    <div class="form-field"><label>Title</label><input id="f_title" value="${escapeHtml(task?.title || '')}"></div>
    <div class="form-field"><label>Description</label><textarea id="f_description">${escapeHtml(task?.description || '')}</textarea></div>
    <div class="form-grid">
      <div class="form-field"><label>Status</label><select id="f_status">${['Todo','In Progress','Blocked','Completed'].map(s => `<option ${task?.status===s?'selected':''}>${s}</option>`).join('')}</select></div>
      <div class="form-field"><label>Priority</label><select id="f_priority">${['Low','Medium','High','Critical'].map(s => `<option ${task?.priority===s?'selected':''}>${s}</option>`).join('')}</select></div>
      <div class="form-field"><label>Due Date</label><input type="date" id="f_due" value="${task?.due_date || ''}"></div>
      <div class="form-field"><label>Tags (comma-separated)</label><input id="f_tags" value="${escapeHtml((task?.tags || []).join(', '))}"></div>
      <div class="form-field"><label>Project</label><select id="f_project"><option value="">None</option>${projOpts}</select></div>
      <div class="form-field"><label>Assignee</label><select id="f_assignee"><option value="">Unassigned</option>${teamOpts}</select></div>
    </div>
    <div class="modal-actions">
      <button class="btn" id="cancelBtn">Cancel</button>
      <button class="btn btn-primary" id="saveBtn">${isEdit ? 'Save Changes' : 'Create Task'}</button>
    </div>
  `);
  document.getElementById('cancelBtn').onclick = closeModal;
  document.getElementById('saveBtn').onclick = async () => {
    const payload = {
      title: document.getElementById('f_title').value.trim(),
      description: document.getElementById('f_description').value,
      status: document.getElementById('f_status').value,
      priority: document.getElementById('f_priority').value,
      due_date: document.getElementById('f_due').value,
      tags: document.getElementById('f_tags').value,
      project_id: document.getElementById('f_project').value ? parseInt(document.getElementById('f_project').value) : null,
      assignee_id: document.getElementById('f_assignee').value ? parseInt(document.getElementById('f_assignee').value) : null,
    };
    if (!payload.title) { toast('Title is required.', 'error'); return; }
    try {
      if (isEdit) await api('PUT', `/api/tasks/${task.id}`, payload);
      else await api('POST', '/api/tasks', payload);
      toast(isEdit ? 'Task updated.' : 'Task created.', 'success');
      closeModal(); renderPage('tasks');
    } catch (e) { toast(e.message, 'error'); }
  };
}
async function runAIPrioritize(taskId) {
  openModal('AI Prioritize', '<div class="empty-state"><span class="spinner"></span> Analyzing task...</div>');
  try {
    const result = await api('POST', '/api/ai/prioritize', withProvider({ task_id: taskId }));
    const t = result.task;
    setModalBody(`
      ${providerPillHtml(result)}
      <div class="ai-box mt-16">
        <h4>AI Recommendation</h4>
        <p><strong>Priority:</strong> ${escapeHtml(t.ai_priority || '-')} &nbsp; <strong>Urgency:</strong> ${t.ai_urgency ?? '-'}/10 &nbsp; <strong>Estimated effort:</strong> ${t.ai_effort_hours ?? '-'} hours</p>
        <p><strong>Reason:</strong> ${nl2br(t.ai_reason)}</p>
      </div>
      <div class="modal-actions">
        <button class="btn btn-danger" id="rejectBtn">Reject</button>
        <button class="btn btn-primary" id="acceptBtn">Accept Recommendation</button>
      </div>
    `);
    document.getElementById('acceptBtn').onclick = async () => {
      try { await api('PUT', `/api/tasks/${taskId}/ai-recommendation`, { accept: true }); toast('Recommendation applied.', 'success'); closeModal(); renderPage('tasks'); }
      catch (e) { toast(e.message, 'error'); }
    };
    document.getElementById('rejectBtn').onclick = async () => {
      try { await api('PUT', `/api/tasks/${taskId}/ai-recommendation`, { accept: false }); toast('Recommendation rejected.', 'success'); closeModal(); renderPage('tasks'); }
      catch (e) { toast(e.message, 'error'); }
    };
  } catch (e) {
    setModalBody(`<div class="ai-box" style="border-color:#f87171;background:rgba(248,113,113,0.08);">${escapeHtml(e.message)}</div><div class="modal-actions"><button class="btn" id="closeErrBtn">Close</button></div>`);
    document.getElementById('closeErrBtn').onclick = closeModal;
  }
}

// ============================================================= Projects
async function renderProjects() {
  const [projects, team] = await Promise.all([api('GET', '/api/projects'), api('GET', '/api/team')]);
  state.cache.team = team;
  const content = document.getElementById('content');
  content.innerHTML = `
    <div class="flex-between mb-8">
      <div></div>
      <button class="btn btn-primary" id="newProjectBtn">+ New Project</button>
    </div>
    <div class="cards-grid" id="projectsGrid" style="grid-template-columns:repeat(auto-fit,minmax(320px,1fr));"></div>
  `;
  document.getElementById('newProjectBtn').onclick = () => openProjectModal(null, team);
  document.getElementById('projectsGrid').innerHTML = projects.length ? projects.map(p => projectCard(p)).join('') :
    '<div class="empty-state">No projects yet. Create your first project.</div>';
  projects.forEach(p => {
    document.getElementById(`review_${p.id}`)?.addEventListener('click', () => runProjectReview(p.id));
    document.getElementById(`edit_${p.id}`)?.addEventListener('click', () => openProjectModal(p, team));
    document.getElementById(`del_${p.id}`)?.addEventListener('click', async () => {
      if (!confirm('Delete this project? Its tasks will remain but become unassigned.')) return;
      try { await api('DELETE', `/api/projects/${p.id}`); toast('Project deleted.', 'success'); renderPage('projects'); }
      catch (e) { toast(e.message, 'error'); }
    });
  });
}
function projectCard(p) {
  return `<div class="panel">
    <div class="flex-between"><h3 style="margin:0;">${escapeHtml(p.name)}</h3>${badge(p.status)}</div>
    <p class="text-dim mt-8">${escapeHtml(p.description || 'No description.')}</p>
    ${progressBar(p.progress, progressColor(p.progress))}
    <div class="flex-between text-faint mt-8" style="font-size:12px;">
      <span>${p.tasks_completed}/${p.tasks_total} tasks complete</span><span>${p.progress}%</span>
    </div>
    <div class="mt-8 text-faint" style="font-size:12px;">Deadline: ${fmtDate(p.deadline)}</div>
    <div class="mt-8">${(p.team_member_names || []).map(n => `<span class="tag-chip">${escapeHtml(n)}</span>`).join('') || '<span class="text-faint" style="font-size:12px;">No team assigned</span>'}</div>
    ${p.ai_review ? `<div class="ai-box mt-16"><h4>Latest AI Review</h4>${nl2br(p.ai_review)}</div>` : ''}
    <div class="flex-gap mt-16">
      <button class="btn btn-sm btn-ai" id="review_${p.id}">AI Project Review</button>
      <button class="btn btn-sm" id="edit_${p.id}">Edit</button>
      <button class="btn btn-sm btn-danger" id="del_${p.id}">Delete</button>
    </div>
  </div>`;
}
function openProjectModal(project, team) {
  const isEdit = !!project;
  const memberCheckboxes = team.map(m => `
    <label style="display:flex;align-items:center;gap:6px;font-size:13px;margin-bottom:6px;">
      <input type="checkbox" class="proj-member-cb" value="${m.id}" ${project && project.team_members.includes(m.id) ? 'checked' : ''}> ${escapeHtml(m.name)}
    </label>`).join('');
  openModal(isEdit ? 'Edit Project' : 'New Project', `
    <div class="form-field"><label>Name</label><input id="f_name" value="${escapeHtml(project?.name || '')}"></div>
    <div class="form-field"><label>Description</label><textarea id="f_description">${escapeHtml(project?.description || '')}</textarea></div>
    <div class="form-grid">
      <div class="form-field"><label>Start Date</label><input type="date" id="f_start" value="${project?.start_date || ''}"></div>
      <div class="form-field"><label>Deadline</label><input type="date" id="f_deadline" value="${project?.deadline || ''}"></div>
      <div class="form-field"><label>Status</label><select id="f_status">${['Planning','Active','On Hold','Completed'].map(s => `<option ${project?.status===s?'selected':''}>${s}</option>`).join('')}</select></div>
      <div class="form-field"><label>Goals</label><input id="f_goals" value="${escapeHtml(project?.goals || '')}"></div>
    </div>
    <div class="form-field"><label>Team Members</label><div>${memberCheckboxes || '<span class="text-faint">No team members yet.</span>'}</div></div>
    <div class="modal-actions">
      <button class="btn" id="cancelBtn">Cancel</button>
      <button class="btn btn-primary" id="saveBtn">${isEdit ? 'Save Changes' : 'Create Project'}</button>
    </div>
  `, { wide: true });
  document.getElementById('cancelBtn').onclick = closeModal;
  document.getElementById('saveBtn').onclick = async () => {
    const memberIds = Array.from(document.querySelectorAll('.proj-member-cb:checked')).map(cb => parseInt(cb.value));
    const payload = {
      name: document.getElementById('f_name').value.trim(),
      description: document.getElementById('f_description').value,
      start_date: document.getElementById('f_start').value,
      deadline: document.getElementById('f_deadline').value,
      status: document.getElementById('f_status').value,
      goals: document.getElementById('f_goals').value,
      team_member_ids: memberIds,
    };
    if (!payload.name) { toast('Name is required.', 'error'); return; }
    try {
      if (isEdit) await api('PUT', `/api/projects/${project.id}`, payload);
      else await api('POST', '/api/projects', payload);
      toast(isEdit ? 'Project updated.' : 'Project created.', 'success');
      closeModal(); renderPage('projects');
    } catch (e) { toast(e.message, 'error'); }
  };
}
async function runProjectReview(projectId) {
  openModal('AI Project Review', '<div class="empty-state"><span class="spinner"></span> Reviewing project...</div>');
  try {
    const result = await api('POST', '/api/ai/project-review', withProvider({ project_id: projectId }));
    setModalBody(`${providerPillHtml(result)}<div class="ai-box mt-16">${nl2br(result.analysis)}</div><div class="modal-actions"><button class="btn btn-primary" id="closeBtn">Close</button></div>`);
    document.getElementById('closeBtn').onclick = () => { closeModal(); renderPage('projects'); };
  } catch (e) { aiErrorModal(e); }
}

// ============================================================= Team
async function renderTeam() {
  const team = await api('GET', '/api/team');
  const content = document.getElementById('content');
  content.innerHTML = `
    <div id="workloadAnalysis"></div>
    <div class="panel">
      <div class="flex-between mb-8">
        <button class="btn btn-ai" id="workloadBtn">AI Workload Analysis</button>
        <button class="btn btn-primary" id="newMemberBtn">+ New Member</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Name</th><th>Role</th><th>Email</th><th>Skills</th><th>Workload</th><th>Status</th><th></th></tr></thead>
          <tbody>${team.length ? team.map(memberRow).join('') : `<tr><td colspan="7"><div class="empty-state">No team members yet.</div></td></tr>`}</tbody>
        </table>
      </div>
    </div>`;
  document.getElementById('newMemberBtn').onclick = () => openMemberModal(null);
  document.getElementById('workloadBtn').onclick = () => runWorkloadAnalysis();
  team.forEach(m => {
    document.getElementById(`edit_m_${m.id}`)?.addEventListener('click', () => openMemberModal(m));
    document.getElementById(`del_m_${m.id}`)?.addEventListener('click', async () => {
      if (!confirm(`Remove ${m.name} from the team?`)) return;
      try { await api('DELETE', `/api/team/${m.id}`); toast('Team member removed.', 'success'); renderPage('team'); }
      catch (e) { toast(e.message, 'error'); }
    });
  });
}
function memberRow(m) {
  return `<tr>
    <td><strong>${escapeHtml(m.name)}</strong></td>
    <td class="text-dim">${escapeHtml(m.role)}</td>
    <td class="text-dim">${escapeHtml(m.email)}</td>
    <td>${m.skills.map(s => `<span class="tag-chip">${escapeHtml(s)}</span>`).join('')}</td>
    <td style="min-width:120px;">${progressBar(m.workload, m.workload > 85 ? 'red' : progressColor(100 - m.workload))}<span class="text-faint" style="font-size:11px;">${m.workload}%</span></td>
    <td>${badge(m.status)}</td>
    <td class="flex-gap"><button class="btn btn-sm" id="edit_m_${m.id}">Edit</button><button class="btn btn-sm btn-danger" id="del_m_${m.id}">Delete</button></td>
  </tr>`;
}
function openMemberModal(member) {
  const isEdit = !!member;
  openModal(isEdit ? 'Edit Team Member' : 'New Team Member', `
    <div class="form-grid">
      <div class="form-field"><label>Name</label><input id="f_name" value="${escapeHtml(member?.name || '')}"></div>
      <div class="form-field"><label>Role</label><input id="f_role" value="${escapeHtml(member?.role || '')}"></div>
      <div class="form-field"><label>Email</label><input id="f_email" value="${escapeHtml(member?.email || '')}"></div>
      <div class="form-field"><label>Status</label><select id="f_status">${['Active','Away','Inactive'].map(s => `<option ${member?.status===s?'selected':''}>${s}</option>`).join('')}</select></div>
      <div class="form-field"><label>Workload (%)</label><input type="number" min="0" max="100" id="f_workload" value="${member?.workload ?? 0}"></div>
      <div class="form-field"><label>Skills (comma-separated)</label><input id="f_skills" value="${escapeHtml((member?.skills || []).join(', '))}"></div>
    </div>
    <div class="modal-actions"><button class="btn" id="cancelBtn">Cancel</button><button class="btn btn-primary" id="saveBtn">${isEdit ? 'Save Changes' : 'Add Member'}</button></div>
  `);
  document.getElementById('cancelBtn').onclick = closeModal;
  document.getElementById('saveBtn').onclick = async () => {
    const payload = {
      name: document.getElementById('f_name').value.trim(),
      role: document.getElementById('f_role').value,
      email: document.getElementById('f_email').value,
      status: document.getElementById('f_status').value,
      workload: parseInt(document.getElementById('f_workload').value || '0'),
      skills: document.getElementById('f_skills').value,
    };
    if (!payload.name) { toast('Name is required.', 'error'); return; }
    try {
      if (isEdit) await api('PUT', `/api/team/${member.id}`, payload);
      else await api('POST', '/api/team', payload);
      toast(isEdit ? 'Member updated.' : 'Member added.', 'success');
      closeModal(); renderPage('team');
    } catch (e) { toast(e.message, 'error'); }
  };
}
async function runWorkloadAnalysis() {
  const box = document.getElementById('workloadAnalysis');
  box.innerHTML = '<div class="panel"><div class="empty-state"><span class="spinner"></span> Analyzing team workload...</div></div>';
  try {
    const result = await api('POST', '/api/ai/workload-analysis', withProvider({}));
    box.innerHTML = `<div class="panel">${providerPillHtml(result)}<div class="ai-box mt-16"><h4>AI Workload Analysis</h4>${nl2br(result.analysis)}</div></div>`;
  } catch (e) { box.innerHTML = `<div class="panel"><div class="ai-box" style="border-color:#f87171;">${escapeHtml(e.message)}</div></div>`; }
}

// ============================================================= Meetings
async function renderMeetings() {
  const meetings = await api('GET', '/api/meetings');
  const content = document.getElementById('content');
  content.innerHTML = `
    <div class="flex-between mb-8"><div></div><button class="btn btn-primary" id="newMeetingBtn">+ New Meeting</button></div>
    <div id="meetingsList">${meetings.length ? meetings.map(meetingCard).join('') : '<div class="empty-state">No meetings recorded yet.</div>'}</div>
  `;
  document.getElementById('newMeetingBtn').onclick = () => openMeetingModal(null);
  meetings.forEach(m => {
    document.getElementById(`analyze_${m.id}`)?.addEventListener('click', () => runMeetingAnalysis(m.id));
    document.getElementById(`edit_mt_${m.id}`)?.addEventListener('click', () => openMeetingModal(m));
    document.getElementById(`del_mt_${m.id}`)?.addEventListener('click', async () => {
      if (!confirm('Delete this meeting?')) return;
      try { await api('DELETE', `/api/meetings/${m.id}`); toast('Meeting deleted.', 'success'); renderPage('meetings'); }
      catch (e) { toast(e.message, 'error'); }
    });
  });
}
function meetingCard(m) {
  return `<div class="panel">
    <div class="flex-between"><h3 style="margin:0;">${escapeHtml(m.title)}</h3><span class="text-faint">${fmtDate(m.date)} ${escapeHtml(m.time || '')}</span></div>
    <div class="mt-8">${m.participants.map(p => `<span class="tag-chip">${escapeHtml(p)}</span>`).join('')}</div>
    <p class="text-dim mt-8"><strong>Agenda:</strong> ${escapeHtml(m.agenda || '-')}</p>
    ${m.ai_summary ? `<div class="ai-box mt-16">
      <h4>AI Summary</h4><p>${nl2br(m.ai_summary)}</p>
      ${m.ai_decisions ? `<p><strong>Decisions:</strong> ${nl2br(m.ai_decisions)}</p>` : ''}
      ${m.ai_action_items && m.ai_action_items.length ? `<p><strong>Action Items:</strong></p><ul>${m.ai_action_items.map(a => `<li>${escapeHtml(a.item || a)} ${a.owner ? `- <em>${escapeHtml(a.owner)}</em>` : ''} ${a.deadline ? `(${escapeHtml(a.deadline)})` : ''}</li>`).join('')}</ul>` : ''}
      ${m.ai_follow_up ? `<p><strong>Follow-up:</strong> ${nl2br(m.ai_follow_up)}</p>` : ''}
    </div>` : ''}
    <div class="flex-gap mt-16">
      <button class="btn btn-sm btn-ai" id="analyze_${m.id}">AI Meeting Analysis</button>
      <button class="btn btn-sm" id="edit_mt_${m.id}">Edit</button>
      <button class="btn btn-sm btn-danger" id="del_mt_${m.id}">Delete</button>
    </div>
  </div>`;
}
function openMeetingModal(meeting) {
  const isEdit = !!meeting;
  openModal(isEdit ? 'Edit Meeting' : 'New Meeting', `
    <div class="form-field"><label>Title</label><input id="f_title" value="${escapeHtml(meeting?.title || '')}"></div>
    <div class="form-grid">
      <div class="form-field"><label>Date</label><input type="date" id="f_date" value="${meeting?.date || ''}"></div>
      <div class="form-field"><label>Time</label><input type="time" id="f_time" value="${meeting?.time || ''}"></div>
    </div>
    <div class="form-field"><label>Participants (comma-separated)</label><input id="f_participants" value="${escapeHtml((meeting?.participants || []).join(', '))}"></div>
    <div class="form-field"><label>Agenda</label><textarea id="f_agenda">${escapeHtml(meeting?.agenda || '')}</textarea></div>
    <div class="form-field"><label>Notes</label><textarea id="f_notes" style="min-height:110px;">${escapeHtml(meeting?.notes || '')}</textarea></div>
    <div class="modal-actions"><button class="btn" id="cancelBtn">Cancel</button><button class="btn btn-primary" id="saveBtn">${isEdit ? 'Save Changes' : 'Create Meeting'}</button></div>
  `, { wide: true });
  document.getElementById('cancelBtn').onclick = closeModal;
  document.getElementById('saveBtn').onclick = async () => {
    const payload = {
      title: document.getElementById('f_title').value.trim(),
      date: document.getElementById('f_date').value,
      time: document.getElementById('f_time').value,
      participants: document.getElementById('f_participants').value,
      agenda: document.getElementById('f_agenda').value,
      notes: document.getElementById('f_notes').value,
    };
    if (!payload.title) { toast('Title is required.', 'error'); return; }
    try {
      if (isEdit) await api('PUT', `/api/meetings/${meeting.id}`, payload);
      else await api('POST', '/api/meetings', payload);
      toast(isEdit ? 'Meeting updated.' : 'Meeting created.', 'success');
      closeModal(); renderPage('meetings');
    } catch (e) { toast(e.message, 'error'); }
  };
}
async function runMeetingAnalysis(id) {
  openModal('AI Meeting Analysis', '<div class="empty-state"><span class="spinner"></span> Analyzing meeting notes...</div>');
  try {
    const result = await api('POST', '/api/ai/meeting-analysis', withProvider({ meeting_id: id }));
    setModalBody(`${providerPillHtml(result)}<div class="ai-box mt-16">Analysis saved. Action items were automatically converted into tasks (see Automation Logs).</div><div class="modal-actions"><button class="btn btn-primary" id="closeBtn">Close</button></div>`);
    document.getElementById('closeBtn').onclick = () => { closeModal(); renderPage('meetings'); };
  } catch (e) { aiErrorModal(e); }
}

// ============================================================= Goals
async function renderGoals() {
  const goals = await api('GET', '/api/goals');
  const content = document.getElementById('content');
  content.innerHTML = `
    <div class="flex-between mb-8"><div></div><button class="btn btn-primary" id="newGoalBtn">+ New Goal</button></div>
    <div class="cards-grid" id="goalsGrid" style="grid-template-columns:repeat(auto-fit,minmax(300px,1fr));">
      ${goals.length ? goals.map(goalCard).join('') : '<div class="empty-state">No goals yet.</div>'}
    </div>`;
  document.getElementById('newGoalBtn').onclick = () => openGoalModal(null);
  goals.forEach(g => {
    document.getElementById(`kpi_${g.id}`)?.addEventListener('click', () => runKpiAnalysis(g.id));
    document.getElementById(`edit_g_${g.id}`)?.addEventListener('click', () => openGoalModal(g));
    document.getElementById(`del_g_${g.id}`)?.addEventListener('click', async () => {
      if (!confirm('Delete this goal?')) return;
      try { await api('DELETE', `/api/goals/${g.id}`); toast('Goal deleted.', 'success'); renderPage('goals'); }
      catch (e) { toast(e.message, 'error'); }
    });
  });
}
function goalCard(g) {
  return `<div class="panel">
    <div class="flex-between"><h3 style="margin:0;">${escapeHtml(g.name)}</h3><span class="text-faint">${g.progress}%</span></div>
    <p class="text-dim mt-8">${escapeHtml(g.description || '')}</p>
    ${progressBar(g.progress, progressColor(g.progress))}
    <div class="flex-between text-faint mt-8" style="font-size:12px;"><span>${g.current_value} / ${g.target} ${escapeHtml(g.unit || '')}</span><span>Deadline: ${fmtDate(g.deadline)}</span></div>
    <div class="text-faint mt-8" style="font-size:12px;">Owner: ${escapeHtml(g.owner || '-')}</div>
    ${g.ai_analysis ? `<div class="ai-box mt-16">${nl2br(g.ai_analysis)}</div>` : ''}
    <div class="flex-gap mt-16">
      <button class="btn btn-sm btn-ai" id="kpi_${g.id}">AI KPI Analysis</button>
      <button class="btn btn-sm" id="edit_g_${g.id}">Edit</button>
      <button class="btn btn-sm btn-danger" id="del_g_${g.id}">Delete</button>
    </div>
  </div>`;
}
function openGoalModal(goal) {
  const isEdit = !!goal;
  openModal(isEdit ? 'Edit Goal' : 'New Goal', `
    <div class="form-field"><label>Goal Name</label><input id="f_name" value="${escapeHtml(goal?.name || '')}"></div>
    <div class="form-field"><label>Description</label><textarea id="f_description">${escapeHtml(goal?.description || '')}</textarea></div>
    <div class="form-grid">
      <div class="form-field"><label>Target</label><input type="number" id="f_target" value="${goal?.target ?? 0}"></div>
      <div class="form-field"><label>Current Value</label><input type="number" id="f_current" value="${goal?.current_value ?? 0}"></div>
      <div class="form-field"><label>Unit</label><input id="f_unit" value="${escapeHtml(goal?.unit || '')}"></div>
      <div class="form-field"><label>Deadline</label><input type="date" id="f_deadline" value="${goal?.deadline || ''}"></div>
      <div class="form-field"><label>Owner</label><input id="f_owner" value="${escapeHtml(goal?.owner || '')}"></div>
    </div>
    <div class="modal-actions"><button class="btn" id="cancelBtn">Cancel</button><button class="btn btn-primary" id="saveBtn">${isEdit ? 'Save Changes' : 'Create Goal'}</button></div>
  `);
  document.getElementById('cancelBtn').onclick = closeModal;
  document.getElementById('saveBtn').onclick = async () => {
    const payload = {
      name: document.getElementById('f_name').value.trim(),
      description: document.getElementById('f_description').value,
      target: parseFloat(document.getElementById('f_target').value || '0'),
      current_value: parseFloat(document.getElementById('f_current').value || '0'),
      unit: document.getElementById('f_unit').value,
      deadline: document.getElementById('f_deadline').value,
      owner: document.getElementById('f_owner').value,
    };
    if (!payload.name) { toast('Name is required.', 'error'); return; }
    try {
      if (isEdit) await api('PUT', `/api/goals/${goal.id}`, payload);
      else await api('POST', '/api/goals', payload);
      toast(isEdit ? 'Goal updated.' : 'Goal created.', 'success');
      closeModal(); renderPage('goals');
    } catch (e) { toast(e.message, 'error'); }
  };
}
async function runKpiAnalysis(id) {
  openModal('AI KPI Analysis', '<div class="empty-state"><span class="spinner"></span> Analyzing KPI performance...</div>');
  try {
    const result = await api('POST', '/api/ai/kpi-analysis', withProvider({ goal_id: id }));
    setModalBody(`${providerPillHtml(result)}<div class="ai-box mt-16">${nl2br(result.analysis)}</div><div class="modal-actions"><button class="btn btn-primary" id="closeBtn">Close</button></div>`);
    document.getElementById('closeBtn').onclick = () => { closeModal(); renderPage('goals'); };
  } catch (e) { aiErrorModal(e); }
}

// ============================================================= Risks
async function renderRisks() {
  const risks = await api('GET', '/api/risks');
  const content = document.getElementById('content');
  content.innerHTML = `
    <div class="flex-between mb-8"><div></div><button class="btn btn-primary" id="newRiskBtn">+ New Risk</button></div>
    <div class="panel">
      <div class="table-wrap">
        <table>
          <thead><tr><th>Title</th><th>Prob.</th><th>Impact</th><th>Score</th><th>Level</th><th>Status</th><th>Owner</th><th></th></tr></thead>
          <tbody>${risks.length ? risks.map(riskRow).join('') : `<tr><td colspan="8"><div class="empty-state">No risks logged yet.</div></td></tr>`}</tbody>
        </table>
      </div>
      <div id="riskDetails"></div>
    </div>`;
  document.getElementById('newRiskBtn').onclick = () => openRiskModal(null);
  risks.forEach(r => {
    document.getElementById(`analyze_r_${r.id}`)?.addEventListener('click', () => runRiskAnalysis(r.id));
    document.getElementById(`edit_r_${r.id}`)?.addEventListener('click', () => openRiskModal(r));
    document.getElementById(`del_r_${r.id}`)?.addEventListener('click', async () => {
      if (!confirm('Delete this risk?')) return;
      try { await api('DELETE', `/api/risks/${r.id}`); toast('Risk deleted.', 'success'); renderPage('risks'); }
      catch (e) { toast(e.message, 'error'); }
    });
  });
}
function riskRow(r) {
  const levelClass = { Critical: 'badge-critical', High: 'badge-high', Medium: 'badge-medium', Low: 'badge-low' }[r.risk_level];
  return `<tr>
    <td><strong>${escapeHtml(r.title)}</strong>${r.ai_analysis ? '<div class="text-faint" style="font-size:11px;">AI analysis available</div>' : ''}</td>
    <td>${r.probability}/5</td><td>${r.impact}/5</td>
    <td class="risk-matrix-score">${r.risk_score}</td>
    <td><span class="badge ${levelClass}">${r.risk_level}</span></td>
    <td>${badge(r.status)}</td>
    <td class="text-dim">${escapeHtml(r.owner || '-')}</td>
    <td class="flex-gap">
      <button class="btn btn-sm btn-ai" id="analyze_r_${r.id}">AI Analysis</button>
      <button class="btn btn-sm" id="edit_r_${r.id}">Edit</button>
      <button class="btn btn-sm btn-danger" id="del_r_${r.id}">Delete</button>
    </td>
  </tr>`;
}
function openRiskModal(risk) {
  const isEdit = !!risk;
  openModal(isEdit ? 'Edit Risk' : 'New Risk', `
    <div class="form-field"><label>Title</label><input id="f_title" value="${escapeHtml(risk?.title || '')}"></div>
    <div class="form-field"><label>Description</label><textarea id="f_description">${escapeHtml(risk?.description || '')}</textarea></div>
    <div class="form-grid">
      <div class="form-field"><label>Probability (1-5)</label><input type="number" min="1" max="5" id="f_prob" value="${risk?.probability ?? 3}"></div>
      <div class="form-field"><label>Impact (1-5)</label><input type="number" min="1" max="5" id="f_impact" value="${risk?.impact ?? 3}"></div>
      <div class="form-field"><label>Status</label><select id="f_status">${['Open','Mitigated','Closed'].map(s => `<option ${risk?.status===s?'selected':''}>${s}</option>`).join('')}</select></div>
      <div class="form-field"><label>Owner</label><input id="f_owner" value="${escapeHtml(risk?.owner || '')}"></div>
    </div>
    <div class="form-field"><label>Mitigation Plan</label><textarea id="f_mitigation">${escapeHtml(risk?.mitigation_plan || '')}</textarea></div>
    <div class="modal-actions"><button class="btn" id="cancelBtn">Cancel</button><button class="btn btn-primary" id="saveBtn">${isEdit ? 'Save Changes' : 'Create Risk'}</button></div>
    <p class="text-faint mt-8" style="font-size:11.5px;">Risks scoring 10+ (probability x impact) automatically trigger AI mitigation analysis on save.</p>
  `);
  document.getElementById('cancelBtn').onclick = closeModal;
  document.getElementById('saveBtn').onclick = async () => {
    const payload = {
      title: document.getElementById('f_title').value.trim(),
      description: document.getElementById('f_description').value,
      probability: parseInt(document.getElementById('f_prob').value || '3'),
      impact: parseInt(document.getElementById('f_impact').value || '3'),
      status: document.getElementById('f_status').value,
      owner: document.getElementById('f_owner').value,
      mitigation_plan: document.getElementById('f_mitigation').value,
    };
    if (!payload.title) { toast('Title is required.', 'error'); return; }
    try {
      if (isEdit) await api('PUT', `/api/risks/${risk.id}`, payload);
      else { await api('POST', '/api/risks', payload); toast('Risk created. High-risk items are auto-analyzed by AI.', 'success'); }
      if (isEdit) toast('Risk updated.', 'success');
      closeModal(); renderPage('risks');
    } catch (e) { toast(e.message, 'error'); }
  };
}
async function runRiskAnalysis(id) {
  openModal('AI Risk Analysis', '<div class="empty-state"><span class="spinner"></span> Analyzing risk...</div>');
  try {
    const result = await api('POST', '/api/ai/risk-analysis', withProvider({ risk_id: id }));
    setModalBody(`${providerPillHtml(result)}<div class="ai-box mt-16">${nl2br(result.analysis)}</div><div class="modal-actions"><button class="btn btn-primary" id="closeBtn">Close</button></div>`);
    document.getElementById('closeBtn').onclick = () => { closeModal(); renderPage('risks'); };
  } catch (e) { aiErrorModal(e); }
}

// ============================================================= Ideas
async function renderIdeas() {
  const ideas = await api('GET', '/api/ideas');
  const content = document.getElementById('content');
  content.innerHTML = `
    <div class="flex-between mb-8"><div></div><button class="btn btn-primary" id="newIdeaBtn">+ New Idea</button></div>
    <div class="cards-grid" id="ideasGrid" style="grid-template-columns:repeat(auto-fit,minmax(320px,1fr));">
      ${ideas.length ? ideas.map(ideaCard).join('') : '<div class="empty-state">No ideas submitted yet.</div>'}
    </div>`;
  document.getElementById('newIdeaBtn').onclick = () => openIdeaModal(null);
  ideas.forEach(i => {
    document.getElementById(`eval_${i.id}`)?.addEventListener('click', () => runIdeaEvaluation(i.id));
    document.getElementById(`edit_i_${i.id}`)?.addEventListener('click', () => openIdeaModal(i));
    document.getElementById(`del_i_${i.id}`)?.addEventListener('click', async () => {
      if (!confirm('Delete this idea?')) return;
      try { await api('DELETE', `/api/ideas/${i.id}`); toast('Idea deleted.', 'success'); renderPage('ideas'); }
      catch (e) { toast(e.message, 'error'); }
    });
  });
}
function scoreRow(label, value) {
  if (value === null || value === undefined) return '';
  return `<div class="flex-between" style="font-size:12px;margin-top:4px;"><span class="text-dim">${label}</span><span>${value}/10</span></div>`;
}
function ideaCard(i) {
  return `<div class="panel">
    <div class="flex-between"><h3 style="margin:0;">${escapeHtml(i.title)}</h3>${badge(i.estimated_difficulty)}</div>
    <p class="text-dim mt-8">${escapeHtml(i.description || '')}</p>
    <div class="text-faint" style="font-size:12px;">Target: ${escapeHtml(i.target_customer || '-')}</div>
    ${i.ai_overall_score !== null && i.ai_overall_score !== undefined ? `
      <div class="ai-box mt-16">
        <h4>AI Evaluation - Overall Score: ${i.ai_overall_score}/10</h4>
        ${scoreRow('Market Potential', i.ai_market_potential)}
        ${scoreRow('Difficulty', i.ai_difficulty_score)}
        ${scoreRow('Business Value', i.ai_business_value)}
        ${scoreRow('Risk', i.ai_risk_score)}
        ${scoreRow('Innovation', i.ai_innovation_score)}
        <p class="mt-8">${nl2br(i.ai_evaluation_text)}</p>
      </div>` : ''}
    <div class="flex-gap mt-16">
      <button class="btn btn-sm btn-ai" id="eval_${i.id}">Evaluate Idea</button>
      <button class="btn btn-sm" id="edit_i_${i.id}">Edit</button>
      <button class="btn btn-sm btn-danger" id="del_i_${i.id}">Delete</button>
    </div>
  </div>`;
}
function openIdeaModal(idea) {
  const isEdit = !!idea;
  openModal(isEdit ? 'Edit Idea' : 'New Business Idea', `
    <div class="form-field"><label>Title</label><input id="f_title" value="${escapeHtml(idea?.title || '')}"></div>
    <div class="form-field"><label>Description</label><textarea id="f_description">${escapeHtml(idea?.description || '')}</textarea></div>
    <div class="form-grid">
      <div class="form-field"><label>Target Customer</label><input id="f_target" value="${escapeHtml(idea?.target_customer || '')}"></div>
      <div class="form-field"><label>Expected Value</label><input id="f_value" value="${escapeHtml(idea?.expected_value || '')}"></div>
      <div class="form-field"><label>Estimated Difficulty</label><select id="f_difficulty">${['Low','Medium','High'].map(s => `<option ${idea?.estimated_difficulty===s?'selected':''}>${s}</option>`).join('')}</select></div>
    </div>
    <div class="modal-actions"><button class="btn" id="cancelBtn">Cancel</button><button class="btn btn-primary" id="saveBtn">${isEdit ? 'Save Changes' : 'Submit Idea'}</button></div>
  `);
  document.getElementById('cancelBtn').onclick = closeModal;
  document.getElementById('saveBtn').onclick = async () => {
    const payload = {
      title: document.getElementById('f_title').value.trim(),
      description: document.getElementById('f_description').value,
      target_customer: document.getElementById('f_target').value,
      expected_value: document.getElementById('f_value').value,
      estimated_difficulty: document.getElementById('f_difficulty').value,
    };
    if (!payload.title) { toast('Title is required.', 'error'); return; }
    try {
      if (isEdit) await api('PUT', `/api/ideas/${idea.id}`, payload);
      else await api('POST', '/api/ideas', payload);
      toast(isEdit ? 'Idea updated.' : 'Idea submitted.', 'success');
      closeModal(); renderPage('ideas');
    } catch (e) { toast(e.message, 'error'); }
  };
}
async function runIdeaEvaluation(id) {
  openModal('Evaluate Idea', '<div class="empty-state"><span class="spinner"></span> Evaluating idea...</div>');
  try {
    const result = await api('POST', '/api/ai/idea-evaluation', withProvider({ idea_id: id }));
    setModalBody(`${providerPillHtml(result)}<div class="ai-box mt-16">Evaluation complete - overall score: ${result.idea.ai_overall_score}/10.</div><div class="modal-actions"><button class="btn btn-primary" id="closeBtn">Close</button></div>`);
    document.getElementById('closeBtn').onclick = () => { closeModal(); renderPage('ideas'); };
  } catch (e) { aiErrorModal(e); }
}

// ============================================================= AI Operations Center
async function renderAIOps() {
  const [providers, logs] = await Promise.all([api('GET', '/api/ai/providers'), api('GET', '/api/ai/logs')]);
  const content = document.getElementById('content');
  content.innerHTML = `
    <div class="panel">
      <div class="flex-between mb-8"><h3 style="margin:0;">Provider Status</h3><button class="btn btn-ai" id="testAllBtn">Test All Providers</button></div>
      <div class="cards-grid" id="providerCards" style="grid-template-columns:repeat(auto-fit,minmax(260px,1fr));">
        ${Object.entries(providers).map(([key, p]) => providerCard(key, p)).join('')}
      </div>
    </div>
    <div class="panel">
      <div class="panel-header"><h3>Recent AI Activity</h3></div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Time</th><th>Provider</th><th>Operation</th><th>Success</th><th>Response Time</th><th>Fallback</th><th>Error</th></tr></thead>
          <tbody>${logs.length ? logs.map(logRow).join('') : `<tr><td colspan="7"><div class="empty-state">No AI calls yet.</div></td></tr>`}</tbody>
        </table>
      </div>
    </div>`;
  Object.keys(providers).forEach(key => {
    document.getElementById(`test_${key}`).onclick = () => testProvider(key);
  });
  document.getElementById('testAllBtn').onclick = async () => {
    for (const key of Object.keys(providers)) await testProvider(key);
  };
}
function providerCard(key, p) {
  const dot = p.configured ? '<span class="status-dot online"></span>Configured' : '<span class="status-dot offline"></span>Not Configured';
  return `<div class="provider-card" id="card_${key}">
    <h4>${escapeHtml(p.name)}</h4>
    <div class="text-faint" style="font-size:12px;">${dot}</div>
    <div class="text-faint" style="font-size:11.5px;">Model: ${escapeHtml(p.model)}</div>
    <div class="roles">Roles: ${p.roles.map(r => escapeHtml(r)).join(', ')}</div>
    <button class="btn btn-sm btn-ai btn-block" id="test_${key}">Test ${escapeHtml(p.name)}</button>
    <div class="test-result" id="result_${key}"></div>
  </div>`;
}
async function testProvider(key) {
  const resultEl = document.getElementById(`result_${key}`);
  resultEl.innerHTML = '<span class="spinner"></span> Testing...';
  try {
    const r = await api('POST', `/api/ai/test/${key}`);
    if (r.success) {
      resultEl.innerHTML = `<span class="status-dot online"></span>Available - ${r.response_time_ms}ms<br><span class="text-faint">${escapeHtml(r.message)}</span>`;
    } else {
      resultEl.innerHTML = `<span class="status-dot ${r.status === 'not_configured' ? 'offline' : 'err'}"></span>${escapeHtml(r.message)}`;
    }
  } catch (e) {
    resultEl.innerHTML = `<span class="status-dot err"></span>${escapeHtml(e.message)}`;
  }
}
function logRow(l) {
  return `<tr>
    <td class="text-dim">${fmtDateTime(l.timestamp)}</td>
    <td>${escapeHtml(l.provider)}</td>
    <td>${escapeHtml(l.operation)}</td>
    <td>${l.success ? '<span class="badge badge-completed">Success</span>' : '<span class="badge badge-failed">Failed</span>'}</td>
    <td>${l.response_time_ms ? Math.round(l.response_time_ms) + 'ms' : '-'}</td>
    <td>${l.fallback_used ? 'Yes' : 'No'}</td>
    <td class="text-faint">${escapeHtml(l.error_type || '-')}</td>
  </tr>`;
}

// ============================================================= Automations
async function renderAutomations() {
  const [automations, logs] = await Promise.all([api('GET', '/api/automations'), api('GET', '/api/automations/logs')]);
  const content = document.getElementById('content');
  content.innerHTML = `
    <div class="panel">
      <div class="panel-header"><h3>Automation Workflows</h3></div>
      <div class="cards-grid" id="automationCards" style="grid-template-columns:repeat(auto-fit,minmax(280px,1fr));">
        ${automations.map(a => `<div class="provider-card">
          <h4>${escapeHtml(a.name)}</h4>
          <div class="text-faint" style="font-size:11.5px;">${escapeHtml(a.trigger_type)}</div>
          <p class="text-dim mt-8" style="font-size:12.5px;">${escapeHtml(a.description)}</p>
          ${a.trigger_type.startsWith('manual') ? `<button class="btn btn-sm btn-ai btn-block mt-8" id="run_${a.key}">Run Now</button>` : `<div class="text-faint mt-8" style="font-size:11.5px;">Runs automatically when triggered.</div>`}
        </div>`).join('')}
      </div>
    </div>
    <div class="panel">
      <div class="flex-between mb-8"><h3 style="margin:0;">Automation Logs</h3><button class="btn" id="refreshLogsBtn">Refresh</button></div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Automation</th><th>Trigger</th><th>Started</th><th>Status</th><th>AI Provider</th><th>Result</th></tr></thead>
          <tbody id="autoLogsBody">${logs.length ? logs.map(automationLogRow).join('') : `<tr><td colspan="6"><div class="empty-state">No automation runs yet. Try "Run Now" above.</div></td></tr>`}</tbody>
        </table>
      </div>
    </div>`;
  automations.filter(a => a.trigger_type.startsWith('manual')).forEach(a => {
    document.getElementById(`run_${a.key}`).onclick = () => runAutomation(a.key);
  });
  document.getElementById('refreshLogsBtn').onclick = () => renderPage('automations');
}
function automationLogRow(l) {
  return `<tr>
    <td><strong>${escapeHtml(l.automation_name)}</strong></td>
    <td class="text-dim" style="max-width:220px;">${escapeHtml(l.trigger)}</td>
    <td class="text-dim">${fmtDateTime(l.started_at)}</td>
    <td>${badge(l.status)}</td>
    <td>${escapeHtml(l.ai_provider_used || '-')}</td>
    <td class="text-faint" style="max-width:320px;">${escapeHtml(l.result || '-')}</td>
  </tr>`;
}
async function runAutomation(key) {
  toast('Running automation...');
  try {
    const result = await api('POST', '/api/automations/run', withProvider({ name: key }));
    toast('Automation completed.', 'success');
    renderPage('automations');
  } catch (e) { toast(e.message, 'error'); }
}

// ============================================================= Analytics
async function renderAnalytics() {
  const a = await api('GET', '/api/analytics');
  const content = document.getElementById('content');
  content.innerHTML = `
    <div class="cards-grid">
      ${statCard('Task Completion Rate', a.task_completion_rate + '%')}
      ${statCard('Automation Runs', a.automation_execution_count.total, `${a.automation_execution_count.Success} success / ${a.automation_execution_count.Failed} failed`)}
    </div>
    <div class="two-col">
      <div class="panel"><div class="panel-header"><h3>Tasks by Priority</h3></div><div class="chart-wrap"><canvas id="chartPriority"></canvas></div></div>
      <div class="panel"><div class="panel-header"><h3>Risk Distribution</h3></div><div class="chart-wrap"><canvas id="chartRisk"></canvas></div></div>
    </div>
    <div class="two-col">
      <div class="panel"><div class="panel-header"><h3>KPI Performance</h3></div><div class="chart-wrap"><canvas id="chartKpi"></canvas></div></div>
      <div class="panel"><div class="panel-header"><h3>Team Workload</h3></div><div class="chart-wrap"><canvas id="chartWorkload"></canvas></div></div>
    </div>
    <div class="panel"><div class="panel-header"><h3>Project Progress</h3></div><div class="chart-wrap"><canvas id="chartProjects"></canvas></div></div>
  `;
  drawBar('chartPriority', Object.keys(a.tasks_by_priority), Object.values(a.tasks_by_priority), 'Tasks');
  drawDoughnut('chartRisk', Object.keys(a.risk_distribution), Object.values(a.risk_distribution));
  drawBar('chartKpi', a.kpi_performance.map(k => k.name), a.kpi_performance.map(k => k.progress), 'Progress %');
  drawBar('chartWorkload', a.team_workload.map(w => w.name), a.team_workload.map(w => w.workload), 'Workload %');
  drawBar('chartProjects', a.project_progress.map(p => p.name), a.project_progress.map(p => p.progress), 'Progress %');
}

// ============================================================= Settings
async function renderSettings() {
  const settings = await api('GET', '/api/settings');
  const content = document.getElementById('content');
  content.innerHTML = `
    <div class="panel">
      <div class="panel-header"><h3>General</h3></div>
      <div class="settings-row">
        <div><strong>Application Name</strong><div class="text-faint" style="font-size:12px;">Shown in the sidebar and browser title.</div></div>
        <input id="s_appname" value="${escapeHtml(settings.app_name)}" style="max-width:220px;background:var(--panel-2);border:1px solid var(--border);border-radius:8px;padding:8px;color:var(--text);">
      </div>
      <div class="settings-row">
        <div><strong>Default AI Provider</strong><div class="text-faint" style="font-size:12px;">Used when "Automatic" routing selects a starting provider.</div></div>
        <select id="s_provider" style="background:var(--panel-2);border:1px solid var(--border);border-radius:8px;padding:8px;color:var(--text);">
          ${['automatic','openai','claude','gemini'].map(p => `<option value="${p}" ${settings.default_ai_provider===p?'selected':''}>${p === 'automatic' ? 'Automatic' : p[0].toUpperCase()+p.slice(1)}</option>`).join('')}
        </select>
      </div>
      <div class="settings-row">
        <div><strong>Automatic Fallback</strong><div class="text-faint" style="font-size:12px;">If a provider fails, try the next configured provider.</div></div>
        <label class="toggle-switch"><input type="checkbox" id="s_fallback" ${settings.auto_fallback ? 'checked' : ''}><span class="toggle-slider"></span></label>
      </div>
      <div class="settings-row">
        <div><strong>Theme</strong><div class="text-faint" style="font-size:12px;">Choose light or dark mode.</div></div>
        <select id="s_theme" style="background:var(--panel-2);border:1px solid var(--border);border-radius:8px;padding:8px;color:var(--text);">
          <option value="dark">Dark</option><option value="light">Light</option>
        </select>
      </div>
      <div class="mt-16"><button class="btn btn-primary" id="saveSettingsBtn">Save Settings</button></div>
    </div>
    <div class="panel">
      <div class="panel-header"><h3>AI Provider Configuration Status</h3></div>
      <div class="cards-grid" style="grid-template-columns:repeat(auto-fit,minmax(240px,1fr));">
        ${Object.entries(settings.providers).map(([key, p]) => `
          <div class="provider-card">
            <h4>${escapeHtml(p.name)}</h4>
            <div class="text-faint" style="font-size:12px;">${p.configured ? '<span class="status-dot online"></span>Configured' : '<span class="status-dot offline"></span>Not configured'}</div>
            <div class="text-faint" style="font-size:11.5px;">API keys are set via environment variables and are never shown here.</div>
          </div>`).join('')}
      </div>
      <p class="text-faint mt-16" style="font-size:12px;">To configure a provider, set its API key in your <code>.env</code> file locally or in your Render environment variables, then restart the app.</p>
    </div>
  `;
  document.getElementById('s_theme').value = localStorage.getItem('opspilot_theme') || 'dark';
  document.getElementById('saveSettingsBtn').onclick = async () => {
    const theme = document.getElementById('s_theme').value;
    localStorage.setItem('opspilot_theme', theme);
    applyTheme(theme);
    try {
      await api('PUT', '/api/settings', {
        app_name: document.getElementById('s_appname').value,
        default_ai_provider: document.getElementById('s_provider').value,
        auto_fallback: document.getElementById('s_fallback').checked,
      });
      toast('Settings saved.', 'success');
    } catch (e) { toast(e.message, 'error'); }
  };
}
function applyTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
}

// ============================================================= AI Assistant
function openAssistant() {
  openModal('AI Operations Assistant', `
    <div class="chip-row" id="assistantChips">
      ${['What should the team focus on today?','Which projects are at risk?','Which tasks should I prioritize?','What are our biggest operational risks?','How can we improve our current workflow?','What should we discuss in our next meeting?'].map(q => `<div class="chip-btn" data-q="${escapeHtml(q)}">${escapeHtml(q)}</div>`).join('')}
    </div>
    <div class="form-field"><textarea id="assistantInput" placeholder="Ask about your tasks, projects, risks, goals..."></textarea></div>
    <div class="modal-actions"><button class="btn btn-primary" id="askBtn">Ask</button></div>
    <div id="assistantAnswer" class="mt-16"></div>
  `, { wide: true });
  document.querySelectorAll('#assistantChips .chip-btn').forEach(c => c.onclick = () => {
    document.getElementById('assistantInput').value = c.dataset.q;
  });
  document.getElementById('askBtn').onclick = async () => {
    const q = document.getElementById('assistantInput').value.trim();
    if (!q) { toast('Enter a question first.', 'error'); return; }
    const answerBox = document.getElementById('assistantAnswer');
    answerBox.innerHTML = '<div class="empty-state"><span class="spinner"></span> Thinking...</div>';
    try {
      const result = await api('POST', '/api/ai/assistant', withProvider({ question: q }));
      answerBox.innerHTML = `${providerPillHtml(result)}<div class="ai-box mt-16">${nl2br(result.answer)}</div>`;
    } catch (e) {
      answerBox.innerHTML = `<div class="ai-box" style="border-color:#f87171;background:rgba(248,113,113,0.08);">${escapeHtml(e.message)}</div>`;
    }
  };
}

function aiErrorModal(e) {
  setModalBody(`<div class="ai-box" style="border-color:#f87171;background:rgba(248,113,113,0.08);">${escapeHtml(e.message)}</div><div class="modal-actions"><button class="btn" id="closeErrBtn">Close</button></div>`);
  document.getElementById('closeErrBtn').onclick = closeModal;
}

// ============================================================= Notifications
async function loadNotifications() {
  const notifs = await api('GET', '/api/notifications');
  state.notifications = notifs;
  const unread = notifs.filter(n => !n.is_read).length;
  const countEl = document.getElementById('notifCount');
  if (unread > 0) { countEl.style.display = 'flex'; countEl.textContent = unread; }
  else { countEl.style.display = 'none'; }
}
function openNotifications() {
  const notifs = state.notifications;
  openModal('Notifications', `
    ${notifs.length ? `<div class="mb-8"><button class="btn btn-sm" id="markAllBtn">Mark all as read</button></div>` : ''}
    <div>${notifs.length ? notifs.map(n => `
      <div class="notif-item ${n.is_read ? '' : 'unread'}" data-id="${n.id}">
        <div>${escapeHtml(n.message)}</div>
        <div class="notif-time">${fmtDateTime(n.created_at)} ${n.type ? '· ' + escapeHtml(n.type) : ''}</div>
      </div>`).join('') : '<div class="empty-state">No notifications.</div>'}</div>
  `);
  document.getElementById('markAllBtn')?.addEventListener('click', async () => {
    await api('PUT', '/api/notifications/read-all');
    await loadNotifications();
    closeModal();
  });
  document.querySelectorAll('.notif-item.unread').forEach(el => {
    el.addEventListener('click', async () => {
      await api('PUT', `/api/notifications/${el.dataset.id}/read`);
      await loadNotifications();
      el.classList.remove('unread');
    });
  });
}

// ============================================================= Init
function init() {
  document.querySelectorAll('.nav-link').forEach(el => el.addEventListener('click', () => navigate(el.dataset.page)));
  document.getElementById('mobileToggle').addEventListener('click', () => document.getElementById('sidebar').classList.toggle('open'));
  document.getElementById('assistantBtn').addEventListener('click', openAssistant);
  document.getElementById('notifBtn').addEventListener('click', openNotifications);

  const savedTheme = localStorage.getItem('opspilot_theme') || 'dark';
  applyTheme(savedTheme);

  loadNotifications();
  setInterval(loadNotifications, 30000);
  navigate('dashboard');
}

document.addEventListener('DOMContentLoaded', init);
