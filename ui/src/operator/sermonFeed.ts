import { api } from "./api";

const PAUSE = 3000; // this long after the last word, what was said is kept
const LONGEST = 8000; // and never longer than this without keeping it, even if the speaker does not pause

/**
 * Passes what the pastor says to the sermon notes. The listener gives the words said so far;
 * after a pause the new part goes to Worshiply, so no one has to press anything.
 */
export function sermonFeed() {
  let words: string[] = [];
  let sent = 0;
  let timer: number | undefined;
  let limit: number | undefined;

  const flush = () => {
    window.clearTimeout(timer);
    window.clearTimeout(limit);
    limit = undefined;
    const fresh = words.slice(sent).join(" ");
    sent = words.length;
    if (fresh) void api("POST", "/sermon/words", { text: fresh }).catch(() => {});
  };

  return {
    push(text: string) {
      words = text.trim().split(/\s+/).filter(Boolean);
      if (words.length < sent) sent = 0; // the engine began again
      window.clearTimeout(timer);
      timer = window.setTimeout(flush, PAUSE);
      // A sermon played or spoken without a pause would otherwise never be kept.
      if (limit === undefined) limit = window.setTimeout(flush, LONGEST);
    },
    flush,
  };
}
