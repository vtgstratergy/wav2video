"""Kho mô hình thời lượng & ngân sách cảnh/từ dùng chung.

Nguồn số liệu duy nhất cho cả `architect_prompt` (prompt) và `deterministic_validator`
(budget kiểm định), tránh lệch chuẩn khi tinh chỉnh.
"""

from __future__ import annotations

import re
from typing import Any

VIDEO_DURATION_THEORIES: dict[str, dict[str, Any]] = {
    "micro_shorts_loop": {
        "name": "Micro-Shorts Infinite Loop (<15s)",
        "duration_range": "9–13 giây (25–35 từ, 3–4 cảnh)",
        "duration_sec": 12,
        "scene_budget": 3,
        "min_scenes": 3,
        "max_scenes": 4,
        "word_budget": (25, 35),
        "theoretical_basis": "Dopamine Micro-Hit & Re-watch Rate Optimization (WTR >= 130%)",
        "structure": "1 Nghịch lý duy nhất (0–3s) -> Cú lật trực quan (3–8s) -> Nối vòng lặp vô tận Loop Seam (8–12s)",
        "best_for": "Khái niệm cực ngắn, nghịch lý thị giác, meme tri thức, kích hoạt xem lặp lại",
    },
    "edutainment_sweet_spot": {
        "name": "Edutainment Retention Sweet-Spot (20–23s)",
        "duration_range": "20–23 giây (40–58 từ, 5–6 cảnh)",
        "duration_sec": 22,
        "scene_budget": 5,
        "min_scenes": 5,
        "max_scenes": 6,
        "word_budget": (40, 58),
        "theoretical_basis": "Cognitive Load Theory (Sweller) & LC4MP Pacing (Lang) — Completion Rate >= 80%",
        "structure": "Hook câu đố (0–4s) -> Tư liệu lịch sử B&W (4–8s) -> Trực giác hình học (8–13s) -> Ứng dụng (13–17s) -> Đúc kết (17–22s)",
        "best_for": "Mặc định chuẩn mực cho phim tài liệu giáo dục ngắn: cân bằng hoàn hảo giữa chiều sâu học thuật và tốc độ lướt",
    },
    "deep_mini_doc": {
        "name": "Deep Mini-Documentary (45–55s)",
        "duration_range": "45–55 giây (130–185 từ, 8–10 cảnh)",
        "duration_sec": 50,
        "scene_budget": 9,
        "min_scenes": 8,
        "max_scenes": 10,
        "word_budget": (130, 185),
        "theoretical_basis": "Information Gap Theory (Loewenstein) & Multi-Stage Benefits Realization — Completion Rate >= 65%",
        "structure": "Hook Staccato -> Bối cảnh đa tầng -> Lịch sử sâu rộng -> Biến đổi cơ chế -> Twist -> Bản đồ ứng dụng -> Đúc kết sâu sắc",
        "best_for": "Chủ đề phức tạp, phân tích đa chiều nhiều nhân vật/sự kiện, cần khoảng thở nhận thức",
    },
}

VALID_DURATION_MODELS = frozenset(VIDEO_DURATION_THEORIES.keys())

# Hằng mặc định DUY NHẤT — mọi default `duration_sec/scene_budget/word_budget` suy ra từ đây.
DEFAULT_DURATION_MODEL = "deep_mini_doc"


def get_duration_budget_fields(duration_model: str = "") -> dict[str, Any]:
    """Trả `{duration_model, duration_sec, scene_budget, word_budget}` dạng chuỗi cho prompt.

    Khoá rỗng/không hợp lệ quay về `DEFAULT_DURATION_MODEL` (dùng cho template/scorer/outro).
    """
    key = str(duration_model or "").strip().lower()
    if key not in VIDEO_DURATION_THEORIES:
        key = DEFAULT_DURATION_MODEL
    entry = VIDEO_DURATION_THEORIES[key]
    return {
        "duration_model": key,
        "duration_sec": entry["duration_sec"],
        "scene_budget": f"{entry['min_scenes']}–{entry['max_scenes']}",
        "word_budget": f"{entry['word_budget'][0]}–{entry['word_budget'][1]}",
    }


_DEFAULT_FIELDS = get_duration_budget_fields(DEFAULT_DURATION_MODEL)
DEFAULT_DURATION_SEC: int = int(_DEFAULT_FIELDS["duration_sec"])
DEFAULT_SCENE_BUDGET: str = str(_DEFAULT_FIELDS["scene_budget"])
DEFAULT_WORD_BUDGET: str = str(_DEFAULT_FIELDS["word_budget"])

