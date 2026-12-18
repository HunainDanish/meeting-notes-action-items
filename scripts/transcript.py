"""Parse a meeting transcript (Zoom, Teams, Google Meet, Otter, Fireflies, plain text; .vtt .srt
.txt .md .docx) into a clean speaker-by-speaker transcript, talk-time stats, and candidate action
items / decisions / dates with timestamps, for writing accurate meeting notes.

  python transcript.py meeting.vtt [--outdir notes] [--names "Speaker 1=Sara,Speaker 2=Ali"]

Writes clean_transcript.md and signals.md. Standard library (python-docx for .docx).
"""
import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

TS = r"(?:\d{1,2}:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?"

ACTION = re.compile(
    r"\b(i'll|i will|i can|we'll|we will|you'll|can you|could you|would you|let's|let me|action item|"
    r"follow[ -]?up|to-?do|need(?:s)? to|have to|going to|gonna|send|share|schedule|set up|book|"
    r"review|draft|prepare|update|fix|by (?:mon|tue|wed|thu|fri|sat|sun)\w*|by (?:end of|eod|eow|tomorrow|next)|"
    r"deadline|due)\b", re.I)
DECISION = re.compile(r"\b(we agreed|agreed|we decided|decided|decision|let's go with|go with|final(?:ly|ise|ize)?|"
                      r"approved?|sign(?:ed)? off|confirmed?|we'll use|we will use|settled)\b", re.I)
DATE = re.compile(r"\b(today|tomorrow|tonight|this week|next week|end of (?:day|week|month|quarter)|eod|eow|"
                  r"(?:mon|tues|wednes|thurs|fri|satur|sun)day|"
                  r"\d{1,2}(?:st|nd|rd|th)?\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*|"
                  r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*\s+\d{1,2}(?:st|nd|rd|th)?|"
                  r"q[1-4]|\d{1,2}/\d{1,2}(?:/\d{2,4})?)\b", re.I)
RISK = re.compile(r"\b(blocker|blocked|risk|concern|worried|issue|problem|delay(?:ed)?|behind|budget|"
                  r"can't|cannot|won't work|depends on|waiting (?:on|for))\b", re.I)
FILLER = re.compile(r"\b(?:um+|uh+|erm|you know|i mean)\b,?\s*", re.I)


def to_sec(t):
    if not t:
        return None
    t = t.replace(",", ".")
    s = 0.0
    for p in t.split(":"):
        s = s * 60 + float(p)
    return s


def hms(s):
    if s is None:
        return ""
    s = int(s)
    return f"{s // 3600:d}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60:d}:{s % 60:02d}"


def read_text(path):
    p = Path(path)
    if p.suffix.lower() == ".docx":
        try:
            import docx
        except ImportError:
            sys.exit("pip install python-docx  (or save the transcript as .txt)")
        return "\n".join(par.text for par in docx.Document(p).paragraphs)
    return p.read_text(encoding="utf-8-sig", errors="replace")


def split_speaker(text):
    m = re.match(r"^<v(?:\.[^ >]*)?\s+([^>]+)>(.*?)(?:</v>)?$", text.strip())
    if m:
        return m.group(1).strip(), m.group(2).strip()
    m = re.match(r"^([A-Z][\w.'-]*(?:\s+[A-Z][\w.'-]*){0,3}|Speaker\s*\d+|SPEAKER_\d+)\s*:\s+(.+)$", text.strip())
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return None, text.strip()


def parse(text):
    """-> list of (start_sec|None, end_sec|None, speaker|None, text)"""
    lines = text.splitlines()
    out = []
    cue = re.compile(rf"^\s*({TS})\s*-->\s*({TS})")
    if any(cue.match(l) for l in lines[:50]):
        i = 0
        while i < len(lines):
            m = cue.match(lines[i])
            if m:
                s, e = to_sec(m.group(1)), to_sec(m.group(2))
                i += 1
                body = []
                while i < len(lines) and lines[i].strip() and not cue.match(lines[i]):
                    body.append(lines[i].strip())
                    i += 1
                # drop trailing SRT index number
                if body and re.fullmatch(r"\d+", body[-1]):
                    body.pop()
                txt = re.sub(r"</?c[^>]*>|<\d\d:[^>]+>", "", " ".join(body))
                spk, t = split_speaker(txt)
                if t:
                    out.append((s, e, spk, t))
            else:
                i += 1
        return out
    # plain text formats
    cur_spk, cur_t = None, None
    head = re.compile(rf"^\s*(?:\[?({TS})\]?\s*[-–]?\s*)?(.+?)\s*(?:\(?({TS})\)?)?\s*$")
    for raw in lines:
        l = raw.strip()
        if not l or re.fullmatch(r"WEBVTT.*|\d+", l):
            continue
        # "[00:01:02] Name: text" or "Name: text"
        m = re.match(rf"^\[?({TS})\]?\s*[-–]?\s*(.*)$", l)
        t_here = None
        if m:
            t_here, l = to_sec(m.group(1)), m.group(2).strip()
        spk, txt = split_speaker(l)
        if spk:
            out.append((t_here, None, spk, txt))
            cur_spk = spk
            continue
        # Otter/Meet style: "Name  0:05" on its own line, text below
        m2 = re.match(rf"^(.{{2,40}}?)\s{{2,}}({TS})$", l) or re.match(rf"^([A-Z][\w.' -]{{1,38}})\s+({TS})$", l)
        if m2:
            cur_spk, cur_t = m2.group(1).strip(), to_sec(m2.group(2))
            continue
        out.append((t_here if t_here is not None else cur_t, None, cur_spk, l))
        cur_t = None
    return out


