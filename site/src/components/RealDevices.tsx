import React from "react";

/**
 * Devices drawn with CSS: a MacBook that can open, an iPad, an iPhone, an Android phone and a monitor.
 * Pure markup (no hooks); the same file is used in the promo video.
 * `screen` is given the pixel size of the display so what it shows can fill it exactly.
 */
export type ScreenFn = (w: number, h: number) => React.ReactNode;

const metal = (a: string, b: string, c: string) => `linear-gradient(145deg, ${a}, ${b} 46%, ${c})`;

function Glare({ r }: { r: number }) {
  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        borderRadius: r,
        pointerEvents: "none",
        background: "linear-gradient(118deg, rgba(255,255,255,0.16) 0%, rgba(255,255,255,0.05) 22%, rgba(255,255,255,0) 40%, rgba(255,255,255,0) 72%, rgba(255,255,255,0.05) 100%)",
      }}
    />
  );
}

/* ----------------------------------------------------------------- MacBook */

export function MacBook({ w, screen, open = 1, tilt = 8, ratio = 16 / 10 }: { w: number; screen: ScreenFn; open?: number; tilt?: number; ratio?: number }) {
  const lidW = w * 0.94;
  const bezel = lidW * 0.0105;
  const frame = Math.max(2, lidW * 0.0022);
  const sw = lidW - (bezel + frame) * 2;
  const sh = sw / ratio;
  const lidH = sh + (bezel + frame) * 2 + bezel * 0.9;
  const r = lidW * 0.021;
  const angle = -(1 - open) * 96 - tilt * open; // closed: flat on the base
  const baseH = w * 0.019;
  return (
    <div style={{ position: "relative", width: w, height: lidH + baseH, transformStyle: "preserve-3d" }}>
      {/* the lid */}
      <div style={{ position: "absolute", left: (w - lidW) / 2, top: 0, width: lidW, height: lidH, transformOrigin: "50% 100%", transform: `rotateX(${angle}deg)`, transformStyle: "preserve-3d" }}>
        <div style={{ position: "absolute", inset: 0, borderRadius: r, padding: frame, background: metal("#a9acb3", "#4b4d54", "#8d9097"), boxShadow: "0 30px 80px rgba(0,0,0,0.55), 0 0 0 1px rgba(0,0,0,0.5)" }}>
          <div style={{ position: "relative", width: "100%", height: "100%", borderRadius: r - frame, background: "#050506", padding: `${bezel}px ${bezel}px ${bezel * 1.9}px` }}>
            <div style={{ position: "relative", width: sw, height: sh, borderRadius: lidW * 0.006, overflow: "hidden", background: "#000" }}>
              {screen(sw, sh)}
              <Glare r={0} />
              {/* the notch and camera */}
              <div style={{ position: "absolute", top: 0, left: "50%", width: sw * 0.075, height: sw * 0.0165, marginLeft: -sw * 0.0375, background: "#050506", borderRadius: `0 0 ${sw * 0.007}px ${sw * 0.007}px` }}>
                <div style={{ position: "absolute", left: "50%", top: "28%", width: sw * 0.0042, height: sw * 0.0042, marginLeft: -sw * 0.0021, borderRadius: "50%", background: "#14233a", boxShadow: "inset 0 0 0 1px #243b5c" }} />
              </div>
            </div>
          </div>
        </div>
      </div>
      {/* the base */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: lidH - 1,
          width: w,
          height: baseH,
          borderRadius: `0 0 ${w * 0.028}px ${w * 0.028}px / 0 0 ${baseH * 1.1}px ${baseH * 1.1}px`,
          background: "linear-gradient(180deg, #7d8087 0%, #4a4c52 14%, #2c2d31 55%, #1a1b1e 100%)",
          boxShadow: "0 40px 60px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.35)",
        }}
      >
        <div style={{ position: "absolute", left: "50%", top: 0, width: w * 0.14, height: baseH * 0.42, marginLeft: -w * 0.07, borderRadius: `0 0 ${baseH}px ${baseH}px`, background: "linear-gradient(180deg, #17181b, #2a2b2f)" }} />
      </div>
      {/* the light on the desk */}
      <div style={{ position: "absolute", left: w * 0.05, top: lidH + baseH * 0.7, width: w * 0.9, height: w * 0.05, background: "radial-gradient(ellipse at 50% 0%, rgba(0,0,0,0.6), rgba(0,0,0,0) 70%)", filter: "blur(6px)" }} />
    </div>
  );
}

