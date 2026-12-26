import { useEffect, useMemo, useState, type ReactNode } from "react";
import { Dialog } from "./Dialog";
import { useDialogs } from "./dialogState";
import { useOp } from "./store";
import { useToast } from "./Toast";
import { api } from "./api";
import { SlideView } from "../slide/SlideView";

type Monitor = { id: string; name: string; width: number; height: number; primary: boolean; number: number };

/** Every setting this window shows. The window works on a copy: OK keeps it, Cancel drops it. */
type Values = {
  screen_output: string;
  screen2_output: string;
  screen_margin_x: number;
  screen_margin_y: number;
  screen_ratio: string;
  screen_fit: string;
  screen_color: string;
  screen_fullscreen: boolean;
  lines_per_slide: number;
  font_min: number;
  same_size: boolean;
  highlight_words: boolean;
  highlight_color: string;
  scripture_verse_numbers: boolean;
  scripture_reference: string;
  scripture_per_verse: boolean;
  scripture_confirm: boolean;
  scripture_listen: boolean;
  alert_nursery_enabled: boolean;
  alert_nursery_color: string;
  alert_nursery_opacity: number;
  alert_nursery_location: string;
  alert_nursery_remove_after: number;
  alert_message_enabled: boolean;
  alert_message_color: string;
  alert_message_opacity: number;
  alert_message_location: string;
  alert_message_speed: number;
  alert_message_size: number;
  startup_live: boolean;
  auto_save_schedule: boolean;
  auto_save_online: boolean;
  check_updates: boolean;
};

const TABS = [
  ["general", "General"],
  ["song", "Song"],
  ["scripture", "Scripture"],
  ["alerts", "Alerts"],
] as const;
type Tab = (typeof TABS)[number][0];

const row = (label: string, control: ReactNode) => (
  <label className="op-row">
    <span>{label}</span>
    {control}
  </label>
);

