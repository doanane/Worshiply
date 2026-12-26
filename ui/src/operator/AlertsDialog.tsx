import { useCallback, useEffect, useRef, useState } from "react";
import { Dialog } from "./Dialog";
import { useDialogs } from "./dialogState";
import { useOp } from "./store";
import { useToast } from "./Toast";
import { api } from "./api";

export type AlertTemplate = {
  id: string;
  name: string;
  text: string;
  font: string;
  color: string;
  bold: boolean;
  italic: boolean;
  underline: boolean;
  shadow: boolean;
  outline: boolean;
  method: "static" | "scrolling" | "needed";
  align: "left" | "center" | "right";
  count: string;
  token: string;
  minutes: number;
};

const FONTS = ["Noto Sans", "Arial", "Calibri", "Georgia", "Times New Roman", "Trebuchet MS", "Verdana", "Impact"];
const COUNTS = ["1", "2", "3", "4", "5", "6", "7", "8", "9"];

/** The saved alerts, loaded again whenever a dialog needs them. */
export function useAlertTemplates() {
  const [templates, setTemplates] = useState<AlertTemplate[]>([]);
  const reload = useCallback(async () => {
    const got = await api<{ templates: AlertTemplate[] }>("GET", "/alerts").catch(() => null);
    if (got) setTemplates(got.templates);
  }, []);
  useEffect(() => void reload(), [reload]);
  return { templates, reload, setTemplates };
}

const blank = (): AlertTemplate => ({
  id: `a${Date.now().toString(36)}`,
  name: "",
  text: "",
  font: "Noto Sans",
  color: "#ffffff",
  bold: true,
  italic: false,
  underline: false,
  shadow: true,
  outline: false,
  method: "scrolling",
  align: "center",
  count: "2",
  token: "cdtimer",
  minutes: 5,
});

/** The Live Alert Editor: the nursery call, and the message alerts ready to show. */
export function AlertsDialog() {
  const dialogs = useDialogs();
  const op = useOp();
  const { toast } = useToast();
  const open = dialogs.current === "alerts";
  const { templates, reload, setTemplates } = useAlertTemplates();
  const [picked, setPicked] = useState("");
  const [nursery, setNursery] = useState("");
  const [editing, setEditing] = useState<AlertTemplate | null>(null);
  const [minutes, setMinutes] = useState("");

  useEffect(() => {
    if (open) void reload();
  }, [open, reload]);

  const chosen = templates.find((t) => t.id === picked) ?? null;
  const timed = chosen ? chosen.text.includes(`{${chosen.token}}`) : false;
  const failed = (problem: unknown) => toast(problem instanceof Error ? problem.message : "That did not work.", true);

  const save = async (next: AlertTemplate[]) => {
    try {
      await api("PUT", "/alerts/templates", { templates: next });
      setTemplates(next);
    } catch (problem) {
      failed(problem);
    }
  };

  const done = async (template: AlertTemplate) => {
    const exists = templates.some((t) => t.id === template.id);
    await save(exists ? templates.map((t) => (t.id === template.id ? template : t)) : [...templates, template]);
    setPicked(template.id);
    setEditing(null);
  };

  const remove = () => {
    if (!chosen) return;
    void save(templates.filter((t) => t.id !== chosen.id));
    setPicked("");
  };

  const show = async () => {
    if (!chosen) return;
    try {
      await api("POST", "/alerts/message", { template: chosen.id, minutes: timed && minutes ? Number(minutes) : undefined });
    } catch (problem) {
      failed(problem);
    }
  };

  return (
    <Dialog id="alerts" open={open} onClose={dialogs.close}>
      <h2>Live Alert Editor</h2>
      <div className="al-grid">
        <section className="al-box">
          <h3>Nursery Alert</h3>
          <form
            className="al-row"
            onSubmit={(event) => {
              event.preventDefault();
              if (!nursery.trim()) return;
              api("POST", "/alerts/nursery", { text: nursery.trim() }).then(() => setNursery(""), failed);
            }}
          >
            <input type="text" maxLength={60} placeholder="Number or name" value={nursery} onChange={(e) => setNursery(e.target.value)} aria-label="Nursery call" />
            <button type="submit" disabled={!nursery.trim()}>Add</button>
            <button type="button" disabled={!op.alerts?.nursery} onClick={() => void api("DELETE", "/alerts/nursery").catch(failed)}>Remove</button>
          </form>
          <p className="al-note">Calls a parent to the nursery. It shows in the corner of the screen.</p>
        </section>
        <section className="al-box">
          <h3>Message Alert</h3>
          <div className="al-list" role="listbox" aria-label="Alert templates">
            {templates.map((t) => (
              <button
                key={t.id}
                type="button"
                role="option"
                aria-selected={t.id === picked}
                className={t.id === picked ? "on" : ""}
                onClick={() => setPicked(t.id)}
                onDoubleClick={() => void show()}
              >
                {t.name}
              </button>
            ))}
          </div>
          <div className="al-row">
            <button type="button" title="New alert" aria-label="New alert" onClick={() => setEditing(blank())}>+</button>
            <button type="button" title="Delete alert" aria-label="Delete alert" disabled={!chosen} onClick={remove}>−</button>
            <button type="button" disabled={!chosen} onClick={() => chosen && setEditing({ ...chosen })}>Edit…</button>
            {timed && (
              <label className="al-minutes">
                Minutes
                <input type="number" min={1} max={720} placeholder={String(chosen?.minutes ?? 5)} value={minutes} onChange={(e) => setMinutes(e.target.value)} />
              </label>
            )}
          </div>
          <div className="al-row">
            <button type="button" disabled={!chosen} onClick={() => void show()}>Show alert</button>
            <button type="button" disabled={!op.alerts?.message} onClick={() => void api("DELETE", "/alerts/message").catch(failed)}>Remove alert</button>
          </div>
        </section>
      </div>
      <div className="bar">
        <button type="button" onClick={() => void api("DELETE", "/alerts").catch(failed)}>Clear all alerts</button>
        <span className="grow" />
        <button type="button" onClick={dialogs.close}>Close</button>
      </div>
      <AlertEditor template={editing} onCancel={() => setEditing(null)} onOk={(t) => void done(t)} />
    </Dialog>
  );
}

