import { asset } from "../lib/assets";
import { Fit } from "./Fit";
import { IPad, IPhone, MacBook } from "./RealDevices";

const pic = (name: string, alt: string) => (sw: number, sh: number) => (
  <img src={asset(`shots/${name}.webp`)} alt={alt} width={sw} height={sh} className="block size-full object-cover" />
);

/** The app on three real-looking devices, standing on the horizon. */
export function HeroStage() {
  return (
    <Fit w={1280} h={600} className="[perspective:1800px]">
      <div className="absolute inset-0 [transform-style:preserve-3d]">
        <div className="absolute left-[258px] top-[118px] animate-bob [transform-style:preserve-3d]" style={{ transform: "rotateY(-4deg)" }}>
          <MacBook w={764} ratio={16 / 9} screen={pic("app-live", "Worshiply on a laptop, with the song on the live screen")} />
        </div>
        <div className="absolute left-[6px] top-[150px] [transform-style:preserve-3d]" style={{ transform: "rotateY(20deg)" }}>
          <div className="animate-bob [animation-delay:-2s]">
            <IPad w={300} screen={pic("tablet", "The remote on a tablet")} />
          </div>
        </div>
        <div className="absolute left-[1112px] top-[252px] [transform-style:preserve-3d]" style={{ transform: "rotateY(-20deg)" }}>
          <div className="animate-bob [animation-delay:-4s]">
            <IPhone w={150} screen={pic("phone-ios", "The remote on an iPhone")} />
          </div>
        </div>
      </div>
    </Fit>
  );
}
