import { Check } from "lucide-react";
import { useEffect, useState } from "react";
import { fetchPantryPicks } from "../../api/client";
import { toggle } from "../../format";

export default function PantryStep({ answers, update }) {
  const [items, setItems] = useState(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let stale = false;
    fetchPantryPicks(answers.region)
      .then((d) => !stale && setItems(d.items))
      .catch(() => !stale && setFailed(true));
    return () => {
      stale = true;
    };
  }, [answers.region]);

  if (failed) return <p>The pantry list didn't load. You can skip this step and still build your plan.</p>;

  const relevant = (items ?? []).filter(
    (i) => !answers.skip_foods.includes(i.food_type) && !(i.food_type === "Egg" && answers.diet === "Veg"),
  );
  return (
    <>
      <p className="-mt-3 mb-4 text-muted">Tap only what will last the week. Oil, salt and basic spices are already assumed.</p>
      <div className="grid grid-cols-3 gap-2.5">
        {relevant.map((item) => {
          const selected = answers.pantry_items.includes(item.id);
          return (
            <button
              key={item.id}
              type="button"
              className="option flex flex-col items-center gap-1 px-1 py-3 text-center"
              aria-pressed={selected}
              onClick={() => update({ pantry_items: toggle(answers.pantry_items, item.id) })}
            >
              <span aria-hidden="true" className="text-3xl">{item.emoji}</span>
              <span className="leading-tight">{item.label}</span>
              {selected && (
                <span className="absolute top-1.5 right-1.5 grid size-5 animate-pop place-items-center rounded-full bg-primary text-white">
                  <Check size={13} strokeWidth={3} aria-hidden="true" />
                </span>
              )}
            </button>
          );
        })}
      </div>
    </>
  );
}
