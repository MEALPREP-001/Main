from contextlib import contextmanager

from fastapi import APIRouter, HTTPException

from app.engine.solver import (
    BoostOverBudget, BudgetTooLow, NoSwapAvailable, budget_range, generate_plan, set_boosts, swap_meal,
)
from app.models.schemas import BoostRequest, BudgetRange, PlanRequest, SwapRequest, WeeklyPlanResponse
from app.providers.json_provider import JsonProvider, RegionNotAvailable, list_regions

router = APIRouter()


def _error(status: int, code: str, error: Exception, **extra) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "message": str(error), **extra})


@contextmanager
def _engine_errors():
    """Maps engine exceptions to HTTP errors shaped as {code, message}."""
    try:
        yield
    except RegionNotAvailable as e:
        raise _error(404, "region_unavailable", e)
    except BudgetTooLow as e:
        raise _error(422, "budget_too_low", e, minimum_budget_inr=e.minimum_budget_inr)
    except NoSwapAvailable as e:
        raise _error(409, "no_swap", e)
    except BoostOverBudget as e:
        raise _error(409, "boost_over_budget", e)
    except ValueError as e:
        raise _error(422, "invalid_request", e)


@router.get("/regions")
def get_regions():
    return {"regions": list_regions()}


@router.get("/meals/{region}")
def get_region_meals(region: str):
    with _engine_errors():
        meals = JsonProvider(region).get_meals()
    return {"region": region, "count": len(meals), "meals": meals}


@router.get("/pantry/{region}")
def get_pantry_picks(region: str):
    """The common staples offered in the pantry step."""
    with _engine_errors():
        provider = JsonProvider(region)
    ingredients = provider.get_ingredients()
    picks = [{**p, "food_type": ingredients[p["id"]].food_type} for p in provider.get_config()["pantry_picks"]]
    return {"region": region, "items": picks}


@router.post("/budget-range", response_model=BudgetRange)
def get_budget_range(req: PlanRequest):
    """Slider limits for this household; ignores the request's own budget."""
    with _engine_errors():
        return budget_range(req, JsonProvider(req.region))


@router.post("/plan", response_model=WeeklyPlanResponse)
def create_plan(req: PlanRequest):
    with _engine_errors():
        return generate_plan(req, JsonProvider(req.region))


@router.post("/swap", response_model=WeeklyPlanResponse)
def swap_planned_meal(req: SwapRequest):
    with _engine_errors():
        return swap_meal(req, JsonProvider(req.plan_request.region))


@router.post("/boost", response_model=WeeklyPlanResponse)
def update_boosts(req: BoostRequest):
    with _engine_errors():
        return set_boosts(req, JsonProvider(req.plan_request.region))
