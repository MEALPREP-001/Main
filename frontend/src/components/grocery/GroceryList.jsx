import { ChevronDown } from "lucide-react";
import { rupees, toggle } from "../../format";

export default function GroceryList({ items, bought, onBoughtChange }) {
  // Items arrive already sorted by group.
  const groups = [...new Set(items.map((i) => i.group))];
  return (
    <div className="space-y-4">
      {groups.map((group) => {
        const rows = items.filter((i) => i.group === group);
        const left = rows.filter((i) => !bought.includes(i.ingredient_id)).length;
        return (
          <details key={group} open className="card group">
            <summary className="flex min-h-14 list-none items-center gap-3 px-4 [&::-webkit-details-marker]:hidden">
              <h2 className="flex-1 text-xl">{group}</h2>
              <span className="text-muted">{left ? `${left} left` : "Done"}</span>
              <ChevronDown aria-hidden="true" className="text-muted transition-transform group-open:rotate-180" />
            </summary>
            <ul className="divide-y divide-stone-100 px-4 pb-2">
              {rows.map((item) => (
                <li key={item.ingredient_id}>
                  <label className="flex min-h-12 cursor-pointer items-center gap-3 py-1.5 has-checked:text-muted has-checked:line-through">
                    <input
                      type="checkbox"
                      className="size-5 shrink-0 accent-primary"
                      checked={bought.includes(item.ingredient_id)}
                      onChange={() => onBoughtChange(toggle(bought, item.ingredient_id))}
                    />
                    <span className="flex-1">{item.name}</span>
                    <span className="text-muted">{item.display_qty}</span>
                    <span className="w-14 text-right font-semibold">{rupees(item.estimated_cost_inr)}</span>
                  </label>
                </li>
              ))}
            </ul>
          </details>
        );
      })}
    </div>
  );
}
