"""
Ứng dụng Desktop đơn giản cho người dùng phổ thông (Không cần biết code).
Chỉ cần mở app -> dán Gemini API Key -> nhập chủ đề (Prompt) -> bấm TẠO VIDEO NGAY.
Hỗ trợ giao diện cửa sổ (Tkinter) trên Windows/macOS/Linux và chế độ cấu hình nhanh trên Terminal nếu thiếu Tk.
"""

import json
import os
import platform
import queue
import re
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
ENV_EXAMPLE_PATH = BASE_DIR / ".env.example"
CONFIG_PATH = BASE_DIR / "app_config.json"
WORKSPACE_DIR = BASE_DIR / "workspace"

VOICE_OPTIONS = [
    ("vanthanhthu", "vanthanhthu — Nam trầm khoa học (Nhanh, khuyên dùng)"),
    ("review_phim", "review_phim — Nữ Review Phim (Dồn dập, kịch tính)"),
    ("gen_z", "gen_z — Nữ Gen Z (Tươi sáng, bắt trend)"),
    ("giat_gan", "giat_gan — Nam Giật Gân (Bí ẩn, tài liệu)"),
    ("nam_review", "nam_review — Nam Hiện Đại (Công nghệ, tài chính)"),
    ("clone", "clone — Giọng Clone Offline (từ workspace/voice-preview.mp3)"),
]

ASPECT_OPTIONS = [
    ("9:16", "9:16 — Dọc (TikTok / YouTube Shorts / Reels)"),
    ("16:9", "16:9 — Ngang (YouTube)"),
]

SUB_OPTIONS = [
    ("none", "none — Không phụ đề (Khung hình sạch 100%)"),
    ("tiktok_yellow", "tiktok_yellow — Phụ đề TikTok chữ vàng viền đen"),
]

NARRATIVE_OPTIONS = [
    ("auto", "auto — Tự động phân tích theo chủ đề (Khuyên dùng)"),
    ("hook_retain_payoff", "hook_retain_payoff — Hook giữ chân & Trả giá trị (Viral Shorts/TikTok)"),
    ("abt", "abt — Bối cảnh -> Mâu thuẫn -> Hệ quả (And-But-Therefore)"),
    ("in_medias_res", "in_medias_res — Nhảy thẳng vào hiện trường nghẹt thở"),
    ("visual_math_essay", "visual_math_essay — Luận văn thị giác toán học / 3Blue1Brown"),
    ("freytag_3_act", "freytag_3_act — Cấu trúc kịch tính 3 hồi kinh điển Freytag"),
    ("pixar_story_spine", "pixar_story_spine — Xương sống chuyện kể Pixar truyền cảm hứng"),
    ("myth_vs_reality", "myth_vs_reality — Bóc trần sự thật vs Huyền thoại"),
    ("scqa", "scqa — Tình huống -> Biến cố -> Câu hỏi -> Lời giải (McKinsey)"),
    ("open_loops", "open_loops — Vòng lặp tò mò đa tầng (Hiệu ứng Zeigarnik)"),
    ("rule_of_three", "rule_of_three — Quy tắc tam đoạn nhịp điệu ghi nhớ"),
    ("pas", "pas — Nỗi đau -> Khoét sâu -> Giải pháp (Problem-Agitate-Solve)"),
    ("bab", "bab — Trước -> Sau -> Chiếc cầu chuyển hóa (Before-After-Bridge)"),
    ("aida", "aida — Chú ý -> Thích thú -> Khao khát -> Hành động"),
]

EXPERT_OPTIONS = [
    ("auto", "auto — Tự động chọn theo chủ đề (Khuyên dùng)"),
    ("general_documentary_researcher", "general_documentary_researcher — Nhà nghiên cứu & Biên kịch tài liệu tổng hợp"),
    ("math_olympiad_historian", "math_olympiad_historian — Nhà sử học & Chuyên gia câu đố Toán học / Olympia"),
    ("aerospace_systems_engineer", "aerospace_systems_engineer — Kỹ sư trưởng hệ thống Hàng không & Vũ trụ"),
    ("semiconductor_physics_phd", "semiconductor_physics_phd — Tiến sĩ Vật lý Bán dẫn & Vi mạch tích hợp"),
    ("geopolitical_energy_analyst", "geopolitical_energy_analyst — Chuyên gia Phân tích Địa chính trị & Chuỗi cung ứng Năng lượng"),
    ("macroeconomist_emerging_markets", "macroeconomist_emerging_markets — Nhà Kinh tế trưởng Thị trường mới nổi"),
    ("cybersecurity_forensic_architect", "cybersecurity_forensic_architect — Kiến trúc sư Điều tra An ninh mạng & Mã độc"),
    ("military_tactics_logistics_historian", "military_tactics_logistics_historian — Nhà sử học Chiến thuật & Hậu cần Quân sự"),
    ("evolutionary_biologist_geneticist", "evolutionary_biologist_geneticist — Nhà Sinh học tiến hóa & Di truyền học"),
    ("deep_sea_oceanographer", "deep_sea_oceanographer — Nhà Hải dương học & Địa chất đáy biển sâu"),
    ("neuroscientist_cognitive_psychologist", "neuroscientist_cognitive_psychologist — Chuyên gia Khoa học thần kinh & Nhận thức hành vi"),
    ("ancient_archaeologist_anthropologist", "ancient_archaeologist_anthropologist — Nhà khảo cổ học & Nhân học văn hóa cổ đại"),
    ("materials_science_nanotech_engineer", "materials_science_nanotech_engineer — Kỹ sư Khoa học vật liệu & Công nghệ Nano"),
    ("urban_transport_infrastructure_planner", "urban_transport_infrastructure_planner — Chuyên gia Quy hoạch Hạ tầng Đô thị & Giao thông"),
]

UI_OPTIONS = [
    ("auto", "auto — Tự động chọn theo mô hình (Khuyên dùng)"),
    ("editorial_mixed_media", "editorial_mixed_media — Điện ảnh tài liệu 4K & Ảnh lưu trữ"),
    ("frameless_glassmorphism", "frameless_glassmorphism — Kính mờ tràn viền hiện đại & Tối giản"),
    ("terminal_phosphor_hud", "terminal_phosphor_hud — Màn hình quân sự / HUD viễn tưởng Sci-Fi"),
    ("kinetic_swiss_typography", "kinetic_swiss_typography — Chữ động Thụy Sĩ & Đồ họa tương phản cao"),
    ("blueprint_isometric", "blueprint_isometric — Bản vẽ kỹ thuật Isometric & Sơ đồ kiến trúc"),
    ("parchment_archival", "parchment_archival — Bản đồ cổ, Tài liệu cổ & Kỷ vật lịch sử"),
]


def load_env_dict() -> Dict[str, str]:
    data: Dict[str, str] = {}
    if not ENV_PATH.is_file():
        if ENV_EXAMPLE_PATH.is_file():
            try:
                ENV_PATH.write_text(ENV_EXAMPLE_PATH.read_text(encoding="utf-8"), encoding="utf-8")
            except Exception:
                pass
    if ENV_PATH.is_file():
        for line in ENV_PATH.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            data[k.strip()] = v.strip().strip("\"'")
    return data


