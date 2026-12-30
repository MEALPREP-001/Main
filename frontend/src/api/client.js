const API_BASE = "http://localhost:8000/api/v1";

export class ApiError extends Error {
  constructor(message, code, detail) {
    super(message);
    this.code = code;
    this.detail = detail;
  }
}

async function request(path, body) {
  let res;
  try {
    res = await fetch(
      `${API_BASE}${path}`,
      body && {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      },
    );
  } catch {
    throw new ApiError("Can't reach the planner. Check that the backend is running, then try again.", "offline");
  }
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const detail = data?.detail;
    // FastAPI's own validation errors arrive as a list instead of our {code, message}.
    throw new ApiError(
      detail?.message ?? "Some of those details aren't valid. Check them and try again.",
      detail?.code ?? "invalid_request",
      detail,
    );
  }
  return data;
}

export const fetchRegions = () => request("/regions");
export const fetchPantryPicks = (region) => request(`/pantry/${region}`);
export const fetchBudgetRange = (planRequest) => request("/budget-range", planRequest);
export const generatePlan = (planRequest) => request("/plan", planRequest);

// The API is stateless, so changes to a plan send the current one along.
const planState = (planRequest, plan) => ({
  plan_request: planRequest,
  current_plan: plan.days.map((p) => ({ day: p.day, slot: p.slot, meal_id: p.meal.id })),
  boosts: plan.daily_summary
    .filter((d) => d.added_boost)
    .map((d) => ({ day: d.day, ingredient_id: d.added_boost.ingredient_id })),
});

export function swapMeal(planRequest, plan, { day, slot }, excludeMealIds) {
  return request("/swap", { ...planState(planRequest, plan), day, slot, exclude_meal_ids: excludeMealIds });
}

/** Pass an ingredient id to add a boost to the day, or null to remove it. */
export function setBoost(planRequest, plan, day, ingredientId) {
  const state = planState(planRequest, plan);
  const others = state.boosts.filter((b) => b.day !== day);
  return request("/boost", {
    ...state,
    boosts: ingredientId ? [...others, { day, ingredient_id: ingredientId }] : others,
  });
}
