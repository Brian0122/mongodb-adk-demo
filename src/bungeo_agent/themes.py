from dataclasses import dataclass
import os


@dataclass(frozen=True)
class DemoTheme:
    name: str
    assistant_name: str
    food_name: str
    response_language: str
    filling_labels: dict[str, str]
    filling_aliases: dict[str, str]
    filling_suffixes: tuple[str, ...]
    geocoding_language: str
    geocoding_region: str
    venues: tuple[str, ...]
    supports_bite_order: bool = False

    @property
    def preference_categories(self) -> set[str]:
        categories = {"favorite_fillings", "preferred_texture"}
        if self.supports_bite_order:
            categories.add("bite_order")
        return categories

    def normalize_filling(self, value: str) -> str:
        def compact(text: str) -> str:
            return "".join(text.strip().casefold().split()).replace("_", "")

        normalized = compact(value)
        for suffix in self.filling_suffixes:
            if normalized.endswith(suffix):
                normalized = normalized.removesuffix(suffix)
                break
        aliases = {
            **{compact(key): key for key in self.filling_labels},
            **{compact(label): key for key, label in self.filling_labels.items()},
            **{compact(alias): key for alias, key in self.filling_aliases.items()},
        }
        if normalized not in aliases:
            raise ValueError(
                f"Unsupported filling: {value}. "
                f"Use one of {sorted(self.filling_labels)}."
            )
        return aliases[normalized]


THEMES = {
    "bungeoppang": DemoTheme(
        name="bungeoppang",
        assistant_name="붕어봇",
        food_name="bungeoppang",
        response_language="Korean",
        filling_labels={
            "custard": "슈크림", "red_bean": "팥", "pizza": "피자", "kimchi": "김치",
        },
        filling_aliases={"custardcream": "custard", "커스터드": "custard"},
        filling_suffixes=("붕어빵",),
        geocoding_language="ko",
        geocoding_region="kr",
        venues=("seoul", "incheon"),
        supports_bite_order=True,
    ),
    "hongdoubing": DemoTheme(
        name="hongdoubing",
        assistant_name="Wheel Cake Guide",
        food_name="hongdoubing (Taiwanese wheel cakes)",
        response_language="English",
        filling_labels={"custard": "Custard", "red_bean": "Red bean", "taro": "Taro"},
        filling_aliases={"custardcream": "custard"},
        filling_suffixes=("hongdoubing", "wheelcakes", "wheelcake"),
        geocoding_language="en",
        geocoding_region="tw",
        venues=("taipei",),
    ),
    "hongdoubing_zh": DemoTheme(
        name="hongdoubing_zh",
        assistant_name="紅豆餅小幫手",
        food_name="紅豆餅 (Taiwanese wheel cakes, also called 車輪餅)",
        response_language="Traditional Chinese as used in Taiwan (zh-TW), never Simplified Chinese",
        filling_labels={"custard": "卡士達", "red_bean": "紅豆", "taro": "芋頭"},
        filling_aliases={
            "custardcream": "custard", "奶油": "custard", "克林姆": "custard",
            "紅豆泥": "red_bean", "芋泥": "taro",
        },
        filling_suffixes=(
            "紅豆餅", "車輪餅", "今川燒", "口味", "hongdoubing", "wheelcakes", "wheelcake",
        ),
        geocoding_language="zh-TW",
        geocoding_region="tw",
        venues=("taipei_zh",),
    ),
}


def get_theme() -> DemoTheme:
    name = os.getenv("DEMO_THEME", "bungeoppang")
    if name not in THEMES:
        raise ValueError(f"DEMO_THEME must be one of {sorted(THEMES)}; got {name!r}.")
    return THEMES[name]
