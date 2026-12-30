import { ArrowLeftRight } from "lucide-react";
import { rupees } from "../../format";

const BATCH_TEXT = { cook: "🍳 Prep for 2 days", carryover: "🍳 Prepped yesterday" };

export default function MealCard({ planned, swapping, disabled, onSwap }) {
  const { day, slot, meal } = planned;
  return (
    <article className="card p-4" aria-busy={swapping}>
      <p className="text-sm font-semibold text-muted">
        {day.slice(0, 3).toUpperCase()} · {slot.toUpperCase()} · {meal.prep_mins} min
      </p>
      <h3 className="mt-1 text-xl">{meal.name}</h3>
      {planned.batch_role && (
        <p className="mt-2 w-fit rounded-full bg-green-900 px-3 py-1 text-sm font-semibold text-white">{BATCH_TEXT[planned.batch_role]}</p>
      )}
      <div className="mt-3 flex items-center gap-2">
        <span className="rounded-full bg-stone-100 px-3 py-1 font-semibold">{rupees(planned.estimated_cost_inr)}</span>
        <button
          type="button"
          className="chip ml-auto flex items-center gap-1.5 font-semibold text-primary disabled:opacity-50"
          disabled={disabled}
          onClick={onSwap}
          aria-label={`Swap ${slot}: ${meal.name}`}
        >
          <ArrowLeftRight size={17} aria-hidden="true" className={swapping ? "animate-pulse" : ""} />
          {swapping ? "Swapping…" : "Swap"}
        </button>
      </div>
    </article>
  );
}
