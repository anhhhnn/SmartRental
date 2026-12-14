import os
import json
import logging
import re
import sys
import time
from contextlib import asynccontextmanager

import joblib
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AI_DIR = os.path.abspath(os.path.join(BASE_DIR, ".."))
MODEL_DIR = os.path.join(BASE_DIR, "..", "models")
if AI_DIR not in sys.path:
    sys.path.insert(0, AI_DIR)

from recommendation.recommendation_service import RecommendationService
from search_nlp import AREA_NAMES, extract_amenity_intent, normalize_text


logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(application: FastAPI):
    started_at = time.perf_counter()
    application.state.recommendation_service = None
    application.state.recommendation_error = None
    try:
        service = RecommendationService()
        application.state.recommendation_service = service
        logger.info(
            "Recommendation ready: rooms=%d visible=%d profiles=%d config=%s",
            service.room_count,
            service.visible_room_count,
            service.user_profile_count,
            service.config_name,
        )
    except Exception as exc:  # Search API must remain available on recommendation failure.
        application.state.recommendation_error = str(exc)
        logger.exception("Recommendation service failed to load")
    application.state.recommendation_startup_seconds = time.perf_counter() - started_at
    yield


app = FastAPI(title="SmartRental AI Search API", lifespan=lifespan)

area_model = joblib.load(os.path.join(MODEL_DIR, "area_model.pkl"))
amenity_model = joblib.load(os.path.join(MODEL_DIR, "amenity_model.pkl"))
amenity_mlb = joblib.load(os.path.join(MODEL_DIR, "amenity_mlb.pkl"))

AREA_CONFIDENCE_THRESHOLD = 0.55
with open(os.path.join(MODEL_DIR, "model_metadata.json"), encoding="utf-8") as metadata_file:
    model_metadata = json.load(metadata_file)
AMENITY_CONFIDENCE_THRESHOLD = float(model_metadata["amenity_threshold"])

LANDMARK_ALIASES = {
    "Đại học Công nghệ Thông tin và Truyền thông": (
        "đại học công nghệ thông tin và truyền thông",
        "đại học công nghệ thông tin",
        "đại học cntt",
        "cntt thái nguyên",
        "ictu",
        "cntt&tt",
    ),
    "Đại học Nông Lâm": (
        "đại học nông lâm",
        "trường nông lâm",
        "nông lâm",
        "nong lam",
        "tuaf",
    ),
    "Đại học Khoa học": (
        "đại học khoa học",
        "trường khoa học",
        "dh khoa hoc",
        "khoa học",
        "khoa hoc",
        "tnus",
    ),
    "Đại học Sư phạm": (
        "đại học sư phạm",
        "trường sư phạm",
        "dh su pham",
        "sư phạm",
        "su pham",
        "tnue",
    ),
    "Trường Ngoại ngữ": (
        "trường ngoại ngữ - đại học thái nguyên",
        "trường ngoại ngữ thái nguyên",
        "đại học ngoại ngữ",
        "trường ngoại ngữ",
        "ngoại ngữ",
        "sfl tnu",
        "sfl",
    ),
}


class SearchRequest(BaseModel):
    text: str


class RecommendationItem(BaseModel):
    phongtroId: int
    score: float
    rank: int
    reasons: list[str]


class RecommendationProfile(BaseModel):
    userKnown: bool
    coldStart: bool
    interactionCount: int
    topAreas: list[str] = []
    topAmenities: list[str] = []
    averagePrice: float | None = None
    averageSize: float | None = None
    averageCapacity: float | None = None


class RecommendationRoomSync(BaseModel):
    roomId: int
    area: str
    price: float
    size: float
    capacity: int
    amenities: list[str] = []
    isVisible: bool


class RecommendationCatalogSync(BaseModel):
    rooms: list[RecommendationRoomSync]


class RecommendationInteractionSync(BaseModel):
    roomId: int
    views: float = 0
    favorite: bool = False
    booking: bool = False
    rating: int = 0


class RecommendationUserSync(BaseModel):
    userId: str
    interactions: list[RecommendationInteractionSync] = []


class RecommendationResponse(BaseModel):
    userId: str
    userKnown: bool
    coldStart: bool
    model: str
    recommendations: list[RecommendationItem]
    profile: RecommendationProfile