/** The Edit Alert box: the words, how they look and how they move. */
function AlertEditor({ template, onCancel, onOk }: { template: AlertTemplate | null; onCancel: () => void; onOk: (template: AlertTemplate) => void }) {
  const [draft, setDraft] = useState<AlertTemplate>(blank());
  const words = useRef<HTMLTextAreaElement>(null);
  const [tokens, setTokens] = useState(false);

  useEffect(() => {
    if (template) setDraft(template);
    setTokens(false);
  }, [template]);

  const set = <K extends keyof AlertTemplate>(key: K, value: AlertTemplate[K]) => setDraft((d) => ({ ...d, [key]: value }));
  const insert = (token: string) => {
    const box = words.current;
    const at = box ? box.selectionStart : draft.text.length;
    const end = box ? box.selectionEnd : at;
    set("text", `${draft.text.slice(0, at)}{${token}}${draft.text.slice(end)}`);
    setTokens(false);
    box?.focus();
  };
  const style = (key: "bold" | "italic" | "underline" | "shadow" | "outline", label: string, title: string, look: string) => (
    <button type="button" className={`al-style ${draft[key] ? "on" : ""}`} aria-pressed={draft[key]} title={title} onClick={() => set(key, !draft[key])}>
      <span style={{ fontWeight: look === "b" ? 700 : 400, fontStyle: look === "i" ? "italic" : "normal", textDecoration: look === "u" ? "underline" : "none" }}>{label}</span>
    </button>
  );
  const ready = draft.name.trim() && draft.text.trim();

  return (
    <Dialog id="alert-edit" className="narrow" open={template !== null} onClose={onCancel}>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          if (ready) onOk({ ...draft, name: draft.name.trim(), token: draft.token.trim() || "cdtimer" });
        }}
      >
        <h2>Edit Alert</h2>
        <div className="grid">
          <label htmlFor="ae-name">Alert Name</label>
          <input id="ae-name" type="text" maxLength={60} value={draft.name} onChange={(e) => set("name", e.target.value)} autoFocus />
          <label htmlFor="ae-text">Message</label>
          <div className="al-compose">
            <div className="al-tools">
              <select aria-label="Font" value={draft.font} onChange={(e) => set("font", e.target.value)}>
                {FONTS.map((f) => <option key={f}>{f}</option>)}
              </select>
              <input type="color" aria-label="Colour" value={draft.color} onChange={(e) => set("color", e.target.value)} />
              {style("bold", "B", "Bold", "b")}
              {style("italic", "I", "Italic", "i")}
              {style("underline", "U", "Underline", "u")}
              {style("shadow", "S", "Shadow", "s")}
              {style("outline", "O", "Outline", "o")}
              <span className="al-menu">
                <button type="button" onClick={() => setTokens(!tokens)} aria-expanded={tokens}>Tokens</button>
                {tokens && (
                  <div className="al-pop">
                    <button type="button" onClick={() => insert(draft.token || "cdtimer")}>Timer {`{${draft.token || "cdtimer"}}`}</button>
                    <button type="button" onClick={() => insert("time")}>Time of day {"{time}"}</button>
                    <button type="button" onClick={() => insert("date")}>Date {"{date}"}</button>
                  </div>
                )}
              </span>
              <button type="button" onClick={() => setDraft((d) => ({ ...d, font: "Noto Sans", color: "#ffffff", bold: true, italic: false, underline: false, shadow: true, outline: false }))}>Reset Styles</button>
            </div>
            <textarea
              id="ae-text"
              ref={words}
              rows={4}
              maxLength={500}
              value={draft.text}
              onChange={(e) => set("text", e.target.value)}
              style={{
                fontFamily: draft.font,
                color: draft.color,
                fontWeight: draft.bold ? 700 : 400,
                fontStyle: draft.italic ? "italic" : "normal",
                textDecoration: draft.underline ? "underline" : "none",
                textShadow: draft.shadow ? "1px 1px 2px #000" : "none",
                WebkitTextStroke: draft.outline ? "1px #000" : undefined,
                textAlign: draft.align,
              }}
            />
          </div>
          <label htmlFor="ae-method">Display Method</label>
          <select id="ae-method" value={draft.method} onChange={(e) => set("method", e.target.value as AlertTemplate["method"])}>
            <option value="static">Static</option>
            <option value="scrolling">Scrolling</option>
            <option value="needed">Scrolling when needed</option>
          </select>
          <label htmlFor="ae-align">Text Alignment</label>
          <select id="ae-align" value={draft.align} disabled={draft.method !== "static"} onChange={(e) => set("align", e.target.value as AlertTemplate["align"])}>
            <option value="left">Left</option>
            <option value="center">Center</option>
            <option value="right">Right</option>
          </select>
          <label htmlFor="ae-count">Display Count</label>
          <select id="ae-count" value={draft.count} onChange={(e) => set("count", e.target.value)}>
            {COUNTS.map((c) => <option key={c}>{c}</option>)}
            <option value="until_removed">Until I Remove</option>
            <option value="until_token">Until Token Expiration</option>
          </select>
          <label htmlFor="ae-token">Token Name</label>
          <input id="ae-token" type="text" maxLength={30} pattern="[A-Za-z0-9_]{1,30}" value={draft.token} onChange={(e) => set("token", e.target.value.replace(/[^A-Za-z0-9_]/g, ""))} />
          <label htmlFor="ae-minutes">Timer Minutes</label>
          <input id="ae-minutes" type="number" min={1} max={720} value={draft.minutes} onChange={(e) => set("minutes", Math.max(1, Math.min(720, Number(e.target.value) || 1)))} />
        </div>
        <div className="bar">
          <span className="grow" />
          <button type="submit" disabled={!ready}>OK</button>
          <button type="button" onClick={onCancel}>Cancel</button>
        </div>
      </form>
    </Dialog>
  );
}

