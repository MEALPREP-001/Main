import { Check } from "lucide-react";
import { useEffect, useRef, useState } from "react";

// A landmark per state: houseboat, gopuram, Hampi chariot wheel, fort arches.
const SCENES = {
  kerala: {
    sky: "#cdeadd",
    art: (
      <>
        <circle cx="122" cy="24" r="10" fill="#f59e0b" />
        <path d="M0 62H160V90H0Z" fill="#3b9c8f" />
        <path d="M28 64C27 44 30 32 35 20" stroke="#6b4423" strokeWidth="4" fill="none" />
        <path d="M35 20C22 12 12 18 8 28 18 21 27 20 35 20 26 24 20 32 20 40 26 30 31 24 35 20 48 10 58 16 62 26 52 20 43 19 35 20 44 24 50 32 50 40 45 30 40 24 35 20Z" fill="#2f7d32" />
        <path d="M66 68H146C142 78 136 80 128 80H84C76 80 70 76 66 68Z" fill="#5b3a21" />
        <path d="M80 68C80 50 90 46 106 46 124 46 132 52 132 68Z" fill="#c98f4a" />
        <path d="M96 68V57H104V68M110 68V57H118V68" fill="#5b3a21" />
      </>
    ),
  },
  tamil_nadu: {
    sky: "#f6e3c5",
    art: <path d="M44 90V74H50V60H56V46H62V32H68V20H92V32H98V46H104V60H110V74H116V90H88V78A8 8 0 0 0 72 78V90Z" fill="#b8683a" />,
  },
  karnataka: {
    sky: "#f3dccb",
    art: (
      <>
        <path d="M30 90V70H130V90ZM44 70V44H116V70ZM38 44L80 16 122 44Z" fill="#a5673f" />
        <circle cx="80" cy="66" r="19" fill="#f3dccb" stroke="#7a4527" strokeWidth="5" />
        <path d="M80 48V84M62 66H98M67 53L93 79M93 53L67 79" stroke="#7a4527" strokeWidth="3" />
      </>
    ),
  },
  north_india: {
    sky: "#f5d9d2",
    art: (
      <>
        <path d="M20 90V46H140V90Z" fill="#b5523c" />
        <path d="M20 46V38H28V46M36 46V38H44V46M116 46V38H124V46M132 46V38H140V46" fill="#b5523c" />
        <path d="M58 46C58 30 72 28 80 16 88 28 102 30 102 46Z" fill="#8e3b2a" />
        <path d="M66 90V68C66 58 74 56 80 50 86 56 94 58 94 68V90ZM32 90V70A8 8 0 0 1 48 70V90ZM112 90V70A8 8 0 0 1 128 70V90Z" fill="#f5d9d2" />
      </>
    ),
  },
};

export default function StateSelector({ regions, value, onChoose }) {
  const [tapped, setTapped] = useState(null);
  const timer = useRef(null);
  useEffect(() => () => clearTimeout(timer.current), []);

  const choose = (id) => {
    if (tapped) return;
    setTapped(id);
    // Leave time to see the checkmark before moving on.
    timer.current = setTimeout(() => onChoose(id), 550);
  };

  return (
    <div className="grid grid-cols-2 gap-3">
      {regions.map((region) => {
        const active = region.status === "active";
        const selected = active && (tapped ?? value) === region.id;
        const scene = SCENES[region.id];
        return (
          <button
            key={region.id}
            type="button"
            disabled={!active}
            aria-pressed={selected}
            onClick={() => choose(region.id)}
            className={`card relative overflow-hidden text-left transition duration-300 ${
              active ? "border-primary shadow-lg shadow-lime-700/20 active:scale-95" : "cursor-not-allowed opacity-60 grayscale"
            } ${tapped === region.id ? "scale-105" : ""}`}
          >
            <svg viewBox="0 0 160 90" aria-hidden="true" className="w-full" style={{ background: scene?.sky }}>
              {scene?.art}
            </svg>
            <span className="block p-3">
              <span className="block font-display text-lg font-bold">{region.name}</span>
              <span className={`mt-1 inline-block rounded-full px-2.5 py-0.5 text-sm font-semibold ${active ? "bg-primary text-white" : "bg-stone-200"}`}>
                {active ? "Active" : "Coming Soon"}
              </span>
            </span>
            {selected && (
              <span className="absolute top-2 right-2 grid size-8 animate-pop place-items-center rounded-full bg-primary text-white">
                <Check size={20} strokeWidth={3} aria-hidden="true" />
              </span>
            )}
          </button>
        );
      })}
    </div>
  );
}
