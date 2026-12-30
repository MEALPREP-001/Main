import { toggle } from "../../format";
import OptionCard from "./OptionCard";

const MEALS = [
  { id: "Breakfast", emoji: "🌅", detail: "Puttu, Appam, Dosa, Upma" },
  { id: "Lunch", emoji: "🍛", detail: "Matta Rice, Curries & Thoran" },
  { id: "Dinner", emoji: "🌙", detail: "Chapati, Kanji, Light Combos" },
];

export default function MealsStep({ answers, update }) {
  return (
    <div className="space-y-3">
      {MEALS.map((meal) => (
        <OptionCard
          key={meal.id}
          emoji={meal.emoji}
          title={meal.id}
          detail={meal.detail}
          selected={answers.meals.includes(meal.id)}
          onClick={() => {
            const chosen = toggle(answers.meals, meal.id);
            update({ meals: MEALS.map((m) => m.id).filter((id) => chosen.includes(id)) });
          }}
        />
      ))}
      {answers.meals.length === 0 && <p role="status">Pick at least one meal to continue.</p>}
    </div>
  );
}
