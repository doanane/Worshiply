import { useEffect, useState } from "react";
import { REPO } from "../data/site";
import { useInView } from "../hooks/useInView";
import { useReducedMotion } from "../hooks/useReducedMotion";
import { Reveal } from "./Reveal";

type Counts = { total: number; windows: number; mac: number; linux: number };
const KEY = "worshiply-downloads";
const MAX_AGE = 2 * 60 * 1000; // refetch after two minutes
const API = `https://api.github.com/repos/${REPO.split("github.com/")[1]}/releases?per_page=100`;

/** Real download counts from the GitHub releases, summed over every version. */
async function load(): Promise<Counts | null> {
  try {
    const cached = sessionStorage.getItem(KEY);
    if (cached) {
      const saved = JSON.parse(cached) as { at?: number; counts?: Counts };
      if (saved.counts && saved.at && Date.now() - saved.at < MAX_AGE) return saved.counts;
    }
    const reply = await fetch(API, { headers: { Accept: "application/vnd.github+json" } });
    if (!reply.ok) return null;
    const releases = (await reply.json()) as { assets: { name: string; download_count: number }[] }[];
    const counts: Counts = { total: 0, windows: 0, mac: 0, linux: 0 };
    for (const { assets } of releases)
      for (const { name, download_count: n } of assets) {
        if (name.endsWith(".sha256")) continue;
        if (name.endsWith(".exe")) counts.windows += n;
        else if (name.endsWith(".dmg")) counts.mac += n;
        else if (name.endsWith(".tar.gz")) counts.linux += n;
        else continue;
        counts.total += n;
      }
    sessionStorage.setItem(KEY, JSON.stringify({ at: Date.now(), counts }));
    return counts;
  } catch {
    return null;
  }
}

/** Counts up to `to` once it scrolls into view. */
function useCountUp(to: number, go: boolean) {
  const still = useReducedMotion();
  const [now, setNow] = useState(0);
  useEffect(() => {
    if (!go) return;
    if (still) return setNow(to);
    let frame = 0;
    const start = performance.now();
    const step = (t: number) => {
      const p = Math.min(1, (t - start) / 1600);
      setNow(Math.round(to * (1 - Math.pow(1 - p, 4))));
      if (p < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [to, go, still]);
  return now;
}

const WindowsIcon = () => <svg viewBox="0 0 24 24" className="size-5" fill="currentColor" aria-hidden="true"><path d="M3 5.5l7.5-1v7H3zM11.5 4.4L21 3v8.5h-9.5zM3 12.5h7.5v7L3 18.5zM11.5 12.5H21V21l-9.5-1.4z" /></svg>;
const AppleIcon = () => <svg viewBox="0 0 24 24" className="size-5" fill="currentColor" aria-hidden="true"><path d="M16.4 12.6c0-2.2 1.8-3.2 1.9-3.3-1-1.5-2.6-1.7-3.2-1.7-1.4-.1-2.7.8-3.4.8s-1.8-.8-3-.8c-1.5 0-3 .9-3.8 2.3-1.6 2.8-.4 7 1.2 9.3.8 1.1 1.700 2.400 2.900 2.300 1.200 0 1.600-.7 3-.7s1.800.7 3 .7c1.300 0 2.100-1.100 2.800-2.200.9-1.300 1.200-2.500 1.300-2.600-.1 0-2.700-1-2.700-4.100zM14.200 6c.6-.8 1.100-1.800 1-2.900-.9 0-2 .6-2.700 1.400-.6.700-1.100 1.800-1 2.800 1 .1 2-.5 2.700-1.300z" /></svg>;
const LinuxIcon = () => <svg viewBox="0 0 24 24" className="size-5" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 3c-2.200 0-3 2-3 4.500 0 1.500-.5 2.500-1.500 4C6.500 13.500 6 15.500 6 17c0 2 1.500 3 3.500 3h5c2 0 3.500-1 3.500-3 0-1.500-.5-3.500-1.500-5.500-1-1.500-1.500-2.500-1.500-4C15 5 14.200 3 12 3zM10.500 7.500h.01M13.500 7.500h.01M10.500 10c.9.700 2.100.7 3 0" /></svg>;

/** "People who have downloaded so far", on a liquid blue glass card. Hidden if the count cannot be read. */
export function DownloadCount() {
  const [counts, setCounts] = useState<Counts | null>(null);
  useEffect(() => void load().then(setCounts), []);
  return counts && counts.total > 0 ? <Slab counts={counts} /> : null;
}

function Slab({ counts }: { counts: Counts }) {
  const [ref, seen] = useInView<HTMLElement>();
  const total = useCountUp(counts.total, seen);
  const rows = [
    { name: "Windows", n: counts.windows, icon: <WindowsIcon /> },
    { name: "Mac", n: counts.mac, icon: <AppleIcon /> },
    { name: "Linux", n: counts.linux, icon: <LinuxIcon /> },
  ];
  return (
    <section ref={ref} aria-label="Downloads so far" className="pb-[120px] max-sm:pb-14">
      <div className="wrap">
        <Reveal className="download-glass mx-auto max-w-[920px] rounded-card p-10 text-center max-sm:p-6">
          <h2 className="text-lead font-semibold text-ink-2">Downloaded so far</h2>
          <p className="mt-2 text-[clamp(4rem,12vw,8.5rem)] font-extrabold leading-none tracking-[-0.05em] [font-variant-numeric:lining-nums_tabular-nums] download-number" aria-label={`${counts.total} downloads`}>{total.toLocaleString()}</p>
          <ul className="mt-9 flex flex-wrap items-center justify-center gap-4 p-0 [list-style:none]">
            {rows.map((r) => (
              <li key={r.name} className="glass flex min-w-[140px] items-center justify-center gap-3 rounded-full px-5 py-3 text-ink">
                {r.icon}
                <span className="font-semibold [font-variant-numeric:tabular-nums]">{r.n.toLocaleString()}</span>
                <span className="text-sm text-muted">{r.name}</span>
              </li>
            ))}
          </ul>
          <p className="mt-6 text-sm text-muted">Counted from the GitHub releases, every version.</p>
        </Reveal>
      </div>
    </section>
  );
}
