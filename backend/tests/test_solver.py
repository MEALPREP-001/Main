from collections import Counter

import pytest

from app.engine.filters import DAYS, SLOTS
from app.engine.solver import (
    BoostOverBudget, BudgetTooLow, NoSwapAvailable, budget_range, generate_plan, set_boosts, swap_meal,
)
from app.models.schemas import BoostRef, BoostRequest, MealRef, PlanRequest, SwapRequest
from app.providers.json_provider import JsonProvider

KERALA = JsonProvider("kerala")
INGREDIENTS = KERALA.get_ingredients()


def plan(**kwargs):
    kwargs.setdefault("weekly_budget_inr", 6000)
    req = PlanRequest(**kwargs)
    return req, generate_plan(req, KERALA)


def refs(result):
    return [MealRef(day=p.day, slot=p.slot, meal_id=p.meal.id) for p in result.days]


def minimum(**kwargs):
    with pytest.raises(BudgetTooLow) as e:
        plan(**{**kwargs, "weekly_budget_inr": 1})
    return e.value.minimum_budget_inr


def check(req, result):
    """Rules every plan must satisfy, recomputed from raw data rather than engine helpers."""
    assert [(p.day, p.slot) for p in result.days] == [(d, s) for d in DAYS for s in SLOTS if s in req.meals]
    allowed = {"Veg": {"Veg"}, "Egg": {"Veg", "Egg"}, "Non-Veg": {"Veg", "Egg", "Non-Veg"}}
    for p in result.days:
        assert p.meal.diet in allowed["Veg" if p.day in req.veg_only_days else req.diet]
        assert p.plate_split.carbs_pct + p.plate_split.protein_pct + p.plate_split.fiber_pct == 100
    assert max(Counter(p.meal.id for p in result.days).values()) <= 2

    need = Counter()
    for p in result.days:
        for i in p.meal.ingredients:
            assert INGREDIENTS[i.ingredient_id].food_type not in req.skip_foods
            need[i.ingredient_id] += i.qty_per_adult * (req.adults + 0.5 * req.kids)
    hidden = {i for i in need if INGREDIENTS[i].is_basic_staple} | set(req.pantry_items)
    bought = {g.ingredient_id: g for g in result.grocery_list}
    assert set(bought) == set(need) - hidden
    for ing_id, g in bought.items():
        pack = INGREDIENTS[ing_id].pack_size
        assert g.total_qty % pack == 0
        assert need[ing_id] - 1e-6 <= g.total_qty < need[ing_id] + pack
    total = sum(g.total_qty * INGREDIENTS[i].price_per_unit_inr for i, g in bought.items())
    assert result.total_cost_inr == pytest.approx(total, abs=0.01)
    assert result.total_cost_inr <= req.weekly_budget_inr


@pytest.mark.parametrize("diet", ["Veg", "Egg", "Non-Veg"])
@pytest.mark.parametrize("home", [(1, 0), (2, 1), (4, 3)])
def test_rules_hold_from_minimum_budget_upwards(diet, home):
    base = dict(adults=home[0], kids=home[1], diet=diet, veg_only_days=["Tuesday", "Friday"])
    low = minimum(**base)
    for factor in (1, 1.15, 2):
        check(*plan(**base, weekly_budget_inr=low * factor))
    with pytest.raises(BudgetTooLow):
        plan(**base, weekly_budget_inr=low - 1)


def test_every_day_veg_only():
    check(*plan(veg_only_days=DAYS))


def test_same_request_gives_same_plan():
    assert plan()[1] == plan()[1]


def test_bigger_budget_never_lowers_protein():
    low = minimum()
    values = [plan(weekly_budget_inr=low * f)[1].avg_daily_protein_g for f in (1, 1.5, 3)]
    assert values == sorted(values)


def test_batches_are_cooked_then_carried_over():
    _, result = plan()
    roles = {(p.day, p.slot): p for p in result.days if p.meal.prep_batch == 2}
    assert roles
    for (day, slot), p in roles.items():
        step = 1 if p.batch_role == "cook" else -1
        partner = roles[(DAYS[DAYS.index(day) + step], slot)]
        assert partner.meal.id == p.meal.id
        assert {p.batch_role, partner.batch_role} == {"cook", "carryover"}


def test_pantry_items_are_free_and_hidden():
    req, result = plan(pantry_items=["matta_rice", "coconut"])
    check(req, result)
    assert "Matta Rice" not in result.whatsapp_text
    assert minimum(pantry_items=["matta_rice", "coconut"]) < minimum()


def test_unknown_pantry_item_is_rejected():
    with pytest.raises(ValueError):
        plan(pantry_items=["dragonfruit"])


def test_protein_tips_respect_veg_only_days():
    _, result = plan(diet="Egg", veg_only_days=["Tuesday"])
    tips = {p.day: [] for p in result.days}
    for p in result.days:
        tips[p.day].append(p.meal.protein_upgrade_tip or "")
    assert not any("egg" in t for t in tips["Tuesday"])


@pytest.mark.parametrize("headroom", [1, 1.3])
def test_swap_changes_only_one_slot_and_keeps_budget(headroom):
    base = dict(adults=2, kids=1, veg_only_days=["Tuesday"])
    req, before = plan(**base, weekly_budget_inr=minimum(**base) * headroom)
    swapped = 0
    for target in before.days:
        body = SwapRequest(plan_request=req, current_plan=refs(before), day=target.day, slot=target.slot)
        try:
            after = swap_meal(body, KERALA)
        except NoSwapAvailable:
            continue
        swapped += 1
        check(req, after)
        changed = [(b.day, b.slot) for b, a in zip(before.days, after.days) if a.meal.id != b.meal.id]
        assert changed == [(target.day, target.slot)]
    if headroom > 1:
        assert swapped == 21


