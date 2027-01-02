import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api";
import { Dialog } from "./Dialog";
import { useDialogs } from "./dialogState";
import { useToast } from "./Toast";

type Monitor = { id: string; name: string; x: number; y: number; width: number; height: number; primary: boolean; number: number };
type Virtual = { id: string; kind: "ndi" | "placeholder"; name: string; size: string; width: number; height: number; fps: number };
type Output = { monitors: Monitor[]; open: boolean; supported: boolean; virtual: Virtual[]; ndi: boolean; virtual_error?: string };
type Made = { kind: "ndi" | "placeholder"; size: string; fps: number };
/** What "New NDI" offers, as in ProPresenter: a size and a frame rate. */
const NDI_SIZES: [string, number][] = [["720p", 30], ["720p", 60], ["1080p", 25], ["1080p", 30], ["1080p", 50], ["1080p", 60], ["4K", 30]];
type Look = {
  screen_output: string;
  screen_fullscreen: boolean;
  screen_ratio: string;
  screen_fit: string;
  screen_color: string;
  screen_test: string;
};
type Tab = "hardware" | "colour" | "test";

const TABS: [Tab, string][] = [["hardware", "Hardware"], ["colour", "Colour"], ["test", "Test Patterns"]];
const PATTERNS: [string, string][] = [["", "Off"], ["bars", "Colour bars"], ["grid", "Grid"], ["white", "White"]];

/** The outputs as a list, grouped as in ProPresenter: System (monitors), NDI and Placeholder. */
function MonitorPicker({ monitors, virtual, ndi, chosen, chosenVirtual, onPick, onPickVirtual, onAdd, onRemove }: {
  monitors: Monitor[]; virtual: Virtual[]; ndi: boolean; chosen: Monitor | null; chosenVirtual: Virtual | null;
  onPick: (m: Monitor) => void; onPickVirtual: (v: Virtual) => void; onAdd: (made: Made) => void; onRemove: (v: Virtual) => void;
}) {
  const [open, setOpen] = useState(false);
  const [sub, setSub] = useState(false);
  const holder = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const away = (e: PointerEvent) => { if (!holder.current?.contains(e.target as Node)) setOpen(false); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") { e.stopPropagation(); setOpen(false); } };
    document.addEventListener("pointerdown", away);
    document.addEventListener("keydown", esc, true);
    return () => { document.removeEventListener("pointerdown", away); document.removeEventListener("keydown", esc, true); };
  }, [open]);
  const made = (kind: "ndi" | "placeholder") => virtual.filter((v) => v.kind === kind);
  const row = (v: Virtual) => (
    <div key={v.id} className={`sc-out${v.id === chosenVirtual?.id ? " on" : ""}`}>
      <button type="button" role="option" aria-selected={v.id === chosenVirtual?.id} onClick={() => { onPickVirtual(v); setOpen(false); }}>
        <i className="sc-check-mark">{v.id === chosenVirtual?.id ? "\u2713" : ""}</i>
        <span className="sc-picker-name">{v.name}<small>{v.kind === "ndi" ? `${v.size}${v.fps}` : "No picture is sent"}</small></span>
      </button>
      <button type="button" className="sc-out-remove" aria-label={`Remove ${v.name}`} title="Remove" onClick={() => onRemove(v)}>&times;</button>
    </div>
  );
  return (
    <div className="sc-picker" ref={holder}>
      <button type="button" className="sc-picker-button" aria-haspopup="listbox" aria-expanded={open} onClick={() => setOpen((o) => !o)}>
        <span>
          {chosenVirtual ? chosenVirtual.name : chosen ? `${chosen.number}. ${chosen.name} (${chosen.width} x ${chosen.height})` : "Main screen"}
        </span>
      </button>
      {open && (
        <div className="sc-picker-list" role="listbox">
          <h5>System</h5>
          {monitors.map((m) => (
            <button key={m.id} type="button" role="option" aria-selected={m.id === chosen?.id} className={m.id === chosen?.id ? "on" : ""} onClick={() => { onPick(m); setOpen(false); }}>
              <i className="sc-check-mark">{m.id === chosen?.id ? "\u2713" : ""}</i>
              <span className="sc-thumb" style={{ aspectRatio: `${m.width} / ${m.height}` }} />
              <span className="sc-picker-name">{m.number}. {m.name}<small>{m.width} x {m.height}{m.primary ? " \u00b7 main" : ""}</small></span>
            </button>
          ))}
          {monitors.length === 0 && <p className="sc-picker-empty">This computer does not list its monitors.</p>}
          {ndi && (
            <>
              <h5>NDI</h5>
              {made("ndi").map(row)}
              <div className="sc-new">
                <button type="button" aria-expanded={sub} onClick={() => setSub((o) => !o)}>New NDI <span aria-hidden>&rsaquo;</span></button>
                {sub && (
                  <div className="sc-sizes">
                    {NDI_SIZES.map(([size, fps]) => (
                      <button key={`${size}${fps}`} type="button" onClick={() => { onAdd({ kind: "ndi", size, fps }); setSub(false); }}>{size}{fps}</button>
                    ))}
                  </div>
                )}
              </div>
            </>
          )}
          <h5>Placeholder</h5>
          {made("placeholder").map(row)}
          <div className="sc-new">
            <button type="button" onClick={() => onAdd({ kind: "placeholder", size: "1080p", fps: 30 })}>New Placeholder</button>
          </div>
        </div>
      )}
    </div>
  );
}

