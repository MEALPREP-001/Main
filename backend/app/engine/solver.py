"""Deterministic 7-day planner. The cart never costs more than the weekly budget.

generate_plan runs a beam search over the week's slots several times, each time weighing
cost against meal quality more heavily, then keeps the best-scoring week that fits.
The searches don't depend on the budget, so the cheapest week found is also the
minimum budget we can promise to satisfy.
"""
import math
from typing import Dict, List, Optional, Tuple

from app.engine.filters import (
    DAYS, SLOTS, allowed_diets, household_multiplier, meals_for, without_skipped,
)
from app.engine.grocery import (
    build_grocery_list, cart_total, owned_ids, packs_needed, portion_cost, whatsapp_text,
)
from app.engine.nutrients import (
    allowed_upgrades, apply_portion_scale, plate_split, protein_tip, upgrade_protein,
)
from app.engine.scorer import score_addition
from app.models.schemas import (
    BoostRef, BoostRequest, BudgetRange, DaySummary, MealCombo, MealIngredient, PlannedMeal, PlanRequest,
    ProteinBoost, SwapRequest, WeeklyPlanResponse,
)
from app.providers.base import BaseProvider

BEAM_WIDTH = 30
COST_WEIGHTS = (0.002, 0.01, 0.02, 0.04, 0.08, 0.2, 1.0, 100.0)  # points per rupee per adult portion
MAX_USES = 2  # per meal per week
CARB_HEAVY_MEAL = 0.1  # protein share of the plate below which a boost is worth suggesting
BUDGET_STEP = 50


class BudgetTooLow(Exception):
    def __init__(self, minimum_budget_inr: int, meal_count: int):
        self.minimum_budget_inr = minimum_budget_inr
        super().__init__(f"This budget is too low for {meal_count} meals. The cheapest plan needs ₹{minimum_budget_inr:,}.")


class NoSwapAvailable(Exception):
    pass


class BoostOverBudget(Exception):
    pass


class _Context:
    """Region data plus the per-household values every step needs."""

    def __init__(self, req: PlanRequest, provider: BaseProvider):
        self.req = req
        self.config = provider.get_config()
        self.ingredients = provider.get_ingredients()
        unknown = set(req.pantry_items) - set(self.ingredients)
        if unknown:
            raise ValueError(f"Unknown pantry items: {', '.join(sorted(unknown))}")
        self.multiplier = household_multiplier(req.adults, req.kids)
        self.owned = owned_ids(self.config, self.ingredients, req.pantry_items)
        focus = self.config["plate_focus"][req.plate_focus]
        self.meals = [
            apply_portion_scale(m, self.ingredients, focus["portion_scale"])
            for m in without_skipped(provider.get_meals(), self.ingredients, req.skip_foods)
        ]
        self.slots = [s for s in SLOTS if s in req.meals]
        # Slot by slot, so the two days of a batch are neighbours.
        self.positions = [(day, slot) for slot in self.slots for day in DAYS]
        # Someone planning only lunch shouldn't be judged against a full day's protein.
        share = sum(self.config["meal_protein_share"][s] for s in self.slots)
        self.daily_protein = round(focus["protein_target_g"] * share)
        self.protein_range = [round(g * share) for g in focus["protein_range_g"]]
        self.weekly_protein = self.daily_protein * len(DAYS)
        self.upgrades = {u["ingredient_id"]: u for u in self.config["protein_upgrades"]}

    def upgrades_for(self, day: str) -> List[dict]:
        return allowed_upgrades(
            self.config["protein_upgrades"], allowed_diets(self.req, day), self.req.skip_foods, self.ingredients
        )

    def cart(self, meals: List[MealCombo], boosts: Optional[Dict[str, str]] = None):
        portions = [m.ingredients for m in meals]
        for ing_id in (boosts or {}).values():
            portions.append([MealIngredient(ingredient_id=ing_id, qty_per_adult=self.upgrades[ing_id]["qty"])])
        return build_grocery_list(portions, self.ingredients, self.owned, self.multiplier)


def generate_plan(req: PlanRequest, provider: BaseProvider) -> WeeklyPlanResponse:
    ctx = _Context(req, provider)
    weeks = _candidate_weeks(ctx)
    affordable = [w for w in weeks if round(w[1], 2) <= req.weekly_budget_inr]
    if not affordable:
        raise BudgetTooLow(math.ceil(round(min(w[1] for w in weeks), 2)), len(ctx.positions))
    return _build_response(ctx, dict(zip(ctx.positions, _best(affordable)[2])), {})