# Bảng budget cho validator — suy ra trực tiếp từ registry để không lệch số.
DURATION_BUDGET_MAP: dict[str, dict[str, int]] = {
    model_id: {
        "min_scenes": int(entry["min_scenes"]),
        "max_scenes": int(entry["max_scenes"]),
        "min_words": int(entry["word_budget"][0]),
        "max_words": int(entry["word_budget"][1]),
    }
    for model_id, entry in VIDEO_DURATION_THEORIES.items()
}

# Regex an toàn chống false-positive ("2015", "chiều dài", "Hai mươi...", "open loop").
# Không nhận "loop" trần (khớp nhầm "open loop" — kỹ thuật tự sự); chỉ nhận "video loop"/"loop 15s".
_RE_15S = re.compile(
    r"(?<!\w)(?:dưới\s*15\s*s|<\s*15\s*s|15\s*s|10\s*s|12\s*s|siêu\s*ngắn"
    r"|video\s*loop|loop\s*(?:dưới\s*)?1[0-5]\s*s)(?!\w)",
    re.IGNORECASE,
)
_RE_22S = re.compile(
    r"(?<!\w)(?:20\s*s|22\s*s|25\s*s|sweet[-_\s]*spot|edutainment)(?!\w)",
    re.IGNORECASE,
)
_RE_LONG = re.compile(
    r"(?<!\w)(?:video\s*dài|nội\s*dung\s*dài|bản\s*đầy\s*đủ|chuyên\s*sâu|45\s*s|50\s*s|60\s*s)(?!\w)",
    re.IGNORECASE,
)

# Tín hiệu nội dung phục vụ định tuyến thời lượng linh hoạt (Content ↔ Audience Fit)
_RE_MICRO_PARADOX = re.compile(
    r"(?<!\w)(?:nghịch\s*lý|đố\s*vui\s*nhanh|ảo\s*ảnh|meme|1\s*cú\s*lật|vô\s*hạn\s*lặp|siêu\s*ngắn)(?!\w)",
    re.IGNORECASE,
)
_RE_EDUTAINMENT_CONCEPT = re.compile(
    r"(?<!\w)(?:tích\s*phân|đạo\s*hàm|số\s*0|số\s*không|ma\s*trận|vector|giải\s*tích|toán|nguyên\s*lý|mẹo\s*nhanh|quy\s*tắc|là\s*gì)(?!\w)",
    re.IGNORECASE,
)
_RE_DEEP_DOCUMENTARY = re.compile(
    r"(?<!\w)(?:chiến\s*tranh|chiến\s*dịch|đế\s*chế|lịch\s*sử|cổ\s*đại|thành\s*phố\s*đá|khủng\s*hoảng|hồ\s*sơ\s*mật|đại\s*án|điều\s*tra|thảm\s*họa|địa\s*chính\s*trị|văn\s*minh)(?!\w)",
    re.IGNORECASE,
)


