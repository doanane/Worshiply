import { useCallback, useEffect, useState } from "react";
import { api, ApiError } from "./api";
import { useToast } from "./Toast";

/** Is the projector window open? It answers a call on a channel between windows. */
function projectorIsOpen(): Promise<boolean> {
  return new Promise((resolve) => {
    const channel = new BroadcastChannel("nnwom-projector");
    const done = (open: boolean) => {
      clearTimeout(timer);
      channel.close();
      resolve(open);
    };
    const timer = setTimeout(() => done(false), 250);
    channel.onmessage = (event) => event.data === "here" && done(true);
    channel.postMessage("ping");
  });
}

/** Is the live screen open, either in its own full-screen window or as a window of this browser? */
async function anyScreenOpen(): Promise<boolean> {
  if (await projectorIsOpen()) return true;
  try {
    return (await api<{ open: boolean }>("GET", "/output/status")).open;
  } catch {
    return false;
  }
}

/** As in EasyWorship: Live shows the projector window, and again takes it away. */
export function useProjector() {
  const { toast } = useToast();
  const [open, setOpen] = useState(false);
  const [open2, setOpen2] = useState(false);

  // The Live button stays pressed while the projector window is open.
  useEffect(() => {
    const check = () => {
      void anyScreenOpen().then(setOpen);
      void api<{ open2: boolean }>("GET", "/output/status").then((s) => setOpen2(s.open2), () => {});
    };
    check();
    const timer = window.setInterval(check, 2000);
    return () => window.clearInterval(timer);
  }, []);

  const toggle = useCallback(async () => {
    if (await anyScreenOpen()) {
      const channel = new BroadcastChannel("nnwom-projector");
      channel.postMessage("close");
      channel.close();
      await api("POST", "/output/close").catch(() => {});
      setOpen(false);
      toast("The live screen is closed.");
      return;
    }
    // Live opens the screen full size on its monitor, with no second click.
    try {
      const mine = await api<{ screen_fullscreen: boolean }>("GET", "/settings");
      if (mine.screen_fullscreen !== false) {
        await api("POST", "/output/open", {});
        setOpen(true);
        toast("The live screen is open. Press Live again to close it, or Esc on that screen.");
        return;
      }
    } catch (failure) {
      // No browser to draw it (or it would not start): a window of this browser is the fallback.
      if (!(failure instanceof ApiError)) console.warn(failure);
    }
    let features = "popup,width=960,height=540";
    try {
      // Chrome and Edge can place the window on the second screen themselves.
      const anyScreen = window.screen as Screen & { isExtended?: boolean };
      const ask = (window as unknown as { getScreenDetails?: () => Promise<{ screens: (Screen & { availLeft: number; availTop: number })[]; currentScreen: unknown }> }).getScreenDetails;
      if (anyScreen.isExtended && ask) {
        const details = await ask.call(window);
        const other = details.screens.find((s) => s !== details.currentScreen);
        if (other) {
          features = `popup,left=${other.availLeft},top=${other.availTop},width=${other.availWidth},height=${other.availHeight}`;
        }
      }
    } catch {
      // Permission refused: the operator drags the window across instead.
    }
    if (!window.open("/display", "nnwom-display", features)) {
      toast("The browser blocked the window. Allow pop-ups, then click again.", true);
      return;
    }
    setOpen(true);
    toast("Move the window to the projector, then double-click it. Press Live again to close it.");
  }, [toast]);

  /** The second screen, which shows its own content: opened and closed like the first. */
  const toggle2 = useCallback(async () => {
    if (open2) {
      await api("POST", "/output/close?screen=2").catch(() => {});
      setOpen2(false);
      toast("Screen 2 is closed.");
      return;
    }
    try {
      await api("POST", "/output/open?screen=2", {});
      setOpen2(true);
      toast("Screen 2 is open. Send it content with the Screen 2 switch above the Live panel.");
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 501) {
        // No browser to draw it: a window of this browser, to be dragged to the other screen.
        if (window.open("/display?screen=2", "nnwom-display-2", "popup,width=960,height=540")) setOpen2(true);
        else toast("The browser blocked the window. Allow pop-ups, then try again.", true);
      } else toast("Could not open Screen 2.", true);
    }
  }, [open2, toast]);

  return { open, toggle, open2, toggle2 };
}