def budget_range(req: PlanRequest, provider: BaseProvider) -> BudgetRange:
    """Slider limits: the cheapest week, and the week we'd pick if money were no object."""
    weeks = _candidate_weeks(_Context(req, provider))

    def round_up(cost: float) -> int:
        return math.ceil(round(cost, 2) / BUDGET_STEP) * BUDGET_STEP

    comfortable = round_up(_best(weeks)[1])
    return BudgetRange(
        min_inr=round_up(min(w[1] for w in weeks)),
        comfortable_inr=comfortable,
        max_inr=round_up(comfortable * 1.5),
        step_inr=BUDGET_STEP,
    )


def _best(weeks: list) -> tuple:
    return max(weeks, key=lambda w: (round(w[0], 6), -round(w[1], 2)))


def _candidate_weeks(ctx: _Context) -> List[Tuple[float, float, tuple]]:
    options = [meals_for(ctx.meals, ctx.req, day, slot) for day, slot in ctx.positions]
    weeks = [week for weight in COST_WEIGHTS for week in _search(ctx, options, weight)]
    if not weeks:
        raise ValueError("There aren't enough dishes for these food rules. Allow one more food and try again.")
    return weeks


def _search(ctx: _Context, options: List[List[MealCombo]], cost_weight: float) -> List[Tuple[float, float, tuple]]:
    """Returns finished weeks as (score, cart cost, meals)."""
    weight = cost_weight / ctx.multiplier
    ing = ctx.ingredients
    items = {
        m.id: [
            (i.ingredient_id, i.qty_per_adult * ctx.multiplier, ing[i.ingredient_id].pack_size,
             ing[i.ingredient_id].pack_size * ing[i.ingredient_id].price_per_unit_inr,
             ing[i.ingredient_id].is_perishable)
            for i in m.ingredients if i.ingredient_id not in ctx.owned
        ]
        for m in ctx.meals
    }
    total = len(ctx.positions)
    # beams[p] holds partial weeks with exactly p slots filled: (rank, score, cost, protein, qtys, meals)
    beams: List[list] = [[] for _ in range(total + 1)]
    beams[0] = [(0.0, 0.0, 0.0, 0.0, {}, ())]

    for pos in range(total):
        for _, score, cost, protein, qtys, chosen in _prune(beams[pos]):
            for meal in options[pos]:
                uses = sum(1 for m in chosen if m.id == meal.id)
                span = meal.prep_batch
                if span > 1:
                    # A batch is cooked once and eaten on consecutive days of the same slot.
                    if uses or pos % len(DAYS) + span > len(DAYS) or any(
                        meal not in options[pos + k] for k in range(1, span)
                    ):
                        continue
                elif uses >= MAX_USES or (pos % len(DAYS) and chosen[-1].id == meal.id):
                    continue

                new_qtys, added_cost, shared = dict(qtys), 0.0, 0
                for ing_id, qty, pack, pack_price, perishable in items[meal.id]:
                    have = qtys.get(ing_id, 0.0)
                    new_qtys[ing_id] = have + qty * span
                    added_cost += (packs_needed(have + qty * span, pack) - packs_needed(have, pack)) * pack_price
                    shared += perishable and have > 0
                new_score = score + score_addition(
                    meal.protein_g * span, protein, ctx.weekly_protein, shared,
                    meal.has_veggie, is_repeat=uses > 0, is_batch=span > 1,
                )
                new_cost = cost + added_cost
                beams[pos + span].append((
                    new_score - weight * new_cost, new_score, new_cost,
                    protein + meal.protein_g * span, new_qtys, chosen + (meal,) * span,
                ))
    return [(s, c, chosen) for _, s, c, _, _, chosen in _prune(beams[total])]


def _prune(beam: list) -> list:
    """Keeps the best partial weeks, treating reorderings of the same meals as one."""
    kept, seen = [], set()
    for state in sorted(beam, key=lambda s: -s[0]):
        chosen = state[5]
        key = (tuple(sorted(m.id for m in chosen)), chosen[-1].id if chosen else None)
        if key not in seen:
            seen.add(key)
            kept.append(state)
            if len(kept) == BEAM_WIDTH:
                break
    return kept