def merge(rows, names):
    merged = []
    for s, e, spk, t in rows:
        spk = names.get(spk, spk) if spk else (merged[-1][2] if merged else "Unknown")
        if merged and merged[-1][2] == spk:
            ps, pe, _, pt = merged[-1]
            merged[-1] = (ps, e if e is not None else pe, spk, pt + " " + t)
        else:
            merged.append((s, e, spk, t))
    return merged


def sentences(t):
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+", t) if x.strip()]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--outdir", default=".")
    ap.add_argument("--names", default="", help='rename speakers: "Speaker 1=Sara,Speaker 2=Ali"')
    ap.add_argument("--keep-fillers", action="store_true")
    a = ap.parse_args()
    names = dict(x.split("=", 1) for x in a.names.split(",") if "=" in x)
    names = {k.strip(): v.strip() for k, v in names.items()}
    rows = parse(read_text(a.file))
    if not rows:
        sys.exit("Could not read any lines from the transcript")
    turns = merge(rows, names)
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)

    words = defaultdict(int)
    secs = defaultdict(float)
    turns_n = defaultdict(int)
    qs = defaultdict(int)
    timed = all(r[0] is not None and r[1] is not None for r in rows)
    for s, e, spk, t in rows:
        spk = names.get(spk, spk) if spk else None
        if spk is None:
            continue
        words[spk] += len(t.split())
        if timed:
            secs[spk] += max(0.0, e - s)
        qs[spk] += t.count("?")
    for _, _, spk, _ in turns:
        turns_n[spk] += 1
    starts = [r[0] for r in rows if r[0] is not None]
    ends = [r[1] or r[0] for r in rows if (r[1] or r[0]) is not None]
    duration = (max(ends) - min(starts)) if starts and ends else None

    with open(out / "clean_transcript.md", "w", encoding="utf-8") as f:
        f.write(f"# Transcript: {Path(a.file).name}\n\n")
        for s, _, spk, t in turns:
            if not a.keep_fillers:
                t = re.sub(r"\s+([,.?!])", r"\1", re.sub(r",\s*,", ",", FILLER.sub("", t)))
                t = re.sub(r"\s{2,}", " ", t).strip()
            stamp = f"[{hms(s)}] " if s is not None else ""
            f.write(f"**{spk}** {stamp}\n{t}\n\n")

    cands = {"action": [], "decision": [], "date": [], "risk": []}
    for s, _, spk, t in turns:
        for sen in sentences(t):
            tag = f"[{hms(s)}] " if s is not None else ""
            line = f"- {tag}**{spk}**: {sen}"
            if DECISION.search(sen):
                cands["decision"].append(line)
            if ACTION.search(sen) and len(sen.split()) >= 4:
                cands["action"].append(line)
            if DATE.search(sen):
                cands["date"].append(line + f"  _(mentions: {', '.join(sorted({m.group(0) for m in DATE.finditer(sen)}))})_")
            if RISK.search(sen):
                cands["risk"].append(line)

    total_w = sum(words.values()) or 1
    with open(out / "signals.md", "w", encoding="utf-8") as f:
        f.write(f"# Signals: {Path(a.file).name}\n\n")
        f.write(f"Length: {hms(duration) if duration else 'unknown'} | speakers: {len(words)} | "
                f"words: {total_w:,} | turns: {len(turns)}\n\n## Talk time\n\n| Speaker | Share | Words | ")
        f.write("Minutes | " if timed else "")
        f.write("Turns | Questions |\n|---|---|---|" + ("---|" if timed else "") + "---|---|\n")
        for spk in sorted(words, key=words.get, reverse=True):
            f.write(f"| {spk} | {words[spk] / total_w:.0%} | {words[spk]:,} | " + (f"{secs[spk] / 60:.1f} | " if timed else "")
                    + f"{turns_n[spk]} | {qs[spk]} |\n")
        for key, title in (("decision", "Possible decisions"), ("action", "Possible action items"),
                           ("date", "Dates and deadlines mentioned"), ("risk", "Risks, blockers, concerns")):
            f.write(f"\n## {title} ({len(cands[key])})\n\n" + ("\n".join(cands[key]) if cands[key] else "_none found_") + "\n")
        f.write("\n_These are keyword matches to check against the transcript, not final notes._\n")

    print(f"{len(rows)} lines -> {len(turns)} turns, {len(words)} speakers, {total_w:,} words"
          + (f", {hms(duration)}" if duration else ""))
    for spk in sorted(words, key=words.get, reverse=True):
        print(f"  {spk:20s} {words[spk] / total_w:5.0%}")
    print(f"candidates: {len(cands['action'])} actions, {len(cands['decision'])} decisions, "
          f"{len(cands['date'])} dates, {len(cands['risk'])} risks")
    print(f"wrote {out / 'clean_transcript.md'} and {out / 'signals.md'}")
    if "Unknown" in words or any(re.fullmatch(r"(Speaker\s*\d+|SPEAKER_\d+)", s) for s in words):
        print("NOTE: some speakers are unnamed - ask the user who is who and re-run with --names")


if __name__ == "__main__":
    main()
