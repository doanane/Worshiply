import { useEffect, useRef, useState } from "react";
import { asset } from "../lib/assets";
import { Fit } from "./Fit";
import { IPad, IPhone, MacBook } from "./RealDevices";

const pic = (name: string, alt: string) => (sw: number, sh: number) => (
  <img src={asset(`shots/${name}.webp`)} alt={alt} width={sw} height={sh} className="block size-full object-cover" />
);

/** 0 to 1 over `ms`, starting after `wait`; jumps to 1 when motion is reduced. */
function useLid(wait: number, ms: number) {
  const [open, setOpen] = useState(0);
  useEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return setOpen(1);
    let frame = 0;
    const begin = performance.now() + wait;
    const step = (now: number) => {
      const p = Math.min(1, Math.max(0, (now - begin) / ms));
      setOpen(1 - Math.pow(1 - p, 3));
      if (p < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [wait, ms]);
  return open;
}

/** The scene leans toward the pointer and tips back as the page is scrolled. */
function useTilt(stage: React.RefObject<HTMLDivElement | null>) {
  useEffect(() => {
    const el = stage.current;
    if (!el || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const want = { mx: 0, my: 0, sy: 0 };
    const now = { mx: 0, my: 0, sy: 0 };
    const move = (e: PointerEvent) => {
      want.mx = (e.clientX / innerWidth - 0.5) * 2;
      want.my = (e.clientY / innerHeight - 0.5) * 2;
    };
    const scroll = () => (want.sy = Math.min(1, Math.max(0, scrollY / 600)));
    scroll();
    let frame = 0;
    const loop = () => {
      for (const k of ["mx", "my", "sy"] as const) {
        now[k] += (want[k] - now[k]) * 0.07;
        el.style.setProperty(`--${k}`, now[k].toFixed(4));
      }
      frame = requestAnimationFrame(loop);
    };
    frame = requestAnimationFrame(loop);
    addEventListener("pointermove", move, { passive: true });
    addEventListener("scroll", scroll, { passive: true });
    return () => {
      cancelAnimationFrame(frame);
      removeEventListener("pointermove", move);
      removeEventListener("scroll", scroll);
    };
  }, [stage]);
}

/** The app on a laptop, a tablet and a phone, standing on the horizon in real depth. */
export function HeroStage() {
  const stage = useRef<HTMLDivElement>(null);
  const open = useLid(500, 1500);
  useTilt(stage);
  return (
    <Fit w={1280} h={640} className="[perspective:1700px]">
      <div ref={stage} className="stage3d absolute inset-0">
        <div className="fly absolute left-[222px] top-[70px] [transform-style:preserve-3d]" style={{ ["--i" as string]: 0 }}>
          <div className="animate-bob [transform-style:preserve-3d]">
            <MacBook w={836} ratio={16 / 9} open={open} screen={pic("app-live", "Worshiply on a laptop, with the song on the live screen")} />
          </div>
        </div>
        <div className="fly absolute left-[0px] top-[190px] [transform-style:preserve-3d]" style={{ ["--i" as string]: 2 }}>
          <div style={{ transform: "translateZ(120px) rotateY(22deg)", transformStyle: "preserve-3d" }}>
            <div className="animate-bob [animation-delay:-2s]">
              <IPad w={320} screen={pic("tablet", "The remote on a tablet")} />
            </div>
          </div>
        </div>
        <div className="fly absolute left-[1096px] top-[290px] [transform-style:preserve-3d]" style={{ ["--i" as string]: 3 }}>
          <div style={{ transform: "translateZ(220px) rotateY(-22deg)", transformStyle: "preserve-3d" }}>
            <div className="animate-bob [animation-delay:-4s]">
              <IPhone w={166} screen={pic("phone-ios", "The remote on an iPhone")} />
            </div>
          </div>
        </div>
      </div>
    </Fit>
  );
}