def extract_price_bounds(text: str) -> tuple[int | None, int | None]:
    """Extract common Vietnamese price spellings without confusing km/m/person."""
    normalized = normalize_text(text)
    money_pattern = re.compile(
        r"(?<!\w)(?:(?P<tr_major>\d+)\s*tr\s*(?P<tr_tail>\d{1,3})(?!\w)"
        r"|(?P<number>\d+(?:[.,]\d+)?)\s*(?P<unit>trieu|tr|cu|k|nghin|ngan)"
        r"(?:\s*(?P<half>ruoi))?)(?!\w)"
    )

    def value_of(match: re.Match[str]) -> int:
        if match.group("tr_major") is not None:
            tail = match.group("tr_tail")
            return int(match.group("tr_major")) * 1_000_000 + int(tail) * 10 ** (6 - len(tail))
        number = float(match.group("number").replace(",", "."))
        unit = match.group("unit")
        multiplier = 1_000 if unit in {"k", "nghin", "ngan"} else 1_000_000
        if match.group("half"):
            number += 0.5
        return int(number * multiplier)

    matches = list(money_pattern.finditer(normalized))

    # "từ 1 đến 2 triệu": infer the first amount's unit from the second.
    implied_range = re.search(
        r"\btu\s+(\d+(?:[.,]\d+)?)\s+den\s+(\d+(?:[.,]\d+)?)\s*(trieu|tr|cu|k)\b",
        normalized,
    )
    if implied_range:
        multiplier = 1_000 if implied_range.group(3) == "k" else 1_000_000
        return (
            int(float(implied_range.group(1).replace(",", ".")) * multiplier),
            int(float(implied_range.group(2).replace(",", ".")) * multiplier),
        )

    if len(matches) >= 2:
        between = normalized[matches[0].end():matches[1].start()]
        before = normalized[max(0, matches[0].start() - 12):matches[0].start()]
        if re.search(r"\btu\s*$", before) and re.search(r"\bden\b|\-", between):
            return value_of(matches[0]), value_of(matches[1])

    minimum = None
    maximum = None
    for match in matches:
        prefix = normalized[max(0, match.start() - 18):match.start()]
        value = value_of(match)
        if re.search(r"(?:\btu|\btren|it nhat|toi thieu)\s*$", prefix):
            minimum = value
        elif re.search(r"(?:\bduoi|khong qua|toi da|cao nhat|\btam|\bkhoang)\s*$", prefix):
            maximum = value
        elif minimum is None and maximum is None:
            maximum = value
    return minimum, maximum


def extract_people(text: str):
    """Lấy số người được nhắc đến; trả về None nếu truy vấn không có số người."""
    normalized = normalize_text(text)
    digit_match = re.search(r"(?<!\w)(\d+)\s*nguoi(?!\w)", normalized)
    if digit_match:
        return int(digit_match.group(1))
    word_match = re.search(
        r"\b(mot|hai|ba|bon|tu|nam|sau|bay|tam|chin|muoi)\s+nguoi\b",
        normalized,
    )
    if not word_match:
        return None
    return {
        "mot": 1, "hai": 2, "ba": 3, "bon": 4, "tu": 4,
        "nam": 5, "sau": 6, "bay": 7, "tam": 8, "chin": 9, "muoi": 10,
    }[word_match.group(1)]


def extract_landmark(text: str):
    normalized_text = normalize_text(text)
    matches = []

    for canonical_name, aliases in LANDMARK_ALIASES.items():
        for alias in aliases:
            normalized_alias = normalize_text(alias)
            if re.search(rf"(?<!\w){re.escape(normalized_alias)}(?!\w)", normalized_text):
                matches.append((len(normalized_alias), canonical_name))

    return max(matches, default=(0, None))[1]


def extract_distance_km(text: str, near_place):
    if near_place is None:
        return None

    normalized = normalize_text(text)
    match = re.search(r"(?<!\w)(\d+(?:[.,]\d+)?)\s*(km|m|met)(?!\w)", normalized)
    if not match:
        return None

    value = float(match.group(1).replace(",", "."))
    if match.group(2) in {"m", "met"}:
        value /= 1000
    return value if value >= 0 else None


