import { plural } from "../../format";
import OptionCard from "./OptionCard";

const SETUPS = [
  { id: "alone", emoji: "🧑", title: "Living Alone", detail: "Solo or student", adults: 1, kids: 0 },
  { id: "partner", emoji: "👫", title: "With Partner", detail: "Couple", adults: 2, kids: 0 },
  { id: "friends", emoji: "🧑‍🤝‍🧑", title: "With Friends / Roommates", detail: "Shared kitchen", adults: 3, kids: 0, members: true },
  { id: "family", emoji: "👨‍👩‍👧", title: "With Family", detail: "Adults and kids", adults: 2, kids: 1, members: true },
];

function Stepper({ label, hint, value, min, onChange }) {
  const button = "size-12 rounded-full border border-stone-300 text-2xl leading-none transition active:scale-90 disabled:opacity-30";
  return (
    <div role="group" aria-label={label} className="card flex items-center justify-between p-4">
      <div>
        <div className="font-display text-xl font-bold">{label}</div>
        <div className="text-muted">{hint}</div>
      </div>
      <div className="flex items-center gap-2">
        <button type="button" className={button} aria-label={`Fewer ${label.toLowerCase()}`} disabled={value <= min} onClick={() => onChange(value - 1)}>
          −
        </button>
        <output className="w-8 text-center font-display text-2xl font-bold">{value}</output>
        <button type="button" className={button} aria-label={`More ${label.toLowerCase()}`} disabled={value >= 10} onClick={() => onChange(value + 1)}>
          +
        </button>
      </div>
    </div>
  );
}

export default function HouseholdStep({ answers, update, showMembers, onChoose }) {
  if (showMembers) {
    const portions = answers.adults + answers.kids / 2;
    return (
      <div className="space-y-3">
        <Stepper label="Adults" hint="Full portions" value={answers.adults} min={1} onChange={(adults) => update({ adults })} />
        {answers.household === "family" && (
          <Stepper label="Kids" hint="Half portions" value={answers.kids} min={0} onChange={(kids) => update({ kids })} />
        )}
        <p className="mx-auto w-fit rounded-full bg-lime-100 px-4 py-1.5 font-semibold text-lime-900" aria-live="polite">
          {plural(portions, "portion")} per meal
        </p>
      </div>
    );
  }
  return (
    <div className="space-y-3">
      {SETUPS.map(({ adults, kids, members, ...setup }) => (
        <OptionCard
          key={setup.id}
          {...setup}
          selected={answers.household === setup.id}
          onClick={() => {
            // Re-choosing the same setup keeps the numbers already entered.
            if (answers.household !== setup.id) update({ household: setup.id, adults, kids });
            onChoose(Boolean(members));
          }}
        />
      ))}
    </div>
  );
}
