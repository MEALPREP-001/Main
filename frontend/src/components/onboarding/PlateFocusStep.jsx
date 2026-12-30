import OptionCard from "./OptionCard";

// What high-protein plans reach with a comfortable budget. Without fish and meat, 80g is out of range.
const HIGH_PROTEIN = {
  "Non-Veg": "80g+ protein a day with extra eggs, fish, kadala and chicken.",
  Egg: "Around 75g protein a day with extra eggs, soya and kadala.",
  Veg: "Around 70g protein a day with extra soya, dal and kadala.",
};

export default function PlateFocusStep({ answers, update }) {
  const styles = [
    {
      id: "Balanced",
      emoji: "🍽️",
      title: "Balanced Plate",
      badge: "Recommended",
      detail: "Familiar Kerala meals around the 55–65g daily protein baseline.",
    },
    { id: "High-Protein", emoji: "💪", title: "High-Protein", detail: HIGH_PROTEIN[answers.diet] },
    {
      id: "Lighter-Rice",
      emoji: "🥗",
      title: "Lighter Rice / Sugar-Smart",
      detail: "Smaller rice portions with double thoran and more pulses.",
    },
  ];
  return (
    <div className="space-y-3">
      {styles.map((style) => (
        <OptionCard key={style.id} {...style} selected={answers.plate_focus === style.id} onClick={() => update({ plate_focus: style.id })} />
      ))}
      {answers.meals.length < 3 && <p className="text-muted">Protein figures are for a full day of three meals.</p>}
    </div>
  );
}
