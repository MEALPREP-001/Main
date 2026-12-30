import { rupees } from "../../format";

export default function PlateSplitBar({ summary, disabled, onBoost }) {
  const { plate_split: split, suggested_boost: offer, added_boost: added } = summary;
  const parts = [
    { name: "Carbs", pct: split.carbs_pct, color: "bg-carbs" },
    { name: "Protein", pct: split.protein_pct, color: "bg-protein" },
    { name: "Fiber", pct: split.fiber_pct, color: "bg-fiber" },
  ];
  return (
    <section className="card p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3">
        <h2 className="text-lg">TODAY'S PLATE BALANCE</h2>
        <p className="font-semibold">{summary.protein_g}g / {summary.protein_target_g}g protein</p>
      </div>
      <div aria-hidden="true" className="mt-3 flex h-5 gap-0.5 overflow-hidden rounded-full">
        {parts.map((p) => (
          <div key={p.name} className={`${p.color} transition-[width] duration-500`} style={{ width: `${p.pct}%` }} />
        ))}
      </div>
      <ul className="mt-2 flex justify-between">
        {parts.map((p) => (
          <li key={p.name} className="flex items-center gap-1.5">
            <span aria-hidden="true" className={`size-3 rounded-full ${p.color}`} />
            {p.name} {p.pct}%
          </li>
        ))}
      </ul>

      {offer && (
        <button
          type="button"
          disabled={disabled}
          onClick={() => onBoost(offer.ingredient_id)}
          className="mt-4 flex w-full items-center gap-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-left transition active:scale-95 disabled:opacity-60"
        >
          <span className="flex-1">
            💡 Boost today's protein: {offer.label} (
            {offer.added_cost_inr > 0 ? `+${rupees(offer.added_cost_inr)}` : "no extra cost"}) →{" "}
            {offer.day_total_g >= summary.protein_target_g ? "hits" : "gets you to"} {offer.day_total_g}g
          </span>
          <span className="rounded-full bg-primary px-4 py-1.5 font-semibold text-white">Add</span>
        </button>
      )}
      {added && (
        <div className="mt-4 flex items-center gap-3 rounded-xl border border-lime-200 bg-lime-50 p-3">
          <p className="flex-1">Added {added.label.replace(/^Add /, "")} per adult (+{added.protein_g}g protein)</p>
          <button type="button" className="chip font-semibold" disabled={disabled} onClick={() => onBoost(null)}>Undo</button>
        </div>
      )}
    </section>
  );
}
