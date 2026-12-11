from bungeo_agent.seed_data import load_seed_data
from bungeo_agent.themes import THEMES


def test_zh_theme_normalizes_chinese_and_canonical_fillings() -> None:
    theme = THEMES["hongdoubing_zh"]
    assert theme.normalize_filling("芋頭") == "taro"
    assert theme.normalize_filling("芋頭紅豆餅") == "taro"
    assert theme.normalize_filling("卡士達口味") == "custard"
    assert theme.normalize_filling("紅豆") == "red_bean"
    assert theme.normalize_filling("red_bean") == "red_bean"
    assert theme.normalize_filling("Custard") == "custard"


def test_zh_theme_uses_taiwan_geocoding_and_chinese_venue() -> None:
    theme = THEMES["hongdoubing_zh"]
    assert (theme.geocoding_language, theme.geocoding_region) == ("zh-TW", "tw")
    assert theme.venues == ("taipei_zh",)
    assert not theme.supports_bite_order


def test_zh_seed_mirrors_english_taipei_seed() -> None:
    english = load_seed_data("taipei")
    chinese = load_seed_data("taipei_zh")
    for collection in ("stalls", "visits", "profiles"):
        assert len(chinese[collection]) == len(english[collection])
    for en, zh in zip(english["stalls"], chinese["stalls"]):
        assert zh["location"] == en["location"]
        assert [o["filling"] for o in zh["offerings"]] == [o["filling"] for o in en["offerings"]]
        assert zh["texture"] == en["texture"]
    for en, zh in zip(english["visits"], chinese["visits"]):
        assert (zh["days_ago"], zh["filling"], zh["rating"]) == (
            en["days_ago"], en["filling"], en["rating"],
        )
    assert chinese["profiles"] == english["profiles"]
    labels = {o["label"] for s in chinese["stalls"] for o in s["offerings"]}
    assert labels == {"卡士達", "紅豆", "芋頭"}