def select_optimal_duration_theory(
    user_request: str,
    preferred_duration: str = "auto",
    narrative_model: str = "auto",
    genre_hint: str = "",
) -> dict[str, Any]:
    """Linh hoạt lựa chọn mô hình lý thuyết thời lượng tối ưu dựa trên tương quan nội dung và người nghe.

    Cơ sở lý thuyết kinh điển:
    - Cognitive Load Theory (Sweller): Tải nhận thức nội tại vs. ngoại lai của người học.
    - LC4MP (Annie Lang): Phân bổ nguồn lực nhận thức theo nhịp độ và cấu trúc thông điệp.
    - Information Gap Theory (Loewenstein): Thời lượng cần thiết để mở, leo thang và đóng khoảng trống tò mò.
    """
    pref = str(preferred_duration or "").strip().lower()
    if pref and pref != "auto":
        if pref not in VALID_DURATION_MODELS:
            raise ValueError(
                f"`preferred_duration` không hợp lệ: '{pref}'. Hợp lệ: {sorted(VALID_DURATION_MODELS)}"
            )
        entry = VIDEO_DURATION_THEORIES[pref]
        return {
            "selected_duration_model": pref,
            "duration_name": entry["name"],
            "duration_range": entry["duration_range"],
            "duration_sec": entry["duration_sec"],
            "scene_budget": entry["scene_budget"],
            "min_scenes": entry["min_scenes"],
            "max_scenes": entry["max_scenes"],
            "word_budget": entry["word_budget"],
            "theoretical_basis": entry["theoretical_basis"],
            "rationale": f"Chỉ định trực tiếp mô hình thời lượng `{pref}`.",
        }

    req_low = user_request.lower()
    model_key = str(narrative_model or "auto").strip().lower()
    genre_key = str(genre_hint or "").strip().lower()

    # 1. Ưu tiên chỉ báo tường minh về thời lượng trong câu lệnh người dùng
    if _RE_15S.search(req_low):
        m = "micro_shorts_loop"
        reason = "Chỉ báo thời lượng siêu ngắn: tối ưu vòng lặp vô tận (Infinite Loop) theo Zeigarnik Effect & Rewatch Rate (WTR >= 130%)."
    elif _RE_22S.search(req_low):
        m = "edutainment_sweet_spot"
        reason = "Chỉ báo thời lượng 20–23s: tối ưu điểm rơi vàng nhận thức theo Sweller's Cognitive Load & Lang's LC4MP (Completion Rate >= 80%)."
    elif _RE_LONG.search(req_low):
        m = "deep_mini_doc"
        reason = "Chỉ báo nội dung dài/chuyên sâu: áp dụng Deep Mini-Doc 45–55s theo Information Gap Theory & Scaffolding."

    # 2. Phân tích tương quan giữa nội dung và tâm lý tiếp nhận của người nghe (Content ↔ Audience Fit)
    elif _RE_MICRO_PARADOX.search(req_low) and not _RE_DEEP_DOCUMENTARY.search(req_low):
        m = "micro_shorts_loop"
        reason = (
            "Nội dung nghịch lý logic / đố vui 1 nhịp hướng tới người lướt nhanh: áp dụng Micro-Shorts Loop <15s "
            "theo Dopamine Micro-Hit & Zeigarnik Effect, cô đọng tối đa tải nhận thức để kích hoạt xem lặp lại."
        )
    elif (
        model_key == "visual_math_essay"
        or (_RE_EDUTAINMENT_CONCEPT.search(req_low) and genre_key in ("science_nature", "tech_future", ""))
    ) and not _RE_DEEP_DOCUMENTARY.search(req_low) and genre_key not in ("history_war", "history_culture", "true_story_crime"):
        m = "edutainment_sweet_spot"
        reason = (
            "Đề tài giải thích 1 trực giác khoa học / toán học đơn niệm (Visual Math Essay / Edutainment): "
            "áp dụng Edutainment Retention Sweet-Spot 20–23s theo Cognitive Load Theory (Sweller) & LC4MP (Lang) "
            "nhằm giữ trọn vẹn sự chú ý của người học trước khi suy giảm trí nhớ ngắn hạn (Working Memory Overload)."
        )
    elif (
        genre_key in ("history_war", "history_culture", "economics_business", "true_story_crime")
        or _RE_DEEP_DOCUMENTARY.search(req_low)
        or model_key in ("abt", "in_medias_res", "freytag_3_act", "pixar_story_spine", "pas", "bab", "aida")
    ):
        m = "deep_mini_doc"
        reason = (
            "Đề tài lịch sử, hồ sơ điều tra hoặc phân tích đa tầng hướng tới người nghe trưởng thành cần luận chứng sâu: "
            "áp dụng Deep Mini-Doc 45–55s theo Information Gap Theory (Loewenstein) nhằm mở rộng bối cảnh, "
            "leo thang kịch tính và đúc kết ý nghĩa lịch sử sâu sắc."
        )
    else:
        m = DEFAULT_DURATION_MODEL
        reason = (
            "Không có tín hiệu nội dung/thời lượng rõ ràng: dùng mặc định heuristic Deep Mini-Doc (45–55s, 8–10 cảnh) "
            "cân bằng giữa chiều sâu tự sự và bằng chứng thực nghiệm."
        )

    entry = VIDEO_DURATION_THEORIES[m]
    return {
        "selected_duration_model": m,
        "duration_name": entry["name"],
        "duration_range": entry["duration_range"],
        "duration_sec": entry["duration_sec"],
        "scene_budget": entry["scene_budget"],
        "min_scenes": entry["min_scenes"],
        "max_scenes": entry["max_scenes"],
        "word_budget": entry["word_budget"],
        "theoretical_basis": entry["theoretical_basis"],
        "rationale": reason,
    }


__all__ = [
    "VIDEO_DURATION_THEORIES",
    "VALID_DURATION_MODELS",
    "DURATION_BUDGET_MAP",
    "DEFAULT_DURATION_MODEL",
    "DEFAULT_DURATION_SEC",
    "DEFAULT_SCENE_BUDGET",
    "DEFAULT_WORD_BUDGET",
    "get_duration_budget_fields",
    "select_optimal_duration_theory",
]
