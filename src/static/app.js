const STATUSES = ["Applied", "Interviewing", "Offer", "Rejected"];

async function fetchJSON(url, options) {
  const res = await fetch(url, options);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${res.status})`);
  }
  return res.json();
}

async function loadDashboard() {
  const stats = await fetchJSON("/api/dashboard");

  document.getElementById("stat-total").textContent = stats.total_applications;

  const statusList = document.getElementById("status-breakdown");
  statusList.innerHTML = "";
  const entries = Object.entries(stats.status_counts);
  if (entries.length === 0) {
    statusList.innerHTML = "<li>No data yet</li>";
  } else {
    for (const [status, count] of entries) {
      const li = document.createElement("li");
      li.textContent = `${status}: ${count}`;
      statusList.appendChild(li);
    }
  }

  const skillsList = document.getElementById("top-skills");
  skillsList.innerHTML = "";
  if (stats.top_skills.length === 0) {
    skillsList.innerHTML = "<li>No data yet</li>";
  } else {
    for (const { skill, count } of stats.top_skills) {
      const li = document.createElement("li");
      li.textContent = `${skill} (${count})`;
      skillsList.appendChild(li);
    }
  }
}

function statusSelect(company, jobTitle, currentStatus) {
  const select = document.createElement("select");
  const options = STATUSES.includes(currentStatus) ? STATUSES : [currentStatus, ...STATUSES];
  for (const status of options) {
    const opt = document.createElement("option");
    opt.value = status;
    opt.textContent = status;
    if (status === currentStatus) opt.selected = true;
    select.appendChild(opt);
  }
  select.addEventListener("change", async () => {
    select.disabled = true;
    try {
      await fetchJSON("/api/applications/status", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ company, job_title: jobTitle, status: select.value }),
      });
      await loadDashboard();
    } catch (err) {
      alert(`Failed to update status: ${err.message}`);
      select.value = currentStatus;
    } finally {
      select.disabled = false;
    }
  });
  return select;
}

async function loadApplications() {
  const applications = await fetchJSON("/api/applications");
  const body = document.getElementById("applications-body");
  body.innerHTML = "";

  if (applications.length === 0) {
    body.innerHTML = '<tr><td colspan="7" class="empty-row">No applications yet.</td></tr>';
    return;
  }

  for (const app of applications) {
    const tr = document.createElement("tr");

    const cells = [app.company, app.job_title, app.location || "—", app.pay || "—"];
    for (const value of cells) {
      const td = document.createElement("td");
      td.textContent = value;
      tr.appendChild(td);
    }

    const statusTd = document.createElement("td");
    statusTd.appendChild(statusSelect(app.company, app.job_title, app.status));
    tr.appendChild(statusTd);

    const dateTd = document.createElement("td");
    dateTd.textContent = app.date_applied;
    tr.appendChild(dateTd);

    const skillsTd = document.createElement("td");
    const skillsWrap = document.createElement("div");
    skillsWrap.className = "skills-cell";
    for (const skill of app.skills) {
      const tag = document.createElement("span");
      tag.className = "skill-tag";
      tag.textContent = skill;
      skillsWrap.appendChild(tag);
    }
    skillsTd.appendChild(skillsWrap);
    tr.appendChild(skillsTd);

    body.appendChild(tr);
  }
}

async function refreshAll() {
  await Promise.all([loadDashboard(), loadApplications()]);
}

function setFormStatus(message, kind) {
  const el = document.getElementById("add-status");
  el.textContent = message;
  el.className = `form-status ${kind || ""}`.trim();
}

document.getElementById("add-form").addEventListener("submit", async (event) => {
  event.preventDefault();

  const text = document.getElementById("job-text").value.trim();
  const fileInput = document.getElementById("job-file");
  const file = fileInput.files[0];

  if (!text && !file) {
    setFormStatus("Paste a job description or choose a file.", "error");
    return;
  }

  const submitBtn = document.getElementById("add-submit");
  submitBtn.disabled = true;
  setFormStatus("Analyzing with Gemini...", "");

  try {
    const formData = new FormData();
    if (file) {
      formData.append("file", file);
    } else {
      formData.append("text", text);
    }

    const job = await fetchJSON("/api/applications", { method: "POST", body: formData });
    setFormStatus(`Saved "${job.job_title}" at ${job.company}.`, "success");
    document.getElementById("job-text").value = "";
    fileInput.value = "";
    await refreshAll();
  } catch (err) {
    setFormStatus(err.message, "error");
  } finally {
    submitBtn.disabled = false;
  }
});

refreshAll();
