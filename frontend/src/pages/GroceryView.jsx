import GroceryList from "../components/grocery/GroceryList";
import { plural, rupees } from "../format";

export default function GroceryView({ plan, bought, onBoughtChange }) {
  return (
    <>
      <section className="card mb-4 p-4">
        <h1 className="text-2xl">
          {plural(plan.grocery_list.length, "item")} · {rupees(plan.total_cost_inr)} total
        </h1>
        <p className="mt-1 text-muted">Basic Kerala spices & your pantry items are already deducted. Prices are estimates.</p>
      </section>
      <GroceryList items={plan.grocery_list} bought={bought} onBoughtChange={onBoughtChange} />
      <div className="fixed inset-x-0 bottom-16 mx-auto max-w-md bg-canvas px-5 py-3">
        <a className="cta" href={`https://wa.me/?text=${encodeURIComponent(plan.whatsapp_text)}`} target="_blank" rel="noreferrer">
          Send list on WhatsApp
        </a>
      </div>
    </>
  );
}
