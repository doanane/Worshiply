import { useEffect, useState } from "react";
import { api } from "./api";
import { Dialog } from "./Dialog";
import { useDialogs } from "./dialogState";
import { openSite } from "./site";
import { ObsPanel } from "./ObsPanel";
import { useToast } from "./Toast";

/** The two pictures OBS and vMix can take from Worshiply, each one address. */
const WAYS = [
  {
    name: "Words over your camera",
    path: "/display?mode=overlay&transparent=1",
    hint: "Transparent, words in the lower third. Black, Clear, Logo and Countdown hide it.",
  },
  {
    name: "The whole slide",
    path: "/display?mode=stream",
    hint: "The slide with its background, picture or video, as the projector shows it.",
  },
] as const;

/** Send the live screen to OBS or vMix, and from there to Facebook or YouTube. */
export function StreamDialog() {
  const dialogs = useDialogs();
  const open = dialogs.current === "stream";
  const { toast } = useToast();
  const [bases, setBases] = useState<string[]>([location.origin]);
  const [base, setBase] = useState(location.origin);

  // OBS on another computer needs this laptop's network address instead of "localhost".
  useEffect(() => {
    if (!open) return;
    api<{ remote_urls: string[] }>("GET", "/network")
      .then((network) => {
        const others = network.remote_urls.map((url) => new URL(url).origin);
        setBases([location.origin, ...new Set(others)]);
      })
      .catch(() => setBases([location.origin]));
    setBase(location.origin);
  }, [open]);

  const copy = (address: string) => {
    void navigator.clipboard?.writeText(address);
    toast("Address copied.");
  };

  return (
    <Dialog id="stream" open={open} onClose={dialogs.close}>
      <h2>Live stream</h2>
      <p>OBS and vMix read Worshiply from an address. Whatever goes live here goes out at the same moment.</p>
      <ObsPanel open={open} />
      {bases.length > 1 && (
        <p className="stream-where">
          <label>
            OBS or vMix is on{" "}
            <select value={base} onChange={(event) => setBase(event.target.value)}>
              {bases.map((b) => (
                <option key={b} value={b}>{b === location.origin ? "this computer" : new URL(b).hostname}</option>
              ))}
            </select>
          </label>
        </p>
      )}
      <ul className="stream-ways">
        {WAYS.map((way) => {
          const address = `${base}${way.path}`;
          return (
            <li key={way.path}>
              <strong>{way.name}</strong>
              <span className="copy">
                <code>{address}</code>
                <button type="button" onClick={() => copy(address)}>Copy</button>
                <button type="button" onClick={() => window.open(address, "_blank", "noopener")}>Check</button>
              </span>
              <span className="hint">{way.hint}</span>
            </li>
          );
        })}
      </ul>
      <dl className="tips stream-steps">
        <dt>OBS</dt>
        <dd>Sources, <strong>+</strong>, Browser. Paste the address, set Width 1920 and Height 1080, then OK. Put your camera under it.</dd>
        <dt>vMix</dt>
        <dd>Add Input, Web Browser. Paste the address and set Width 1920 and Height 1080. Add the camera as another input.</dd>
        <dt>Facebook or YouTube</dt>
        <dd>On their live page, copy the stream key. In OBS open Settings, Stream, choose the service and paste the key. Then Start Streaming.</dd>
      </dl>
      <div className="bar">
        <button type="button" onClick={() => openSite("/support")}>More help online</button>
        <span className="spacer" />
        <button type="button" onClick={dialogs.close}>Close</button>
      </div>
    </Dialog>
  );
}
