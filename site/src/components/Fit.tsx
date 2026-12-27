import { useEffect, useRef, useState, type ReactNode } from "react";

/** Draws a fixed-size stage (w by h) and shrinks it to fit the width it is given, never larger than itself. */
export function Fit({ w, h, children, className = "" }: { w: number; h: number; children: ReactNode; className?: string }) {
  const box = useRef<HTMLDivElement>(null);
  const [scale, setScale] = useState(1);
  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const measure = () => setScale(Math.min(1, el.clientWidth / w));
    measure();
    const watch = new ResizeObserver(measure);
    watch.observe(el);
    return () => watch.disconnect();
  }, [w]);
  return (
    <div ref={box} className={`relative w-full ${className}`} style={{ height: h * scale }}>
      <div className="absolute left-1/2 top-0 origin-top" style={{ width: w, height: h, transform: `translateX(-50%) scale(${scale})` }}>
        {children}
      </div>
    </div>
  );
}
