import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { Icon } from "./icons";
import { useOp } from "./store";
import { useToast } from "./Toast";
import { useVerses } from "./verse";

type Place = { reference: string; q: string };
type Sermon = {
  id: string;
  title: string;
  started: string;
  updated: string;
  words: number;
  lines: { at: string; text: string }[];
  mentioned: Place[];
  quoted: Place[];
  notes: string;
  writing: boolean;
  ai: boolean;
};
type Brief = { id: string; title: string; started: string; words: number };

const when = (stamp: string) => new Date(stamp);
const day = (stamp: string) => when(stamp).toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long", year: "numeric" });
const clock = (stamp: string) => when(stamp).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });

/** Sermon notes: what the pastor says is kept while Worshiply listens, and notes are written from it. */
export function SermonTab() {
  const op = useOp();
  const { toast } = useToast();
  const verses = useVerses();
  const [sermon, setSermon] = useState<Sermon | null>(null);
  const [earlier, setEarlier] = useState<Brief[] | null>(null);
  const [pickedId, setPickedId] = useState<string | null>(null); // a sermon opened from Earlier sermons

  const load = useCallback(async () => {
    try {
      setSermon(pickedId ? await api<Sermon>("GET", `/sermons/${pickedId}`) : await api<Sermon | null>("GET", "/sermon"));
    } catch {
      setPickedId(null);
    }
  }, [pickedId]);

  useEffect(() => void load(), [load, op.sermonVersion]);

  const listening = Boolean(op.settings?.scripture_listen);
  const recording = op.settings?.sermon_record !== false;
  const change = (values: object) => void api("PATCH", "/settings", values).catch(() => toast("Could not save that.", true));

  const copy = async () => {
    if (!sermon) return;
    const text = await fetch(`/api/sermons/${sermon.id}/export?format=txt`).then((r) => r.text());
    try {
      await navigator.clipboard.writeText(text);
      toast("Copied. Paste it into any AI to ask for more.");
    } catch {
      toast("Could not copy. Use Save as text instead.", true);
    }
  };

  const place = (p: Place, how: "preview" | "show") => void verses[how]({ q: p.q, version: localStorage.getItem("nnwom-bible") || "kjv" });
  const places = (list: Place[]) => (
    <ul className="sm-places">
      {list.map((p) => (
        <li key={p.reference}>
          <button type="button" className="link" title="See it in Preview" onClick={() => place(p, "preview")}>{p.reference}</button>
          <button type="button" className="compact" title="Show it on the screen" aria-label={`Show ${p.reference}`} onClick={() => place(p, "show")}>
            <Icon name="send" />
          </button>
        </li>
      ))}
    </ul>
  );

  return (
    <div id="sermon-tab">
      <div className="sm-bar">
        <label className="sm-switch" title="Worshiply listens to the pastor and keeps the words">
          <input type="checkbox" checked={listening} onChange={(e) => change({ scripture_listen: e.target.checked })} />
          Listen to the pastor
        </label>
        <label className="sm-switch" title="Keep what is heard as sermon notes">
          <input type="checkbox" checked={recording} onChange={(e) => change({ sermon_record: e.target.checked })} />
          Keep sermon notes
        </label>
        <label className="sm-switch" title="With an AI key (Settings > Integrations), notes are written as the sermon goes on. What was said is sent to that AI service.">
          <input type="checkbox" checked={op.settings?.sermon_ai !== false} onChange={(e) => change({ sermon_ai: e.target.checked })} />
          Write notes with AI
        </label>
        <span className="spacer" />
        {sermon && (
          <>
            <button type="button" onClick={() => void copy()}>Copy for AI</button>
            <a className="button" href={`/api/sermons/${sermon.id}/export?format=docx`} download>Save as Word</a>
            <a className="button" href={`/api/sermons/${sermon.id}/export?format=txt`} download>Save as text</a>
          </>
        )}
        <button type="button" onClick={() => void api<Brief[]>("GET", "/sermons").then(setEarlier)}>
          <Icon name="history" />Earlier sermons
        </button>
        <button type="button" onClick={() => void api("POST", "/sermon/new").then(() => { setPickedId(null); setEarlier(null); })}>
          <Icon name="plus" />New sermon
        </button>
      </div>

      {earlier && (
        <div className="sm-earlier" role="list">
          {earlier.length === 0 && <p className="sm-empty">No sermons are saved yet.</p>}
          {earlier.map((e) => (
            <button key={e.id} type="button" role="listitem" onClick={() => { setPickedId(e.id); setEarlier(null); }}>
              <strong>{e.title}</strong>
              <span>{day(e.started)} · {e.words} words</span>
            </button>
          ))}
          <button type="button" onClick={() => setEarlier(null)}>Close</button>
        </div>
      )}

      {!sermon ? (
        <p className="sm-empty">
          {listening ? "Listening. The sermon notes start when the pastor speaks." : "Turn on Listen to the pastor, and the notes start by themselves."}
        </p>
      ) : (
        <div className="sm-page">
          <h3 className="sm-title">{sermon.title}</h3>
          <p className="sm-meta">{day(sermon.started)}, {clock(sermon.started)} · {sermon.words} words{sermon.writing ? " · writing the notes…" : ""}</p>
          {sermon.notes ? (
            <section><h4>Notes</h4><p className="sm-notes">{sermon.notes}</p></section>
          ) : sermon.ai ? (
            <p className="sm-empty">The notes are written as the sermon goes on.</p>
          ) : null}
          {!sermon.ai && sermon.lines.length > 0 && (
            <p className="sm-empty">To have notes written for you, add an AI key in Settings, then Integrations.</p>
          )}
          {sermon.ai && sermon.lines.length > 0 && !sermon.writing && (
            <button type="button" onClick={() => void api("POST", `/sermons/${sermon.id}/notes`).catch((e) => toast(e instanceof Error ? e.message : "Could not write the notes.", true))}>Write the notes now</button>
          )}
          {sermon.mentioned.length > 0 && <section><h4>Scriptures mentioned</h4>{places(sermon.mentioned)}</section>}
          {sermon.quoted.length > 0 && <section><h4>Read or quoted, please check</h4>{places(sermon.quoted)}</section>}
          {sermon.lines.length > 0 && (
            <section>
              <h4>What was said</h4>
              {sermon.lines.map((line, at) => (
                <p key={at} className="sm-line"><time>{clock(line.at)}</time> {line.text}</p>
              ))}
              <p className="sm-meta">Written by the computer, so some words may be misheard.</p>
            </section>
          )}
        </div>
      )}
    </div>
  );
}