def test_rejected_dishes_are_not_offered_again():
    req, current = plan()
    seen = [current.days[1].meal.id]
    with pytest.raises(NoSwapAvailable):
        for _ in range(30):
            current = swap_meal(SwapRequest(
                plan_request=req, current_plan=refs(current), day="Monday", slot="Lunch", exclude_meal_ids=seen,
            ), KERALA)
            assert current.days[1].meal.id not in seen
            seen.append(current.days[1].meal.id)
    assert len(seen) > 2


def test_swap_rejects_a_plan_that_breaks_the_rules():
    _, result = plan()
    veg = PlanRequest(diet="Veg", weekly_budget_inr=6000)
    with pytest.raises(ValueError):
        swap_meal(SwapRequest(plan_request=veg, current_plan=refs(result), day="Monday", slot="Lunch"), KERALA)
    doubled = refs(result)[:-1] + refs(result)[:1]
    with pytest.raises(ValueError):
        swap_meal(SwapRequest(plan_request=PlanRequest(), current_plan=doubled, day="Monday", slot="Lunch"), KERALA)


@pytest.mark.parametrize("focus", ["Balanced", "High-Protein", "Lighter-Rice"])
@pytest.mark.parametrize("diet", ["Veg", "Egg", "Non-Veg"])
def test_strictest_food_rules_still_give_a_week(diet, focus):
    check(*plan(diet=diet, plate_focus=focus, veg_only_days=["Tuesday", "Friday"],
                skip_foods=["Fish", "Chicken", "Beef", "Pork", "Dairy"]))


@pytest.mark.parametrize("meals", [["Lunch"], ["Dinner", "Breakfast"]])
def test_plans_only_the_chosen_meals(meals):
    req, result = plan(meals=meals)
    check(req, result)
    assert result.protein_target_g < plan()[1].protein_target_g
    target = result.days[0]
    check(req, swap_meal(SwapRequest(
        plan_request=req, current_plan=refs(result), day=target.day, slot=target.slot), KERALA))
    missing = next(s for s in SLOTS if s not in meals)
    with pytest.raises(ValueError):
        swap_meal(SwapRequest(plan_request=req, current_plan=refs(result), day="Monday", slot=missing), KERALA)


def test_plate_focus_changes_the_food():
    base, high, light = (plan(plate_focus=f)[1] for f in ("Balanced", "High-Protein", "Lighter-Rice"))
    assert high.avg_daily_protein_g >= 80 > base.avg_daily_protein_g
    carbs = [sum(d.carbs_g for d in r.daily_summary) for r in (light, base)]
    assert carbs[0] < 0.85 * carbs[1]


@pytest.mark.parametrize("kwargs", [dict(adults=1), dict(adults=2, kids=2, diet="Veg"), dict(meals=["Lunch"])])
def test_budget_range_matches_what_the_planner_can_do(kwargs):
    limits = budget_range(PlanRequest(**kwargs), KERALA)
    assert limits.min_inr <= limits.comfortable_inr < limits.max_inr
    check(*plan(**kwargs, weekly_budget_inr=limits.min_inr))
    at_comfortable = plan(**kwargs, weekly_budget_inr=limits.comfortable_inr)[1]
    assert at_comfortable.total_cost_inr == plan(**kwargs, weekly_budget_inr=limits.max_inr)[1].total_cost_inr


def test_boost_adds_exactly_what_it_promised_and_survives_a_swap():
    req, before = plan(diet="Egg")
    day = next(d for d in before.daily_summary if d.suggested_boost)
    offer = day.suggested_boost
    boosts = [BoostRef(day=day.day, ingredient_id=offer.ingredient_id)]
    after = set_boosts(BoostRequest(plan_request=req, current_plan=refs(before), boosts=boosts), KERALA)
    changed = next(d for d in after.daily_summary if d.day == day.day)
    assert after.total_cost_inr - before.total_cost_inr == pytest.approx(offer.added_cost_inr)
    assert changed.protein_g == offer.day_total_g == day.protein_g + offer.protein_g
    assert changed.added_boost and not changed.suggested_boost

    swapped = swap_meal(SwapRequest(
        plan_request=req, current_plan=refs(after), boosts=boosts, day=day.day, slot="Lunch"), KERALA)
    assert next(d for d in swapped.daily_summary if d.day == day.day).added_boost
    assert set_boosts(BoostRequest(plan_request=req, current_plan=refs(before)), KERALA) == before


def test_boost_respects_budget_and_food_rules():
    req, result = plan(diet="Egg", veg_only_days=["Tuesday"])
    egg = [BoostRef(day="Tuesday", ingredient_id="egg")]
    with pytest.raises(ValueError):
        set_boosts(BoostRequest(plan_request=req, current_plan=refs(result), boosts=egg), KERALA)
    tight = req.model_copy(update={"weekly_budget_inr": result.total_cost_inr})
    eggs = [BoostRef(day=d, ingredient_id="egg") for d in DAYS if d != "Tuesday"]
    with pytest.raises(BoostOverBudget):
        set_boosts(BoostRequest(plan_request=tight, current_plan=refs(result), boosts=eggs), KERALA)


def test_whatsapp_text_layout():
    _, result = plan()
    lines = result.whatsapp_text.split("\n")
    assert lines[0] == f"🛒 Weekly Kerala Grocery List (Est. ₹{result.total_cost_inr:,.0f})"
    assert [x for x in lines if x.endswith(":")] == ["🥬 Veggies:", "🐟 Fish/Meat/Eggs:", "🌾 Provisions & Dairy:"]
    assert sum(x.startswith("- ") for x in lines) == len(result.grocery_list)
