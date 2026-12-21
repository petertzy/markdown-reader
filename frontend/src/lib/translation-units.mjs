/**
 * Sentence splitting for sentence-by-sentence translation.
 *
 * This must agree with the backend splitter in `backend/ai_logic.py`
 * (`split_text_into_translation_units`) and its test suite
 * (`tests/test_translation_units.py`): the client batches these units and the
 * backend translates each batch verbatim, so a unit boundary that exists on
 * only one side changes what the user sees as pairs.
 */

const SENTENCE_END_CHARS = ".!?。！？";
// A full-width terminator ends a sentence whatever follows it — CJK text has no
// space after 。！？.
const CJK_SENTENCE_END_CHARS = new Set(["。", "！", "？"]);
// Closing punctuation that belongs to the sentence it terminates; a
// quoted/bracketed sentence keeps its closing quote/bracket in the same unit.
const SENTENCE_CLOSING_CHARS = new Set([
  ...'"\')]」』）】》〉〙〗〛｝］',
]);

// Abbreviations whose period does not end the sentence (mirrors the backend's
// _PERIOD_NOT_SENTENCE_END).
const PERIOD_NOT_SENTENCE_END = new Set([
  "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st", "rev", "gen", "col",
  "capt", "lt", "sgt", "fig", "ed", "vol", "no", "dept", "univ", "corp",
  "inc", "ltd", "co", "vs", "etc", "al", "approx", "e.g", "i.e", "u.s",
  "u.k", "a.m", "p.m",
]);

// True when the "." at `periodIndex` ends a known abbreviation, a single-letter
// initial ("J."), or a dotted acronym ("U.S.").
function isAbbreviationPeriod(text, periodIndex) {
  let start = periodIndex;
  while (start > 0 && text[start - 1] !== " " && text[start - 1] !== "\t") {
    start -= 1;
  }
  const token = text.slice(start, periodIndex).toLowerCase().replace(/\.+$/, "");
  if (!token) return false;
  return (
    PERIOD_NOT_SENTENCE_END.has(token) ||
    (token.length === 1 && /^\p{L}$/u.test(token)) ||
    /^(?:[a-z]\.)+[a-z]?$/.test(token)
  );
}

function isUpperCaseLetter(char) {
  return char === char.toUpperCase() && char !== char.toLowerCase();
}

// First non-space / non-closing-quote char from `index` on, or null.
function firstCharAfter(line, index) {
  while (index < line.length && (/\s/.test(line[index]) || "\"'`)]}".includes(line[index]))) {
    index += 1;
  }
  return index < line.length ? line[index] : null;
}

export function splitTextIntoTranslationUnits(content) {
  const text = content.trimEnd();
  if (!text) return [];
  const units = [];
  let buffer = "";
  let fence = null;
  const listIndents = [0];

  const flush = () => {
    const unit = buffer.trim();
    if (unit) units.push(unit);
    buffer = "";
  };

  // Match Python's str.splitlines(), including legacy and Unicode line breaks.
  const lines = text.split(/\r\n|[\n\v\f\r\x1C-\x1E\x85\u2028\u2029]/);
  lines.forEach((line, lineIndex) => {
    // Blank lines keep the list open. A dedent ends the item and any
    // unclosed fence inside it, returning to the enclosing indentation.
    const prefix = /^[ \t]*/.exec(line)[0];
    let indent = 0;
    for (const char of prefix) indent += char === "\t" ? 4 - (indent % 4) : 1;
    if (prefix.length < line.length) {
      while (indent < listIndents.at(-1)) {
        listIndents.pop();
        if (fence !== null) {
          flush();
          fence = null;
        }
      }
    }

    // Check columns, but keep the original tabs in the translation unit.
    const relative = indent - listIndents.at(-1) <= 3 ? line.slice(prefix.length) : "";
    const marker = /^(`{3,}|~{3,})(.*)$/.exec(relative);
    if (fence !== null) {
      buffer += `\n${line}`;
      if (marker && marker[1].startsWith(fence) && /^[ \t]*$/.test(marker[2])) {
        flush();
        fence = null;
      }
      return;
    }
    if (marker && (marker[1][0] === "~" || !marker[2].includes("`"))) {
      flush();
      fence = marker[1];
      buffer = line;
      return;
    }
    const item = /^(?:[-*+]|[0-9]{1,9}[.)]) {1,4}(?=\S)/.exec(relative);
    if (item) listIndents.push(indent + item[0].length);

    if (!units.length && !buffer) line = line.trimStart();
    const stripped = line.trim();
    if (!stripped) {
      flush();
      return;
    }
    if (stripped.startsWith("#") || stripped.startsWith(">") || stripped.startsWith("-") ||
        stripped.startsWith("*") || stripped.startsWith("+") || /^\d+\.\s/.test(stripped)) {
      flush();
      units.push(line);
      return;
    }
    for (let index = 0; index < line.length; index += 1) {
      const char = line[index];
      const nextChar = line[index + 1] ?? "";
      buffer += char;
      const boundary =
        CJK_SENTENCE_END_CHARS.has(char) ||
        (SENTENCE_END_CHARS.includes(char) && ["", " ", "\t", "\"", "'", ")", "]"].includes(nextChar));
      if (!boundary) continue;
      let endsSentence = true;
      if (char === ".") {
        // "Dr." / "e.g." / "U.S." do not end a sentence.
        if (isAbbreviationPeriod(line, index)) {
          endsSentence = false;
        } else {
          // "Version 1.2. Next" — only split when the next word is capitalized.
          const following = firstCharAfter(line, index + 1);
          if (following !== null && !isUpperCaseLetter(following)) {
            endsSentence = false;
          }
        }
      }
      if (endsSentence) {
        // Absorb a closing quote/bracket into the finished unit, otherwise it
        // becomes the first character of the next one.
        while (index + 1 < line.length && SENTENCE_CLOSING_CHARS.has(line[index + 1])) {
          index += 1;
          buffer += line[index];
        }
        flush();
      }
    }
    if (lineIndex < lines.length - 1 && buffer) buffer += " ";
  });
  flush();
  return units;
}