/** Words typed on the spot: shown once, not saved. */
export function SimpleAlertDialog() {
  const dialogs = useDialogs();
  const { toast } = useToast();
  const open = dialogs.current === "alert-simple";
  const [text, setText] = useState("");
  const [method, setMethod] = useState("scrolling");
  const [count, setCount] = useState("2");

  const show = (event: React.FormEvent) => {
    event.preventDefault();
    if (!text.trim()) return;
    api("POST", "/alerts/message", { text: text.trim(), method, count }).then(
      () => dialogs.close(),
      (problem) => toast(problem instanceof Error ? problem.message : "That did not work."),
    );
  };

  return (
    <Dialog id="alert-simple" className="narrow" open={open} onClose={dialogs.close}>
      <form onSubmit={show}>
        <h2>Message Alert</h2>
        <div className="grid">
          <label htmlFor="as-text">Message</label>
          <textarea id="as-text" rows={3} maxLength={500} value={text} onChange={(e) => setText(e.target.value)} autoFocus />
          <label htmlFor="as-method">Display Method</label>
          <select id="as-method" value={method} onChange={(e) => setMethod(e.target.value)}>
            <option value="static">Static</option>
            <option value="scrolling">Scrolling</option>
            <option value="needed">Scrolling when needed</option>
          </select>
          <label htmlFor="as-count">Display Count</label>
          <select id="as-count" value={count} onChange={(e) => setCount(e.target.value)}>
            {COUNTS.map((c) => <option key={c}>{c}</option>)}
            <option value="until_removed">Until I Remove</option>
          </select>
        </div>
        <div className="bar">
          <span className="grow" />
          <button type="submit" disabled={!text.trim()}>Show</button>
          <button type="button" onClick={dialogs.close}>Cancel</button>
        </div>
      </form>
    </Dialog>
  );
}
