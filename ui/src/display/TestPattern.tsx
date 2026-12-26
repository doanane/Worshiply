/** Patterns for lining up a projector: colour bars, a grid with the screen's size, or plain white. */
const BARS = ["#c0c0c0", "#c0c000", "#00c0c0", "#00c000", "#c000c0", "#c00000", "#0000c0"];

export function TestPattern({ kind }: { kind: "bars" | "grid" | "white" }) {
  if (kind === "white") return <div className="absolute inset-0 z-10 bg-white" />;
  if (kind === "bars") {
    return (
      <div className="absolute inset-0 z-10 flex">
        {BARS.map((color) => (
          <div key={color} className="flex-1" style={{ background: color }} />
        ))}
      </div>
    );
  }
  const line = "rgb(255 255 255 / 0.55)";
  return (
    <div
      className="absolute inset-0 z-10 flex items-center justify-center bg-black text-white"
      style={{
        backgroundImage: `linear-gradient(${line} 1px, transparent 1px), linear-gradient(90deg, ${line} 1px, transparent 1px)`,
        backgroundSize: "10% 10%",
      }}
    >
      <div className="absolute inset-0 border-[3px] border-[#f2e500]" />
      <div className="absolute left-0 top-0 h-full w-full" style={{ background: `linear-gradient(to top right, transparent calc(50% - 1px), ${line}, transparent calc(50% + 1px)), linear-gradient(to bottom right, transparent calc(50% - 1px), ${line}, transparent calc(50% + 1px))` }} />
      <div className="relative rounded-full border-[3px] border-white" style={{ width: "50vmin", height: "50vmin" }} />
      <div className="absolute rounded bg-black px-4 py-2 text-[3vmin] font-bold">
        {window.innerWidth} x {window.innerHeight}
      </div>
    </div>
  );
}
