from pydantic import BaseModel, Field
from typing import List, Literal, Optional

Day = Literal["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
Slot = Literal["Breakfast", "Lunch", "Dinner"]
Diet = Literal["Veg", "Egg", "Non-Veg"]
SkippableFood = Literal["Fish", "Chicken", "Beef", "Pork", "Dairy"]
PlateFocus = Literal["Balanced", "High-Protein", "Lighter-Rice"]


class Ingredient(BaseModel):
    id: str
    name: str
    category: Literal["Veggies", "Fish/Meat", "Provisions", "Dairy"]
    unit: Literal["g", "ml", "pcs"]
    price_per_unit_inr: float
    pack_size: float = Field(default=1, gt=0)  # smallest quantity a shop sells
    is_perishable: bool = False
    is_basic_staple: bool = False
    food_type: Optional[Literal["Fish", "Chicken", "Beef", "Pork", "Egg", "Dairy"]] = None
    role: Literal["grain", "protein", "pulse", "vegetable", "other"] = "other"  # what plate focus scales
    # Nutrition per unit (per g, ml or piece)
    protein_g: float = 0
    carbs_g: float = 0
    fiber_g: float = 0


class MealIngredient(BaseModel):
    ingredient_id: str
    qty_per_adult: float


class MealCombo(BaseModel):
    id: str
    name: str
    slot: Slot
    diet: Diet
    prep_mins: int
    prep_batch: int = 1  # 2 if the batter/curry carries over to the next day
    protein_g: float
    carbs_g: float
    fiber_g: float
    has_veggie: bool = True
    protein_upgrade_tip: Optional[str] = None
    ingredients: List[MealIngredient]


class PlanRequest(BaseModel):
    region: str = "kerala"
    adults: int = Field(default=2, ge=1, le=10)
    kids: int = Field(default=0, ge=0, le=10)
    weekly_budget_inr: float = Field(default=2000.0, gt=0, allow_inf_nan=False)
    diet: Diet = "Non-Veg"
    veg_only_days: List[Day] = Field(default_factory=list)
    pantry_items: List[str] = Field(default_factory=list)
    meals: List[Slot] = Field(default=["Breakfast", "Lunch", "Dinner"], min_length=1)
    skip_foods: List[SkippableFood] = Field(default_factory=list)
    plate_focus: PlateFocus = "Balanced"


class MealRef(BaseModel):
    day: Day
    slot: Slot
    meal_id: str


class BoostRef(BaseModel):
    """A protein add-on the user accepted for one day."""
    day: Day
    ingredient_id: str


class BoostRequest(BaseModel):
    """The API is stateless, so the client sends its current plan. `boosts` is the full wanted list."""
    plan_request: PlanRequest
    current_plan: List[MealRef] = Field(min_length=7, max_length=21)
    boosts: List[BoostRef] = Field(default_factory=list, max_length=7)


class SwapRequest(BoostRequest):
    day: Day
    slot: Slot
    exclude_meal_ids: List[str] = Field(default_factory=list)  # already rejected for this slot


class PlateSplit(BaseModel):
    """Share of the plate by grams; always adds up to 100."""
    carbs_pct: int
    protein_pct: int
    fiber_pct: int


class PlannedMeal(BaseModel):
    day: Day
    slot: Slot
    meal: MealCombo
    estimated_cost_inr: float  # value of the portion eaten, not of the packs bought
    plate_split: PlateSplit
    batch_role: Optional[Literal["cook", "carryover"]] = None


class ProteinBoost(BaseModel):
    ingredient_id: str
    label: str
    protein_g: float  # per adult
    added_cost_inr: float  # what it adds to the household's cart
    day_total_g: float  # the day's protein with the boost included


class DaySummary(BaseModel):
    day: Day
    estimated_cost_inr: float
    protein_g: float
    carbs_g: float
    fiber_g: float
    protein_target_g: float
    plate_split: PlateSplit
    suggested_boost: Optional[ProteinBoost] = None
    added_boost: Optional[ProteinBoost] = None


class GroceryItem(BaseModel):
    ingredient_id: str
    name: str
    category: str
    group: str
    total_qty: float  # quantity to buy, in whole packs
    needed_qty: float  # quantity the recipes use
    unit: str
    display_qty: str
    estimated_cost_inr: float


class WeeklyPlanResponse(BaseModel):
    region: str
    total_cost_inr: float
    budget_remaining_inr: float
    avg_daily_protein_g: float
    protein_target_g: float
    protein_range_g: List[float]
    days: List[PlannedMeal]
    daily_summary: List[DaySummary]
    grocery_list: List[GroceryItem]
    whatsapp_text: str


class BudgetRange(BaseModel):
    """Slider limits taken from real plans for this household."""
    min_inr: int  # the cheapest plan fits this
    comfortable_inr: int  # the best plan fits this
    max_inr: int
    step_inr: int