/** Edit > Options, laid out like EasyWorship's: Main Output with its tabs, and Advanced. */
export function OptionsDialog() {
  const dialogs = useDialogs();
  const op = useOp();
  const { toast } = useToast();
  const open = dialogs.current === "options";
  const [saved, setSaved] = useState<Values | null>(null);
  const [draft, setDraft] = useState<Values | null>(null);
  const [monitors, setMonitors] = useState<Monitor[]>([]);
  const [section, setSection] = useState<"main" | "advanced">("main");
  const [tab, setTab] = useState<Tab>("general");
  const [preview, setPreview] = useState(true);

  useEffect(() => {
    if (!open) return;
    setSection("main");
    setTab("general");
    void api<Values>("GET", "/settings").then((got) => {
      setSaved(got);
      setDraft(got);
    }).catch(() => toast("Could not read the options.", true));
    void api<{ monitors: Monitor[] }>("GET", "/output").then((got) => setMonitors(got.monitors)).catch(() => {});
  }, [open, toast]);

  const set = <K extends keyof Values>(key: K, value: Values[K]) => setDraft((d) => (d ? { ...d, [key]: value } : d));
  const check = (key: keyof Values, label: string) => (
    <label className="op-check">
      <input type="checkbox" checked={Boolean(draft?.[key])} onChange={(e) => set(key, e.target.checked as never)} />
      {label}
    </label>
  );
  const pick = (key: keyof Values, options: [string, string][]) => (
    <select value={String(draft?.[key] ?? "")} onChange={(e) => set(key, e.target.value as never)}>
      {options.map(([value, name]) => <option key={value} value={value}>{name}</option>)}
    </select>
  );
  const whole = (key: keyof Values, min: number, max: number, unit = "") => (
    <span className="op-num">
      <input type="number" min={min} max={max} value={Number(draft?.[key] ?? 0)} onChange={(e) => set(key, Math.max(min, Math.min(max, Math.round(Number(e.target.value) || 0))) as never)} />
      {unit}
    </span>
  );
  const colour = (key: keyof Values) => <input type="color" value={String(draft?.[key] || "#000000")} onChange={(e) => set(key, e.target.value as never)} />;

  const changed = useMemo(() => {
    if (!saved || !draft) return {};
    const out: Record<string, unknown> = {};
    for (const key of Object.keys(draft) as (keyof Values)[]) if (draft[key] !== saved[key]) out[key] = draft[key];
    return out;
  }, [saved, draft]);

  const ok = async () => {
    if (Object.keys(changed).length) {
      try {
        await api("PATCH", "/settings", changed);
      } catch (problem) {
        toast(problem instanceof Error ? problem.message : "Could not save the options.", true);
        return;
      }
    }
    dialogs.close();
  };

  const sample = useMemo(
    () => ({
      lines: ["Amazing grace, how sweet the sound", "That saved a wretch like me"],
      settings: { ...op.settings, ...(draft ?? {}) } as never,
    }),
    [op.settings, draft],
  );

  const nurseryRemoval = draft?.alert_nursery_remove_after ?? 0;
  const pages: Record<Tab, ReactNode> = {
    general: (
      <>
        <fieldset>
          <legend>Output Monitor</legend>
          {row("Show live screen on", (
            <select value={draft?.screen_output ?? ""} onChange={(e) => set("screen_output", e.target.value)}>
              <option value="">The first monitor that is not the main one</option>
              {monitors.map((m) => <option key={m.id} value={m.id}>{`Monitor ${m.number}: ${m.name} (${m.width} x ${m.height})${m.primary ? " main" : ""}`}</option>)}
            </select>
          ))}
          {row("Show screen 2 on", (
            <select value={draft?.screen2_output ?? ""} onChange={(e) => set("screen2_output", e.target.value)}>
              <option value="">Another monitor than the live screen</option>
              {monitors.map((m) => <option key={m.id} value={m.id}>{`Monitor ${m.number}: ${m.name} (${m.width} x ${m.height})`}</option>)}
            </select>
          ))}
          {check("screen_fullscreen", "Open the live screen full size")}
          <button type="button" onClick={() => dialogs.open("screens")}>Screen Configuration…</button>
        </fieldset>
        <fieldset>
          <legend>Screen Margins</legend>
          {row("Left and right", whole("screen_margin_x", 0, 25, "%"))}
          {row("Top and bottom", whole("screen_margin_y", 0, 25, "%"))}
          <p className="op-note">Words stay inside the margins. Projectors that cut off the edges need larger ones.</p>
        </fieldset>
        <fieldset>
          <legend>Pictures and Videos</legend>
          {row("Fill the screen by", pick("screen_fit", [["fill", "Filling it (crop the edges)"], ["fit", "Showing all of it"], ["stretch", "Stretching it"]]))}
          {row("Screen shape", pick("screen_ratio", [["auto", "Match the monitor"], ["16:9", "16:9"], ["16:10", "16:10"], ["4:3", "4:3"]]))}
          {row("Screen colour", colour("screen_color"))}
        </fieldset>
      </>
    ),
    song: (
      <>
        <fieldset>
          <legend>Song Slides</legend>
          {row("Lines on a slide", whole("lines_per_slide", 1, 5))}
          {row("Smallest text", whole("font_min", 12, 120, "pt"))}
          {check("same_size", "Use one text size on every slide")}
        </fieldset>
        <fieldset>
          <legend>While Singing</legend>
          {check("highlight_words", "Colour the word being sung")}
          {row("Colour", colour("highlight_color"))}
        </fieldset>
      </>
    ),
    scripture: (
      <>
        <fieldset>
          <legend>Verses</legend>
          {check("scripture_verse_numbers", "Show verse numbers")}
          {check("scripture_per_verse", "Break to a new slide at every verse")}
          {row("Reference", pick("scripture_reference", [["bottom", "Below the verses"], ["top", "Above the verses"], ["none", "Do not show"]]))}
          <p className="op-note">These apply to passages you add from now on. The look of a passage is chosen on the Themes tab.</p>
        </fieldset>
        <fieldset>
          <legend>Listening</legend>
          {check("scripture_listen", "Offer a place that is spoken aloud")}
          {check("scripture_confirm", "Wait for me to accept it before it shows")}
        </fieldset>
      </>
    ),
    alerts: (
      <>
        <fieldset>
          <legend>Nursery Alert Options</legend>
          {check("alert_nursery_enabled", "Enable nursery alerts")}
          {row("Colour", colour("alert_nursery_color"))}
          {row("Opacity", whole("alert_nursery_opacity", 0, 100, "%"))}
          {row("Screen location", pick("alert_nursery_location", [["top-left", "Top left"], ["top-right", "Top right"], ["bottom-left", "Bottom left"], ["bottom-right", "Bottom right"]]))}
          {row("Remove after", (
            <span className="op-num">
              <input type="number" min={0} max={60} aria-label="Minutes" value={Math.floor(nurseryRemoval / 60)} onChange={(e) => set("alert_nursery_remove_after", Math.min(3600, Math.max(0, Number(e.target.value) || 0) * 60 + (nurseryRemoval % 60)))} />
              m
              <input type="number" min={0} max={59} aria-label="Seconds" value={nurseryRemoval % 60} onChange={(e) => set("alert_nursery_remove_after", Math.min(3600, Math.floor(nurseryRemoval / 60) * 60 + Math.min(59, Math.max(0, Number(e.target.value) || 0))))} />
              s
            </span>
          ))}
          <p className="op-note">0 minutes 0 seconds keeps it until you remove it.</p>
        </fieldset>
        <fieldset>
          <legend>Message Alert Options</legend>
          {check("alert_message_enabled", "Enable message alerts")}
          {row("Background", (
            <span className="op-num">
              <input type="color" value={draft?.alert_message_color || "#000000"} disabled={!draft?.alert_message_color} onChange={(e) => set("alert_message_color", e.target.value)} />
              <label className="op-check">
                <input type="checkbox" checked={!draft?.alert_message_color} onChange={(e) => set("alert_message_color", e.target.checked ? "" : "#000000")} />
                None
              </label>
            </span>
          ))}
          {row("Opacity", whole("alert_message_opacity", 0, 100, "%"))}
          {row("Screen location", pick("alert_message_location", [["top", "Top"], ["middle", "Middle"], ["bottom", "Bottom"]]))}
          {row("Text size", whole("alert_message_size", 3, 14, "% of height"))}
          {row("Scroll speed", whole("alert_message_speed", 1, 100))}
        </fieldset>
      </>
    ),
  };

  return (
    <Dialog id="options" open={open} onClose={dialogs.close}>
      <h2>Options</h2>
      <div className="op-body">
        <nav className="op-nav" aria-label="Options">
          <button type="button" className={section === "main" ? "on" : ""} onClick={() => setSection("main")}>Main Output</button>
          <button type="button" className={section === "advanced" ? "on" : ""} onClick={() => setSection("advanced")}>Advanced</button>
        </nav>
        <div className="op-page">
          {!draft ? null : section === "main" ? (
            <>
              <div className="op-tabs" role="tablist">
                {TABS.map(([id, name]) => (
                  <button key={id} type="button" role="tab" aria-selected={tab === id} className={tab === id ? "on" : ""} onClick={() => setTab(id)}>{name}</button>
                ))}
              </div>
              <div className="op-tabpage">{pages[tab]}</div>
            </>
          ) : (
            <div className="op-tabpage">
              <fieldset>
                <legend>Startup</legend>
                {check("startup_live", "Show the live screen when Worshiply starts")}
                {check("check_updates", "Look for a newer Worshiply when it starts")}
              </fieldset>
              <fieldset>
                <legend>Saving</legend>
                {check("auto_save_schedule", "Save the schedule by itself after each change")}
                {check("auto_save_online", "Keep a song found online at once")}
              </fieldset>
            </div>
          )}
        </div>
      </div>
      <div className="op-foot">
        <div className="op-view">
          {preview && <div className="op-thumb"><SlideView content={sample} video="still" className="h-full w-full" /></div>}
          <label className="op-check"><input type="checkbox" checked={preview} onChange={(e) => setPreview(e.target.checked)} />Preview Output</label>
        </div>
        <span className="grow" />
        <button type="button" onClick={() => void ok()}>OK</button>
        <button type="button" onClick={dialogs.close}>Cancel</button>
      </div>
    </Dialog>
  );
}
