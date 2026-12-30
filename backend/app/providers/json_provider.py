import json
from pathlib import Path
from typing import Dict, List

from app.models.schemas import Ingredient, MealCombo
from app.providers.base import BaseProvider

REGIONS_DIR = Path(__file__).resolve().parents[2] / "data" / "regions"


class RegionNotAvailable(ValueError):
    pass


def list_regions() -> List[Dict]:
    """Returns active and upcoming regions for the frontend state selector."""
    return [
        {"id": "kerala", "name": "Kerala", "status": "active"},
        {"id": "tamil_nadu", "name": "Tamil Nadu", "status": "coming_soon"},
        {"id": "karnataka", "name": "Karnataka", "status": "coming_soon"},
        {"id": "north_india", "name": "North India", "status": "coming_soon"},
    ]


class JsonProvider(BaseProvider):
    def __init__(self, region: str = "kerala"):
        # region comes from the request, so only known active ids may become a folder path.
        active_ids = {r["id"] for r in list_regions() if r["status"] == "active"}
        if region not in active_ids:
            raise RegionNotAvailable(f"Region '{region}' is not available yet.")
        self._path = REGIONS_DIR / region

    def _load(self, filename: str):
        with open(self._path / filename, "r", encoding="utf-8") as f:
            return json.load(f)

    def get_config(self) -> dict:
        return self._load("config.json")

    def get_ingredients(self) -> Dict[str, Ingredient]:
        return {row["id"]: Ingredient(**row) for row in self._load("ingredients.json")}

    def get_meals(self) -> List[MealCombo]:
        return [MealCombo(**row) for row in self._load("meals.json")]
