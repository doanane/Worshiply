import type { ReactNode } from "react";
import { Button } from "../components/Button";
import { PageHead } from "../components/Doc";
import { Reveal } from "../components/Reveal";
import { platforms, VERSION } from "../data/site";

const optional: { title: string; text: string }[] = [
  { title: "A second screen or projector", text: "Worshiply shows the operator on one screen and the congregation on another. With one screen, the live screen opens in a window." },
  { title: "A phone or tablet", text: "For the remote. It needs a browser and to be on the same Wi-Fi as the computer." },
  { title: "A microphone", text: "For Listen, for saying a Bible verse out loud, and for keeping the sermon notes." },
  { title: "The internet", text: "Only for online song search, the AI Assistant, update checks and the browser’s speech engine. Saved songs, themes, pictures and videos work without it." },
];

const faqs: [string, ReactNode][] = [
  ["Do I need the internet during the service?", "No. Songs, scripture, themes, pictures and videos you have saved work offline. You can also download offline speech once, about 145 MB, so listening works without a connection."],
  ["Do I need an administrator password?", "No. The installer for Windows does not ask for one."],
  ["Which phones can use the remote?", "Any phone or tablet with a browser: iPhone, iPad and Android. It must be on the same Wi-Fi as the computer."],
  ["Is there a version for Mac and Linux?", <>Yes. They are built with each release and attached to its download page. Version {VERSION} is the latest.</>],
  ["How much does it cost?", "Worshiply is free."],
  ["Can I show songs that are not in the library?", "Yes. Search online, import a text file, or type the words live."],
];

export default function Requirements() {
  return (
    <>
      <PageHead title="Requirements" lead="What you need to run Worshiply, and what is only nice to have." crumb="Requirements" />
      <div className="wrap pb-[120px]">
        <div className="grid gap-5 md:grid-cols-2">
          <Reveal as="section" className="rounded-card bg-paper-2 p-8 shadow-[inset_0_0_0_1px_var(--color-rule)]">
            <h2 className="text-[1.75rem]">Computer</h2>
            <ul className="m-0 mt-5 grid list-none gap-4 p-0">
              {platforms.map((p) => (
                <li key={p.id} className="border-b border-rule pb-4 last:border-0 last:pb-0">
                  <strong className="block font-semibold">{p.label}</strong>
                  <span className="text-ink-2">{p.needs}</span>
                </li>
              ))}
            </ul>
          </Reveal>
          <Reveal as="section" delay={1} className="rounded-card bg-paper-2 p-8 shadow-[inset_0_0_0_1px_var(--color-rule)]">
            <h2 className="text-[1.75rem]">Nice to have</h2>
            <ul className="m-0 mt-5 grid list-none gap-4 p-0">
              {optional.map((o) => (
                <li key={o.title} className="border-b border-rule pb-4 last:border-0 last:pb-0">
                  <strong className="block font-semibold">{o.title}</strong>
                  <span className="text-ink-2">{o.text}</span>
                </li>
              ))}
            </ul>
          </Reveal>
        </div>

        <h2 className="mb-6 mt-24 text-section">Questions</h2>
        <div className="max-w-[760px]">
          {faqs.map(([q, a]) => (
            <details key={q} className="group border-b border-rule">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-4 py-4 font-medium [&::-webkit-details-marker]:hidden">
                {q}
                <span aria-hidden="true" className="text-[1.5625rem] text-accent transition-transform duration-200 ease-out group-open:rotate-45">+</span>
              </summary>
              <p className="pb-4 text-ink-2">{a}</p>
            </details>
          ))}
        </div>
        <div className="mt-12"><Button to="/download">Download Worshiply</Button></div>
      </div>
    </>
  );
}
