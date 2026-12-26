import { useEffect, useRef, useState } from "react";
import { ToolIcon } from "./icons";
import { useDialogs } from "./dialogState";
import { useOp } from "./store";
import { useToast } from "./Toast";
import { api } from "./api";
import { useAlertTemplates } from "./AlertsDialog";

/** The Alerts button: ready-made alerts to show at once, and the way to edit them. */
export function AlertsButton() {
  const dialogs = useDialogs();
  const op = useOp();
  const { toast } = useToast();
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLSpanElement>(null);
  const { templates, reload } = useAlertTemplates();
  const showing = Boolean(op.alerts?.message || op.alerts?.nursery || op.live?.countdown_end);

  useEffect(() => {
    if (!open) return;
    void reload();
    const away = (event: PointerEvent) => {
      if (!box.current?.contains(event.target as Node)) setOpen(false);
    };
    const key = (event: KeyboardEvent) => event.key === "Escape" && setOpen(false);
    document.addEventListener("pointerdown", away);
    document.addEventListener("keydown", key);
    return () => {
      document.removeEventListener("pointerdown", away);
      document.removeEventListener("keydown", key);
    };
  }, [open, reload]);

  const run = (work: () => unknown) => {
    setOpen(false);
    void Promise.resolve(work()).catch((problem: unknown) => toast(problem instanceof Error ? problem.message : "That did not work.", true));
  };

  return (
    <span ref={box} className="al-anchor">
      <button
        id="open-alerts"
        type="button"
        data-tool="alerts"
        title="Alerts and timer"
        aria-haspopup="menu"
        aria-expanded={open}
        className={showing ? "on" : ""}
        onClick={() => setOpen(!open)}
      >
        <ToolIcon name="alerts" />
        <span className="label">Alerts</span>
      </button>
      {open && (
        <div className="al-dropdown" role="menu">
          {templates.map((t) => (
            <button key={t.id} type="button" role="menuitem" onClick={() => run(() => api("POST", "/alerts/message", { template: t.id }))}>
              {t.name}
            </button>
          ))}
          <hr />
          <button type="button" role="menuitem" onClick={() => run(() => dialogs.open("alert-simple"))}>Add simple message alert…</button>
          <button type="button" role="menuitem" onClick={() => run(() => dialogs.open("alerts"))}>Create/Edit alert template…</button>
          <hr />
          <button type="button" role="menuitem" onClick={() => run(() => dialogs.open("countdown"))}>Timer on the whole screen…</button>
          <button type="button" role="menuitem" disabled={!showing} onClick={() => run(async () => {
            await api("DELETE", "/alerts");
            if (op.live?.countdown_end) await op.liveCommand("countdown", { value: false });
          })}>Clear all alerts</button>
        </div>
      )}
    </span>
  );
}