def save_env_keys(updates: Dict[str, str]) -> None:
    lines: List[str] = []
    seen = set()
    if ENV_PATH.is_file():
        for line in ENV_PATH.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("#") and "=" in stripped:
                k, _ = stripped.split("=", 1)
                k = k.strip()
                if k in updates:
                    lines.append(f"{k}={updates[k]}")
                    seen.add(k)
                    continue
            lines.append(line)
    for k, v in updates.items():
        if k not in seen:
            lines.append(f"{k}={v}")
    ENV_PATH.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")


def load_app_config() -> Dict[str, object]:
    default_cfg: Dict[str, object] = {
        "topic": "Đường Lên Đỉnh Olympia: Giải thích bí ẩn câu hỏi đồng hồ quả lắc đánh chuông",
        "duration_mins": 3.0,
        "voice": "vanthanhthu",
        "aspect": "16:9",
        "sub_style": "tiktok_yellow",
        "footage": "",
        "script_file": "",
        "narrative": "auto",
        "expert": "auto",
        "ui": "editorial_mixed_media",
    }
    if CONFIG_PATH.is_file():
        try:
            loaded = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                default_cfg.update(loaded)
        except Exception:
            pass
    return default_cfg


def save_app_config(cfg: Dict[str, object]) -> None:
    try:
        CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def build_cli_command(cfg: Dict[str, object]) -> List[str]:
    cmd: List[str] = [sys.executable, "-m", "main"]
    script_p = str(cfg.get("script_file", "")).strip()
    if script_p:
        cmd.extend(["--script-file", script_p])
    else:
        topic = str(cfg.get("topic", "")).strip()
        if not topic:
            topic = "Video chủ đề ngẫu nhiên"
        cmd.extend(["--topic", topic])
        cmd.extend(["--duration-mins", str(cfg.get("duration_mins", 3.0))])

    voice = str(cfg.get("voice", "vanthanhthu")).strip()
    if voice:
        cmd.extend(["--voice", voice])

    sub_style = str(cfg.get("sub_style", "none")).strip()
    if sub_style and sub_style != "none":
        cmd.extend(["--sub-style", sub_style])

    aspect = str(cfg.get("aspect", "9:16")).strip()
    if aspect:
        cmd.extend(["--aspect", aspect])

    footage = str(cfg.get("footage", "")).strip()
    if footage:
        cmd.extend(["--footage", footage])

    narrative = str(cfg.get("narrative", "auto")).strip()
    if narrative:
        cmd.extend(["--narrative", narrative])

    expert = str(cfg.get("expert", "auto")).strip()
    if expert:
        cmd.extend(["--expert", expert])

    ui = str(cfg.get("ui", "auto")).strip()
    if ui:
        cmd.extend(["--ui", ui])

    return cmd


def estimate_progress_from_log(line: str) -> Optional[tuple]:
    s = line.strip().lower()
    if not s:
        return None
    patterns = [
        (r"bước 1/5|khởi tạo|giai đoạn 1", 5.0, 15.0, "Bước 1/5 — Đang phân tích chủ đề..."),
        (r"sinh kịch bản|broll_director|phân cảnh", 15.0, 30.0, "Bước 2/5 — Đang viết kịch bản điện ảnh..."),
        (r"thu âm|lồng tiếng|edge_tts|tts", 30.0, 50.0, "Bước 3/5 — Đang thu âm lồng tiếng chuẩn..."),
        (r"tìm kiếm b-roll|tải b-roll|pexel|footage|download", 50.0, 70.0, "Bước 4/5 — Đang chuẩn bị video nền..."),
        (r"ghép video|render|ffmpeg|muxing", 70.0, 95.0, "Bước 5/5 — Đang dựng video & xuất file..."),
        (r"thành phẩm|hoàn tất|xong", 100.0, 100.0, "Hoàn tất 100%!"),
    ]
    for pat, min_p, cap_p, lbl in patterns:
        if re.search(pat, s):
            return min_p, cap_p, lbl
    return None


def open_folder(path: Path) -> None:
    try:
        if platform.system() == "Windows":
            os.startfile(str(path))  # type: ignore[attr-defined]
        elif platform.system() == "Darwin":
            subprocess.run(["open", str(path)], check=False)
        else:
            subprocess.run(["xdg-open", str(path)], check=False)
    except Exception:
        pass


def load_media_thumbnail(media_path_str: str, max_w: int, max_h: int):
    """
    Tải và tạo thumbnail cho hình ảnh hoặc video frame để hiển thị trực quan trên Canvas.
    Hỗ trợ .png, .jpg, .jpeg, .webp, .mp4, .mov, .mkv, .avi.
    """
    p = Path(media_path_str)
    if not p.is_file():
        return None
    ext = p.suffix.lower()
    try:
        from PIL import Image, ImageTk
        if ext in [".png", ".jpg", ".jpeg", ".webp", ".bmp"]:
            img = Image.open(p).convert("RGBA")
            img.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
            return ImageTk.PhotoImage(img)
        elif ext in [".mp4", ".mov", ".mkv", ".avi", ".webm"]:
            import cv2
            cap = cv2.VideoCapture(str(p))
            # Đọc frame thứ 15 hoặc frame đầu tiên
            cap.set(cv2.CAP_PROP_POS_FRAMES, 15)
            success, frame = cap.read()
            if not success or frame is None:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                success, frame = cap.read()
            cap.release()
            if success and frame is not None:
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(frame_rgb)
                img.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
                return ImageTk.PhotoImage(img)
    except Exception:
        pass
    return None


