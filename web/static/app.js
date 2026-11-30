const $ = (id) => document.getElementById(id);

const els = {
  engine: $("engine"),
  form: $("job-form"),
  topic: $("topic"),
  duration: $("duration"),
  durationOut: $("duration-out"),
  aspectGroup: $("aspect-group"),
  voice: $("voice"),
  subStyle: $("sub_style"),
  narrative: $("narrative"),
  expert: $("expert"),
  ui: $("ui"),
  submit: $("submit-btn"),
  cancel: $("cancel-btn"),
  bar: $("bar"),
  step: $("step-label"),
  pct: $("pct-label"),
  log: $("log"),
  outputs: $("outputs"),
  recent: $("recent-list"),
};

let currentJobId = null;
let pollTimer = null;
let aspectValue = "9:16";
let lastLogCount = 0;

function setEngine(text, cls) {
  els.engine.textContent = text;
  els.engine.className = "engine" + (cls ? " " + cls : "");
}

function fillSelect(select, items, selected) {
  select.innerHTML = "";
  for (const item of items) {
    const option = document.createElement("option");
    option.value = item.value;
    option.textContent = item.label;
    if (item.value === selected) option.selected = true;
    select.appendChild(option);
  }
}

function renderAspectButtons(items) {
  els.aspectGroup.innerHTML = "";
  for (const item of items) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = item.label.split("—")[0].trim() || item.value;
    button.dataset.value = item.value;
    button.setAttribute("aria-pressed", String(item.value === aspectValue));
    button.addEventListener("click", () => {
      aspectValue = item.value;
      for (const btn of els.aspectGroup.children) {
        btn.setAttribute("aria-pressed", String(btn.dataset.value === aspectValue));
      }
    });
    els.aspectGroup.appendChild(button);
  }
}

function setProgress(pct, status) {
  const value = Math.max(0, Math.min(100, pct || 0));
  els.bar.style.width = value + "%";
  els.bar.className = "bar" + (status === "done" ? " done" : status === "failed" || status === "cancelled" ? " failed" : "");
  els.pct.textContent = Math.round(value) + "%";
}

function renderLog(lines) {
  if (!lines || !lines.length) return;
  const pinned = els.log.scrollTop + els.log.clientHeight >= els.log.scrollHeight - 40;
  els.log.textContent = lines.join("\n");
  if (pinned) els.log.scrollTop = els.log.scrollHeight;
}

function renderOutputs(outputs) {
  els.outputs.innerHTML = "";
  for (const file of outputs || []) {
    const link = document.createElement("a");
    link.href = file.url;
    link.target = "_blank";
    link.rel = "noopener";
    link.innerHTML = "⬇ " + file.name + " <span class=\"size\">" + file.size_mb + " MB</span>";
    els.outputs.appendChild(link);
  }
}

async function refreshRecent() {
  try {
    const res = await fetch("/api/outputs");
    const data = await res.json();
    const items = data.outputs || [];
    if (!items.length) {
      els.recent.innerHTML = '<li class="empty">Chưa có video nào.</li>';
      return;
    }
    els.recent.innerHTML = "";
    for (const file of items) {
      const li = document.createElement("li");
      const link = document.createElement("a");
      link.href = file.url;
      link.target = "_blank";
      link.rel = "noopener";
      link.textContent = file.name;
      const meta = document.createElement("span");
      meta.className = "meta";
      meta.textContent = file.size_mb + " MB · " + new Date(file.mtime * 1000).toLocaleString("vi-VN");
      li.appendChild(link);
      li.appendChild(meta);
      els.recent.appendChild(li);
    }
  } catch (err) {
    /* im lặng: danh sách gần đây không ảnh hưởng tác vụ chính */
  }
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
}

function applyJob(job) {
  setProgress(job.progress, job.status);
  els.step.textContent = job.error || job.step || "";
  renderLog(job.log);
  if (job.outputs && job.outputs.length) renderOutputs(job.outputs);

  const running = job.status === "running";
  els.submit.disabled = running;
  els.cancel.hidden = !running;
  setEngine(
    running ? "Đang dựng video…" : job.status === "done" ? "Hoàn tất" : job.status === "failed" ? "Pipeline lỗi" : "Đã huỷ",
    running ? "busy" : job.status === "done" ? "ready" : "down"
  );
}

async function pollJob() {
  if (!currentJobId) return;
  try {
    const res = await fetch("/api/jobs/" + currentJobId);
    if (!res.ok) throw new Error("Không đọc được trạng thái tác vụ");
    const job = await res.json();
    applyJob(job);
    if (job.status !== "running") {
      stopPolling();
      els.submit.disabled = false;
      els.cancel.hidden = true;
      refreshRecent();
    }
  } catch (err) {
    els.step.textContent = err.message;
  }
}

async function startJob(event) {
  event.preventDefault();
  const topic = els.topic.value.trim();
  if (topic.length < 3) {
    els.topic.focus();
    return;
  }

  els.submit.disabled = true;
  els.outputs.innerHTML = "";
  els.log.textContent = "Đang gửi yêu cầu…";
  setProgress(0, "running");
  els.step.textContent = "Đang khởi động pipeline…";
  setEngine("Đang dựng video…", "busy");

  try {
    const res = await fetch("/api/jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        topic,
        duration: parseFloat(els.duration.value),
        voice: els.voice.value,
        aspect: aspectValue,
        sub_style: els.subStyle.value,
        narrative: els.narrative.value,
        expert: els.expert.value,
        ui: els.ui.value,
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Không tạo được tác vụ");
    currentJobId = data.id;
    lastLogCount = 0;
    stopPolling();
    pollTimer = setInterval(pollJob, 1200);
    pollJob();
  } catch (err) {
    els.step.textContent = err.message;
    setProgress(0, "failed");
    setEngine("Lỗi", "down");
    els.submit.disabled = false;
  }
}

async function cancelJob() {
  if (!currentJobId) return;
  els.cancel.disabled = true;
  try {
    await fetch("/api/jobs/" + currentJobId + "/cancel", { method: "POST" });
    els.step.textContent = "Đang huỷ tác vụ…";
  } finally {
    els.cancel.disabled = false;
  }
}

async function loadOptions() {
  try {
    const res = await fetch("/api/options");
    const data = await res.json();
    fillSelect(els.voice, data.voices, data.defaults.voice);
    fillSelect(els.subStyle, data.sub_styles, data.defaults.sub_style);
    fillSelect(els.narrative, data.narratives, "auto");
    fillSelect(els.expert, data.experts, "auto");
    fillSelect(els.ui, data.uis, "auto");
    renderAspectButtons(data.aspects);
    setEngine("Sẵn sàng", "ready");
  } catch (err) {
    setEngine("Không kết nối được server", "down");
  }
}

els.duration.addEventListener("input", () => {
  const value = parseFloat(els.duration.value);
  els.durationOut.textContent = value + " phút";
});

els.form.addEventListener("submit", startJob);
els.cancel.addEventListener("click", cancelJob);

loadOptions();
refreshRecent();