/* ----------------------------------------------------------------- iPad */

export function IPad({ w, screen, aspect = 0.7 }: { w: number; screen: ScreenFn; aspect?: number }) {
  const frame = Math.max(2, w * 0.006);
  const bezel = w * 0.034;
  const sw = w - (frame + bezel) * 2;
  const sh = sw / aspect;
  const h = sh + (frame + bezel) * 2;
  const r = w * 0.058;
  return (
    <div style={{ position: "relative", width: w, height: h }}>
      <div style={{ position: "absolute", right: -frame * 1.4, top: h * 0.06, width: frame * 1.4, height: h * 0.05, borderRadius: "0 3px 3px 0", background: "#5a5c63" }} />
      <div style={{ position: "absolute", inset: 0, borderRadius: r, padding: frame, background: metal("#b0b3ba", "#55575e", "#9a9da4"), boxShadow: "0 40px 80px rgba(0,0,0,0.55), 0 0 0 1px rgba(0,0,0,0.55)" }}>
        <div style={{ position: "relative", width: "100%", height: "100%", borderRadius: r - frame, background: "#040405", padding: bezel }}>
          <div style={{ position: "relative", width: sw, height: sh, borderRadius: r * 0.5, overflow: "hidden", background: "#000" }}>
            {screen(sw, sh)}
            <Glare r={r * 0.5} />
          </div>
          <div style={{ position: "absolute", top: bezel * 0.42, left: "50%", width: bezel * 0.26, height: bezel * 0.26, marginLeft: -bezel * 0.13, borderRadius: "50%", background: "#101a2b", boxShadow: "inset 0 0 0 1px #1f3252" }} />
        </div>
      </div>
    </div>
  );
}

/* ----------------------------------------------------------------- iPhone */

