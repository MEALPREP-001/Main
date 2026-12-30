import { useEffect, useState } from "react";
import { CalendarDays, Settings, ShoppingBasket } from "lucide-react";
import { generatePlan, setBoost, swapMeal } from "./api/client";
import GroceryView from "./pages/GroceryView";
import Onboarding from "./pages/Onboarding";
import PlanView from "./pages/PlanView";

const DEFAULT_ANSWERS = {
  region: "",
  household: "", // drives the members screen; not part of the API request
  adults: 1,
  kids: 0,
  meals: ["Breakfast", "Lunch", "Dinner"],
  diet: "Non-Veg",
  skip_foods: [],
  veg_only_days: [],
  plate_focus: "Balanced",
  weekly_budget_inr: null, // suggested by the backend at the budget step
  pantry_items: [],
};

const TABS = [
  { id: "plan", label: "Meal Plan", Icon: CalendarDays },
  { id: "groceries", label: "Groceries", Icon: ShoppingBasket },
  { id: "settings", label: "Settings", Icon: Settings },
];

export default function App() {
  const [answers, setAnswers] = useState(DEFAULT_ANSWERS);
  const [request, setRequest] = useState(null);
  const [plan, setPlan] = useState(null);
  const [view, setView] = useState("settings");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [pending, setPending] = useState(null); // the slot or day being updated
  const [rejected, setRejected] = useState({}); // dishes already swapped away, per slot
  const [bought, setBought] = useState([]); // ticked grocery ids
  const [notice, setNotice] = useState("");

  useEffect(() => {
    if (!notice) return;
    const timer = setTimeout(() => setNotice(""), 5000);
    return () => clearTimeout(timer);
  }, [notice]);

  const show = (next) => {
    setView(next);
    setNotice("");
    setError(null);
    window.scrollTo(0, 0);
  };

  const build = async (nextAnswers, planRequest) => {
    setBusy(true);
    setError(null);
    try {
      setPlan(await generatePlan(planRequest));
      setAnswers(nextAnswers);
      setRequest(planRequest);
      setRejected({});
      setBought([]);
      show("plan");
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  const swap = async (planned) => {
    const key = `${planned.day} ${planned.slot}`;
    const seen = rejected[key] ?? [];
    setPending(key);
    setNotice("");
    try {
      const next = await swapMeal(request, plan, planned, seen);
      const dish = next.days.find((p) => p.day === planned.day && p.slot === planned.slot).meal.name;
      setPlan(next);
      setRejected({ ...rejected, [key]: [...seen, planned.meal.id] });
      setNotice(`Swapped to ${dish}`);
    } catch (e) {
      if (e.code === "no_swap" && seen.length) {
        setRejected({ ...rejected, [key]: [] });
        setNotice("You've seen every dish that fits here. Swap again to go back through them.");
      } else {
        setNotice(e.message);
      }
    } finally {
      setPending(null);
    }
  };

  const boost = async (day, ingredientId) => {
    setPending(day);
    setNotice("");
    try {
      setPlan(await setBoost(request, plan, day, ingredientId));
      setNotice(ingredientId ? "Added to your groceries" : "Removed from your groceries");
    } catch (e) {
      setNotice(e.message);
    } finally {
      setPending(null);
    }
  };

  if (view === "settings") {
    return <Onboarding initial={answers} busy={busy} error={error} onSubmit={build} onCancel={plan && (() => show("plan"))} />;
  }

  return (
    <>
      <main className={`mx-auto min-h-dvh max-w-md px-5 pt-5 ${view === "groceries" ? "pb-44" : "pb-28"}`}>
        {view === "plan" ? (
          <PlanView plan={plan} budget={request.weekly_budget_inr} pending={pending} onSwap={swap} onBoost={boost} />
        ) : (
          <GroceryView plan={plan} bought={bought} onBoughtChange={setBought} />
        )}
      </main>

      <div className="fixed inset-x-0 bottom-0 z-10 mx-auto max-w-md">
        <p role="status" className={notice ? "mx-auto mb-3 w-fit max-w-[90%] rounded-2xl bg-ink px-4 py-2 text-white" : ""}>
          {notice}
        </p>
        <nav className="flex h-16 border-t border-stone-200 bg-white" aria-label="Main">
          {TABS.map(({ id, label, Icon }) => (
            <button
              key={id}
              type="button"
              disabled={pending !== null}
              aria-current={view === id ? "page" : undefined}
              onClick={() => show(id)}
              className="flex flex-1 flex-col items-center justify-center gap-0.5 text-sm text-muted aria-[current]:font-bold aria-[current]:text-primary"
            >
              <Icon size={22} aria-hidden="true" />
              {label}
            </button>
          ))}
        </nav>
      </div>
    </>
  );
}
