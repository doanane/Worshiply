import { useEffect, useMemo, useRef, useState } from "react";
import { useLiveSocket } from "../lib/socket";
import { useKeepAwake } from "../lib/useKeepAwake";
import { liveContent } from "../slide/content";
import { SlideView } from "../slide/SlideView";
import type { AlertsState } from "../slide/AlertLayer";
import { TestPattern } from "./TestPattern";
import type { Live, Settings } from "../slide/types";

const options = new URLSearchParams(location.search);
const OVERLAY = options.get("mode") === "overlay";
const TRANSPARENT = options.get("transparent") === "1";
// /display?mode=stream is the whole slide, background and video included, for OBS or vMix.
const STREAM = options.get("mode") === "stream";
// A source in OBS or vMix: nobody clicks it, and it never closes itself.
const PASSIVE = OVERLAY || STREAM;
const CLOSE_AFTER = 12000;
// /display is the main screen; /display?screen=2 is the second one, with its own content.
const SCREEN = options.get("screen") === "2" ? 2 : 1;

/** The projector: the slide on the whole screen, and nothing else. */
export function Display() {
  const [state, setState] = useState<Live | null>(null);
  const [settings, setSettings] = useState<Settings>({});
  const [alerts, setAlerts] = useState<AlertsState | null>(null);
  const [highlight, setHighlight] = useState<{ line: number; word: number } | null>(null);
  const live = useRef<Live | null>(null);
  useKeepAwake();

  useEffect(() => {
    document.documentElement.classList.toggle("transparent", TRANSPARENT);
  }, []);

  // Click or tap the live screen to go to the next slide, as in EasyWorship.
  useEffect(() => {
    if (PASSIVE) return;
    const onClick = () => void fetch(`/api/live?screen=${SCREEN}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: "next" }) }).catch(() => {});
    document.addEventListener("click", onClick);
    return () => document.removeEventListener("click", onClick);
  }, []);

  // Esc closes the live screen when it covers the whole monitor and has no buttons of its own.
  useEffect(() => {
    if (PASSIVE) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      void fetch(`/api/output/close?screen=${SCREEN}`, { method: "POST" }).catch(() => {}).finally(() => window.close());
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);

  // While disconnected the last slide stays up: never blank a live screen.
  const online = useLiveSocket((message) => {
    if (message.type === "highlight") {
      const spoken = message as unknown as { song_id: string; slide_index: number; line: number; word: number };
      // Only for the slide on screen: a late message for another slide is ignored.
      if (live.current?.song_id === spoken.song_id && live.current.slide_index === spoken.slide_index) {
        setHighlight(spoken.word < 0 ? null : { line: spoken.line, word: spoken.word });
      }
    } else if (message.type === "alerts") setAlerts(message as unknown as AlertsState);
    else if (message.type === "settings") setSettings(message as Settings);
    else if (message.type === "close_screen") {
      // Live was switched off in Worshiply: a live screen in a window of the browser closes itself.
      if (!PASSIVE && ((message as { screen?: number }).screen ?? 1) === SCREEN) window.close();
    }
    else if (message.type === "state" && ((message as { screen?: number }).screen ?? 1) === SCREEN) {
      live.current = message as Live;
      setHighlight(null);
      setState(message as Live);
    }
  });

  // Worshiply was closed: close this window too, after a pause in case it is only
  // restarting. The last slide stays up until then.
  useEffect(() => {
    if (online || PASSIVE) return;
    const timer = window.setTimeout(() => window.close(), CLOSE_AFTER);
    return () => window.clearTimeout(timer);
  }, [online]);

  // The Live button of the main window asks whether this screen is open, and can close it.
  useEffect(() => {
    if (PASSIVE || !("BroadcastChannel" in window)) return;
    const channel = new BroadcastChannel(SCREEN === 2 ? "nnwom-projector-2" : "nnwom-projector");
    channel.onmessage = (event) => {
      if (event.data === "ping") channel.postMessage("here");
      else if (event.data === "close") window.close();
    };
    return () => channel.close();
  }, []);

  // Tell Worshiply every second that this live screen is open. That is how the Live button knows
  // it is on, and goes off by itself when this window is closed.
  useEffect(() => {
    if (PASSIVE) return;
    const beat = () => void fetch(`/api/output/alive?screen=${SCREEN}`, { method: "POST" }).catch(() => {});
    beat();
    const timer = window.setInterval(beat, 1000);
    return () => window.clearInterval(timer);
  }, []);

  // The pointer is never shown on the live screen.
  useEffect(() => {
    document.body.classList.add("idle-mouse");
  }, []);

  // A fixed shape (16:9, 4:3) is drawn as large as fits, with the screen colour around it.
  const [shapeW, shapeH] = (settings.screen_ratio ?? "auto").split(":").map(Number);
  const size =
    PASSIVE || !shapeH
      ? { width: "100%", height: "100%" }
      : { width: `min(100vw, calc(100vh * ${shapeW} / ${shapeH}))`, height: `min(100vh, calc(100vw * ${shapeH} / ${shapeW}))` };

  const content = useMemo(() => (state ? liveContent(state, settings) : { settings }), [state, settings]);
  const withAlerts = useMemo(() => ({ ...content, alerts: OVERLAY ? null : alerts }), [content, alerts]);
  const alertDone = (id: string) => void fetch(`/api/alerts/message?id=${encodeURIComponent(id)}`, { method: "DELETE" }).catch(() => {});

  return (
    <>
      <div className="fixed inset-0 flex items-center justify-center" style={{ background: OVERLAY || (STREAM && TRANSPARENT) ? undefined : (settings.screen_color ?? "#000000") }}>
        <div className="relative" style={size}>
        {settings.screen_test && !PASSIVE && <TestPattern kind={settings.screen_test} />}
        <SlideView
          content={withAlerts}
          onAlertDone={alertDone}
          overlay={OVERLAY}
          sound={!OVERLAY}
          highlight={highlight}
          className="h-full w-full"
        />
        </div>
      </div>
    </>
  );
}