export function IPhone({ w, screen, aspect = 1170 / 2532 }: { w: number; screen: ScreenFn; aspect?: number }) {
  const frame = w * 0.026;
  const bezel = w * 0.02;
  const sw = w - (frame + bezel) * 2;
  const sh = sw / aspect;
  const h = sh + (frame + bezel) * 2;
  const r = w * 0.17;
  const btn = (top: number, hh: number, side: "l" | "r") => (
    <div style={{ position: "absolute", [side === "l" ? "left" : "right"]: -w * 0.012, top: h * top, width: w * 0.014, height: h * hh, borderRadius: w * 0.006, background: "linear-gradient(90deg, #6d7078, #3b3d43)" }} />
  );
  return (
    <div style={{ position: "relative", width: w, height: h }}>
      {btn(0.14, 0.035, "l")}
      {btn(0.2, 0.065, "l")}
      {btn(0.285, 0.065, "l")}
      {btn(0.23, 0.1, "r")}
      <div style={{ position: "absolute", inset: 0, borderRadius: r, padding: frame, background: "linear-gradient(145deg, #8c8f97 0%, #3f4147 30%, #6b6e76 55%, #2a2b30 80%, #7a7d85 100%)", boxShadow: "0 40px 80px rgba(0,0,0,0.6), 0 0 0 1px rgba(0,0,0,0.6), inset 0 0 0 1px rgba(255,255,255,0.18)" }}>
        <div style={{ position: "relative", width: "100%", height: "100%", borderRadius: r - frame, background: "#000", padding: bezel }}>
          <div style={{ position: "relative", width: sw, height: sh, borderRadius: r - frame - bezel, overflow: "hidden", background: "#000" }}>
            {screen(sw, sh)}
            <Glare r={r - frame - bezel} />
            <div style={{ position: "absolute", top: sw * 0.03, left: "50%", width: sw * 0.3, height: sw * 0.088, marginLeft: -sw * 0.15, borderRadius: sw, background: "#000", boxShadow: "inset 0 0 0 1px #0f0f12" }}>
              <div style={{ position: "absolute", right: "11%", top: "30%", width: "17%", height: "40%", borderRadius: "50%", background: "radial-gradient(circle at 40% 35%, #1b2b48, #07090f 70%)" }} />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ----------------------------------------------------------------- Android phone */

export function Pixel({ w, screen, aspect = 412 / 915 }: { w: number; screen: ScreenFn; aspect?: number }) {
  const frame = w * 0.02;
  const bezel = w * 0.018;
  const sw = w - (frame + bezel) * 2;
  const sh = sw / aspect;
  const h = sh + (frame + bezel) * 2;
  const r = w * 0.12;
  return (
    <div style={{ position: "relative", width: w, height: h }}>
      <div style={{ position: "absolute", right: -w * 0.012, top: h * 0.2, width: w * 0.014, height: h * 0.07, borderRadius: w * 0.006, background: "#55575e" }} />
      <div style={{ position: "absolute", right: -w * 0.012, top: h * 0.3, width: w * 0.014, height: h * 0.13, borderRadius: w * 0.006, background: "#55575e" }} />
      <div style={{ position: "absolute", inset: 0, borderRadius: r, padding: frame, background: "linear-gradient(145deg, #4b4e55, #1c1d21 40%, #3a3c42 70%, #17181b)", boxShadow: "0 40px 80px rgba(0,0,0,0.6), 0 0 0 1px rgba(0,0,0,0.65), inset 0 0 0 1px rgba(255,255,255,0.12)" }}>
        <div style={{ position: "relative", width: "100%", height: "100%", borderRadius: r - frame, background: "#000", padding: bezel }}>
          <div style={{ position: "relative", width: sw, height: sh, borderRadius: r - frame - bezel, overflow: "hidden", background: "#000" }}>
            {screen(sw, sh)}
            <Glare r={r - frame - bezel} />
            <div style={{ position: "absolute", top: sw * 0.035, left: "50%", width: sw * 0.046, height: sw * 0.046, marginLeft: -sw * 0.023, borderRadius: "50%", background: "radial-gradient(circle at 40% 35%, #1a2a44, #05070b 70%)", boxShadow: "0 0 0 2px #000" }} />
          </div>
        </div>
      </div>
    </div>
  );
}

/* ----------------------------------------------------------------- Monitor */

export function Monitor({ w, screen, glow = "rgba(58,111,224,0.35)" }: { w: number; screen: ScreenFn; glow?: string }) {
  const frame = Math.max(2, w * 0.004);
  const bezel = w * 0.011;
  const sw = w - (frame + bezel) * 2;
  const sh = (sw * 9) / 16;
  const h = sh + (frame + bezel) * 2 + bezel * 0.6;
  const r = w * 0.014;
  return (
    <div style={{ position: "relative", width: w, height: h + w * 0.1 }}>
      <div style={{ position: "absolute", left: 0, top: 0, width: w, height: h, borderRadius: r, padding: frame, background: metal("#9ea1a8", "#45474d", "#868990"), boxShadow: `0 40px 90px rgba(0,0,0,0.6), 0 0 80px ${glow}, 0 0 0 1px rgba(0,0,0,0.55)` }}>
        <div style={{ position: "relative", width: "100%", height: "100%", borderRadius: r - frame, background: "#040405", padding: `${bezel}px ${bezel}px ${bezel * 1.6}px` }}>
          <div style={{ position: "relative", width: sw, height: sh, overflow: "hidden", background: "#000", borderRadius: 3 }}>
            {screen(sw, sh)}
            <Glare r={3} />
          </div>
        </div>
      </div>
      {/* neck and foot */}
      <div style={{ position: "absolute", left: "50%", top: h - 2, width: w * 0.1, height: w * 0.075, marginLeft: -w * 0.05, background: "linear-gradient(90deg, #52545b, #9a9da4 50%, #52545b)" }} />
      <div style={{ position: "absolute", left: "50%", top: h + w * 0.07, width: w * 0.22, height: w * 0.012, marginLeft: -w * 0.11, borderRadius: w, background: "linear-gradient(180deg, #a3a6ad, #4e5056)", boxShadow: "0 18px 30px rgba(0,0,0,0.55)" }} />
    </div>
  );
}
