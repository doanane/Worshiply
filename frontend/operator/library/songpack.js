// Sharing songs: several saved songs go into one .worshiplysongs file.

import { api, attempt, toast } from "../core/common.js";

const TYPES = [
  { description: "Worshiply songs", accept: { "application/json": [".worshiplysongs"] } },
];

/** Save the songs as one file to keep or send. Opening it adds them all. */
export async function shareSongs(ids) {
  await attempt(async () => {
    const pack = await api("POST", "/songs/pack", { ids });
    const count = pack.songs.length;
    const name = count === 1 ? pack.songs[0].name.replace(/\.txt$/, "") : `${count} songs`;
    const text = JSON.stringify(pack, null, 2);
    if (window.showSaveFilePicker) {
      try {
        const handle = await window.showSaveFilePicker({
          suggestedName: `${name.replace(/[\/:*?"<>|]+/g, " ")}.worshiplysongs`,
          types: TYPES,
        });
        const file = await handle.createWritable();
        await file.write(text);
        await file.close();
      } catch (error) {
        if (error.name === "AbortError") return;
        throw error;
      }
    } else {
      const link = document.createElement("a");
      link.href = URL.createObjectURL(new Blob([text], { type: "application/json" }));
      link.download = `${name}.worshiplysongs`;
      link.click();
      URL.revokeObjectURL(link.href);
    }
    toast(`Saved ${count} ${count === 1 ? "song" : "songs"}. Send the file; opening it adds them.`);
  });
}