def predict_area(text: str, has_landmark: bool):
    normalized = normalize_text(text)
    explicit = [
        area for area in AREA_NAMES
        if re.search(rf"(?<!\w){re.escape(normalize_text(area))}(?!\w)", normalized)
    ]
    if explicit:
        return max(explicit, key=len)

    # A landmark must not imply an administrative area.  The ML fallback is
    # limited to queries containing an explicit area preposition.
    if has_landmark or not re.search(r"\b(?:khu|phuong|o|tai)\b", normalized):
        return None

    # Lấy xác suất dự đoán cho từng khu vực và chọn khu vực có xác suất cao nhất.
    probabilities = area_model.predict_proba([text])[0]
    best_index = int(probabilities.argmax())
    area = area_model.classes_[best_index]
    confidence = float(probabilities[best_index])

    # Không trả kết quả nếu mô hình không xác định được khu vực hoặc độ tin cậy thấp.
    if area == "KHONG_XAC_DINH" or confidence < AREA_CONFIDENCE_THRESHOLD:
        return None

    return area


def predict_amenities(text: str):
    explicit_required, _, _ = extract_amenity_intent(text)
    if not explicit_required:
        return []
    # ML scores explicit candidates; the lexical evidence gate prevents the
    # classifier from inventing unrelated amenities on out-of-domain text.
    probabilities = amenity_model.predict_proba([text])
    prediction = (probabilities >= AMENITY_CONFIDENCE_THRESHOLD).astype(int)
    predicted = set(amenity_mlb.inverse_transform(prediction)[0])
    # Both lexical evidence and the validation-selected ML threshold are
    # required. This retains synonym support while blocking unsupported labels.
    return [name for name in explicit_required if name in predicted]


def parse_search(text: str):
    # Trích xuất địa danh và khoảng giá từ nội dung tìm kiếm.
    near_place = extract_landmark(text)
    min_price, max_price = extract_price_bounds(text)

    # Tổng hợp kết quả từ các hàm bổ trợ thành dữ liệu có cấu trúc.
    amenities, excluded_amenities, amenity_match_mode = extract_amenity_intent(text)
    return {
        # Giá thuê tối thiểu và tối đa, tính theo VND.
        "minPrice": min_price,
        "maxPrice": max_price,
        # Số người, khu vực và tiện nghi được nhận diện từ truy vấn.
        "soNguoi": extract_people(text),
        "khuVuc": predict_area(text, near_place is not None),
        "tienNghi": [name for name in predict_amenities(text) if name in amenities],
        "excludedAmenities": excluded_amenities,
        "amenityMatchMode": amenity_match_mode,
        # Địa danh gần đó và khoảng cách tối đa nếu có.
        "nearPlace": near_place,
        "maxDistanceKm": extract_distance_km(text, near_place),
    }


@app.get("/")
def home():
    return {"message": "SmartRental AI API đang hoạt động"}


@app.get("/health")
def health():
    service = getattr(app.state, "recommendation_service", None)
    return {
        "status": "ok" if service is not None else "degraded",
        "search": "ready",
        "recommendation": "ready" if service is not None else "unavailable",
        "rooms": service.room_count if service is not None else 0,
        "userProfiles": service.user_profile_count if service is not None else 0,
    }


@app.post("/parse-search")
def parse_search_api(request: SearchRequest):
    return parse_search(request.text)


@app.post("/sync/catalog")
def sync_catalog(payload: RecommendationCatalogSync):
    service = getattr(app.state, "recommendation_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="Recommendation service is unavailable")
    changed = service.sync_catalog([room.model_dump() for room in payload.rooms])
    return {"status": "ok", "changed": changed}


@app.post("/sync/user")
def sync_user(payload: RecommendationUserSync):
    service = getattr(app.state, "recommendation_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="Recommendation service is unavailable")
    service.sync_user(
        payload.userId,
        [interaction.model_dump() for interaction in payload.interactions],
    )
    return {"status": "ok", "userId": payload.userId}


@app.get("/recommend/{user_id}", response_model=RecommendationResponse)
def recommend(
    user_id: str,
    top_n: int = Query(default=10, ge=1, le=50),
    exclude_seen: bool = Query(default=True),
):
    service = getattr(app.state, "recommendation_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="Recommendation service is unavailable")
    masked_user = f"***{user_id[-4:]}" if user_id else "<empty>"
    logger.info(
        "Recommendation request user=%s top_n=%d exclude_seen=%s",
        masked_user,
        top_n,
        exclude_seen,
    )
    return service.recommend_for_user(user_id, top_n, exclude_seen)
