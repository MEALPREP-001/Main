"""Plate-focus portions, plate split and protein-upgrade tips."""
from typing import Dict, List, Optional

from app.models.schemas import Ingredient, MealCombo, PlateSplit

CARB_HEAVY_PROTEIN_SHARE = 0.17  # tip shown when protein is under this share of the plate


def apply_portion_scale(
    meal: MealCombo, ingredients: Dict[str, Ingredient], scale: Dict[str, float]
) -> MealCombo:
    """Resizes portions by ingredient role (e.g. less grain) and recalculates the nutrition."""
    if not scale:
        return meal
    items = [
        i.model_copy(update={"qty_per_adult": round(i.qty_per_adult * scale.get(ingredients[i.ingredient_id].role, 1), 3)})
        for i in meal.ingredients
    ]
    totals = {
        field: round(sum(i.qty_per_adult * getattr(ingredients[i.ingredient_id], field) for i in items))
        for field in ("protein_g", "carbs_g", "fiber_g")
    }
    return meal.model_copy(update={"ingredients": items, **totals})


def plate_split(carbs_g: float, protein_g: float, fiber_g: float) -> PlateSplit:
    grams = [carbs_g, protein_g, fiber_g]
    total = sum(grams) or 1
    exact = [100 * g / total for g in grams]
    pcts = [int(x) for x in exact]
    # Hand leftover points to the largest remainders so the bar always fills to 100.
    order = sorted(range(3), key=lambda i: pcts[i] - exact[i])
    for i in order[: 100 - sum(pcts)]:
        pcts[i] += 1
    return PlateSplit(carbs_pct=pcts[0], protein_pct=pcts[1], fiber_pct=pcts[2])


def allowed_upgrades(
    upgrades: List[dict], diets: set, skip_foods: List[str], ingredients: Dict[str, Ingredient]
) -> List[dict]:
    return [
        u for u in upgrades
        if u["diet"] in diets and ingredients[u["ingredient_id"]].food_type not in skip_foods
    ]


def upgrade_protein(upgrade: dict, ingredients: Dict[str, Ingredient]) -> int:
    return round(upgrade["qty"] * ingredients[upgrade["ingredient_id"]].protein_g)


def protein_tip(
    meal: MealCombo, upgrades: List[dict], ingredients: Dict[str, Ingredient]
) -> Optional[str]:
    """Cheapest protein add-on for a carb-heavy meal, priced from the region's data."""
    total = meal.carbs_g + meal.protein_g + meal.fiber_g
    if not total or meal.protein_g / total >= CARB_HEAVY_PROTEIN_SHARE:
        return None
    used = {i.ingredient_id for i in meal.ingredients}
    options = [
        (u["qty"] * ingredients[u["ingredient_id"]].price_per_unit_inr, u)
        for u in upgrades
        if u["ingredient_id"] not in used
    ]
    if not options:
        return None
    cost, best = min(options, key=lambda o: o[0] / upgrade_protein(o[1], ingredients))
    return f"+₹{cost:.0f} per person: {best['label']} (+{upgrade_protein(best, ingredients)} g protein)"
