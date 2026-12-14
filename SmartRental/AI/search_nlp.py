"""Shared Vietnamese normalization and dictionaries for AI Search.

This module is intentionally dependency-free so training and inference use the
same text representation.  Rules only normalize spelling; they do not infer a
criterion that the user did not mention.
"""

from __future__ import annotations

import re
import unicodedata


def normalize_text(value: str) -> str:
    """Fold Vietnamese accents/case and normalize punctuation/whitespace."""
    decomposed = unicodedata.normalize("NFD", value.strip().lower().replace("đ", "d"))
    folded = "".join(
        character
        for character in decomposed
        if unicodedata.category(character) != "Mn"
    )
    folded = re.sub(r"[^a-z0-9&.,]+", " ", folded)
    return " ".join(folded.split())


def normalize_for_tfidf(value: str) -> str:
    """Stable preprocessor persisted inside the scikit-learn pipeline."""
    return normalize_text(value)


AREA_NAMES = (
    "Đồng Quang", "Túc Duyên", "Phan Đình Phùng", "Trưng Vương",
    "Hoàng Văn Thụ", "Quang Trung", "Tân Thịnh", "Tích Lương",
    "Trung Thành", "Gia Sàng", "Phú Xá", "Cam Giá", "Hương Sơn",
    "Quan Triều", "Quang Vinh", "Đồng Bẩm", "Chùa Hang", "Thịnh Đán",
    "Quyết Thắng", "Sơn Cẩm", "Tân Long",
)


AMENITY_ALIASES = {
    "wifi": ("wifi", "wi fi", "wi-fi", "mạng internet", "internet không dây", "internet"),
    "điều hòa": ("điều hòa", "máy lạnh", "dieu hoa", "may lanh"),
    "nóng lạnh": ("nóng lạnh", "bình nóng lạnh", "nong lanh", "binh nong lanh"),
    "chỗ để xe": ("chỗ để xe", "chỗ gửi xe", "nơi để xe", "bãi xe", "cho de xe", "cho gui xe"),
    "máy giặt": ("máy giặt", "may giat"),
    "tủ lạnh": ("tủ lạnh", "tu lanh"),
    "ban công": ("ban công", "ban cong"),
    "wc riêng": ("wc riêng", "nhà vệ sinh riêng", "vệ sinh riêng", "wc rieng", "nha ve sinh rieng"),
    "bếp": ("bếp", "khu bếp", "bep", "khu bep"),
    "giường": ("giường", "giường ngủ", "giuong", "giuong ngu"),
    "tủ quần áo": ("tủ quần áo", "tủ đồ", "tu quan ao", "tu do"),
    "khép kín": ("khép kín", "phòng khép kín", "khep kin", "phong khep kin"),
}


def _phrase_pattern(phrase: str) -> str:
    normalized = normalize_text(phrase)
    parts = [re.escape(part) for part in normalized.split()]
    return r"(?<!\w)" + r"[\s.,-]*".join(parts) + r"(?!\w)"


def extract_amenity_intent(value: str) -> tuple[list[str], list[str], str]:
    """Return required, excluded and all/any semantics for explicit mentions."""
    normalized = normalize_text(value)
    mentions: list[tuple[int, int, str]] = []
    for canonical, aliases in AMENITY_ALIASES.items():
        best_by_start: dict[int, tuple[int, int, str]] = {}
        for alias in aliases:
            for match in re.finditer(_phrase_pattern(alias), normalized):
                candidate = (match.start(), match.end(), canonical)
                previous = best_by_start.get(match.start())
                if previous is None or match.end() > previous[1]:
                    best_by_start[match.start()] = candidate
        mentions.extend(best_by_start.values())

    # Prefer longer phrases when aliases overlap (for example "bình nóng lạnh").
    selected: list[tuple[int, int, str]] = []
    for candidate in sorted(mentions, key=lambda item: (item[0], -(item[1] - item[0]))):
        if not any(candidate[0] < end and candidate[1] > start for start, end, _ in selected):
            selected.append(candidate)

    required: list[str] = []
    excluded: list[str] = []
    for start, end, canonical in sorted(selected):
        prefix = normalized[max(0, start - 35):start].strip()
        suffix = normalized[end:end + 22].strip()
        if (
            re.search(r"(?:khong can|khong bat buoc|khong nhat thiet)(?: co)?\s*$", prefix)
            or re.match(r"^(?:thi )?(?:khong can|khong bat buoc|khong nhat thiet)\b", suffix)
        ):
            continue
        if re.search(r"(?:khong co|loai bo|tranh)(?: phong)?(?: co)?\s*$", prefix):
            if canonical not in excluded:
                excluded.append(canonical)
            continue
        if canonical not in required:
            required.append(canonical)

    match_mode = "any" if len(required) > 1 and re.search(r"\bhoac\b", normalized) else "all"
    return required, excluded, match_mode
