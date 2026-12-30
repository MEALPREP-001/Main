"""Turns planned meals into a priced shopping list."""
import math
from typing import Dict, Iterable, List, Set

from app.models.schemas import GroceryItem, Ingredient, MealCombo, MealIngredient

VEG_GROUP = "Veggies & Fresh Produce"
MEAT_GROUP = "Fish, Meat & Eggs"
PROVISIONS_GROUP = "Provisions & Dairy"
GROUP_HEADINGS = {  # in shopping order, with the short WhatsApp heading
    VEG_GROUP: "🥬 Veggies",
    MEAT_GROUP: "🐟 Fish/Meat/Eggs",
    PROVISIONS_GROUP: "🌾 Provisions & Dairy",
}


def group_for(ing: Ingredient) -> str:
    if ing.category == "Veggies":
        return VEG_GROUP
    if ing.category == "Fish/Meat" or ing.food_type == "Egg":
        return MEAT_GROUP
    return PROVISIONS_GROUP


def packs_needed(qty: float, pack_size: float) -> int:
    return math.ceil(qty / pack_size - 1e-9)


def owned_ids(config: dict, ingredients: Dict[str, Ingredient], pantry: Iterable[str]) -> Set[str]:
    """Ingredients that are never charged or listed: masala-dabba basics and the user's pantry."""
    basics = {i.id for i in ingredients.values() if i.is_basic_staple}
    return basics | set(config["default_pantry_staples"]) | set(pantry)


def portion_cost(meal: MealCombo, ingredients: Dict[str, Ingredient], owned: Set[str], multiplier: float) -> float:
    return sum(
        i.qty_per_adult * multiplier * ingredients[i.ingredient_id].price_per_unit_inr
        for i in meal.ingredients
        if i.ingredient_id not in owned
    )


def format_qty(qty: float, unit: str) -> str:
    if unit == "pcs":
        return f"{qty:g} pc" if qty == 1 else f"{qty:g} pcs"
    if qty >= 1000:
        return f"{qty / 1000:g}{'kg' if unit == 'g' else 'L'}"
    return f"{qty:g}{unit}"


def build_grocery_list(
    portions: Iterable[List[MealIngredient]], ingredients: Dict[str, Ingredient], owned: Set[str], multiplier: float
) -> List[GroceryItem]:
    needed: Dict[str, float] = {}
    for portion in portions:
        for item in portion:
            if item.ingredient_id not in owned:
                needed[item.ingredient_id] = needed.get(item.ingredient_id, 0) + item.qty_per_adult * multiplier

    items = []
    for ing_id, qty in needed.items():
        ing = ingredients[ing_id]
        buy = packs_needed(qty, ing.pack_size) * ing.pack_size
        items.append(
            GroceryItem(
                ingredient_id=ing_id,
                name=ing.name,
                category=ing.category,
                group=group_for(ing),
                total_qty=buy,
                needed_qty=round(qty, 2),
                unit=ing.unit,
                display_qty=format_qty(buy, ing.unit),
                estimated_cost_inr=round(buy * ing.price_per_unit_inr, 2),
            )
        )
    order = list(GROUP_HEADINGS)
    return sorted(items, key=lambda i: (order.index(i.group), i.name))


def cart_total(items: Iterable[GroceryItem]) -> float:
    return round(sum(i.estimated_cost_inr for i in items), 2)


def whatsapp_text(items: List[GroceryItem], region_name: str) -> str:
    lines = [f"🛒 Weekly {region_name} Grocery List (Est. ₹{cart_total(items):,.0f})"]
    for group, heading in GROUP_HEADINGS.items():
        rows = [i for i in items if i.group == group]
        if rows:
            lines += ["", f"{heading}:"]
            lines += [f"- {i.name}: {i.display_qty}" for i in rows]
    return "\n".join(lines)
