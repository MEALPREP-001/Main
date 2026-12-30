import { ChevronLeft } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { fetchBudgetRange, fetchRegions } from "../api/client";
import BudgetStep from "../components/onboarding/BudgetStep";
import DietStep from "../components/onboarding/DietStep";
import HouseholdStep from "../components/onboarding/HouseholdStep";
import MealsStep from "../components/onboarding/MealsStep";
import PantryStep from "../components/onboarding/PantryStep";
import PlateFocusStep from "../components/onboarding/PlateFocusStep";
import StateSelector from "../components/onboarding/StateSelector";
import { rupees } from "../format";

const TITLES = [
  "Where are you cooking?",
  "Who are you living with?",
  "Which meals should we plan?",
  "How do you eat?",
  "Pick your plate style",
  "Your weekly budget",
  "What do you already have?",
];
const [REGION, HOUSEHOLD, MEALS, , , BUDGET, PANTRY] = TITLES.keys();

/** Turns the answers into the API's PlanRequest. */
function toPlanRequest({ household: _household, ...answers }) {
  return { ...answers, veg_only_days: answers.diet === "Veg" ? [] : answers.veg_only_days };
}

export default function Onboarding({ initial, busy, error, onSubmit, onCancel }) {
  const [step, setStep] = useState(REGION);
  const [showMembers, setShowMembers] = useState(false);
  const [answers, setAnswers] = useState(initial);
  const [regions, setRegions] = useState(null);
  const [regionsError, setRegionsError] = useState(null);
  const [range, setRange] = useState(null);
  const [rangeError, setRangeError] = useState(null);
  const heading = useRef(null);

  const loadRegions = useCallback(() => {
    fetchRegions()
      .then((d) => {
        setRegions(d.regions);
        setRegionsError(null);
      })
      .catch(setRegionsError);
  }, []);
  useEffect(loadRegions, [loadRegions]);

  const update = (patch) => setAnswers((a) => ({ ...a, ...patch }));

  // Anything except budget and pantry changes prices, so a budget picked earlier no longer means the same.
  const updateRules = (patch) => {
    setAnswers((a) => {
      const changed = Object.keys(patch).some((k) => JSON.stringify(a[k]) !== JSON.stringify(patch[k]));
      return changed ? { ...a, ...patch, weekly_budget_inr: null } : a;
    });
  };

  const loadRange = () => {
    setRange(null);
    setRangeError(null);
    const { weekly_budget_inr: _budget, ...rules } = toPlanRequest({ ...answers, pantry_items: [] });
    fetchBudgetRange(rules)
      .then((r) => {
        setRange(r);
        setAnswers((a) => ({ ...a, weekly_budget_inr: a.weekly_budget_inr ?? r.comfortable_inr }));
      })
      .catch(setRangeError);
  };

  const go = (next, members = false) => {
    setStep(next);
    setShowMembers(members);
    if (next === BUDGET) loadRange();
    window.scrollTo(0, 0);
    requestAnimationFrame(() => heading.current?.focus());
  };

  const hasMembers = answers.household === "friends" || answers.household === "family";
  const back = () => {
    if (step === REGION) onCancel();
    else if (showMembers) go(HOUSEHOLD);
    else if (step === MEALS && hasMembers) go(HOUSEHOLD, true);
    else go(step - 1);
  };

  const build = (patch = {}) => {
    const final = { ...answers, ...patch };
    setAnswers(final);
    onSubmit(final, toPlanRequest(final));
  };

  // Region and household cards move on by themselves when tapped.
  const showFooter = step >= MEALS || showMembers;
  const blocked = busy || (step === MEALS && answers.meals.length === 0) || (step === BUDGET && !range);
  const minimum = error?.detail?.minimum_budget_inr;

  return (
    <main className="mx-auto flex min-h-dvh max-w-md flex-col px-5">
      <header className="sticky top-0 z-10 -mx-5 flex h-16 items-center gap-2 bg-canvas px-3">
        {step > REGION || onCancel ? (
          <button type="button" aria-label="Back" disabled={busy} onClick={back} className="grid size-11 place-items-center rounded-full text-muted transition active:scale-90">
            <ChevronLeft aria-hidden="true" />
          </button>
        ) : (
          <span className="size-11" />
        )}
        <div
          role="progressbar"
          aria-label="Setup progress"
          aria-valuemin={1}
          aria-valuemax={TITLES.length}
          aria-valuenow={step + 1}
          className="mr-11 h-1.5 flex-1 overflow-hidden rounded-full bg-stone-200"
        >
          <div className="h-full rounded-full bg-primary transition-[width] duration-500" style={{ width: `${((step + 1) / TITLES.length) * 100}%` }} />
        </div>
      </header>

      <div key={`${step}${showMembers}`} className="flex-1 animate-step pt-4 pb-6">
        <h1 ref={heading} tabIndex={-1} className="mb-5 text-[2rem] outline-none">
          {showMembers ? "How many of you?" : TITLES[step]}
        </h1>
        {step === REGION &&
          (regions ? (
            <StateSelector
              regions={regions}
              value={answers.region}
              onChoose={(region) => {
                updateRules({ region });
                go(HOUSEHOLD);
              }}
            />
          ) : regionsError ? (
            <div role="alert" className="space-y-4">
              <p>{regionsError.message}</p>
              <button type="button" className="cta" onClick={loadRegions}>Try again</button>
            </div>
          ) : (
            <p className="text-muted">Loading states…</p>
          ))}
        {step === HOUSEHOLD && (
          <HouseholdStep
            answers={answers}
            update={updateRules}
            showMembers={showMembers}
            onChoose={(needsMembers) => (needsMembers ? go(HOUSEHOLD, true) : go(MEALS))}
          />
        )}
        {step === MEALS && <MealsStep answers={answers} update={updateRules} />}
        {step === 3 && <DietStep answers={answers} update={updateRules} />}
        {step === 4 && <PlateFocusStep answers={answers} update={updateRules} />}
        {step === BUDGET && <BudgetStep answers={answers} update={update} range={range} error={rangeError} onRetry={loadRange} />}
        {step === PANTRY && <PantryStep answers={answers} update={update} />}
      </div>

      {showFooter && (
        <footer className="sticky bottom-0 -mx-5 space-y-3 bg-canvas px-5 pt-3 pb-5">
          {error && step === PANTRY && (
            <div role="alert" className="card p-4">
              <p>{error.message}</p>
              {minimum && (
                <button type="button" className="chip mt-3" disabled={busy} onClick={() => build({ weekly_budget_inr: minimum })}>
                  Use {rupees(minimum)} instead
                </button>
              )}
            </div>
          )}
          <button type="button" className="cta" disabled={blocked} onClick={() => (step === PANTRY ? build() : go(step + 1))}>
            {step < PANTRY ? "Continue" : busy ? "Building your plan…" : answers.pantry_items.length ? "Build My Plan" : "Skip for now"}
          </button>
        </footer>
      )}
    </main>
  );
}
