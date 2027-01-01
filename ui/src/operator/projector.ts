import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError } from "./api";
import { useToast } from "./Toast";

type Status = { open: boolean; open2: boolean };

/** What Worshiply says is on. The live screen tells it every second that it is there. */
const status = () => api<Status>("GET", "/output/status");

/** Live is a switch, as in EasyWorship: on shows one live screen, off takes it away. Never a second one. */
export function useProjector() {
  const { toast } = useToast();
  const [open, setOpen] = useState(false);
  const [open2, setOpen2] = useState(false);
  // A click while the last one is still being handled is ignored, so no click can start a second screen.
  const busy = useRef(false);
  const busy2 = useRef(false);

  // The Live button follows what is really on, so it goes off by itself when the screen is closed some other way.
  useEffect(() => {
    const check = () =>
      void status().then(
        (s) => {
          if (!busy.current) setOpen(s.open);
          if (!busy2.current) setOpen2(s.open2);
        },
        () => {},
      );
    check();
    const timer = window.setInterval(check, 1000);
    return () => window.clearInterval(timer);
  }, []);

  const toggle = useCallback(async () => {
    if (busy.current) return;
    busy.current = true;
    try {
      const now = await status().catch(() => ({ open: false, open2: false }));
      if (now.open) {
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
      // The same window name, so even a missed check cannot make a second window.
      if (!window.open("/display", "nnwom-display", features)) {
        toast("The browser blocked the window. Allow pop-ups, then click again.", true);
        return;
      }
      await api("POST", "/output/alive").catch(() => {}); // on from this moment; the window then says so itself
      setOpen(true);
      toast("Move the window to the projector, then double-click it. Press Live again to close it.");
    } finally {
      busy.current = false;
    }
  }, [toast]);

  /** The second screen, which shows its own content: switched on and off the same way. */
  const toggle2 = useCallback(async () => {
    if (busy2.current) return;
    busy2.current = true;
    try {
      const now = await status().catch(() => ({ open: false, open2: false }));
      if (now.open2) {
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
          if (window.open("/display?screen=2", "nnwom-display-2", "popup,width=960,height=540")) {
            await api("POST", "/output/alive?screen=2").catch(() => {});
            setOpen2(true);
          } else toast("The browser blocked the window. Allow pop-ups, then try again.", true);
        } else toast("Could not open Screen 2.", true);
      }
    } finally {
      busy2.current = false;
    }
  }, [toast]);

  return { open, toggle, open2, toggle2 };
}
