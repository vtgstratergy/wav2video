"""
Web UI cho wav2vid — FastAPI wrapper quanh pipeline CLI (`main.py`).

Chạy:
    uvicorn web.server:app --host 0.0.0.0 --port 3000
"""

from __future__ import annotations

import os
import re
import signal
import subprocess
import sys
import threading
import time
import uuid
from collections import deque
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import (  # noqa: E402  (dùng chung danh sách tuỳ chọn với app desktop)
    ASPECT_OPTIONS,
    EXPERT_OPTIONS,
    NARRATIVE_OPTIONS,
    SUB_OPTIONS,
    UI_OPTIONS,
    VOICE_OPTIONS,
)
from config.settings import WORKSPACE_DIR  # noqa: E402

STATIC_DIR = Path(__file__).resolve().parent / "static"
MAX_LOG_LINES = 500

app = FastAPI(title="wav2vid Studio")

JOBS: Dict[str, Dict[str, Any]] = {}
JOBS_LOCK = threading.Lock()


class JobRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=400)
    duration: float = 3.0
    voice: str = "vanthanhthu"
    aspect: str = "9:16"
    sub_style: str = "tiktok_yellow"
    narrative: str = "auto"
    expert: str = "auto"
    ui: str = "auto"


def _pairs(options: List[tuple]) -> List[Dict[str, str]]:
    return [{"value": value, "label": label} for value, label in options]


def _build_cmd(req: JobRequest) -> List[str]:
    duration = max(0.5, min(30.0, float(req.duration)))
    cmd = [
        sys.executable, "-m", "main", "--broll",
        "--duration", f"{duration:g}",
        "--voice", req.voice,
        "--aspect", req.aspect,
        "--narrative", req.narrative,
        "--expert", req.expert,
        "--ui", req.ui,
    ]
    if req.sub_style and req.sub_style != "none":
        cmd.extend(["--sub-style", req.sub_style])
    cmd.append(req.topic.strip())
    return cmd


def _job_summary(job: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": job["id"],
        "status": job["status"],
        "progress": round(job["progress"], 1),
        "step": job["step"],
        "topic": job["topic"],
        "started_at": job["started_at"],
        "finished_at": job["finished_at"],
        "error": job.get("error"),
    }


# Mốc tiến độ theo đúng các dòng pipeline in ra (graph/broll_director.py).
_STAGES = (
    (r"Đang yêu cầu LLM soạn kịch bản", 8.0, "Đang viết kịch bản điện ảnh…"),
    (r"Kịch bản đã sẵn sàng", 28.0, "Kịch bản đã xong"),
    (r"kiến tạo video tư liệu|Tạo thành công footage", 38.0, "Đang tạo footage điện ảnh…"),
    (r"tự động tìm và kiểm duyệt video tư liệu", 46.0, "Đang tìm B-roll phù hợp…"),
    (r"Đã sẵn sàng \d+ video tư liệu|Sử dụng \d+ video tư liệu", 52.0, "Đã có video tư liệu"),
    (r"Đang lồng tiếng", 58.0, "Đang thu âm lồng tiếng…"),
    (r"Thu âm hoàn tất", 68.0, "Đã thu âm xong"),
    (r"Dựng video theo cấu trúc", 74.0, "Đang dựng phân cảnh…"),
    (r"Cắt ghép B-roll bổ trợ", 80.0, "Đang cắt ghép B-roll…"),
    (r"Video B-roll thô đã dựng xong", 86.0, "Đã ghép xong luồng video"),
    (r"hoàn thiện Master Video|ghép luồng video B-Roll", 92.0, "Đang render master 1080p…"),
    (r"MASTER VIDEO ĐÃ HOÀN TẤT", 97.0, "Đã có master video"),
    (r"Omnichannel Bundle", 99.0, "Đang tạo bộ ấn phẩm đăng tải…"),
)


def _progress_from_line(line: str) -> Optional[float]:
    match = re.search(r"(\d{1,3})\s*%", line)
    if match:
        return min(99.0, float(match.group(1)))
    return None


def _stage_from_line(line: str) -> Optional[tuple]:
    for pattern, percent, label in _STAGES:
        if re.search(pattern, line):
            return percent, label
    return None


def _outputs_since(started_ts: float) -> List[Dict[str, Any]]:
    found: List[Dict[str, Any]] = []
    workspace = Path(WORKSPACE_DIR)
    if not workspace.is_dir():
        return found
    for path in workspace.rglob("*.mp4"):
        try:
            stat = path.stat()
        except OSError:
            continue
        if stat.st_mtime < started_ts - 2:
            continue
        rel = path.relative_to(workspace).as_posix()
        found.append({
            "name": path.name,
            "path": rel,
            "size_mb": round(stat.st_size / 1e6, 1),
            "mtime": stat.st_mtime,
            "url": f"/api/files/{rel}",
        })
    found.sort(key=lambda item: item["mtime"], reverse=True)
    return found[:8]


