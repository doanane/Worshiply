import { asset } from "../lib/assets";
import type { ReactNode } from "react";

const line = { fill: "none", stroke: "currentColor", strokeWidth: 2, strokeLinecap: "round", strokeLinejoin: "round" } as const;

export function Mark({ className = "size-[34px]" }: { className?: string }) {
  return <img src={asset("media/app-logo.png")} alt="" aria-hidden="true" className={`${className} rounded-[9px]`} />;
}

export function Download() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" className="size-[18px]" {...line}>
      <path d="M12 4v11m0 0l-4.5-4.5M12 15l4.5-4.5M5 19h14" />
    </svg>
  );
}

export function Search() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" className="size-5 flex-none text-muted" {...line}>
      <circle cx="11" cy="11" r="6.5" />
      <path d="M16 16l4.5 4.5" />
    </svg>
  );
}

export function FeatureIcon({ children }: { children: ReactNode }) {
  return (
    <svg viewBox="0 0 44 44" aria-hidden="true" className="mb-6 size-11 text-accent transition-transform duration-500 ease-out group-hover:-translate-y-1 group-hover:-rotate-6" {...line}>
      {children}
    </svg>
  );
}
