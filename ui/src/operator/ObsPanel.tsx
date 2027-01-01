import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api";
import { useToast } from "./Toast";

type Obs = {
  connected: boolean;
  error?: string;
  version?: string;
  scenes?: string[];
  scene?: string;
  streaming?: boolean;
  recording?: boolean;
};

type Saved = {
  obs_address: string;
  obs_password: string;
  obs_auto: boolean;
  obs_scene_song: string;
  obs_scene_scripture: string;
  obs_scene_media: string;
};

const AUTO = [
  ["obs_scene_song", "Songs"],
  ["obs_scene_scripture", "Scripture"],
  ["obs_scene_media", "Pictures and video"],
] as const;

/** Control OBS Studio from here: go live, record, switch scenes, and add Worshiply to it. */
export function ObsPanel({ open }: { open: boolean }) {
  const { toast } = useToast();
  const [obs, setObs] = useState<Obs | null>(null);
  const [saved, setSaved] = useState<Saved | null>(null);
  const [address, setAddress] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);

  const look = useCallback(async () => {
    if (busyRef.current) return;
    try {
      setObs(await api<Obs>("GET", "/obs"));
    } catch {
      setObs({ connected: false, error: "Worshiply could not ask OBS." });
    }
  }, []);

  useEffect(() => {
    if (!open) return;
    api<Saved>("GET", "/settings").then((s) => {
      setSaved(s);
      setAddress(s.obs_address);
      setPassword(s.obs_password);
    }).catch(() => undefined);
    void look();
    const timer = window.setInterval(look, 2500);
    return () => window.clearInterval(timer);
  }, [open, look]);

  const act = async (work: () => Promise<{ ok?: boolean; error?: string }>, done?: string) => {
    busyRef.current = true;
    setBusy(true);
    try {
      const answer = await work();
      if (answer.ok === false) toast(answer.error || "OBS did not do that.");
      else if (done) toast(done);
    } finally {
      busyRef.current = false;
      setBusy(false);
      void look();
    }
  };

  const save = async (patch: Partial<Saved>) => {
    await api("PATCH", "/settings", patch);
    setSaved((s) => (s ? { ...s, ...patch } : s));
  };

  const connect = async () => {
    await save({ obs_address: address.trim() || "localhost:4455", obs_password: password });
    await look();
  };

  const stream = (on: boolean) => {
    if (on && !confirm("Start streaming now? Everyone watching will see what is on the screen.")) return;
    void act(() => api("POST", "/obs/stream", { on }));
  };

  const add = (which: "words" | "slide") =>
    act(() => api("POST", "/obs/add", { which }), "Added to OBS, in the scene that is on now.");

  return (
    <section className="obs">
      <h3>
        OBS Studio
        <span className={`obs-state ${obs?.connected ? "on" : ""}`}>
          {obs === null ? "Looking" : obs.connected ? `Connected, OBS ${obs.version ?? ""}` : "Not connected"}
        </span>
      </h3>
      {obs && !obs.connected && (
        <div className="obs-connect">
          <p className="hint">{obs.error}</p>
          <label>Address <input value={address} onChange={(e) => setAddress(e.target.value)} placeholder="localhost:4455" /></label>
          <label>Password <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} /></label>
          <button type="button" onClick={() => void connect()}>Connect</button>
        </div>
      )}
      {obs?.connected && (
        <>
          <div className="obs-scenes">
            {obs.scenes?.map((name) => (
              <button
                key={name}
                type="button"
                className={name === obs.scene ? "on" : ""}
                disabled={busy}
                onClick={() => void act(() => api("POST", "/obs/scene", { name }))}
              >
                {name}
              </button>
            ))}
          </div>
          <div className="obs-go">
            <button type="button" className={obs.streaming ? "live on" : "live"} disabled={busy} onClick={() => stream(!obs.streaming)}>
              {obs.streaming ? "Stop streaming" : "Start streaming"}
            </button>
            <button type="button" className={obs.recording ? "on" : ""} disabled={busy} onClick={() => void act(() => api("POST", "/obs/record", { on: !obs.recording }))}>
              {obs.recording ? "Stop recording" : "Start recording"}
            </button>
            <span className="spacer" />
            <button type="button" disabled={busy} onClick={() => void add("words")}>Add words to OBS</button>
            <button type="button" disabled={busy} onClick={() => void add("slide")}>Add slide to OBS</button>
          </div>
          {saved && (
            <div className="obs-auto">
              <label className="check">
                <input type="checkbox" checked={saved.obs_auto} onChange={(e) => void save({ obs_auto: e.target.checked })} />
                Change the OBS scene by what goes live
              </label>
              {saved.obs_auto && AUTO.map(([key, label]) => (
                <label key={key}>
                  {label}
                  <select value={saved[key]} onChange={(e) => void save({ [key]: e.target.value })}>
                    <option value="">Leave as it is</option>
                    {obs.scenes?.map((name) => <option key={name} value={name}>{name}</option>)}
                  </select>
                </label>
              ))}
            </div>
          )}
        </>
      )}
    </section>
  );
}
