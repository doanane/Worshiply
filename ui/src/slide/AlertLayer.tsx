import { useEffect, useLayoutEffect, useRef, useState } from "react";

export type NurseryAlert = {
  text: string;
  color: string;
  opacity: number;
  location: "top-left" | "top-right" | "bottom-left" | "bottom-right";
  size: number;
  expires_at: string | null;
};

export type MessageAlert = {
  id: string;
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
  end: string | null;
  bg: string;
  opacity: number;
  location: "top" | "middle" | "bottom";
  speed: number;
  size: number;
};

export type AlertsState = { nursery: NurseryAlert | null; message: MessageAlert | null };

const STATIC_SECONDS = 10; // a static alert counts in tens of seconds

function rgba(hex: string, opacity: number): string {
  const n = parseInt(hex.slice(1), 16);
  return `rgb(${(n >> 16) & 255} ${(n >> 8) & 255} ${n & 255} / ${opacity / 100})`;
}

function clock(seconds: number): string {
  const s = Math.max(0, Math.ceil(seconds));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const rest = String(s % 60).padStart(2, "0");
  return h ? `${h}:${String(m).padStart(2, "0")}:${rest}` : `${m}:${rest}`;
}

/** Puts the time left, the time now and today's date where the words ask for them. */
export function fillTokens(text: string, token: string, end: string | null, now: number): string {
  return text
    .replaceAll(`{${token}}`, end ? clock((new Date(end).getTime() - now) / 1000) : "0:00")
    .replaceAll("{time}", new Date(now).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }))
    .replaceAll("{date}", new Date(now).toLocaleDateString([], { weekday: "long", day: "numeric", month: "long" }));
}

function Nursery({ alert }: { alert: NurseryAlert }) {
  const place: Record<string, React.CSSProperties> = {
    "top-left": { top: 0, left: 0 },
    "top-right": { top: 0, right: 0 },
    "bottom-left": { bottom: 0, left: 0 },
    "bottom-right": { bottom: 0, right: 0 },
  };
  return (
    <div
      className="absolute z-20 whitespace-nowrap px-[0.5em] py-[0.1em] font-bold text-white"
      style={{ ...place[alert.location], background: rgba(alert.color, alert.opacity), fontSize: `calc(var(--unit) * ${alert.size * 10.8})` }}
    >
      {alert.text}
    </div>
  );
}

function Message({ alert, onDone }: { alert: MessageAlert; onDone: (id: string) => void }) {
  const bar = useRef<HTMLDivElement>(null);
  const words = useRef<HTMLSpanElement>(null);
  const [now, setNow] = useState(Date.now());
  const [width, setWidth] = useState({ bar: 0, words: 0 });
  const finished = useRef(false);
  const done = () => {
    if (finished.current) return;
    finished.current = true;
    onDone(alert.id);
  };

  const tokens = alert.text.includes("{");
  useEffect(() => {
    if (!tokens) return;
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, [tokens]);

  const text = fillTokens(alert.text, alert.token, alert.end, now);

  useLayoutEffect(() => {
    const measure = () => {
      if (!bar.current || !words.current) return;
      setWidth({ bar: bar.current.clientWidth, words: words.current.scrollWidth });
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(bar.current!);
    return () => observer.disconnect();
  }, [text, alert.size]);

  const scrolls = alert.method === "scrolling" || (alert.method === "needed" && width.words > width.bar);
  const limit = /^[1-9]$/.test(alert.count) ? Number(alert.count) : null;

  // How long it stays: until the timer ends, or a number of passes, or for ever.
  useEffect(() => {
    if (alert.count === "until_token" && alert.end) {
      const wait = new Date(alert.end).getTime() - Date.now();
      const timer = window.setTimeout(done, Math.max(0, wait));
      return () => window.clearTimeout(timer);
    }
    if (!scrolls && limit) {
      const timer = window.setTimeout(done, limit * STATIC_SECONDS * 1000);
      return () => window.clearTimeout(timer);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [alert.id, alert.count, alert.end, scrolls, limit]);

  // Speed is in pixels a second on a 1920-wide screen, scaled to the real width.
  const perSecond = (80 + alert.speed * 6) * (width.bar ? width.bar / 1920 : 1);
  const seconds = Math.max(4, (width.bar + width.words) / perSecond);
  const place: Record<string, React.CSSProperties> = {
    top: { top: 0 },
    middle: { top: "50%", transform: "translateY(-50%)" },
    bottom: { bottom: 0 },
  };
  const style: React.CSSProperties = {
    fontFamily: `"${alert.font}", "Noto Sans", sans-serif`,
    fontWeight: alert.bold ? 700 : 400,
    fontStyle: alert.italic ? "italic" : "normal",
    textDecoration: alert.underline ? "underline" : "none",
    color: alert.color,
    textShadow: alert.shadow ? "0 0.04em 0.08em rgb(0 0 0 / 0.9)" : "none",
    WebkitTextStroke: alert.outline ? "calc(var(--unit) * 2) #000" : "0",
    paintOrder: "stroke fill",
  };

  return (
    <div
      ref={bar}
      className="absolute inset-x-0 z-20 overflow-hidden py-[0.2em]"
      style={{ ...place[alert.location], background: alert.bg ? rgba(alert.bg, alert.opacity) : "transparent", fontSize: `calc(var(--unit) * ${alert.size * 10.8})`, lineHeight: 1.2 }}
    >
      <div style={{ textAlign: alert.align, padding: scrolls ? 0 : "0 2%", height: "1.2em", whiteSpace: "nowrap" }}>
        <span
          ref={words}
          className="inline-block"
          style={{
            ...style,
            ...(scrolls
              ? {
                  animation: `alert-scroll ${seconds}s linear ${limit ?? "infinite"}`,
                  ["--from" as string]: `${width.bar}px`,
                }
              : {}),
          }}
          onAnimationEnd={() => limit && done()}
        >
          {text}
        </span>
      </div>
    </div>
  );
}

/** Alerts on top of the live screen: the nursery call in a corner and a message across it. */
export function AlertLayer({ alerts, onDone }: { alerts: AlertsState | null | undefined; onDone?: (id: string) => void }) {
  const [ended, setEnded] = useState<string>("");
  const [tick, setTick] = useState(Date.now());

  // The nursery call has its own time to go.
  const gone = alerts?.nursery?.expires_at;
  useEffect(() => {
    if (!gone) return;
    const wait = new Date(gone).getTime() - Date.now();
    const timer = window.setTimeout(() => setTick(Date.now()), Math.max(0, wait) + 50);
    return () => window.clearTimeout(timer);
  }, [gone]);

  const nursery = alerts?.nursery && (!alerts.nursery.expires_at || new Date(alerts.nursery.expires_at).getTime() > tick) ? alerts.nursery : null;
  const message = alerts?.message && alerts.message.id !== ended ? alerts.message : null;
  return (
    <>
      {nursery && <Nursery alert={nursery} />}
      {message && (
        <Message
          key={message.id}
          alert={message}
          onDone={(id) => {
            setEnded(id);
            onDone?.(id);
          }}
        />
      )}
    </>
  );
}