function Switch({ on, label, onChange }: { on: boolean; label: string; onChange: () => void }) {
  return (
    <button type="button" role="switch" aria-checked={on} aria-label={label} className={`sc-switch${on ? " on" : ""}`} onClick={onChange}>
      <span />
    </button>
  );
}

/** Screen Configuration, as in ProPresenter: the monitors, which one is the live screen, and how it looks. */
export function ScreensDialog() {
  const dialogs = useDialogs();
  const open = dialogs.current === "screens";
  const { toast } = useToast();
  const [output, setOutput] = useState<Output>({ monitors: [], open: false, supported: true, virtual: [], ndi: false });
  const [look, setLook] = useState<Look | null>(null);
  const [tab, setTab] = useState<Tab>("hardware");

  const load = useCallback(async () => {
    const [found, settings] = await Promise.all([api<Output>("GET", "/output"), api<Look>("GET", "/settings")]);
    setOutput(found);
    setLook(settings);
  }, []);

  useEffect(() => {
    if (!open) return;
    setTab(dialogs.page === "test" ? "test" : "hardware");
    void load().catch(() => toast("Could not read the screens.", true));
    const timer = window.setInterval(() => void api<{ open: boolean }>("GET", "/output/status").then((s) => setOutput((o) => ({ ...o, open: s.open }))).catch(() => {}), 2000);
    return () => window.clearInterval(timer);
  }, [open, load, toast, dialogs.page]);

  // Ctrl+Alt+1 opens this window from anywhere.
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.ctrlKey && event.altKey && event.key === "1") {
        event.preventDefault();
        dialogs.open("screens");
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [dialogs]);

  const change = async (values: Partial<Look>) => {
    setLook((was) => (was ? { ...was, ...values } : was));
    try {
      await api("PATCH", "/settings", values);
    } catch {
      toast("Could not save that.", true);
    }
  };

  const close = () => {
    // A test pattern covers the words: never leave one on.
    if (look?.screen_test) void api("PATCH", "/settings", { screen_test: "" });
    dialogs.close();
  };

  const monitors = output.monitors;
  const chosenVirtual = output.virtual.find((v) => v.id === look?.screen_output) ?? null;
  const chosen = chosenVirtual
    ? null
    : monitors.find((m) => m.id === look?.screen_output) ?? monitors.find((m) => !m.primary) ?? monitors[0] ?? null;

  const toggleLive = async () => {
    try {
      if (output.open) {
        await api("POST", "/output/close");
        setOutput((o) => ({ ...o, open: false }));
      } else {
        await api("POST", "/output/open", { monitor: chosenVirtual?.id ?? chosen?.id ?? "" });
        setOutput((o) => ({ ...o, open: true }));
      }
    } catch {
      toast("The live screen could not be opened here. Use the Live button.", true);
    }
  };

  const pick = async (monitor: Monitor) => {
    await change({ screen_output: monitor.id });
    if (output.open) {
      // The screen moves to the monitor chosen.
      await api("POST", "/output/close").catch(() => {});
      await api("POST", "/output/open", { monitor: monitor.id }).catch(() => {});
    }
  };

  const pickVirtual = async (v: Virtual) => {
    await change({ screen_output: v.id });
    if (output.open) {
      await api("POST", "/output/close").catch(() => {});
      await api("POST", "/output/open", { monitor: v.id }).catch(() => {});
    }
  };

  const addVirtual = async (made: Made) => {
    try {
      const v = await api<Virtual>("POST", "/output/virtual", made);
      setOutput((o) => ({ ...o, virtual: [...o.virtual, v] }));
      // Making an output does not switch to it: Live keeps opening where it did until you choose the new one.
      toast(`${v.name} is ready. Choose it in the Output list to send the screen there.`);
    } catch {
      toast("That output could not be made.", true);
    }
  };

  const removeVirtual = async (v: Virtual) => {
    await api("DELETE", `/output/virtual?id=${encodeURIComponent(v.id)}`).catch(() => {});
    setOutput((o) => ({ ...o, virtual: o.virtual.filter((x) => x.id !== v.id), open: v.id === look?.screen_output ? false : o.open }));
    if (v.id === look?.screen_output) await change({ screen_output: "" });
  };

  const identify = async () => {
    try {
      const ask = (window as unknown as { getScreenDetails?: () => Promise<{ screens: (Screen & { availLeft: number; availTop: number })[] }> }).getScreenDetails;
      if (!ask) throw new Error("not supported");
      const { screens } = await ask.call(window);
      screens.forEach((s, index) => {
        const box = window.open("", `nnwom-id-${index}`, `popup,left=${s.availLeft + 40},top=${s.availTop + 40},width=260,height=200`);
        if (!box) return;
        box.document.write(`<body style="margin:0;background:#222;color:#fff;display:grid;place-items:center;font:700 110px system-ui">${index + 1}</body>`);
        window.setTimeout(() => box.close(), 3000);
      });
    } catch {
      toast("This browser cannot show a number on each screen.", true);
    }
  };

  // The monitors drawn where they sit, so the one chosen can be clicked.
  const left = Math.min(0, ...monitors.map((m) => m.x));
  const top = Math.min(0, ...monitors.map((m) => m.y));
  const wide = Math.max(1, ...monitors.map((m) => m.x + m.width)) - left;
  const high = Math.max(1, ...monitors.map((m) => m.y + m.height)) - top;

  return (
    <Dialog id="screens" open={open} onClose={close}>
      <h2>Screen Configuration</h2>
      {look && (
        <div className="sc">
          <aside className="sc-side">
            <div className="sc-group">
              <Switch on={output.open} label="Show the live screen" onChange={() => void toggleLive()} />
              <strong>Audience</strong>
            </div>
            <div className="sc-screen on">
              <b>Screen</b>
              <small>{chosen ? `${chosen.width} x ${chosen.height}` : "1920 x 1080"}</small>
            </div>
            <div className="sc-group">
              <button type="button" className="sc-open" onClick={() => document.getElementById("open-stage")?.click()}>Open</button>
              <strong>Stage</strong>
            </div>
            <div className="sc-spacer" />
            <div className="sc-identify">
              <span>Identify Screens</span>
              <button type="button" className="compact" onClick={() => void identify()}>Show</button>
            </div>
            <button type="button" className="sc-patterns" onClick={() => setTab("test")}>Test Patterns</button>
          </aside>

          <section className="sc-main">
            <header>
              <div>
                <h3>Screen</h3>
                <small>{chosenVirtual ? (chosenVirtual.kind === "ndi" ? `${chosenVirtual.width} x ${chosenVirtual.height}` : "No picture is sent") : chosen ? `${chosen.width} x ${chosen.height}` : "Size follows the monitor"}</small>
              </div>
            </header>

            <div className="sc-map" aria-label="Monitors">
              {chosenVirtual && (
                <button type="button" className="on" style={{ left: 0, top: 0, width: "100%", height: "100%" }}>
                  <b>{chosenVirtual.kind === "ndi" ? "NDI" : "-"}</b>
                  <span>{chosenVirtual.name}</span>
                  <small>{chosenVirtual.kind === "ndi" ? `${chosenVirtual.width} x ${chosenVirtual.height} \u00b7 ${chosenVirtual.fps} frames a second` : "Placeholder"}</small>
                </button>
              )}
              {!chosenVirtual && monitors.length === 0 && <p>This computer does not list its monitors. The live screen opens on the main one.</p>}
              {!chosenVirtual && monitors.map((m) => (
                <button
                  key={m.id}
                  type="button"
                  className={m.id === chosen?.id ? "on" : ""}
                  style={{ left: `${((m.x - left) / wide) * 100}%`, top: `${((m.y - top) / high) * 100}%`, width: `${(m.width / wide) * 100}%`, height: `${(m.height / high) * 100}%` }}
                  onClick={() => void pick(m)}
                >
                  <b>{m.number}</b>
                  <span>{m.name}</span>
                  <small>{m.width} x {m.height}{m.primary ? " · main" : ""}</small>
                </button>
              ))}
            </div>

            <h4>{chosenVirtual?.name ?? chosen?.name ?? "Screen"}</h4>
            <div className="sc-tabs" role="tablist">
              {TABS.map(([id, label]) => (
                <button key={id} type="button" role="tab" aria-selected={tab === id} className={tab === id ? "on" : ""} onClick={() => setTab(id)}>{label}</button>
              ))}
            </div>

            <div className="sc-panel">
              {tab === "hardware" && (
                <>
                  <div className="sc-grid">
                    <div className="sc-field">
                      <span>Output</span>
                      <MonitorPicker
                        monitors={monitors} virtual={output.virtual} ndi={output.ndi} chosen={chosen} chosenVirtual={chosenVirtual}
                        onPick={(m) => void pick(m)} onPickVirtual={(v) => void pickVirtual(v)} onAdd={(m) => void addVirtual(m)} onRemove={(v) => void removeVirtual(v)}
                      />
                    </div>
                    <label>
                      <span>Output Target</span>
                      <select value={look.screen_ratio} onChange={(e) => void change({ screen_ratio: e.target.value })}>
                        <option value="auto">Full</option>
                        <option value="16:9">16:9 widescreen</option>
                        <option value="16:10">16:10</option>
                        <option value="4:3">4:3</option>
                      </select>
                    </label>
                    <label>
                      <span>Pictures and videos</span>
                      <select value={look.screen_fit} onChange={(e) => void change({ screen_fit: e.target.value })}>
                        <option value="fill">Fill the screen (crop the edges)</option>
                        <option value="fit">Fit (show the whole picture)</option>
                        <option value="stretch">Stretch</option>
                      </select>
                    </label>
                  </div>
                  <label className="sc-check">
                    <input type="checkbox" checked={look.screen_fullscreen} onChange={(e) => void change({ screen_fullscreen: e.target.checked })} />
                    Live opens the screen full size by itself
                  </label>
                  {chosenVirtual?.kind === "ndi" && (
                    <p className="sc-note">
                      Turn the Audience switch on and this shows as the NDI source {chosenVirtual.name} to OBS, vMix and other computers on this network.
                    </p>
                  )}
                  {chosenVirtual?.kind === "placeholder" && <p className="sc-note">A placeholder is a screen with no picture. Use it to set things up without a projector.</p>}
                  {output.virtual_error && <p className="sc-note">{output.virtual_error}</p>}
                  <p className="sc-note">
                    Slides are laid out for a 1920 x 1080 screen and scaled to any monitor. Press Esc on the live screen, or Live again, to close it.
                  </p>
                </>
              )}
              {tab === "colour" && (
                <div className="sc-grid">
                  <label>
                    <span>Screen colour</span>
                    <input type="color" value={look.screen_color} onChange={(e) => void change({ screen_color: e.target.value })} />
                  </label>
                  <p className="sc-note">Shows where a picture or a fixed shape does not reach the edges.</p>
                </div>
              )}
              {tab === "test" && (
                <>
                  <div className="sc-patterns-row">
                    {PATTERNS.map(([id, label]) => (
                      <button key={id || "off"} type="button" className={look.screen_test === id ? "on" : ""} disabled={!output.open && id !== ""} onClick={() => void change({ screen_test: id })}>
                        {label}
                      </button>
                    ))}
                  </div>
                  <p className="sc-note">{output.open ? "The pattern shows on the live screen until you press Off or close this window." : "Turn on the Audience screen first."}</p>
                </>
              )}
            </div>
          </section>
        </div>
      )}
      <div className="buttons">
        <button type="button" className="primary" onClick={close}>OK</button>
      </div>
    </Dialog>
  );
}
