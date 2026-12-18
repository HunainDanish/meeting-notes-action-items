---
name: meeting-notes-action-items
description: Turn a meeting transcript or recording (Zoom, Microsoft Teams, Google Meet, Otter, Fireflies, plain text; .vtt .srt .txt .docx) into clear meeting notes - a short summary, decisions, an action-item table with owner and due date, open questions, risks - plus a ready-to-send follow-up email, with every point traceable to a timestamp. Use when the user shares a transcript, call recording or messy notes and wants minutes, a recap, action items, or a follow-up email.
---

# Meeting notes, action items and follow-up

The value of meeting notes is **accuracy**: who agreed to do what, by when. Never invent an owner, a
date or a decision. Everything in the notes must be traceable to something said in the transcript.

Script: `scripts/transcript.py` (Python 3.8+; `python-docx` only for .docx transcripts).

## 1. Get a transcript

- Zoom/Teams/Meet/Otter export (.vtt, .srt, .txt, .docx), or pasted text.
- Only a recording? Transcribe it first (e.g. `faster-whisper`; on a long call use the `small` or
  `medium` model). Make sure the user has everyone's consent to record where that's required.

## 2. Parse it

```
python scripts/transcript.py meeting.vtt --outdir notes [--names "Speaker 1=Sara,Speaker 2=Ali"]
```
Writes:
- `clean_transcript.md` - one paragraph per speaker turn with timestamps, filler words removed.
- `signals.md` - talk-time per speaker, and keyword-matched **candidates** for decisions, action items,
  dates/deadlines and risks, each with speaker and timestamp.

If speakers are unnamed ("Speaker 1"), ask the user who is who and re-run with `--names`.

## 3. Write the notes (read the transcript, don't just copy the candidates)

The candidates are a checklist, not the answer: some are false positives ("I'll be honest..."), and
real commitments can be phrased without keywords. Read `clean_transcript.md` in full, then write
`notes/meeting-notes.md`:

```
# <Meeting title> - <date>
Attendees: ...    Length: ...

## Summary            (3-5 bullets: what was discussed and where it landed)
## Decisions          (each: what was decided, who decided, [timestamp])
## Action items
| # | Action (verb first) | Owner | Due | Source |
|---|---|---|---|---|
| 1 | Email the payment provider for API keys | Ali | Today | [0:20] |
## Open questions     (raised but not answered)
## Risks / blockers
## Next meeting       (if mentioned)
```

Rules:
- Owner = the person who *accepted* the task. If nobody did, write **Unassigned** and list it under
  open questions. Due = only what was said ("Friday" -> convert to a date only if the meeting date is
  known; otherwise keep "Friday"). Never guess.
- Keep the user's terminology and numbers exactly. Mark anything unclear in the audio as `[unclear]`.
- Neutral tone; no opinions about people. Leave out off-topic and personal chat.
- For long meetings (> 45 min) add a short section-by-section outline with timestamps.

## 4. Follow-up email

`notes/follow-up-email.md`: subject `Recap + next steps: <topic> (<date>)`, 2-line summary, decisions,
action items as `Owner - action - due`, open questions, and a closing line. Under 200 words, plain
text, ready to paste. Don't send it - the user sends it.

## 5. Deliver

Show the action-item table and decisions in chat, then the paths to the notes and the email draft.
Mention speaker talk-time only if the user asks for it or it's clearly useful (e.g. a sales call
coaching review).