def swap_meal(swap: SwapRequest, provider: BaseProvider) -> WeeklyPlanResponse:
    """Replaces one slot with the best alternative that keeps the cart within budget."""
    ctx = _Context(swap.plan_request, provider)
    week = _read_week(ctx, swap)
    boosts = _read_boosts(ctx, swap.boosts)
    target = (swap.day, swap.slot)
    if target not in week:
        raise ValueError(f"{swap.slot} isn't part of this plan.")
    current = week.pop(target)
    rest = list(week.values())
    in_cart = {i.ingredient_id for m in rest for i in m.ingredients} - ctx.owned
    protein = sum(m.protein_g for m in rest)
    day_index = DAYS.index(swap.day)
    neighbours = {
        week[(DAYS[d], swap.slot)].id for d in (day_index - 1, day_index + 1) if 0 <= d < len(DAYS)
    }

    ranked = []
    for meal in meals_for(ctx.meals, ctx.req, swap.day, swap.slot):
        uses = sum(1 for m in rest if m.id == meal.id)
        # Next to itself is only fine for a batch meal; a batch meal alone would waste its batch.
        fits_neighbours = (meal.id in neighbours) == (meal.prep_batch > 1)
        if meal.id == current.id or meal.id in swap.exclude_meal_ids or uses >= MAX_USES or not fits_neighbours:
            continue
        cost = cart_total(ctx.cart(rest + [meal], boosts))
        if cost > ctx.req.weekly_budget_inr:
            continue
        shared = sum(
            1 for i in meal.ingredients
            if i.ingredient_id in in_cart and ctx.ingredients[i.ingredient_id].is_perishable
        )
        score = score_addition(
            meal.protein_g, protein, ctx.weekly_protein, shared, meal.has_veggie,
            is_repeat=uses > 0 and meal.prep_batch == 1, is_batch=meal.prep_batch > 1,
        )
        ranked.append((-score, cost, meal.id, meal))
    if not ranked:
        raise NoSwapAvailable("No other dish fits your budget and diet for this meal.")
    week[target] = min(ranked)[3]
    return _build_response(ctx, week, boosts)


def set_boosts(body: BoostRequest, provider: BaseProvider) -> WeeklyPlanResponse:
    """Applies the wanted protein add-ons to the plan, if they fit the budget."""
    ctx = _Context(body.plan_request, provider)
    plan = _build_response(ctx, _read_week(ctx, body), _read_boosts(ctx, body.boosts))
    if plan.budget_remaining_inr < 0:
        raise BoostOverBudget("Adding that would go over your weekly budget.")
    return plan


def _read_boosts(ctx: _Context, refs: List[BoostRef]) -> Dict[str, str]:
    boosts = {}
    for ref in refs:
        if ref.day in boosts or ref.ingredient_id not in {u["ingredient_id"] for u in ctx.upgrades_for(ref.day)}:
            raise ValueError(f"'{ref.ingredient_id}' can't be added on {ref.day}.")
        boosts[ref.day] = ref.ingredient_id
    return boosts


def _read_week(ctx: _Context, swap: BoostRequest) -> Dict[tuple, MealCombo]:
    by_id = {m.id: m for m in ctx.meals}
    week = {}
    for ref in swap.current_plan:
        meal = by_id.get(ref.meal_id)
        if meal is None or meal.slot != ref.slot or meal.diet not in allowed_diets(ctx.req, ref.day):
            raise ValueError(f"'{ref.meal_id}' is not a valid {ref.slot} for {ref.day}.")
        week[(ref.day, ref.slot)] = meal
    if set(week) != set(ctx.positions) or len(swap.current_plan) != len(ctx.positions):
        raise ValueError("The current plan must contain each day and slot exactly once.")
    return week


def _batch_role(week: Dict[tuple, MealCombo], day: str, slot: str):
    meal = week[(day, slot)]
    if meal.prep_batch < 2:
        return None
    i = DAYS.index(day)
    if i > 0 and week[(DAYS[i - 1], slot)].id == meal.id:
        return "carryover"
    if i + 1 < len(DAYS) and week[(DAYS[i + 1], slot)].id == meal.id:
        return "cook"
    return None


