from collections import Counter
from datetime import datetime, timedelta, timezone
import math
from unittest.mock import MagicMock

import pytest

from bungeo_agent.seed_data import (
    VECTOR_SEARCH_INDEX_DEFINITION,
    load_seed_data,
    prepare_seed_data,
)


@pytest.mark.parametrize(
    ("venue", "alternative"), [
        ("seoul", "pizza"), ("incheon", "pizza"), ("taipei", "taro"), ("taipei_zh", "taro"),
    ],
)
def test_seed_data_has_one_recent_custard_answer_and_clear_visit_winner(
    venue, alternative,
) -> None:
    seed = load_seed_data(venue)
    stalls = {stall["_id"]: stall for stall in seed["stalls"]}
    recent = [
        visit
        for visit in seed["visits"]
        if visit["filling"] == "custard" and visit["days_ago"] <= 7
    ]
    assert len(recent) == 1
    assert recent[0]["stall_id"] == f"stall-{venue}-crispy"
    for visit in seed["visits"]:
        stall = stalls[visit["stall_id"]]
        assert visit["stall_name"] == stall["name"]
        assert visit["neighborhood"] == stall["neighborhood"]
        assert visit["filling"] in {item["filling"] for item in stall["offerings"]}
    counts = Counter(visit["stall_id"] for visit in seed["visits"])
    assert counts.most_common() == [
        (f"stall-{venue}-crispy", 3),
        (f"stall-{venue}-{alternative}", 2),
        (f"stall-{venue}-venue", 1),
    ]


@pytest.mark.parametrize(
    ("venue", "center"),
    [
        ("seoul", (127.0306229, 37.500961)),
        ("incheon", (126.6465638, 37.3887576)),
        ("taipei", (121.5367001, 25.0188448)),
        ("taipei_zh", (121.5367001, 25.0188448)),
    ],
)
def test_seeded_stalls_cover_nearby_filters_and_radius_boundary(venue, center) -> None:
    seed = load_seed_data(venue)

    distances = {}
    for stall in seed["stalls"]:
        point = stall["location"]
        assert point["type"] == "Point"
        longitude, latitude = point["coordinates"]
        lat1, lat2 = map(math.radians, [center[1], latitude])
        delta_lon = math.radians(longitude - center[0])
        distance = 6_371_000 * 2 * math.asin(math.sqrt(
            math.sin((lat2 - lat1) / 2) ** 2
            + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
        ))
        distances[stall["_id"]] = distance
        assert stall["offerings"]
        if stall["_id"].endswith("-outside"):
            assert distance > 1_500
        else:
            assert distance < 1_500
    assert min(distances, key=distances.get) == f"stall-{venue}-venue"
    near_custard = [
        stall for stall in seed["stalls"]
        if distances[stall["_id"]] < 1_500
        and any(item["filling"] == "custard" for item in stall["offerings"])
    ]
    assert {stall["_id"] for stall in near_custard} == {
        f"stall-{venue}-venue", f"stall-{venue}-crispy", f"stall-{venue}-queue",
    }


def test_seed_data_rejects_unknown_venue() -> None:
    with pytest.raises(ValueError, match="venue must be"):
        load_seed_data("../unknown")


def test_hongdoubing_seed_defaults_to_taipei_without_bite_order(monkeypatch) -> None:
    from bungeo_agent import seed_data

    client = MagicMock()
    database = client.__enter__.return_value.__getitem__.return_value
    monkeypatch.setenv("DEMO_THEME", "hongdoubing")
    monkeypatch.setenv("MONGODB_URI", "mongodb://localhost")
    monkeypatch.setattr(seed_data, "load_dotenv", lambda: None)
    monkeypatch.setattr(seed_data, "MongoClient", lambda *_args, **_kwargs: client)
    monkeypatch.setattr(seed_data, "_ensure_indexes", MagicMock())

    seed_data.seed_database()

    saved = database["profiles"].replace_one.call_args.args[1]
    assert saved["preferences"] == {
        "favorite_fillings": ["red_bean"], "preferred_texture": ["crispy"],
    }
    stall_ids = {
        call.args[0]["_id"] for call in database["stalls"].update_one.call_args_list
    }
    assert stall_ids == {stall["_id"] for stall in load_seed_data("taipei")["stalls"]}


