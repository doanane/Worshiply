/** Words on a slide with a look of their own: a colour, size or font for just those words. */
export type Span = {
  text: string;
  /** Which of the equal pieces of text on the slide it is: 0 is the first. */
  nth: number;
  color?: string;
  /** Percent of the usual size. */
  size?: number;
  font?: string;
  bold?: boolean;
  italic?: boolean;
  underline?: boolean;
};

export type Piece = { line: number; start: number; end: number };

/** Every place `text` is in the lines, in reading order, never overlapping itself. */
export function occurrences(lines: string[], text: string): { line: number; start: number }[] {
  const found: { line: number; start: number }[] = [];
  if (!text) return found;
  lines.forEach((line, n) => {
    let from = 0;
    for (let at = line.indexOf(text, from); at >= 0; at = line.indexOf(text, from)) {
      found.push({ line: n, start: at });
      from = at + text.length;
    }
  });
  return found;
}

/** The looks that apply on each line, as sorted, non-overlapping marks. */
export function marksFor(lines: string[], spans: Span[] | undefined): { start: number; end: number; span: Span }[][] {
  const out: { start: number; end: number; span: Span }[][] = lines.map(() => []);
  for (const span of spans ?? []) {
    const place = occurrences(lines, span.text)[span.nth];
    if (place) out[place.line].push({ start: place.start, end: place.start + span.text.length, span });
  }
  return out.map((marks) => {
    const kept: typeof marks = [];
    for (const mark of marks.sort((a, b) => a.start - b.start)) if (!kept.length || mark.start >= kept[kept.length - 1].end) kept.push(mark);
    return kept;
  });
}

/** What a selection in the joined text (lines joined by a newline) covers, a piece for each line. */
export function piecesOf(lines: string[], from: number, to: number): Piece[] {
  const pieces: Piece[] = [];
  let at = 0;
  lines.forEach((line, n) => {
    let start = Math.max(from, at) - at;
    let end = Math.min(to, at + line.length) - at;
    while (start < end && /\s/.test(line[start])) start += 1; // spaces at the edges are left out
    while (end > start && /\s/.test(line[end - 1])) end -= 1;
    if (end > start) pieces.push({ line: n, start, end });
    at += line.length + 1;
  });
  return pieces;
}

const STYLE_KEYS = ["color", "size", "font", "bold", "italic", "underline"] as const;

/** Give the selected pieces a look. A value of undefined takes that part of the look away. */
export function restyle(spans: Span[], lines: string[], pieces: Piece[], look: Partial<Omit<Span, "text" | "nth">>): Span[] {
  const next = spans.map((s) => ({ ...s }));
  for (const piece of pieces) {
    const text = lines[piece.line].slice(piece.start, piece.end);
    if (!text.trim()) continue;
    const nth = occurrences(lines, text).findIndex((o) => o.line === piece.line && o.start === piece.start);
    if (nth < 0) continue;
    let span = next.find((s) => s.text === text && s.nth === nth);
    if (!span) next.push((span = { text, nth }));
    Object.assign(span, look);
  }
  return next.filter((s) => STYLE_KEYS.some((key) => s[key] !== undefined)).map((s) => {
    const clean = { ...s };
    for (const key of STYLE_KEYS) if (clean[key] === undefined) delete clean[key];
    return clean;
  });
}

/** What the selected pieces look like now: the look they share, for the controls to show. */
export function lookOf(spans: Span[], lines: string[], pieces: Piece[]): Partial<Span> {
  const looks = pieces.map((p) => {
    const text = lines[p.line].slice(p.start, p.end);
    const nth = occurrences(lines, text).findIndex((o) => o.line === p.line && o.start === p.start);
    return spans.find((s) => s.text === text && s.nth === nth) ?? ({} as Partial<Span>);
  });
  if (!looks.length) return {};
  const same: Partial<Span> = {};
  for (const key of STYLE_KEYS) {
    const first = looks[0][key];
    if (first !== undefined && looks.every((l) => l[key] === first)) (same as Record<string, unknown>)[key] = first;
  }
  return same;
}

/** Take away the looks of the selected pieces, or of everything when `pieces` is null. */
export function clearLooks(spans: Span[], lines: string[], pieces: Piece[] | null): Span[] {
  if (!pieces) return [];
  return restyle(spans, lines, pieces, { color: undefined, size: undefined, font: undefined, bold: undefined, italic: undefined, underline: undefined });
}