def _suggest_boost(
    ctx: _Context, meals: List[MealCombo], boosts: Dict[str, str], day: str, protein: float, cart_cost: float
) -> Optional[ProteinBoost]:
    """The cheapest affordable add-on that reaches the day's target, or the one that gets closest."""
    options = []
    for upgrade in ctx.upgrades_for(day):
        cost = cart_total(ctx.cart(meals, {**boosts, day: upgrade["ingredient_id"]}))
        if cost <= ctx.req.weekly_budget_inr:
            total = protein + upgrade_protein(upgrade, ctx.ingredients)
            shortfall = max(ctx.daily_protein - total, 0)
            options.append((shortfall, round(cost - cart_cost, 2), upgrade["ingredient_id"]))
    if not options:
        return None
    _, added_cost, ing_id = min(options)
    return _boost(ctx, ing_id, added_cost, protein)


def _boost(ctx: _Context, ing_id: str, added_cost: float, protein_before: float) -> ProteinBoost:
    gain = upgrade_protein(ctx.upgrades[ing_id], ctx.ingredients)
    return ProteinBoost(
        ingredient_id=ing_id, label=ctx.upgrades[ing_id]["label"], protein_g=gain,
        added_cost_inr=added_cost, day_total_g=protein_before + gain,
    )


def _build_response(
    ctx: _Context, week: Dict[tuple, MealCombo], boosts: Dict[str, str]
) -> WeeklyPlanResponse:
    meals = list(week.values())
    groceries = ctx.cart(meals, boosts)
    total = cart_total(groceries)

    planned, summary = [], []
    for day in DAYS:
        todays = []
        upgrades = ctx.upgrades_for(day)
        for slot in ctx.slots:
            meal = week[(day, slot)]
            todays.append(PlannedMeal(
                day=day, slot=slot,
                meal=meal.model_copy(update={"protein_upgrade_tip": protein_tip(meal, upgrades, ctx.ingredients)}),
                estimated_cost_inr=round(portion_cost(meal, ctx.ingredients, ctx.owned, ctx.multiplier), 2),
                plate_split=plate_split(meal.carbs_g, meal.protein_g, meal.fiber_g),
                batch_role=_batch_role(week, day, slot),
            ))
        planned += todays

        protein = sum(p.meal.protein_g for p in todays)
        carbs = sum(p.meal.carbs_g for p in todays)
        fiber = sum(p.meal.fiber_g for p in todays)
        cost = sum(p.estimated_cost_inr for p in todays)
        added = suggested = None
        if day in boosts:
            others = {d: i for d, i in boosts.items() if d != day}
            added = _boost(ctx, boosts[day], round(total - cart_total(ctx.cart(meals, others)), 2), protein)
            item, qty = ctx.ingredients[boosts[day]], ctx.upgrades[boosts[day]]["qty"]
            protein = added.day_total_g
            carbs += round(qty * item.carbs_g)
            fiber += round(qty * item.fiber_g)
            if item.id not in ctx.owned:
                cost += qty * ctx.multiplier * item.price_per_unit_inr
        elif protein < ctx.daily_protein or any(
            p.meal.protein_g / ((p.meal.protein_g + p.meal.carbs_g + p.meal.fiber_g) or 1) < CARB_HEAVY_MEAL
            for p in todays
        ):
            suggested = _suggest_boost(ctx, meals, boosts, day, protein, total)
        summary.append(DaySummary(
            day=day,
            estimated_cost_inr=round(cost, 2),
            protein_g=protein,
            carbs_g=carbs,
            fiber_g=fiber,
            protein_target_g=ctx.daily_protein,
            plate_split=plate_split(carbs, protein, fiber),
            suggested_boost=suggested,
            added_boost=added,
        ))

    return WeeklyPlanResponse(
        region=ctx.req.region,
        total_cost_inr=total,
        budget_remaining_inr=round(ctx.req.weekly_budget_inr - total, 2),
        avg_daily_protein_g=round(sum(d.protein_g for d in summary) / len(DAYS), 1),
        protein_target_g=ctx.daily_protein,
        protein_range_g=ctx.protein_range,
        days=planned,
        daily_summary=summary,
        grocery_list=groceries,
        whatsapp_text=whatsapp_text(groceries, ctx.config["display_name"]),
    )
