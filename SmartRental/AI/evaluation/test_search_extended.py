"""Independent, strict regression suite for the complete AI Search payload."""

from __future__ import annotations

import csv
import sys
import unittest
from pathlib import Path


AI_DIR = Path(__file__).resolve().parents[1]
API_DIR = AI_DIR / "api"
for path in (AI_DIR, API_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from main import parse_search  # noqa: E402
from search_nlp import normalize_text  # noqa: E402


DEFAULT = {
    "minPrice": None,
    "maxPrice": None,
    "soNguoi": None,
    "khuVuc": None,
    "tienNghi": [],
    "excludedAmenities": [],
    "amenityMatchMode": "all",
    "nearPlace": None,
    "maxDistanceKm": None,
}


def expected(**overrides):
    return {**DEFAULT, **overrides}


CASES: list[tuple[str, dict]] = []

# Price spellings, bounds and ranges (24).
for query, result in (
    ("Cho mình xem phòng ngân sách 1tr5", {"maxPrice": 1_500_000}),
    ("Có phòng nào giá 1tr500 không", {"maxPrice": 1_500_000}),
    ("Tìm trọ tầm 1,5tr", {"maxPrice": 1_500_000}),
    ("Cần phòng khoảng 1.5tr", {"maxPrice": 1_500_000}),
    ("Ngân sách thuê là 1500k", {"maxPrice": 1_500_000}),
    ("Tìm chỗ ở mức 800k", {"maxPrice": 800_000}),
    ("Phòng giá 2 củ mỗi tháng", {"maxPrice": 2_000_000}),
    ("Muốn thuê tầm 1 triệu rưỡi", {"maxPrice": 1_500_000}),
    ("Giá từ 1tr đến 2tr", {"minPrice": 1_000_000, "maxPrice": 2_000_000}),
    ("Khoảng thuê từ 800k đến 1500k", {"minPrice": 800_000, "maxPrice": 1_500_000}),
    ("Cho thuê từ 1 đến 2 triệu", {"minPrice": 1_000_000, "maxPrice": 2_000_000}),
    ("Mức từ 1,2tr đến 1,9tr", {"minPrice": 1_200_000, "maxPrice": 1_900_000}),
    ("Cần phòng trên 900k", {"minPrice": 900_000}),
    ("Giá tối thiểu 1tr2", {"minPrice": 1_200_000}),
    ("Ngân sách ít nhất 1 triệu", {"minPrice": 1_000_000}),
    ("Phòng thuê từ 1300k", {"minPrice": 1_300_000}),
    ("Tìm phòng dưới 1800k", {"maxPrice": 1_800_000}),
    ("Không quá 1tr8 mỗi tháng", {"maxPrice": 1_800_000}),
    ("Giá tối đa 2 triệu", {"maxPrice": 2_000_000}),
    ("Cao nhất 1,7tr", {"maxPrice": 1_700_000}),
    ("phong tam 950k", {"maxPrice": 950_000}),
    ("phong khong qua 2tr2", {"maxPrice": 2_200_000}),
    ("phong tu 700k den 1tr", {"minPrice": 700_000, "maxPrice": 1_000_000}),
    ("chi duoc 1.25 trieu", {"maxPrice": 1_250_000}),
):
    CASES.append((query, expected(**result)))

# People, accented and accentless (12).
for query, count in (
    ("Mình cần phòng dành cho 1 người", 1),
    ("Chỗ ở vừa cho 2 người", 2),
    ("Tìm căn cho 3 người", 3),
    ("Nhóm 4 người cần thuê trọ", 4),
    ("Có phòng cho 5 người không", 5),
    ("phong danh cho 1 nguoi", 1),
    ("cho o vua 2 nguoi", 2),
    ("tim can cho 3 nguoi", 3),
    ("nhom 4 nguoi thue tro", 4),
    ("can phong 6 nguoi", 6),
    ("Phòng 2 người giá hợp lý", 2),
    ("phong 7 nguoi o", 7),
    ("Mình tìm phòng cho hai người", 2),
):
    CASES.append((query, expected(soNguoi=count)))

# Explicit amenities and synonyms (24).
for query, amenities in (
    ("Mình cần nơi có wifi", ["wifi"]),
    ("Phòng trang bị wi-fi", ["wifi"]),
    ("Chỗ thuê có mạng internet", ["wifi"]),
    ("Cần phòng lắp máy lạnh", ["điều hòa"]),
    ("tim phong co dieu hoa", ["điều hòa"]),
    ("Phòng có bình nóng lạnh", ["nóng lạnh"]),
    ("can cho co nong lanh", ["nóng lạnh"]),
    ("Ưu tiên có chỗ gửi xe", ["chỗ để xe"]),
    ("Phòng cạnh bãi xe", ["chỗ để xe"]),
    ("Cần chỗ có máy giặt", ["máy giặt"]),
    ("tim tro co may giat", ["máy giặt"]),
    ("Phòng đã có tủ lạnh", ["tủ lạnh"]),
    ("Cần nơi có ban công", ["ban công"]),
    ("Muốn nhà vệ sinh riêng", ["wc riêng"]),
    ("phong co wc rieng", ["wc riêng"]),
    ("Tìm chỗ có khu bếp", ["bếp"]),
    ("can phong co bep", ["bếp"]),
    ("Phòng được kê giường ngủ", ["giường"]),
    ("tim tro co giuong", ["giường"]),
    ("Cần có tủ quần áo", ["tủ quần áo"]),
    ("phong co tu do", ["tủ quần áo"]),
    ("Muốn thuê phòng khép kín", ["khép kín"]),
    ("can phong khep kin", ["khép kín"]),
    ("Có wifi, máy lạnh và ban công", ["wifi", "điều hòa", "ban công"]),
):
    CASES.append((query, expected(tienNghi=amenities)))

# Administrative areas (21).
for area in (
    "Đồng Quang", "Túc Duyên", "Phan Đình Phùng", "Trưng Vương",
    "Hoàng Văn Thụ", "Quang Trung", "Tân Thịnh", "Tích Lương",
    "Trung Thành", "Gia Sàng", "Phú Xá", "Cam Giá", "Hương Sơn",
    "Quan Triều", "Quang Vinh", "Đồng Bẩm", "Chùa Hang", "Thịnh Đán",
    "Quyết Thắng", "Sơn Cẩm", "Tân Long",
):
    CASES.append((f"Mình muốn xem phòng khu vực {area}", expected(khuVuc=area)))

# Landmarks and distance unit conversion (15).
for query, place, distance in (
    ("Tìm chỗ quanh ICTU", "Đại học Công nghệ Thông tin và Truyền thông", None),
    ("Trọ gần CNTT&TT", "Đại học Công nghệ Thông tin và Truyền thông", None),
    ("Cách ICTU 500m", "Đại học Công nghệ Thông tin và Truyền thông", 0.5),
    ("Gần ICTU trong 750 mét", "Đại học Công nghệ Thông tin và Truyền thông", 0.75),
    ("Quanh TUAF bán kính 2 km", "Đại học Nông Lâm", 2.0),
    ("can tro gan nong lam 1.5km", "Đại học Nông Lâm", 1.5),
    ("Ở gần TNUS", "Đại học Khoa học", None),
    ("Cách trường Khoa học 900m", "Đại học Khoa học", 0.9),
    ("Tìm quanh TNUE trong 3km", "Đại học Sư phạm", 3.0),
    ("gan truong su pham 1200m", "Đại học Sư phạm", 1.2),
    ("Gần SFL TNU", "Trường Ngoại ngữ", None),
    ("Cách Ngoại ngữ không quá 2 km", "Trường Ngoại ngữ", 2.0),
    ("ngoai ngu ban kinh 650m", "Trường Ngoại ngữ", 0.65),
    ("Đại học Nông Lâm trong bán kính 2,5km", "Đại học Nông Lâm", 2.5),
    ("quanh dai hoc khoa hoc 500 m", "Đại học Khoa học", 0.5),
):
    CASES.append((query, expected(nearPlace=place, maxDistanceKm=distance)))

# Combined criteria and advanced semantics (18).
for query, result in (
    ("Dưới 1tr8 cho 2 người, có wifi tại Đồng Quang", {"maxPrice":1_800_000,"soNguoi":2,"khuVuc":"Đồng Quang","tienNghi":["wifi"]}),
    ("Trên 1tr có máy lạnh khu Tân Thịnh", {"minPrice":1_000_000,"khuVuc":"Tân Thịnh","tienNghi":["điều hòa"]}),
    ("Từ 1tr đến 2tr, 3 người, gần TNUE 2km", {"minPrice":1_000_000,"maxPrice":2_000_000,"soNguoi":3,"nearPlace":"Đại học Sư phạm","maxDistanceKm":2.0}),
    ("phong 2 nguoi 1500k co wifi o Tuc Duyen", {"maxPrice":1_500_000,"soNguoi":2,"khuVuc":"Túc Duyên","tienNghi":["wifi"]}),
    ("Không quá 2 củ có bếp gần TUAF 500m", {"maxPrice":2_000_000,"tienNghi":["bếp"],"nearPlace":"Đại học Nông Lâm","maxDistanceKm":0.5}),
    ("Có wifi hoặc điều hòa", {"tienNghi":["wifi","điều hòa"],"amenityMatchMode":"any"}),
    ("Máy giặt hoặc tủ lạnh đều được", {"tienNghi":["máy giặt","tủ lạnh"],"amenityMatchMode":"any"}),
    ("Có bếp nhưng không cần tủ lạnh", {"tienNghi":["bếp"]}),
    ("Wifi là bắt buộc, máy giặt không cần", {"tienNghi":["wifi"]}),
    ("Phòng không có điều hòa", {"excludedAmenities":["điều hòa"]}),
    ("Tránh phòng có bếp", {"excludedAmenities":["bếp"]}),
    ("Có wifi nhưng không có máy lạnh", {"tienNghi":["wifi"],"excludedAmenities":["điều hòa"]}),
    ("Ở Đồng Quang gần ICTU 2km", {"khuVuc":"Đồng Quang","nearPlace":"Đại học Công nghệ Thông tin và Truyền thông","maxDistanceKm":2.0}),
    ("Tân Thịnh, 2 người, 1tr5, có wc riêng", {"maxPrice":1_500_000,"soNguoi":2,"khuVuc":"Tân Thịnh","tienNghi":["wc riêng"]}),
    ("phong Quang Trung duoi 2tr co may giat", {"maxPrice":2_000_000,"khuVuc":"Quang Trung","tienNghi":["máy giặt"]}),
    ("Gần Ngoại ngữ 800m có nóng lạnh", {"tienNghi":["nóng lạnh"],"nearPlace":"Trường Ngoại ngữ","maxDistanceKm":0.8}),
    ("Cho 4 người từ 2 triệu có ban công", {"minPrice":2_000_000,"soNguoi":4,"tienNghi":["ban công"]}),
    ("Dưới 1tr2 có chỗ để xe hoặc wifi", {"maxPrice":1_200_000,"tienNghi":["chỗ để xe","wifi"],"amenityMatchMode":"any"}),
):
    CASES.append((query, expected(**result)))

# Neutral, ambiguous and out-of-scope: no invented criteria (12).
for query in (
    "Tìm phòng giá rẻ",
    "Có chỗ nào đẹp không",
    "Mình muốn chuyển vào tháng sau",
    "Phòng sáng và yên tĩnh",
    "Cho xem các tin mới đăng",
    "Cần nói chuyện với chủ nhà",
    "Có hỗ trợ hợp đồng không",
    "Tìm nơi thuận tiện đi làm",
    "Phòng rộng cho sinh viên",
    "Tôi muốn đặt lịch xem",
    "Thời tiết Thái Nguyên hôm nay",
    "Xin chào hệ thống tìm trọ",
):
    CASES.append((query, expected()))


class ExtendedSearchTests(unittest.TestCase):
    def test_at_least_one_hundred_independent_queries(self):
        self.assertGreaterEqual(len(CASES), 100)
        self.assertEqual(len(CASES), len({query.casefold() for query, _ in CASES}))

        training_path = AI_DIR / "DATA" / "amenity_search_queries.csv"
        with training_path.open(encoding="utf-8", newline="") as source:
            training_queries = {
                normalize_text(row["query"]) for row in csv.DictReader(source)
            }
        overlap = sorted(
            query for query, _ in CASES if normalize_text(query) in training_queries
        )
        self.assertEqual([], overlap, f"Extended test leaked into training data: {overlap}")

    def test_every_complete_payload(self):
        failures = []
        for query, wanted in CASES:
            actual = parse_search(query)
            if actual != wanted:
                failures.append((query, wanted, actual))
        self.assertEqual([], failures, f"{len(failures)} strict payload mismatch(es): {failures[:8]}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
