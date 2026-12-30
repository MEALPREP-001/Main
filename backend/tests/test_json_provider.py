import pytest

from app.providers.json_provider import JsonProvider, list_regions

ACTIVE = [r["id"] for r in list_regions() if r["status"] == "active"]


@pytest.mark.parametrize("region", ACTIVE)
def test_active_region_pack_is_consistent(region):
    provider = JsonProvider(region)
    config, ingredients, meals = provider.get_config(), provider.get_ingredients(), provider.get_meals()
    assert config["region_id"] == region
    assert set(config["default_pantry_staples"]) <= set(ingredients)
    assert {u["ingredient_id"] for u in config["protein_upgrades"]} <= set(ingredients)
    assert len({m.id for m in meals}) == len(meals)
    assert {p["id"] for p in config["pantry_picks"]} <= set(ingredients)
    for meal in meals:
        for item in meal.ingredients:
            assert item.ingredient_id in ingredients, f"{meal.id}: {item.ingredient_id}"
            food = ingredients[item.ingredient_id].food_type
            if food in {"Fish", "Chicken", "Beef", "Pork"}:
                assert meal.diet == "Non-Veg", meal.id
            if food == "Egg":
                assert meal.diet != "Veg", meal.id
        for field in ("protein_g", "carbs_g", "fiber_g"):
            total = sum(i.qty_per_adult * getattr(ingredients[i.ingredient_id], field) for i in meal.ingredients)
            assert abs(total - getattr(meal, field)) <= 0.51, f"{meal.id}: {field}"


@pytest.mark.parametrize("region", ["tamil_nadu", "unknown", "", ".", "..", "..\\regions\\kerala"])
def test_unavailable_region_is_rejected(region):
    with pytest.raises(ValueError):
        JsonProvider(region)
