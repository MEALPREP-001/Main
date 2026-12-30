import { toggle } from "../../format";
import OptionCard from "./OptionCard";

const DIETS = [
  { id: "Veg", emoji: "🥬", detail: "No eggs, fish or meat" },
  { id: "Egg", emoji: "🥚", detail: "Veg plus eggs" },
  { id: "Non-Veg", emoji: "🐟", detail: "Fish, meat and eggs too" },
];
const SKIPPABLE = ["Fish", "Chicken", "Beef", "Pork", "Dairy"];
const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

export default function DietStep({ answers, update }) {
  const skippable = answers.diet === "Non-Veg" ? SKIPPABLE : ["Dairy"];
  return (
    <div className="space-y-6">
      <div className="space-y-3">
        {DIETS.map((diet) => (
          <OptionCard
            key={diet.id}
            emoji={diet.emoji}
            title={diet.id}
            detail={diet.detail}
            selected={answers.diet === diet.id}
            onClick={() => update({ diet: diet.id })}
          />
        ))}
      </div>

      <fieldset>
        <legend className="font-semibold">Skip anything?</legend>
        <div className="mt-2 flex flex-wrap gap-2">
          {skippable.map((food) => (
            <button
              key={food}
              type="button"
              className="chip"
              aria-pressed={answers.skip_foods.includes(food)}
              onClick={() => update({ skip_foods: toggle(answers.skip_foods, food) })}
            >
              {food}
            </button>
          ))}
        </div>
      </fieldset>

      {answers.diet !== "Veg" && (
        <fieldset>
          <legend className="font-semibold">Veg-only days?</legend>
          <div className="mt-2 grid grid-cols-7 gap-1.5">
            {DAYS.map((day) => (
              <button
                key={day}
                type="button"
                className="chip px-0"
                aria-label={day}
                aria-pressed={answers.veg_only_days.includes(day)}
                onClick={() => update({ veg_only_days: toggle(answers.veg_only_days, day) })}
              >
                {day[0]}
              </button>
            ))}
          </div>
        </fieldset>
      )}
    </div>
  );
}
