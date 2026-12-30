import { useState } from "react";
import DayStrip from "../components/dashboard/DayStrip";
import MealCard from "../components/dashboard/MealCard";
import PlateSplitBar from "../components/dashboard/PlateSplitBar";
import { rupees } from "../format";

export default function PlanView({ plan, budget, pending, onSwap, onBoost }) {
  const [day, setDay] = useState(plan.daily_summary[0].day);
  const summary = plan.daily_summary.find((d) => d.day === day);

  return (
    <>
      <h1 className="sr-only">Meal plan</h1>
      <section className="card grid grid-cols-[3fr_2fr] gap-4 p-4" aria-label="This week">
        <div>
          <p className="text-muted">Weekly total</p>
          <p className="font-display text-2xl leading-tight font-bold">
            {rupees(plan.total_cost_inr)} <span className="text-lg text-muted">/ {rupees(budget)}</span>
          </p>
          <span className="mt-1 inline-block rounded-full bg-lime-100 px-3 py-0.5 text-sm font-semibold text-lime-900">Under Budget</span>
        </div>
        <div>
          <p className="text-muted">Avg protein</p>
          <p className="font-display text-2xl leading-tight font-bold">
            {Math.round(plan.avg_daily_protein_g)}g <span className="text-lg text-muted">/ day</span>
          </p>
          <p className="mt-1 text-sm text-muted">Goal {plan.protein_target_g}g per adult</p>
        </div>
      </section>

      <div className="mt-4">
        <DayStrip days={plan.daily_summary.map((d) => d.day)} value={day} onChange={setDay} />
      </div>

      <div key={day} className="mt-4 animate-step space-y-3">
        {plan.days.filter((p) => p.day === day).map((p) => (
          <MealCard
            key={p.slot}
            planned={p}
            swapping={pending === `${p.day} ${p.slot}`}
            disabled={pending !== null}
            onSwap={() => onSwap(p)}
          />
        ))}
        <PlateSplitBar summary={summary} disabled={pending !== null} onBoost={(ingredientId) => onBoost(day, ingredientId)} />
      </div>
      <p className="mt-4 text-sm text-muted">
        Dish prices cover the portions you eat. The weekly total also includes what's left over in each pack.
      </p>
    </>
  );
}