def _run_job(job_id: str, cmd: List[str]) -> None:
    job = JOBS[job_id]
    env = dict(os.environ)
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONPATH"] = str(ROOT)
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(ROOT),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            start_new_session=True,
        )
    except Exception as exc:  # noqa: BLE001
        job["status"] = "failed"
        job["error"] = f"Không khởi chạy được pipeline: {exc}"
        job["finished_at"] = time.time()
        return

    job["proc"] = proc
    assert proc.stdout is not None
    for raw in proc.stdout:
        line = raw.rstrip()
        if not line:
            continue
        job["log"].append(line)
        pct = _progress_from_line(line)
        if pct is not None:
            job["progress"] = max(job["progress"], pct)
        stage = _stage_from_line(line)
        if stage:
            percent, label = stage
            job["progress"] = max(job["progress"], percent)
            job["step"] = label
    code = proc.wait()

    if job.get("cancelled"):
        job["status"] = "cancelled"
        job["step"] = "Đã huỷ"
    elif code == 0:
        job["status"] = "done"
        job["progress"] = 100.0
        job["step"] = "Hoàn tất 100%"
    else:
        job["status"] = "failed"
        job["error"] = f"Pipeline dừng với mã lỗi {code}. Xem nhật ký bên dưới."
        job["step"] = "Lỗi"
    job["outputs"] = _outputs_since(job["started_at"])
    job["finished_at"] = time.time()


@app.get("/api/health")
def health() -> Dict[str, bool]:
    return {"ok": True}


@app.get("/api/options")
def options() -> Dict[str, Any]:
    return {
        "voices": _pairs(VOICE_OPTIONS),
        "aspects": _pairs(ASPECT_OPTIONS),
        "sub_styles": _pairs(SUB_OPTIONS),
        "narratives": _pairs(NARRATIVE_OPTIONS),
        "experts": _pairs(EXPERT_OPTIONS),
        "uis": _pairs(UI_OPTIONS),
        "defaults": {"duration": 3.0, "voice": "vanthanhthu", "aspect": "9:16", "sub_style": "tiktok_yellow"},
    }


@app.get("/api/jobs")
def list_jobs() -> Dict[str, Any]:
    with JOBS_LOCK:
        jobs = sorted(JOBS.values(), key=lambda job: job["started_at"], reverse=True)
        return {"jobs": [_job_summary(job) for job in jobs[:20]]}


@app.post("/api/jobs")
def create_job(req: JobRequest) -> Dict[str, str]:
    with JOBS_LOCK:
        for job in JOBS.values():
            if job["status"] == "running":
                raise HTTPException(status_code=409, detail="Đang có một video được tạo. Vui lòng chờ hoàn tất hoặc huỷ.")
        job_id = uuid.uuid4().hex[:12]
        JOBS[job_id] = {
            "id": job_id,
            "status": "running",
            "progress": 0.0,
            "step": "Đang khởi động pipeline…",
            "topic": req.topic.strip(),
            "started_at": time.time(),
            "finished_at": None,
            "log": deque(maxlen=MAX_LOG_LINES),
            "outputs": [],
            "cancelled": False,
        }
        cmd = _build_cmd(req)
    threading.Thread(target=_run_job, args=(job_id, cmd), daemon=True).start()
    return {"id": job_id}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str) -> Dict[str, Any]:
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Không tìm thấy tác vụ")
    data = _job_summary(job)
    data["log"] = list(job["log"])
    data["outputs"] = job["outputs"]
    return data


@app.post("/api/jobs/{job_id}/cancel")
def cancel_job(job_id: str) -> Dict[str, str]:
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Không tìm thấy tác vụ")
    if job["status"] != "running":
        raise HTTPException(status_code=400, detail="Tác vụ đã kết thúc")
    job["cancelled"] = True
    proc = job.get("proc")
    if proc and proc.poll() is None:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except OSError:
            proc.terminate()
    return {"status": "cancelling"}


@app.get("/api/outputs")
def recent_outputs() -> Dict[str, Any]:
    return {"outputs": _outputs_since(time.time() - 30 * 24 * 3600)}


@app.get("/api/files/{relpath:path}")
def get_file(relpath: str) -> FileResponse:
    workspace = Path(WORKSPACE_DIR).resolve()
    target = (workspace / relpath).resolve()
    if not str(target).startswith(str(workspace)) or not target.is_file():
        raise HTTPException(status_code=404, detail="Không tìm thấy file")
    return FileResponse(target, filename=target.name)


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
