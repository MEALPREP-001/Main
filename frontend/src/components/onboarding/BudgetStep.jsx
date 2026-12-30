import { plural, rupees } from "../../format";

export default function BudgetStep({ answers, update, range, error, onRetry }) {
  if (error) {
    return (
      <div role="alert" className="card space-y-3 p-4">
        <p>{error.message}</p>
        <button type="button" className="chip" onClick={onRetry}>Try again</button>
      </div>
    );
  }
  if (!range) return <p className="text-muted">Pricing meals for your household…</p>;

  const budget = answers.weekly_budget_inr;
  const comfortable = budget >= range.comfortable_inr;
  const fill = ((budget - range.min_inr) / (range.max_inr - range.min_inr)) * 100;

  return (
    <div className="space-y-6">
      <p className="text-muted">
        {plural(answers.adults, "adult")} · {plural(answers.kids, "kid")} · {plural(answers.meals.length, "meal")}/day
      </p>
      <div className="card p-5">
        <p className="text-center font-display text-6xl font-bold">{rupees(budget)}</p>
        <input
          type="range"
          className="slider mt-4"
          aria-label="Weekly budget"
          aria-valuetext={rupees(budget)}
          min={range.min_inr}
          max={range.max_inr}
          step={range.step_inr}
          value={budget}
          style={{ "--fill": `${fill}%` }}
          onChange={(e) => update({ weekly_budget_inr: Number(e.target.value) })}
        />
        <div className="flex justify-between text-muted">
          <span>{rupees(range.min_inr)}</span>
          <span>{rupees(range.max_inr)}</span>
        </div>
      </div>
      <p
        role="status"
        className={`rounded-2xl border p-4 font-semibold transition-colors ${
          comfortable ? "border-lime-300 bg-lime-50 text-lime-900" : "border-amber-300 bg-amber-50 text-amber-900"
        }`}
      >
        {comfortable
          ? "Comfortable budget — plenty of variety"
          : "Tight budget — we'll prioritize smart overlap & pulses"}
      </p>
    </div>
  );
}
