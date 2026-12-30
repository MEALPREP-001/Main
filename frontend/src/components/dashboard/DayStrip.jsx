export default function DayStrip({ days, value, onChange }) {
  return (
    <div role="group" aria-label="Day" className="-mx-5 flex gap-2 overflow-x-auto px-5 py-1 [scrollbar-width:none]">
      {days.map((day) => (
        <button
          key={day}
          type="button"
          className="chip shrink-0 font-semibold"
          aria-label={day}
          aria-pressed={day === value}
          onClick={(e) => {
            onChange(day);
            e.currentTarget.scrollIntoView({ behavior: "smooth", inline: "center", block: "nearest" });
          }}
        >
          {day.slice(0, 3)}
        </button>
      ))}
    </div>
  );
}
