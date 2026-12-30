"""Diet rules, skipped foods and household scaling."""
from typing import Dict, List

from app.models.schemas import Ingredient, MealCombo, PlanRequest

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
SLOTS = ["Breakfast", "Lunch", "Dinner"]
DIET_ALLOWS = {
    "Veg": {"Veg"},
    "Egg": {"Veg", "Egg"},
    "Non-Veg": {"Veg", "Egg", "Non-Veg"},
}


def household_multiplier(adults: int, kids: int) -> float:
    return adults + 0.5 * kids


def allowed_diets(req: PlanRequest, day: str) -> set:
    """Veg-only days exclude eggs as well as fish and meat."""
    return DIET_ALLOWS["Veg" if day in req.veg_only_days else req.diet]


def without_skipped(
    meals: List[MealCombo], ingredients: Dict[str, Ingredient], skip_foods: List[str]
) -> List[MealCombo]:
    return [m for m in meals if not any(ingredients[i.ingredient_id].food_type in skip_foods for i in m.ingredients)]


def meals_for(meals: List[MealCombo], req: PlanRequest, day: str, slot: str) -> List[MealCombo]:
    diets = allowed_diets(req, day)
    return [m for m in meals if m.slot == slot and m.diet in diets]