def run_gui_app() -> None:
    import tkinter as tk
    from tkinter import filedialog, messagebox, scrolledtext, ttk

    root = tk.Tk()
    root.title("🎬 VIDEO AUTOMATION — Hệ Thống Tự Động Hóa Kịch Bản & Sản Xuất Video")
    root.geometry("1100x840")
    root.minsize(960, 720)

    env_data = load_env_dict()
    cfg_data = load_app_config()

    gemini_key = env_data.get("GEMINI_API_KEY", "")
    if gemini_key == "YOUR_GEMINI_API_KEY_HERE":
        gemini_key = ""

    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass

    # Tùy biến kiểu dáng nút và nhãn hiện đại
    style.configure("Header.TLabel", font=("Segoe UI", 15, "bold"), foreground="#0f172a")
    style.configure("Logo.TLabel", font=("Segoe UI", 11, "bold"), background="#1e293b", foreground="#ffffff", padding=4)
    style.configure("Section.TLabel", font=("Segoe UI", 10, "bold"), foreground="#1e293b")
    style.configure("Primary.TButton", font=("Segoe UI", 9, "bold"))
    style.configure("Accent.TButton", font=("Segoe UI", 9, "bold"))

    main_frame = ttk.Frame(root, padding=12)
    main_frame.pack(fill=tk.BOTH, expand=True)

    gemini_var = tk.StringVar(value=gemini_key)
    pexels_var = tk.StringVar(value=env_data.get("PEXELS_API_KEY", ""))

    def open_settings_dialog() -> None:
        dlg = tk.Toplevel(root)
        dlg.title("⚙️ Cấu hình API Key & Hệ thống")
        dlg.geometry("540x260")
        dlg.resizable(False, False)
        dlg.transient(root)
        dlg.grab_set()

        f = ttk.Frame(dlg, padding=16)
        f.pack(fill=tk.BOTH, expand=True)

        ttk.Label(f, text="Cấu hình Khóa API (Lưu an toàn vào .env):", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 10))

        grid_f = ttk.Frame(f)
        grid_f.pack(fill=tk.X)

        ttk.Label(grid_f, text="Gemini API Key:").grid(row=0, column=0, sticky="w", pady=4, padx=(0, 8))
        key_entry = ttk.Entry(grid_f, textvariable=gemini_var, width=42, show="*")
        key_entry.grid(row=0, column=1, sticky="ew", pady=4)

        def _toggle_key() -> None:
            if key_entry.cget("show") == "*":
                key_entry.configure(show="")
                show_btn.configure(text="Ẩn")
            else:
                key_entry.configure(show="*")
                show_btn.configure(text="Hiện")

        show_btn = ttk.Button(grid_f, text="Hiện", width=6, command=_toggle_key)
        show_btn.grid(row=0, column=2, padx=(6, 0), pady=4)

        ttk.Label(grid_f, text="Pexels API Key:").grid(row=1, column=0, sticky="w", pady=4, padx=(0, 8))
        ttk.Entry(grid_f, textvariable=pexels_var, width=42).grid(row=1, column=1, sticky="ew", pady=4)

        def _save_and_close() -> None:
            save_env_keys({
                "GEMINI_API_KEY": gemini_var.get().strip(),
                "PEXELS_API_KEY": pexels_var.get().strip(),
            })
            messagebox.showinfo("Thành công", "Đã lưu cấu hình API Key vào file .env!")
            dlg.destroy()

        b_row = ttk.Frame(f)
        b_row.pack(fill=tk.X, pady=(16, 0))
        ttk.Button(b_row, text="💾 Lưu cấu hình", command=_save_and_close).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(b_row, text="Đóng", command=dlg.destroy).pack(side=tk.RIGHT)

    # =========================================================================
    # ROW 1: LOGO (KÈM CREAT BY: DUNG.NGO) + VIDEO AUTOMATION + HỆ THỐNG NÚT GÓC PHẢI
    # =========================================================================
    header_frame = ttk.Frame(main_frame)
    header_frame.pack(fill=tk.X, pady=(0, 8))

    # Khung Logo bên trái: Hộp LOGO phía trên + Chữ ký "Creat by: Dung.ngo" tinh tế phía dưới
    logo_container = ttk.Frame(header_frame)
    logo_container.pack(side=tk.LEFT, padx=(0, 10))

    logo_box = ttk.Label(logo_container, text=" 🎬 LOGO ", style="Logo.TLabel")
    logo_box.pack(anchor="w")

    author_lbl = tk.Label(logo_container, text="Creat by: Dung.ngo", fg="#e53935", font=("Segoe UI", 8, "italic"))
    author_lbl.pack(anchor="w", pady=(1, 0))

    # Tiêu đề VIDEO AUTOMATION ở giữa
    title_box = ttk.Frame(header_frame)
    title_box.pack(side=tk.LEFT, fill=tk.X, expand=True)

    ttk.Label(title_box, text="VIDEO AUTOMATION", style="Header.TLabel").pack(anchor="w")

    # Hệ thống nút đưa lên trên cùng góc phải (ngang hàng với text VIDEO AUTOMATION)
    top_btns_frame = ttk.Frame(header_frame)
    top_btns_frame.pack(side=tk.RIGHT, anchor="center")

    setting_btn = ttk.Button(top_btns_frame, text="⚙️ Setting", command=open_settings_dialog, width=9)
    setting_btn.pack(side=tk.LEFT, padx=(0, 4))

    h1_save_btn = ttk.Button(top_btns_frame, text="💾 Lưu", style="Accent.TButton", width=8)
    h1_save_btn.pack(side=tk.LEFT, padx=(0, 4))

    h2_render_btn = ttk.Button(top_btns_frame, text="🎬 Tạo video", style="Primary.TButton", width=12)
    h2_render_btn.pack(side=tk.LEFT, padx=(0, 4))

    script_ai_btn = ttk.Button(top_btns_frame, text="📝 Soạn kịch bản (AI)", width=17)
    script_ai_btn.pack(side=tk.LEFT, padx=(0, 4))

    stop_btn = ttk.Button(top_btns_frame, text="⏹ Dừng", state=tk.DISABLED, width=7)
    stop_btn.pack(side=tk.LEFT, padx=(0, 4))

    play_btn = ttk.Button(top_btns_frame, text="▶ Mở Video", state=tk.DISABLED, width=10)
    play_btn.pack(side=tk.LEFT, padx=(0, 4))

    export_folder_btn = ttk.Button(top_btns_frame, text="📂 Thư mục xuất", command=lambda: open_folder(WORKSPACE_DIR), width=13)
    export_folder_btn.pack(side=tk.LEFT)

    # =========================================================================
    # ROW A: .json Button + Entry A (Chủ đề / Prompt)
    # =========================================================================
    row_a_frame = ttk.Frame(main_frame)
    row_a_frame.pack(fill=tk.X, pady=(0, 6))

    script_var = tk.StringVar(value=str(cfg_data.get("script_file", "")))
    topic_var = tk.StringVar(value=str(cfg_data.get("topic", "")))

    def browse_script() -> None:
        p = filedialog.askopenfilename(
            title="Chọn file kịch bản JSON",
            initialdir=str(BASE_DIR),
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if p:
            script_var.set(p)

    def _auto_fill_topic_from_json(json_path_str: str) -> None:
        p = Path(json_path_str)
        if not p.is_file():
            return
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            inferred_topic = (
                data.get("title")
                or data.get("topic")
                or data.get("topic_summary_vn")
                or ""
            ).strip()
            if not inferred_topic and data.get("sections"):
                sec0 = data["sections"][0]
                inferred_topic = sec0.get("title") or sec0.get("narration_vn", "")[:60]
            if inferred_topic:
                topic_var.set(inferred_topic)
                append_log(f"📋 Đã tự động nạp chủ đề từ JSON: \"{inferred_topic}\"\n")
                root.after(100, lambda: analyze_and_suggest_settings(silent_success=True))
            # Nạp các phân cảnh vào giao diện
            load_script_data_into_cache(data, source_path=p)
        except Exception as e:
            append_log(f"⚠️ Không thể đọc nội dung file JSON ({e})\n")

    def on_script_path_changed(*_args) -> None:
        p_str = script_var.get().strip()
        if p_str and Path(p_str).is_file():
            _auto_fill_topic_from_json(p_str)

    script_var.trace_add("write", on_script_path_changed)

    json_btn = ttk.Button(row_a_frame, text="📂 .json", command=browse_script, width=9)
    json_btn.pack(side=tk.LEFT, padx=(0, 8))

    topic_entry = ttk.Entry(row_a_frame, textvariable=topic_var, font=("Segoe UI", 10))
    topic_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))

    ai_suggest_btn = ttk.Button(
        row_a_frame,
        text="🧠 Gợi ý AI",
        command=lambda: analyze_and_suggest_settings(silent_success=False),
        width=11,
    )
    ai_suggest_btn.pack(side=tk.RIGHT)

    # =========================================================================
    # ROW B: Setup + Horizontal strip of combo boxes (B1, B2, B..)
    # =========================================================================
    row_b_frame = ttk.Frame(main_frame)
    row_b_frame.pack(fill=tk.X, pady=(0, 8))

    ttk.Label(row_b_frame, text="Setup", style="Section.TLabel").pack(side=tk.LEFT, padx=(0, 10))

    # B1: Mô hình kể
    narrative_labels = [lbl for _, lbl in NARRATIVE_OPTIONS]
    cur_narrative = str(cfg_data.get("narrative", "auto"))
    narrative_default = next((lbl for k, lbl in NARRATIVE_OPTIONS if k == cur_narrative), narrative_labels[0])
    narrative_var = tk.StringVar(value=narrative_default)
    narrative_combo = ttk.Combobox(row_b_frame, textvariable=narrative_var, values=narrative_labels, state="readonly", width=18)
    narrative_combo.pack(side=tk.LEFT, padx=(0, 6), fill=tk.X, expand=True)

    # B2: Chuyên gia
    expert_labels = [lbl for _, lbl in EXPERT_OPTIONS]
    cur_expert = str(cfg_data.get("expert", "auto"))
    expert_default = next((lbl for k, lbl in EXPERT_OPTIONS if k == cur_expert), expert_labels[0])
    expert_var = tk.StringVar(value=expert_default)
    expert_combo = ttk.Combobox(row_b_frame, textvariable=expert_var, values=expert_labels, state="readonly", width=18)
    expert_combo.pack(side=tk.LEFT, padx=(0, 6), fill=tk.X, expand=True)

    # B3: Voice
    voice_labels = [lbl for _, lbl in VOICE_OPTIONS]
    cur_voice = str(cfg_data.get("voice", "vanthanhthu"))
    voice_default = next((lbl for k, lbl in VOICE_OPTIONS if k == cur_voice), voice_labels[0])
    voice_var = tk.StringVar(value=voice_default)
    voice_combo = ttk.Combobox(row_b_frame, textvariable=voice_var, values=voice_labels, state="readonly", width=16)
    voice_combo.pack(side=tk.LEFT, padx=(0, 6), fill=tk.X, expand=True)

    # B4: Khổ video
    aspect_labels = [lbl for _, lbl in ASPECT_OPTIONS]
    cur_aspect = str(cfg_data.get("aspect", "16:9"))
    aspect_default = next((lbl for k, lbl in ASPECT_OPTIONS if k == cur_aspect), aspect_labels[0])
    aspect_var = tk.StringVar(value=aspect_default)
    aspect_combo = ttk.Combobox(row_b_frame, textvariable=aspect_var, values=aspect_labels, state="readonly", width=12)
    aspect_combo.pack(side=tk.LEFT, padx=(0, 6))

    # B5: Thời lượng (phút)
    dur_var = tk.StringVar(value=str(cfg_data.get("duration_mins", 3.0)))
    dur_combo = ttk.Combobox(row_b_frame, textvariable=dur_var, values=["1.0", "2.0", "3.0", "4.0", "5.0"], width=6)
    dur_combo.pack(side=tk.LEFT, padx=(0, 6))

    # B6: UI Style
    ui_labels = [lbl for _, lbl in UI_OPTIONS]
    cur_ui = str(cfg_data.get("ui", "auto"))
    ui_default = next((lbl for k, lbl in UI_OPTIONS if k == cur_ui), ui_labels[0])
    ui_var = tk.StringVar(value=ui_default)
    ui_combo = ttk.Combobox(row_b_frame, textvariable=ui_var, values=ui_labels, state="readonly", width=18)
    ui_combo.pack(side=tk.LEFT, padx=(0, 4), fill=tk.X, expand=True)

    # =========================================================================
    # MAIN SPLIT BODY: Left Column (C) vs Right Section (D, E, F, G)
    # =========================================================================
    body_paned = ttk.PanedWindow(main_frame, orient=tk.HORIZONTAL)
    body_paned.pack(fill=tk.BOTH, expand=True, pady=(0, 6))

    # -------------------------------------------------------------------------
    # ZONE C: DANH SÁCH / TAB PHÂN CẢNH (C1, C2, C3, C...)
    # -------------------------------------------------------------------------
    c_frame = ttk.LabelFrame(body_paned, text="Phân cảnh (C)", padding=6)
    body_paned.add(c_frame, weight=1)

    scene_listbox = tk.Listbox(c_frame, font=("Segoe UI", 10), selectmode=tk.SINGLE, width=22)
    scene_listbox.pack(fill=tk.BOTH, expand=True, side=tk.TOP)

    c_btn_row = ttk.Frame(c_frame)
    c_btn_row.pack(fill=tk.X, pady=(6, 0))
    add_scene_btn = ttk.Button(c_btn_row, text="➕ Thêm", width=7)
    add_scene_btn.pack(side=tk.LEFT, padx=(0, 4))
    del_scene_btn = ttk.Button(c_btn_row, text="➖ Xóa", width=7)
    del_scene_btn.pack(side=tk.LEFT)

    # -------------------------------------------------------------------------
    # RIGHT SECTION (D, E, F, G)
    # -------------------------------------------------------------------------
    def_g_frame = ttk.Frame(body_paned, padding=6)
    body_paned.add(def_g_frame, weight=3)

    # ROW D: Tiêu đề: D + [✨ Tạo lại (AI)]
    d_frame = ttk.Frame(def_g_frame)
    d_frame.pack(fill=tk.X, pady=(0, 6))

    ttk.Label(d_frame, text="Tiêu đề: (D)", style="Section.TLabel").pack(side=tk.LEFT, padx=(0, 6))
    scene_title_var = tk.StringVar()
    scene_title_entry = ttk.Entry(d_frame, textvariable=scene_title_var, font=("Segoe UI", 10))
    scene_title_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))

    regen_scene_btn = ttk.Button(d_frame, text="✨ Tạo lại (AI)", width=14)
    regen_scene_btn.pack(side=tk.RIGHT)

    # ROW E & F: Thuyết minh (E) vs Visual (F)
    ef_frame = ttk.Frame(def_g_frame)
    ef_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 6))

    # Cột E: Thuyết minh
    e_frame = ttk.LabelFrame(ef_frame, text="Thuyết minh: (E)", padding=6)
    e_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))

    narration_text = scrolledtext.ScrolledText(e_frame, height=7, wrap=tk.WORD, font=("Segoe UI", 10))
    narration_text.pack(fill=tk.BOTH, expand=True)

    # Cột F: Visual
    f_frame = ttk.LabelFrame(ef_frame, text="Visual: (F)", padding=6)
    f_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

    visual_desc_lbl = ttk.Label(f_frame, text="Mô tả góc quay / Gợi ý hình ảnh AI:")
    visual_desc_lbl.pack(anchor="w", pady=(0, 2))

    visual_text = scrolledtext.ScrolledText(f_frame, height=4, wrap=tk.WORD, font=("Segoe UI", 9))
    visual_text.pack(fill=tk.BOTH, expand=True, pady=(0, 4))

    f_media_row = ttk.Frame(f_frame)
    f_media_row.pack(fill=tk.X)

    custom_media_var = tk.StringVar()
    custom_media_entry = ttk.Entry(f_media_row, textvariable=custom_media_var, font=("Segoe UI", 9))
    custom_media_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

    def browse_scene_media() -> None:
        p = filedialog.askopenfilename(
            title="Chọn hình ảnh hoặc video có sẵn cho phân cảnh này",
            initialdir=str(BASE_DIR),
            filetypes=[("Media files", "*.mp4;*.mov;*.mkv;*.png;*.jpg;*.jpeg;*.webp"), ("All files", "*.*")],
        )
        if p:
            custom_media_var.set(p)
            update_preview_canvas()

    media_browse_btn = ttk.Button(f_media_row, text="📁 Chọn media...", command=browse_scene_media)
    media_browse_btn.pack(side=tk.RIGHT)

    # ROW G: Thể hiện hình ảnh + text
    g_frame = ttk.LabelFrame(def_g_frame, text="Thể hiện hình ảnh / video + phụ đề (G)", padding=6)
    g_frame.pack(fill=tk.BOTH, expand=True)

    preview_canvas = tk.Canvas(g_frame, height=210, bg="#0f172a", highlightthickness=1, highlightbackground="#334155")
    preview_canvas.pack(fill=tk.BOTH, expand=True)

    # Cache tham chiếu ảnh hiển thị để tránh garbage collection của Tkinter
    preview_img_ref: Dict[str, Any] = {"img": None}

    def update_preview_canvas() -> None:
        """Vẽ lại mockup preview phân cảnh: hiển thị trực tiếp hình ảnh/video nền đã chọn + watermark + phụ đề chữ vàng viền đen."""
        try:
            preview_canvas.delete("all")
            w = preview_canvas.winfo_width()
            h = preview_canvas.winfo_height()
            if w <= 1:
                w = 680
            if h <= 1:
                h = 210

            idx = current_idx[0]
            title = scene_title_var.get().strip() or (f"Phân cảnh {idx + 1}" if idx >= 0 else "Chưa chọn phân cảnh")
            narr = narration_text.get("1.0", tk.END).strip()
            vis = visual_text.get("1.0", tk.END).strip()
            media = custom_media_var.get().strip()

            # Nền Canvas tổng thể
            preview_canvas.create_rectangle(4, 4, w - 4, h - 4, outline="#334155", fill="#090d16", width=1)

            # 1. Tải và hiển thị trực tiếp Hình ảnh / Video đã chọn
            tk_thumb = None
            if media:
                tk_thumb = load_media_thumbnail(media, w - 8, h - 8)

            if tk_thumb:
                preview_img_ref["img"] = tk_thumb
                preview_canvas.create_image(w // 2, h // 2, image=tk_thumb, anchor="center")
                # Lớp phủ mờ bảo vệ vùng đọc phụ đề phía dưới
                preview_canvas.create_rectangle(4, h - 56, w - 4, h - 4, fill="#000000", outline="")
            else:
                preview_img_ref["img"] = None
                # Nền giả lập điện ảnh khi chưa chọn media
                preview_canvas.create_rectangle(6, 6, w - 6, h - 6, outline="#475569", fill="#1e293b", width=1)
                vis_display = f"Visual Lens: {vis[:90]}..." if len(vis) > 90 else (vis or "Cinematic 4K Archival Footage")
                preview_canvas.create_text(w // 2, h // 2 - 12, text=vis_display, fill="#94a3b8", font=("Segoe UI", 9, "italic"), justify="center")

            # 2. Thẻ Watermark phân cảnh góc trên bên trái
            preview_canvas.create_rectangle(12, 12, 180, 36, outline="", fill="#0284c7")
            preview_canvas.create_text(96, 24, text=f"🎬 SCENE {idx + 1 if idx >= 0 else 1}: {title[:16]}", fill="#ffffff", font=("Segoe UI", 9, "bold"))

            # 3. Thẻ trạng thái Media góc trên bên phải
            media_info = f"🎞️ {Path(media).name}" if media else "🤖 AI Visual Mood Match"
            preview_canvas.create_text(w - 18, 24, text=media_info, fill="#38bdf8" if media else "#64748b", font=("Segoe UI", 9, "bold" if media else "normal"), anchor="e")

            # 4. Phụ đề TikTok chữ vàng viền đen nổi bật ở nửa dưới
            sub_snippet = narr[:110] + "..." if len(narr) > 110 else (narr or "Lời thuyết minh sẽ hiển thị phụ đề tại đây...")

            # Đổ bóng đen nhiều lớp để viền sắc nét trên mọi loại nền
            for dx, dy in [(-1, -1), (1, -1), (-1, 1), (1, 1), (0, 2), (0, -2), (2, 0), (-2, 0)]:
                preview_canvas.create_text(w // 2 + dx, h - 32 + dy, text=sub_snippet, fill="#000000", font=("Segoe UI", 12, "bold"), justify="center", width=w - 70)

            # Chữ vàng TikTok nổi bật
            preview_canvas.create_text(w // 2, h - 32, text=sub_snippet, fill="#facc15", font=("Segoe UI", 12, "bold"), justify="center", width=w - 70)
        except Exception:
            pass

    preview_canvas.bind("<Configure>", lambda e: update_preview_canvas())

    # =========================================================================
    # TIẾN TRÌNH & CONSOLE LOG NHẬT KÝ (Ở PHÍA DƯỚI CÙNG)
    # =========================================================================
    log_frame = ttk.LabelFrame(main_frame, text="Tiến trình & Nhật ký hệ thống", padding=6)
    log_frame.pack(fill=tk.X, pady=(4, 0))

    prog_row = ttk.Frame(log_frame)
    prog_row.pack(fill=tk.X, pady=(0, 4))
    progress_lbl_var = tk.StringVar(value="Sẵn sàng — 0%")
    ttk.Label(prog_row, textvariable=progress_lbl_var, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
    progress_bar = ttk.Progressbar(prog_row, orient=tk.HORIZONTAL, mode="determinate", maximum=100)
    progress_bar.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(10, 0))

    log_box = scrolledtext.ScrolledText(log_frame, height=5, state=tk.DISABLED, font=("Consolas", 9))
    log_box.pack(fill=tk.X)

    # =========================================================================
    # DỮ LIỆU & QUẢN LÝ PHÂN CẢNH (CACHE & PERSISTENCE)
    # =========================================================================
    script_cache: Dict[str, Any] = {
        "title": topic_var.get(),
        "sections": [],
        "broll_search_queries": [],
    }
    current_idx = [-1]

    proc_ref: Dict[str, Optional[subprocess.Popen]] = {"proc": None}
    last_video_ref: Dict[str, Optional[Path]] = {"path": None}
    log_queue: "queue.Queue[str]" = queue.Queue()
    progress_state: Dict[str, object] = {"pct": 0.0, "cap": 0.0, "running": False, "label": "Sẵn sàng (0%)"}

    def append_log(msg: str) -> None:
        log_box.configure(state=tk.NORMAL)
        log_box.insert(tk.END, msg)
        log_box.see(tk.END)
        log_box.configure(state=tk.DISABLED)

    def poll_logs() -> None:
        while not log_queue.empty():
            line = log_queue.get_nowait()
            append_log(line)
            est = estimate_progress_from_log(line)
            if est is not None:
                min_p, cap_p, lbl = est
                progress_state["pct"] = max(float(progress_state["pct"]), min_p)
                progress_state["cap"] = max(float(progress_state["cap"]), cap_p)
                progress_state["label"] = lbl

        if progress_state["running"]:
            cur = float(progress_state["pct"])
            cap = float(progress_state["cap"])
            if cur < cap:
                progress_state["pct"] = min(cap, cur + 0.35)
        cur_pct = float(progress_state["pct"])
        progress_bar["value"] = cur_pct
        progress_lbl_var.set(f"{progress_state['label']} — {int(round(cur_pct))}%")
        root.after(200, poll_logs)

    def save_current_form_to_cache() -> None:
        idx = current_idx[0]
        if 0 <= idx < len(script_cache["sections"]):
            s = script_cache["sections"][idx]
            s["title"] = scene_title_var.get().strip()
            s["narration_vn"] = narration_text.get("1.0", tk.END).strip()
            s["visual_mood"] = visual_text.get("1.0", tk.END).strip()
            s["media_path"] = custom_media_var.get().strip()

    def display_scene(idx: int) -> None:
        if idx < 0 or idx >= len(script_cache["sections"]):
            return
        current_idx[0] = idx
        s = script_cache["sections"][idx]
        scene_title_var.set(s.get("title", f"Phân cảnh {idx + 1}"))
        narration_text.delete("1.0", tk.END)
        narration_text.insert("1.0", s.get("narration_vn") or s.get("content") or s.get("text") or "")
        visual_text.delete("1.0", tk.END)
        visual_text.insert("1.0", s.get("visual_mood") or "")
        custom_media_var.set(s.get("media_path") or "")
        update_preview_canvas()

    def on_scene_select(event=None) -> None:
        sel = scene_listbox.curselection()
        if sel:
            save_current_form_to_cache()
            display_scene(sel[0])

    scene_listbox.bind("<<ListboxSelect>>", on_scene_select)

    def reload_listbox() -> None:
        scene_listbox.delete(0, tk.END)
        for i, s in enumerate(script_cache["sections"], 1):
            t = s.get("title") or f"Phân cảnh {i}"
            scene_listbox.insert(tk.END, f"C{i}. {t}")
        if script_cache["sections"]:
            cur = max(0, min(current_idx[0], len(script_cache["sections"]) - 1))
            scene_listbox.select_set(cur)
            display_scene(cur)

    def load_script_data_into_cache(data: Dict[str, Any], source_path: Optional[Path] = None) -> None:
        script_cache.update(data)
        if data.get("title"):
            topic_var.set(data["title"])
        if source_path:
            script_var.set(str(source_path))
        reload_listbox()
        append_log(f"📋 Đã nạp {len(script_cache.get('sections', []))} phân cảnh vào giao diện.\n")

    def persist_script_to_disk() -> Path:
        save_current_form_to_cache()
        active_p = script_var.get().strip()
        if active_p and Path(active_p).is_file():
            target_file = Path(active_p)
        else:
            target_file = Path(WORKSPACE_DIR) / f"script_working_{int(time.time())}.json"
            target_file.parent.mkdir(parents=True, exist_ok=True)
            script_var.set(str(target_file))

        script_cache["title"] = topic_var.get().strip() or script_cache.get("title", "")
        target_file.write_text(json.dumps(script_cache, ensure_ascii=False, indent=2), encoding="utf-8")
        return target_file

    def collect_config() -> Dict[str, object]:
        v_code = next((k for k, lbl in VOICE_OPTIONS if lbl == voice_var.get()), "vanthanhthu")
        a_code = next((k for k, lbl in ASPECT_OPTIONS if lbl == aspect_var.get()), "16:9")
        s_code = next((k for k, lbl in SUB_OPTIONS if lbl == "tiktok_yellow"), "tiktok_yellow")
        n_code = next((k for k, lbl in NARRATIVE_OPTIONS if lbl == narrative_var.get()), "auto")
        e_code = next((k for k, lbl in EXPERT_OPTIONS if lbl == expert_var.get()), "auto")
        u_code = next((k for k, lbl in UI_OPTIONS if lbl == ui_var.get()), "auto")
        try:
            dur_val = max(0.5, min(30.0, float(dur_var.get().strip())))
        except ValueError:
            dur_val = 3.0
        return {
            "topic": topic_var.get().strip(),
            "duration_mins": dur_val,
            "voice": v_code,
            "aspect": a_code,
            "sub_style": s_code,
            "footage": "",
            "script_file": script_var.get().strip(),
            "narrative": n_code,
            "expert": e_code,
            "ui": u_code,
        }

    def save_all() -> Dict[str, object]:
        save_env_keys({
            "GEMINI_API_KEY": gemini_var.get().strip(),
            "PEXELS_API_KEY": pexels_var.get().strip(),
        })
        saved_file = persist_script_to_disk()
        cfg = collect_config()
        cfg["script_file"] = str(saved_file)
        save_app_config(cfg)
        append_log(f"💾 [Lưu] Đã lưu phân cảnh & kịch bản vào file: {saved_file.name}\n")
        messagebox.showinfo("Đã lưu", f"Đã lưu thành công kịch bản {len(script_cache['sections'])} phân cảnh vào:\n{saved_file.name}")
        return cfg

    h1_save_btn.configure(command=save_all)

    # Phân tích & Gợi ý Cấu hình Tối ưu
    def analyze_and_suggest_settings(silent_success: bool = False) -> None:
        topic = topic_var.get().strip()
        script_p = script_var.get().strip()

        context_text = topic
        if script_p and Path(script_p).is_file():
            try:
                js_data = json.loads(Path(script_p).read_text(encoding="utf-8"))
                context_text = f"{context_text}\n{js_data.get('topic_summary_vn', '')}\n{js_data.get('title', '')}"
                sections = js_data.get("sections", [])
                if sections:
                    context_text += " " + " ".join(s.get("narration_vn", "") for s in sections[:3])
            except Exception:
                pass

        if not context_text.strip():
            if not silent_success:
                messagebox.showinfo("Chưa có nội dung", "Vui lòng nhập Chủ đề hoặc chọn file JSON trước khi phân tích!")
            return

        try:
            from prompts.architect_prompt import resolve_architect_config
            cfg_resolved = resolve_architect_config(user_request=context_text)

            rec_model = cfg_resolved.get("narrative_model", "abt")
            for code, lbl in NARRATIVE_OPTIONS:
                if code == rec_model:
                    narrative_var.set(lbl)
                    break

            rec_expert = cfg_resolved.get("domain_expert", "general_documentary_researcher")
            for code, lbl in EXPERT_OPTIONS:
                if code == rec_expert:
                    expert_var.set(lbl)
                    break

            rec_ui = cfg_resolved.get("visual_ui_model", "editorial_mixed_media")
            for code, lbl in UI_OPTIONS:
                if code == rec_ui:
                    ui_var.set(lbl)
                    break

            rec_voice = cfg_resolved.get("vocal_persona", "vanthanhthu")
            for code, lbl in VOICE_OPTIONS:
                if code == rec_voice:
                    voice_var.set(lbl)
                    break

            rec_dur = cfg_resolved.get("target_duration_mins", 3.0)
            dur_var.set(str(round(float(rec_dur), 1)))

            append_log(
                f"💡 [AI Gợi ý] Mô hình: {rec_model} | Chuyên gia: {rec_expert} | UI: {rec_ui} | Giọng: {rec_voice}\n"
            )
        except Exception as exc:
            append_log(f"⚠️ Không thể phân tích tự động ({exc})\n")

    # =========================================================================
    # REGENERATE SCENE (AI) & FULL SCRIPT GENERATION
    # =========================================================================
    def _regenerate_current_scene_with_ai():
        idx = current_idx[0]
        if idx < 0 or idx >= len(script_cache["sections"]):
            messagebox.showinfo("Thông báo", "Vui lòng chọn một phân cảnh cần tạo lại!")
            return
        if not gemini_var.get().strip():
            messagebox.showwarning("Thiếu API Key", "Vui lòng cấu hình Gemini API Key trước!")
            return

        cur_sec = script_cache["sections"][idx]
        cur_title = scene_title_var.get().strip() or cur_sec.get("title", f"Phân cảnh {idx + 1}")
        cur_narr = narration_text.get("1.0", tk.END).strip()
        total_sec_cnt = len(script_cache["sections"])
        topic = topic_var.get().strip()

        append_log(f"⏳ Đang dùng AI tạo lại Phân cảnh C{idx + 1}...\n")

        def _regen_worker():
            try:
                from graph.llm_client import call_gemini_thinking_structured
                prompt_regen = f"""Bạn là Đạo diễn kiêm Nhà biên kịch xuất sắc. Hãy viết lại duy nhất 1 PHÂN CẢNH số {idx + 1}/{total_sec_cnt} cho video tài liệu:
CHỦ ĐỀ TOÀN BỘ VIDEO: "{topic}"
TIÊU ĐỀ PHÂN CẢNH HIỆN TẠI: "{cur_title}"
NỘI DUNG HIỆN TẠI: "{cur_narr}"
VỊ TRÍ PHÂN CẢNH: Phân cảnh số {idx + 1} trên tổng số {total_sec_cnt} phân cảnh.

YÊU CẦU:
1. Viết lại lời thuyết minh (narration_vn): Độ dài 35 - 55 từ tiếng Việt, mang đậm tính điện ảnh, sắc bén, cuốn hút, giàu hình ảnh thực tế, tuyệt đối không sáo rỗng.
2. Mô tả hình ảnh (visual_mood): Gợi ý góc quay điện ảnh 4K sắc nét (drone shot, close-up, archival, macro...).
3. Tiêu đề phân cảnh (title): Giật gân, súc tích (3-7 từ).

Trả về DUY NHẤT 1 JSON Object:
{{
  "title": "Tiêu đề mới cho phân cảnh",
  "narration_vn": "Lời thuyết minh hoàn toàn mới đạt chuẩn điện ảnh...",
  "visual_mood": "Mô tả góc quay điện ảnh chi tiết bằng tiếng Anh"
}}"""
                regen_schema = {
                    "type": "OBJECT",
                    "properties": {
                        "title": {"type": "STRING"},
                        "narration_vn": {"type": "STRING"},
                        "visual_mood": {"type": "STRING"},
                    },
                    "required": ["title", "narration_vn", "visual_mood"],
                }
                res_sec = call_gemini_thinking_structured(
                    prompt=prompt_regen,
                    response_schema=regen_schema,
                    system_instruction="Bạn là Đạo diễn phim tài liệu bậc thầy. Hãy viết lại phân cảnh hoàn hảo, hấp dẫn nhất.",
                )
                if res_sec and res_sec.get("narration_vn"):
                    new_t = res_sec.get("title", cur_title)
                    new_n = res_sec.get("narration_vn", "")
                    new_v = res_sec.get("visual_mood", "")
                    cur_sec["title"] = new_t
                    cur_sec["narration_vn"] = new_n
                    cur_sec["visual_mood"] = new_v

                    def _update_ui():
                        scene_title_var.set(new_t)
                        narration_text.delete("1.0", tk.END)
                        narration_text.insert("1.0", new_n)
                        visual_text.delete("1.0", tk.END)
                        visual_text.insert("1.0", new_v)
                        scene_listbox.delete(idx)
                        scene_listbox.insert(idx, f"C{idx + 1}. {new_t}")
                        scene_listbox.select_set(idx)
                        update_preview_canvas()
                        saved_path = persist_script_to_disk()
                        append_log(f"✨ [AI Scene] Đã viết lại Phân cảnh C{idx + 1} và lưu vào: {saved_path.name}\n")

                    root.after(0, _update_ui)
            except Exception as exc:
                append_log(f"❌ Lỗi tạo lại phân cảnh: {exc}\n")

        threading.Thread(target=_regen_worker, daemon=True).start()

    regen_scene_btn.configure(command=_regenerate_current_scene_with_ai)

    def _generate_full_script_ai():
        topic = topic_var.get().strip()
        if not topic:
            messagebox.showwarning("Thiếu chủ đề", "Vui lòng nhập Chủ đề / Prompt trước khi soạn kịch bản!")
            return
        if not gemini_var.get().strip():
            messagebox.showwarning("Thiếu API Key", "Vui lòng nhập Gemini API Key trước!")
            return

        cfg = collect_config()
        append_log(f"📝 Đang gọi AI soạn kịch bản hoàn chỉnh cho: \"{topic}\"...\n")
        script_ai_btn.configure(state=tk.DISABLED)

        def _full_script_worker():
            try:
                from graph.broll_director import generate_broll_script
                res = generate_broll_script(
                    topic=topic,
                    duration_mins=float(cfg.get("duration_mins") or 3.0),
                    narrative_model=str(cfg.get("narrative") or "auto"),
                    domain_expert=str(cfg.get("expert") or "auto"),
                    visual_ui_model=str(cfg.get("ui") or "auto"),
                )
                def _apply():
                    load_script_data_into_cache(res)
                    saved_path = persist_script_to_disk()
                    append_log(f"✅ Đã soạn xong kịch bản {len(res.get('sections', []))} phân cảnh vào: {saved_path.name}\n")
                    script_ai_btn.configure(state=tk.NORMAL)
                root.after(0, _apply)
            except Exception as exc:
                append_log(f"❌ Lỗi soạn kịch bản: {exc}\n")
                root.after(0, lambda: script_ai_btn.configure(state=tk.NORMAL))

        threading.Thread(target=_full_script_worker, daemon=True).start()

    script_ai_btn.configure(command=_generate_full_script_ai)

    def _add_scene():
        save_current_form_to_cache()
        new_idx = len(script_cache["sections"]) + 1
        script_cache["sections"].append({
            "section_index": new_idx,
            "title": f"Phân cảnh mới {new_idx}",
            "narration_vn": "Nhập lời thoại thuyết minh tại đây...",
            "visual_mood": "Cinematic documentary b-roll 4K",
            "media_path": "",
        })
        reload_listbox()
        scene_listbox.select_clear(0, tk.END)
        scene_listbox.select_set(new_idx - 1)
        display_scene(new_idx - 1)

    def _delete_scene():
        idx = current_idx[0]
        if 0 <= idx < len(script_cache["sections"]):
            del script_cache["sections"][idx]
            current_idx[0] = max(0, idx - 1)
            reload_listbox()

    add_scene_btn.configure(command=_add_scene)
    del_scene_btn.configure(command=_delete_scene)

    # Tự động cập nhật preview canvas khi người dùng gõ hoặc thay đổi media
    scene_title_entry.bind("<KeyRelease>", lambda e: update_preview_canvas())
    narration_text.bind("<KeyRelease>", lambda e: update_preview_canvas())
    visual_text.bind("<KeyRelease>", lambda e: update_preview_canvas())
    custom_media_entry.bind("<KeyRelease>", lambda e: update_preview_canvas())
    custom_media_entry.bind("<FocusOut>", lambda e: update_preview_canvas())

    # =========================================================================
    # RENDER ENGINE LAUNCHER (H2)
    # =========================================================================
    def open_latest_video() -> None:
        vid = last_video_ref.get("path")
        if vid and vid.exists():
            open_folder(vid)

    play_btn.configure(command=open_latest_video)

    def start_render() -> None:
        if proc_ref["proc"] is not None:
            return
        if not gemini_var.get().strip():
            messagebox.showwarning("Thiếu API Key", "Vui lòng nhập Gemini API Key trước khi tạo video!")
            return

        cfg = save_all()
        if not cfg["topic"] and not cfg["script_file"]:
            messagebox.showwarning("Thiếu nội dung", "Vui lòng nhập Chủ đề / Prompt hoặc chọn file kịch bản JSON!")
            return

        cmd = build_cli_command(cfg)
        log_box.configure(state=tk.NORMAL)
        log_box.delete("1.0", tk.END)
        log_box.configure(state=tk.DISABLED)
        append_log("🚀 Đang khởi chạy quy trình tạo video...\n")
        append_log(f"📌 Chủ đề: {cfg['topic']}\n\n")

        h2_render_btn.configure(state=tk.DISABLED)
        stop_btn.configure(state=tk.NORMAL)
        play_btn.configure(state=tk.DISABLED)
        last_video_ref["path"] = None
        progress_state.update({"pct": 4.0, "cap": 9.0, "running": True, "label": "Đang khởi tạo..."})

        def worker() -> None:
            env = os.environ.copy()
            env["PYTHONPATH"] = f"{BASE_DIR}{os.pathsep}{env.get('PYTHONPATH', '')}"
            env["PYTHONIOENCODING"] = "utf-8"
            env["PYTHONUTF8"] = "1"
            env["GEMINI_API_KEY"] = gemini_var.get().strip()
            if pexels_var.get().strip():
                env["PEXELS_API_KEY"] = pexels_var.get().strip()
            try:
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(BASE_DIR),
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    bufsize=1,
                )
                proc_ref["proc"] = proc
                assert proc.stdout is not None
                for line in proc.stdout:
                    log_queue.put(line)
                    m_vid = re.search(r"(?:Video thành phẩm\s*:|MASTER VIDEO ĐÃ HOÀN TẤT\s*:)\s*(.+?\.mp4)", line)
                    if m_vid:
                        cand = Path(m_vid.group(1).strip())
                        if cand.exists():
                            last_video_ref["path"] = cand
                code = proc.wait()
                if code == 0:
                    progress_state.update({"pct": 100.0, "cap": 100.0, "running": False, "label": "Hoàn tất"})
                    log_queue.put("\n✅ HOÀN TẤT! Bạn có thể bấm '▶ Mở Video' hoặc '📂 Thư mục xuất'.\n")
                else:
                    progress_state.update({"running": False, "label": f"Đã dừng (mã {code})"})
                    log_queue.put(f"\n⚠️ Tiến trình dừng với mã lỗi: {code}\n")
            except Exception as exc:
                progress_state.update({"running": False, "label": "Lỗi khởi chạy"})
                log_queue.put(f"\n❌ Lỗi khởi chạy: {exc}\n")
            finally:
                proc_ref["proc"] = None
                has_vid = last_video_ref["path"] is not None and last_video_ref["path"].exists()
                root.after(
                    0,
                    lambda: (
                        h2_render_btn.configure(state=tk.NORMAL),
                        stop_btn.configure(state=tk.DISABLED),
                        play_btn.configure(state=tk.NORMAL if has_vid else tk.DISABLED),
                    ),
                )

        threading.Thread(target=worker, daemon=True).start()

    def stop_render() -> None:
        proc = proc_ref.get("proc")
        if proc is not None:
            proc.terminate()
            append_log("\n⏹ Đã gửi lệnh dừng tiến trình.\n")

    h2_render_btn.configure(command=start_render)
    stop_btn.configure(command=stop_render)

    # Nạp dữ liệu ban đầu nếu đã có file script
    init_script = script_var.get().strip()
    if init_script and Path(init_script).is_file():
        try:
            init_data = json.loads(Path(init_script).read_text(encoding="utf-8"))
            load_script_data_into_cache(init_data, source_path=Path(init_script))
        except Exception:
            pass
    elif not script_cache["sections"]:
        # Khởi tạo mặc định 3 phân cảnh mẫu nếu trống
        script_cache["sections"] = [
            {
                "section_index": 1,
                "title": "Mở đầu kịch tính (Hook)",
                "narration_vn": "Đố nhanh ba giây câu hỏi Đường lên đỉnh Olympia: một chiếc đồng hồ quả lắc điểm sáu tiếng chuông mất ba mươi giây. Hỏi lúc mười hai giờ mất bao nhiêu giây?",
                "visual_mood": "antique pendulum clock ticking close up dramatic lighting 4k",
                "media_path": "",
            },
            {
                "section_index": 2,
                "title": "Mâu thuẫn & Cạm bẫy toán học",
                "narration_vn": "Chín mươi phần trăm thí sinh phản xạ ngay sáu mươi giây và mất sạch điểm ngay vòng thi khởi động vì bẫy khoảng cách nhịp chuông!",
                "visual_mood": "student thinking quiz show competition nervous dramatic lighting",
                "media_path": "",
            },
            {
                "section_index": 3,
                "title": "Giải mã & Bí mật thực sự",
                "narration_vn": "Sáu tiếng chuông tương ứng với năm khoảng nghỉ, mỗi khoảng mất đúng sáu giây. Khi mười hai tiếng chuông sẽ có mười một khoảng nghỉ, tổng cộng là sáu mươi sáu giây!",
                "visual_mood": "clock gears mechanism turning macro slow motion cinematic",
                "media_path": "",
            },
        ]
        reload_listbox()

    root.after(150, update_preview_canvas)
    root.after(200, poll_logs)
    root.mainloop()


def run_terminal_wizard() -> None:
    """Chế độ dự phòng trên Terminal khi hệ thống không có Tkinter (ví dụ Linux tối giản)."""
    print("=" * 72)
    print("🎬 wav2video — TRÌNH CẤU HÌNH NHANH (KHÔNG CẦN CODE)")
    print("=" * 72)

    env_data = load_env_dict()
    cfg = load_app_config()

    cur_key = env_data.get("GEMINI_API_KEY", "")
    if cur_key == "YOUR_GEMINI_API_KEY_HERE":
        cur_key = ""
    masked = f"{cur_key[:6]}...{cur_key[-4:]}" if len(cur_key) > 10 else "(chưa có)"
    new_key = input(f"1. Nhập Gemini API Key [{masked}] (Enter để giữ nguyên): ").strip()
    if new_key:
        save_env_keys({"GEMINI_API_KEY": new_key})
    elif not cur_key:
        print("⚠️ Chưa có GEMINI_API_KEY. Vui lòng nhập API Key hợp lệ trước khi chạy.")
        return

    new_topic = input(f"2. Nhập chủ đề / Prompt [{cfg['topic']}]: ").strip()
    if new_topic:
        cfg["topic"] = new_topic

    new_dur = input(f"3. Thời lượng phút [{cfg['duration_mins']}]: ").strip()
    if new_dur:
        try:
            cfg["duration_mins"] = float(new_dur)
        except ValueError:
            pass

    print("4. Chọn giọng đọc: vanthanhthu | review_phim | gen_z | giat_gan | nam_review | clone")
    new_voice = input(f"   Giọng đọc [{cfg['voice']}]: ").strip()
    if new_voice:
        cfg["voice"] = new_voice

    save_app_config(cfg)
    cmd = build_cli_command(cfg)
    print("\n🚀 Đang chạy lệnh tạo video...\n")
    env = os.environ.copy()
    env["PYTHONPATH"] = f"{BASE_DIR}{os.pathsep}{env.get('PYTHONPATH', '')}"
    subprocess.run(cmd, cwd=str(BASE_DIR), env=env)


if __name__ == "__main__":
    try:
        import tkinter  # noqa: F401
        run_gui_app()
    except Exception:
        run_terminal_wizard()
