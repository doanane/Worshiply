import { useState, type ReactNode } from "react";
import { asset } from "../lib/assets";
import { Fit } from "./Fit";
import { IPad, IPhone, MacBook, Pixel } from "./RealDevices";

const pic = (name: string, alt: string, zoom = 1, origin = "50% 50%") => (sw: number, sh: number) => (
  <img src={asset(`shots/${name}.webp`)} alt={alt} width={sw} height={sh} loading="lazy" className="block size-full object-cover" style={zoom > 1 ? { transform: `scale(${zoom})`, transformOrigin: origin } : undefined} />
);
/** A laptop showing the picture; `zoom` brings the useful lower part of the app closer. */
const laptop = (name: string, alt: string, zoom = 1, origin?: string) => (
  <Fit w={900} h={540}>
    <MacBook w={900} ratio={16 / 9} screen={pic(name, alt, zoom, origin)} />
  </Fit>
);

const remote = (
  <Fit w={900} h={520} className="[perspective:1600px]">
    <div className="absolute left-[40px] top-[60px]" style={{ transform: "rotateY(14deg)" }}>
      <IPad w={380} screen={pic("tablet", "The remote on a tablet")} />
    </div>
    <div className="absolute left-[470px] top-[40px]" style={{ transform: "rotateY(-10deg)" }}>
      <IPhone w={190} screen={pic("phone-ios", "The remote on an iPhone")} />
    </div>
    <div className="absolute left-[690px] top-[110px]" style={{ transform: "rotateY(-16deg)" }}>
      <Pixel w={170} screen={pic("phone-android", "The remote on an Android phone")} />
    </div>
  </Fit>
);

type Tab = { id: string; label: string; title: string; text: string; points: string[]; view: ReactNode };

const tabs: Tab[] = [
  { id: "songs", label: "Songs", title: "Find any song in seconds.", text: "Search by title, author or any line you remember.", points: ["Spelling mistakes and punctuation are forgiven", "The letters ɛ and ɔ work as you type", "Hundreds of gospel songs come with the app"], view: laptop("app-songs", "The song search in Worshiply", 1.45, "0% 100%") },
  { id: "online", label: "Online", title: "Not in your library? Search online.", text: "Every match is listed with its lyrics, as a list or as slides.", points: ["Save the songs you want to use offline", "Search a title, a singer or a line"], view: laptop("app-online", "Online search results, with the lyrics as slides") },
  { id: "bible", label: "Bible", title: "Open any verse in seconds.", text: "Pick the translation, or say the verse out loud.", points: ["Turn on the microphone and say “John 3:16”", "Ask first, or show the place at once"], view: laptop("app-bible", "The Bible tab", 1.45, "0% 100%") },
  { id: "screens", label: "Screens", title: "A different message on every screen.", text: "Choose the monitor, the shape and what each one shows.", points: ["Main screen and a second screen, at the same time", "A countdown on one while a song is on the other"], view: laptop("app-screens", "Screen Configuration") },
  { id: "remote", label: "Remote", title: "Run the service from a phone or tablet.", text: "Open the remote in a browser on the same Wi-Fi.", points: ["iPhone, iPad and Android", "Every slide is shown, and one tap jumps to it"], view: remote },
  { id: "sermon", label: "Sermon notes", title: "Keep the sermon as it is preached.", text: "Worshiply can listen and keep what the pastor says.", points: ["With an AI key you add yourself, notes are written for you", "Scriptures mentioned are listed, ready to show"], view: laptop("app-sermon", "Sermon notes") },
  { id: "themes", label: "Themes", title: "Themes, alerts and motion.", text: "Ready-made looks, and yours to change.", points: ["Alerts for the nursery and announcements", "Pictures and motion backgrounds"], view: laptop("app-themes", "Themes") },
];

/** Pill tabs, each with a short pitch and the app on a device. */
export function Explorer() {
  const [open, setOpen] = useState(tabs[0].id);
  const tab = tabs.find((t) => t.id === open) ?? tabs[0];
  return (
    <section id="features" className="py-[120px] max-sm:py-14">
      <div className="wrap">
        <h2 className="mx-auto max-w-[22ch] text-center text-section">Everything for the service, in one app.</h2>
        <div role="tablist" aria-label="Features" className="mx-auto mt-10 flex max-w-full flex-wrap justify-center gap-2">
          {tabs.map((t) => (
            <button
              key={t.id}
              type="button"
              role="tab"
              id={`tab-${t.id}`}
              aria-selected={t.id === open}
              aria-controls="explorer-panel"
              onClick={() => setOpen(t.id)}
              className={`min-h-11 cursor-pointer rounded-full px-5 text-sm font-semibold transition-colors duration-200 ${t.id === open ? "bg-ink text-paper" : "bg-paper-2 text-ink-2 shadow-[inset_0_0_0_1px_var(--color-rule)] hover:bg-paper-3 hover:text-ink"}`}
            >
              {t.label}
            </button>
          ))}
        </div>
        <div id="explorer-panel" role="tabpanel" aria-labelledby={`tab-${tab.id}`} className="mt-14 grid items-center gap-10 rounded-card bg-paper-2 p-8 shadow-[inset_0_0_0_1px_var(--color-rule)] lg:grid-cols-[4fr_7fr] lg:p-14">
          <div>
            <h3 className="text-[2rem] leading-tight">{tab.title}</h3>
            <p className="mt-4 text-lead text-ink-2">{tab.text}</p>
            <ul className="m-0 mt-6 grid list-none gap-3 p-0 text-ink-2">
              {tab.points.map((p) => (
                <li key={p} className="flex gap-3"><span aria-hidden="true" className="mt-[0.6em] size-1.5 flex-none rounded-full bg-accent" />{p}</li>
              ))}
            </ul>
          </div>
          <div key={tab.id}>{tab.view}</div>
        </div>
      </div>
    </section>
  );
}
