---
title: Đề Xuất Nâng Cấp Hệ Thống wav2video Theo Chuẩn Architect Prompt
created: 2026-11-25
updated: 2026-11-25
type: proposal
tags: [wav2video, architect-prompt, video-production, narrative-models, broll, tiktok, ai-director]
status: active
---

# Đề Xuất Nâng Cấp Hệ Thống `wav2video` Dựa Trên Chuẩn Mực `architect_prompt.py`

> **Tài liệu tham chiếu chuẩn:** [`Work/1-idea/xay-dung-video/package/architect_prompt.py`](file:///e:/KHDN/Work/1-idea/xay-dung-video/package/architect_prompt.py)  
> **Dự án mục tiêu:** [`Work/1-idea/xay-dung-video/wav2video`](file:///e:/KHDN/Work/1-idea/xay-dung-video/wav2video)  
> **Thời điểm thẩm định & đề xuất:** 25/11/2026  
> **Mục tiêu:** Nâng tầm `wav2video` từ một công cụ cắt ghép B-roll bán tự động thành **Hệ Thống Đạo Diễn Điện Ảnh Ngắn AI Toàn Diện (AI Film Studio Workbench)** có chiều sâu học thuật, kỷ luật thị giác và xuất bản đa kênh trọn gói.

---

## 1. Phân Tích Khoảng Trống Nghiệp Vụ (Gap Analysis)

Hiện tại, `wav2video` vận hành tốt ở tầng hạ tầng (FFmpeg, yt-dlp, Edge-TTS, Desktop GUI). Tuy nhiên, tầng **Biên kịch & Đạo diễn (Directorial Intelligence)** trong `graph/broll_director.py` còn tồn tại các khoảng trống lớn khi đối chiếu với chuẩn mực kiến trúc trong `architect_prompt.py`:

| Tiêu chí Đánh giá | Hiện trạng của `wav2video` | Chuẩn mực trong `architect_prompt.py` | Mức độ tác động |
| :--- | :--- | :--- | :---: |
| **1. Cấu trúc Tự sự (Narrative Theory)** | 1 mẫu prompt cố định ghép 6 kiểu Hook ngắn | **13 Mô hình Tự sự độc lập** (ABT, Freytag 3-Act, SCQA, Visual Math Essay, Pixar Story Spine, Myth vs Reality...) | **Cực cao (P0)** |
| **2. Chiều sâu Học thuật (Domain Expert)** | Văn phong chung chung của LLM | **14 Lăng kính Chuyên gia** (Sử gia tư liệu, Triết gia, Nhà Toán học, Nhà Khoa học Tự nhiên, Nhà Báo chí điều tra...) | **Cực cao (P0)** |
| **3. Định hướng Thị giác (Visual UI Paradigms)** | Tìm video ngẫu nhiên theo từ khóa tự do | **7 Trường phái thị giác chuẩn** (Manim Dark-Mode, Editorial Mixed-Media, Frameless Glassmorphism, Swiss Minimal...) | **Cao (P1)** |
| **4. Giải quyết Kết "Cụt" (Resolution Rigor)** | Câu kết ngẫu nhiên do LLM tự ngắt | **10 Nguyên lý chống kết cụt** (Peak-End Rule, Zeigarnik Closed Loop, Bookend Callback, Aristotle Catharsis, Sonic Cadence...) | **Cực cao (P0)** |
| **5. Âm học Tâm lý (Psychoacoustics Voice)** | Chọn giọng đọc thủ công theo sở thích | **4 Hồ sơ Giọng đọc theo lý thuyết F0 & Arousal** (Pitch-Dominance `nam_tram_am`, Dual-Coding `nu_truyen_cam`, LC4MP `nu_hoat_ngon`) | **Trung bình (P2)** |
| **6. Gói Xuất bản (Omnichannel Posting Bundle)** | Chỉ xuất 1 file video thô `final_master.mp4` | **Bộ 8 sản phẩm đóng gói hoàn chỉnh** (`video_9x16`, `cover_9x16`, `thumbnail_16x9`, `caption.txt`, `subtitles.srt/ass`, `credits.txt`, `post_metadata.json`) | **Cao (P1)** |
| **7. Quản lý Thư mục Kết quả** | Thư mục timestamp lẫn lộn trong `workspace/` | **Gom nhóm theo Chủ đề & Version Run Folder** (`parent_dir / topic_slug / run_YYYYMMDD_HHMMSS`) | **Trung bình (P2)** |

---

## 2. Chi Tiết 5 Đề Xuất Cải Thiện Trọng Tâm

### Đề xuất 1: Tích Hợp Hệ Thống 13 Mô Hình Tự Sự & 14 Lăng Kính Chuyên Gia
- **Vấn đề hiện tại:** Kịch bản tạo bởi `broll_director.py` thường đều đều, thiếu cấu trúc dẫn dắt kịch tính. Khi làm về chủ đề Toán ("Bí mật số Pi") hay Lịch sử ("Universe 25"), LLM dùng chung một cấu trúc giật gân bề nổi.
- **Giải pháp:** 
  1. Thay thế hàm `compose_broll_script()` trong `broll_director.py` bằng lời gọi đến `resolve_architect_config()`.
  2. Tự động nhận diện chủ đề:
     - Với đề tài toán học/thuật toán $\rightarrow$ Kích hoạt `narrative_model = "visual_math_essay"` và `domain_expert = "mathematician"`.
     - Với đề tài lịch sử/hồ sơ đen $\rightarrow$ Kích hoạt `narrative_model = "abt"` hoặc `in_medias_res` và `domain_expert = "historian"`.
     - Với đề tài công nghệ AI/vốn hóa $\rightarrow$ Kích hoạt `narrative_model = "pas"` và `domain_expert = "tech_futurist"`.

### Đề xuất 2: Bơm 7 Trường Phái Thị Giác Vào Bộ Tìm Kiếm B-Roll & Renderer
- **Vấn đề hiện tại:** `broll_director.py` tìm kiếm video B-roll qua `yt-dlp` dựa trên các từ khóa chung chung như `"cinematic 4k footage"`, dễ nhầm lẫn hoặc không đồng nhất về mặt thẩm mỹ giữa các cảnh.
- **Giải pháp:**
  1. Trích xuất thuộc tính `ui_style_tag` và `ui_style_rule` từ `VISUAL_UI_MODELS` đưa vào prompt sinh từ khóa B-roll.
  2. Ví dụ:
     - **Manim Dark-Mode:** Bắt buộc từ khóa B-roll chứa `mathematics geometry animation 4k`, `abstract monochrome dark background`, phụ đề viền vàng hổ phách (Amber-gold).
     - **Editorial Mixed-Media:** Bắt buộc từ khóa chứa `archival footage`, `vintage document scan`, `satellite map zoom`.
     - **Frameless Glassmorphism:** Bắt buộc từ khóa chứa `aurora abstract light refraction 4k`, `3d high tech floating crystal`.

### Đề xuất 3: Khắc Phục Triệt Để Kết "Cụt" Bằng Khung 10 Lý Thuyết Kinh Điển
- **Vấn đề hiện tại:** Video ngắn thường dừng lại đột ngột ở phân đoạn cuối hoặc kết thúc bằng một câu hỏi lửng lơ gây hụt hẫng (Zeigarnik Loop không được đóng).
- **Giải pháp:** Ràng buộc chặt chẽ phân đoạn cuối cùng (`sections[-1]`) của kịch bản phải tuân thủ:
  1. **Peak–End Rule (Kahneman):** Câu cuối cùng phải là câu đắt giá, quyền lực nhất, không tóm tắt thừa.
  2. **Zeigarnik Information Gap (Loewenstein):** Đóng rốt ráo câu hỏi mở ra từ phân đoạn Hook (Cảnh 1), tuyệt đối không mở loop dữ kiện mới.
  3. **Bookend Callback:** Lặp lại hình ảnh hoặc biểu tượng ẩn dụ ban đầu nhưng ở tầm nhận thức cao hơn.
  4. **Sonic Cadence Closure:** Phân đoạn cuối tự động chèn hiệu ứng âm thanh lắng dần (`sfx_cue = "low_thud"` hoặc `"clock_tick_stop"`), BGM fade out 0.5s tĩnh lặng.

### Đề xuất 4: Điều Phối Giọng Đọc Dựa Trên Âm Học Tâm Lý (Psychoacoustics Voice Matching)
- **Vấn đề hiện tại:** Người dùng chọn giọng theo cảm tính hoặc mặc định `vanthanhthu`.
- **Giải pháp:** Áp dụng hàm `select_optimal_voice_theory()` trong `architect_prompt.py`:
  - **Pitch-Dominance Theory (Puts/Wolff):** Tự động gợi ý giọng Nam Trầm (`namminh` hoặc F5-TTS nam trầm) cho Lịch sử, Đại án, Toán học và Triết học để tạo uy quyền học thuật (F0: 75–160Hz).
  - **Dual-Coding Resonance (Paivio/Mayer):** Gợi ý giọng Nữ Truyền Cảm (`hoaimy`) cho tâm lý học, số phận con người, văn hóa.
  - **LC4MP Arousal (Lang):** Gợi ý giọng Nữ Hoạt Ngôn (`vanthanhthu`) với tiết tấu 1.15x cho Công nghệ số, AI, phát minh và xu hướng hiện đại.

### Đề xuất 5: Chuẩn Hóa Bộ Đăng Bài Đa Nền Tảng (Omnichannel Posting Bundle)
- **Vấn đề hiện tại:** Sau khi render xong, `wav2video` chỉ lưu file `final_master.mp4`. Người dùng muốn đăng lên TikTok/YouTube Shorts/Facebook Reels phải tự chụp cover, tự viết caption và hashtags bằng tay.
- **Giải pháp:** Mở rộng module `run_broll_pipeline()` để tự động xuất xưởng đủ 8 tệp chuẩn:
  1. `video_9x16.mp4`: Video chính 1080x1920, chuẩn màu yuv420p, âm thanh -14 LUFS.
  2. `cover_9x16.jpg`: Tự động trích khung hình đắt giá nhất + ép title typography lớn làm bìa TikTok/Reels.
  3. `thumbnail_16x9.jpg`: Thumbnail 1280x720 cho YouTube & Facebook link preview.
  4. `caption.txt`: Tiêu đề giật gân, tóm tắt 3 câu, 5 hashtags tiếng Việt và khối dán 1-click.
  5. `subtitles.srt`: Phụ đề rời chuẩn UTF-8.
  6. `subtitles.ass`: Phụ đề typography PlayRes 1080x1920 căn chỉnh safe-zone.
  7. `credits.txt`: Ghi nhận nguồn gốc video B-roll / Pexels / YouTube.
  8. `post_metadata.json`: Bản ghi máy đọc chứa toàn bộ quyết định đạo diễn (`routing_decision`).

---

## 3. Kiến Trúc Kỹ Thuật Đề Xuất (System Architecture)

```mermaid
flowchart TD
    subgraph InputLayer["1. Đầu Vào & Định Tuyến"]
        UserTopic(["Chủ đề / Yêu cầu người dùng"]) --> ResolveConfig["resolve_architect_config()"]
        ResolveConfig -->|5 Quyết định Định tuyến| RoutingDecision["Routing Context:\n• 13 Narrative Models\n• 14 Domain Experts\n• 7 Visual UI Paradigms\n• 3 Duration Curves\n• 4 Vocal Personas"]
    end

    subgraph ScriptLayer["2. Biên Kịch & Đạo Diễn Điện Ảnh"]
        RoutingDecision --> RenderPrompt["render_architect_prompt()"]
        RenderPrompt --> LLMCall["Gemini Thinking Structured (JSON)"]
        LLMCall --> Validator["deterministic_validator.py\n(Kiểm duyệt Beat Sheet & Anti-Abrupt Ending)"]
    end

    subgraph AssemblyLayer["3. Sản Xuất Âm Thanh & B-Roll"]
        Validator --> VoiceModule["Audio Engine:\nEdge-TTS / MMS / F5-TTS\n(DSP -14 LUFS + Auto-Ducking)"]
        Validator --> BRollModule["B-Roll Director:\nFetch Footage theo Visual UI\n(Lọc Khung Hình Sạch & Cut 3-5s)"]
        VoiceModule --> MasterSync["FFmpeg Mastering Engine"]
        BRollModule --> MasterSync
    end

    subgraph OutputBundle["4. Omnichannel Posting Bundle (Thư mục Version)"]
        MasterSync --> VideoOut["video_9x16.mp4"]
        MasterSync --> CoverOut["cover_9x16.jpg + thumbnail_16x9.jpg"]
        MasterSync --> TextOut["caption.txt + subtitles.srt / .ass"]
        MasterSync --> MetaOut["credits.txt + post_metadata.json"]
    end
```

---

## 4. Lộ Trình Triển Khai Thực Thi (3 Giai Đoạn)

### Giai đoạn 1: Kế Thừa Trực Tiếp Module Biên Kịch (Ngay Lập Tức)
- Nhập (Import) trực tiếp `Work/1-idea/xay-dung-video/package/architect_prompt.py` vào `wav2video/graph/`.
- Sửa hàm `compose_broll_script()` trong `broll_director.py` để dùng `resolve_architect_config()` và `render_architect_prompt()` thay thế cho đoạn prompt tĩnh cũ.
- Tự động áp dụng bộ 10 quy tắc chống kết cụt cho cảnh kết thúc.

### Giai đoạn 2: Tích Hợp Lăng Kính Thị Giác & Thư Mục Phiên Chạy
- Kết nối `visual_ui_model` vào bộ sinh query của `fetch_broll_footage()` để đảm bảo footage tải về có cùng ngôn ngữ thị giác.
- Áp dụng `prepare_run_output_directory()` gom nhóm sản phẩm theo cấu trúc `workspace/runs/<topic_slug>/run_<timestamp>/`.

### Giai đoạn 3: Tự Động Hóa Bộ Đóng Gói Đa Kênh (Omnichannel Bundle)
- Bổ sung logic trích xuất frame làm bìa `cover_9x16.jpg` và `thumbnail_16x9.jpg`.
- Tự động sinh `caption.txt` và `post_metadata.json` sẵn sàng cho đăng tải tự động lên TikTok / YouTube.

---

> [!TIP] Kết Luận & Khuyến Nghị
> Việc tích hợp tinh hoa kiến trúc từ `package/architect_prompt.py` vào `wav2video` sẽ giải quyết dứt điểm điểm yếu lớn nhất hiện nay của `wav2video` (kịch bản đơn điệu, dễ kết cụt, thiếu phong cách thị giác), biến dự án thành cỗ máy sản xuất nội dung ngắn đạt đẳng cấp truyền hình tài liệu chuyên nghiệp.
