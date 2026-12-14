from __future__ import annotations

import json
import math
import tempfile
import unittest
from pathlib import Path

from recommendation_service import RecommendationService


class RecommendationServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temp_directory = tempfile.TemporaryDirectory()
        directory = Path(cls.temp_directory.name)
        cls.rooms_path = directory / "rooms.csv"
        cls.interactions_path = directory / "interactions.csv"
        cls.config_path = directory / "config.json"
        cls.rooms_path.write_text(
            "PhongtroId,KhuVuc,Gia,DienTich,SoNguoiToiDa,TienNghi,IsVisible\n"
            "1,A,1000000,20,2,Wifi,1\n"
            "2,A,1200000,22,2,Wifi|Bep,1\n"
            "3,B,2000000,30,3,Bep,0\n"
            "4,B,1800000,28,3,Bep,1\n"
            "5,C,800000,16,1,,1\n",
            encoding="utf-8",
        )
        cls.interactions_path.write_text(
            "UserId,PhongtroId,Views,Favorite,Booking,Rating,Score\n"
            "known-user,1,5,1,0,4,12\n"
            "known-user,3,2,0,0,3,5\n"
            "other-user,2,8,1,1,5,20\n",
            encoding="utf-8",
        )
        cls.config_path.write_text(
            json.dumps(
                {
                    "name": "B_non_negative__feature_2",
                    "view_transform": "log1p",
                    "view_weight": 1.0,
                    "favorite_weight": 3.0,
                    "booking_weight": 5.0,
                    "rating_mapping": {
                        "0": 0.0, "1": 0.0, "2": 0.0,
                        "3": 0.5, "4": 2.0, "5": 4.0,
                    },
                    "feature_weights": {
                        "khuVuc": 1.3, "tienNghi": 1.7, "gia": 1.4,
                        "dienTich": 0.8, "soNguoi": 0.8,
                    },
                }
            ),
            encoding="utf-8",
        )
        cls.service = RecommendationService(
            cls.rooms_path, cls.interactions_path, cls.config_path
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temp_directory.cleanup()

    def test_known_user_has_personalized_recommendations(self) -> None:
        response = self.service.recommend_for_user("known-user")
        self.assertTrue(response["userKnown"])
        self.assertFalse(response["coldStart"])
        self.assertEqual("content_based_optimized", response["model"])
        self.assertGreater(len(response["recommendations"]), 0)
        self.assertTrue(
            all(isinstance(item["reasons"], list) and len(item["reasons"]) <= 3
                for item in response["recommendations"])
        )
        self.assertTrue(any(item["reasons"] for item in response["recommendations"]))

    def test_unknown_user_uses_cold_start(self) -> None:
        response = self.service.recommend_for_user("unknown-user", top_n=2)
        self.assertFalse(response["userKnown"])
        self.assertTrue(response["coldStart"])
        self.assertEqual("popular_fallback", response["model"])
        self.assertEqual(2, len(response["recommendations"]))
        self.assertTrue(
            all(
                item["reasons"] == ["Phòng đang được nhiều người quan tâm"]
                for item in response["recommendations"]
            )
        )

    def test_cold_start_limits_area_concentration(self) -> None:
        response = self.service.recommend_for_user("new-user", top_n=4)
        area_by_room = {room.room_id: room.area for room in self.service.rooms}
        counts = {}
        for item in response["recommendations"]:
            area = area_by_room[item["phongtroId"]]
            counts[area] = counts.get(area, 0) + 1
        self.assertLessEqual(max(counts.values()), 2)

    def test_reasons_come_from_profile_and_room_features(self) -> None:
        response = self.service.recommend_for_user(
            "known-user", top_n=5, exclude_seen=False
        )
        room_two = next(
            item for item in response["recommendations"] if item["phongtroId"] == 2
        )
        self.assertIn("Cùng khu vực bạn thường xem", room_two["reasons"])
        self.assertTrue(any("Wifi" in reason for reason in room_two["reasons"]))

    def test_only_visible_rooms_are_returned(self) -> None:
        visible_ids = {1, 2, 4, 5}
        for user_id in ("known-user", "unknown-user"):
            response = self.service.recommend_for_user(
                user_id, top_n=50, exclude_seen=False
            )
            ids = {item["phongtroId"] for item in response["recommendations"]}
            self.assertTrue(ids.issubset(visible_ids))
            self.assertNotIn(3, ids)

    def test_top_n_is_respected(self) -> None:
        response = self.service.recommend_for_user(
            "known-user", top_n=2, exclude_seen=False
        )
        self.assertEqual(2, len(response["recommendations"]))

    def test_exclude_seen_removes_seen_room(self) -> None:
        excluded = self.service.recommend_for_user(
            "known-user", top_n=50, exclude_seen=True
        )
        included = self.service.recommend_for_user(
            "known-user", top_n=50, exclude_seen=False
        )
        self.assertNotIn(1, {item["phongtroId"] for item in excluded["recommendations"]})
        self.assertIn(1, {item["phongtroId"] for item in included["recommendations"]})

    def test_scores_are_finite(self) -> None:
        for user_id in ("known-user", "unknown-user"):
            response = self.service.recommend_for_user(user_id, top_n=4)
            self.assertTrue(
                all(math.isfinite(item["score"]) for item in response["recommendations"])
            )

    def test_results_are_deterministic(self) -> None:
        first = self.service.recommend_for_user("known-user", top_n=3)
        second = self.service.recommend_for_user("known-user", top_n=3)
        self.assertEqual(first, second)

    def test_optimized_config_and_profiles_load(self) -> None:
        self.assertEqual("B_non_negative__feature_2", self.service.config_name)
        self.assertEqual(2, self.service.user_profile_count)
        summary = self.service.get_user_profile_summary("known-user")
        self.assertFalse(summary["coldStart"])
        self.assertEqual(2, summary["interactionCount"])

    def test_invalid_top_n_is_rejected(self) -> None:
        for top_n in (0, -1, 51):
            with self.subTest(top_n=top_n), self.assertRaises(ValueError):
                self.service.recommend_for_user("known-user", top_n=top_n)

    def test_sync_user_replaces_profile_without_rebuilding_room_vectors(self) -> None:
        original_vectors = self.service.recommender.room_vectors
        self.service.sync_user(
            "sync-user",
            [
                {
                    "roomId": 4,
                    "views": 12,
                    "favorite": True,
                    "booking": False,
                    "rating": 5,
                }
            ],
        )
        summary = self.service.get_user_profile_summary("sync-user")
        self.assertFalse(summary["coldStart"])
        self.assertEqual(1, summary["interactionCount"])
        self.assertEqual("B", summary["topAreas"][0])
        self.assertIn("Bep", summary["topAmenities"])
        self.assertIs(original_vectors, self.service.recommender.room_vectors)

        self.service.sync_user("sync-user", [])
        cleared = self.service.get_user_profile_summary("sync-user")
        self.assertTrue(cleared["coldStart"])
        self.assertEqual(0, cleared["interactionCount"])

    def test_sync_user_refreshes_cold_start_popularity(self) -> None:
        service = RecommendationService(
            self.rooms_path, self.interactions_path, self.config_path
        )
        before = service.recommend_for_user("brand-new", top_n=1)
        self.assertNotEqual(4, before["recommendations"][0]["phongtroId"])
        service.sync_user(
            "strong-signal-user",
            [{"roomId": 4, "views": 1000, "favorite": True,
              "booking": True, "rating": 5}],
        )
        after = service.recommend_for_user("brand-new", top_n=1)
        self.assertEqual(4, after["recommendations"][0]["phongtroId"])

    def test_sync_catalog_rebuilds_only_when_room_signature_changes(self) -> None:
        rooms = [
            {
                "roomId": 1, "area": "A", "price": 1000000,
                "size": 20, "capacity": 2, "amenities": ["Wifi"], "isVisible": True,
            },
            {
                "roomId": 2, "area": "A", "price": 1200000,
                "size": 22, "capacity": 2, "amenities": ["Wifi", "Bep"], "isVisible": True,
            },
            {
                "roomId": 3, "area": "B", "price": 2000000,
                "size": 30, "capacity": 3, "amenities": ["Bep"], "isVisible": False,
            },
            {
                "roomId": 4, "area": "B", "price": 1800000,
                "size": 28, "capacity": 3, "amenities": ["Bep"], "isVisible": True,
            },
            {
                "roomId": 5, "area": "C", "price": 800000,
                "size": 16, "capacity": 1, "amenities": [], "isVisible": True,
            },
        ]
        self.assertFalse(self.service.sync_catalog(rooms))
        self.assertFalse(self.service.sync_catalog(list(reversed(rooms))))

        rooms[3] = {**rooms[3], "price": 1900000}
        self.assertTrue(self.service.sync_catalog(rooms))


if __name__ == "__main__":
    unittest.main()
