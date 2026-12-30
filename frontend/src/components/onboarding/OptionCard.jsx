import { Check } from "lucide-react";

export default function OptionCard({ emoji, title, badge, detail, selected, onClick }) {
  return (
    <button type="button" className="option flex min-h-20 items-center gap-4" aria-pressed={selected} onClick={onClick}>
      <span aria-hidden="true" className="text-3xl">{emoji}</span>
      <span className="flex-1">
        <span className="flex flex-wrap items-center gap-x-2">
          <span className="font-display text-xl font-bold">{title}</span>
          {badge && <span className="rounded-full bg-lime-100 px-2 text-sm font-semibold text-lime-900">{badge}</span>}
        </span>
        <span className="block text-muted">{detail}</span>
      </span>
      <span className={`grid size-6 shrink-0 place-items-center rounded-full ${selected ? "bg-primary text-white" : "border-2 border-stone-200"}`}>
        {selected && <Check size={16} strokeWidth={3} aria-hidden="true" className="animate-pop" />}
      </span>
    </button>
  );
}