@pytest.mark.parametrize(
    ("theme", "venue"),
    [
        ("hongdoubing", "seoul"), ("bungeoppang", "taipei"),
        ("hongdoubing", "taipei_zh"), ("hongdoubing_zh", "taipei"),
    ],
)
def test_mismatched_theme_and_venue_fail_before_database_access(
    monkeypatch, theme, venue,
) -> None:
    from bungeo_agent import seed_data

    client = MagicMock()
    monkeypatch.setenv("DEMO_THEME", theme)
    monkeypatch.setattr(seed_data, "load_dotenv", lambda: None)
    monkeypatch.setattr(seed_data, "MongoClient", client)
    with pytest.raises(ValueError, match="not supported by DEMO_THEME"):
        seed_data.seed_database(venue, reset=True)
    client.assert_not_called()


@pytest.mark.parametrize("reset", [False, True])
def test_seed_reset_only_deletes_known_demo_collections_and_preserves_indexes(
    monkeypatch, reset,
) -> None:
    from bungeo_agent import seed_data

    client = MagicMock()
    database = client.__enter__.return_value.__getitem__.return_value
    monkeypatch.setattr(seed_data, "MongoClient", lambda *_args, **_kwargs: client)
    monkeypatch.setattr(seed_data, "load_dotenv", lambda: None)
    monkeypatch.setattr(seed_data, "_ensure_indexes", MagicMock())
    monkeypatch.setenv("MONGODB_URI", "mongodb://localhost")
    monkeypatch.setenv("MONGODB_DATABASE", "demo-test")

    seed_data.seed_database("incheon", reset=reset)

    deletions = [
        call for call in database.mock_calls if call[0].endswith(".delete_many")
    ]
    assert len(deletions) == (len(seed_data.DEMO_COLLECTIONS) if reset else 0)
    if reset:
        for name in seed_data.DEMO_COLLECTIONS:
            database[name].delete_many.assert_any_call({})
        names = [call[0] for call in database.mock_calls]
        assert max(i for i, name in enumerate(names) if name.endswith(".delete_many")) < min(
            i for i, name in enumerate(names)
            if name.endswith((".update_one", ".replace_one"))
        )
    database.drop_collection.assert_not_called()
    client.drop_database.assert_not_called()
    database["stalls"].drop_search_index.assert_not_called()


def test_seed_data_uses_atlas_voyage_auto_embedding_without_client_vectors() -> None:
    seed = load_seed_data()
    now = datetime(2026, 11, 20, tzinfo=timezone.utc)

    prepared = prepare_seed_data(seed, now)

    assert prepared["stalls"][0]["is_demo"] is True
    assert "search_text" in prepared["stalls"][0]
    assert "embedding" not in prepared["stalls"][0]
    assert prepared["visits"][0]["visited_at"] == now - timedelta(days=3)
    assert seed["visits"][0]["days_ago"] == 3
    assert VECTOR_SEARCH_INDEX_DEFINITION["fields"][0] == {
        "type": "autoEmbed",
        "path": "search_text",
        "model": "voyage-4",
        "modality": "text",
    }


def test_seed_index_rejects_existing_index_with_incompatible_definition() -> None:
    from bungeo_agent.seed_data import _ensure_search_index

    class ExistingIndexCollection:
        def list_search_indexes(self):
            return [
                {
                    "name": "stalls_vector_index",
                    "type": "vectorSearch",
                    "latestDefinition": {
                        "fields": [
                            {
                                "type": "vector",
                                "path": "embedding",
                                "numDimensions": 768,
                                "similarity": "cosine",
                            }
                        ]
                    },
                }
            ]

        def create_search_index(self, model):
            pytest.fail("Must not create a conflicting index silently.")

    with pytest.raises(RuntimeError, match="Voyage autoEmbed"):
        _ensure_search_index(
            ExistingIndexCollection(),
            "stalls_vector_index",
            "vectorSearch",
            VECTOR_SEARCH_INDEX_DEFINITION,
        )

