# Meeting notes, action items and follow-up

![cover](assets/cover.png)

Turn a meeting transcript or recording (Zoom, Microsoft Teams, Google Meet, Otter, Fireflies, plain text; .vtt .srt .txt .docx) into clear meeting notes - a short summary, decisions, an action-item table with owner and due date, open questions, risks - plus a ready-to-send follow-up email, with every point traceable to a timestamp. Use when the user shares a transcript, call recording or messy notes and wants minutes, a recap, action items, or a follow-up email.

An agent skill in the open **SKILL.md** format. It works with Claude Code, Codex CLI, Cursor, Gemini CLI, VS Code Copilot and other agents that load skills.

## Install

**Claude Code** (personal skills folder):

```bash
git clone https://github.com/HunainDanish/meeting-notes-action-items.git ~/.claude/skills/meeting-notes-action-items
```

Windows (PowerShell):

```powershell
git clone https://github.com/HunainDanish/meeting-notes-action-items.git "$env:USERPROFILE\.claude\skills\meeting-notes-action-items"
```

Other agents: copy this folder into the agent's skills directory. Then just ask your agent for the task; it loads the skill when it fits.

Also on the Agensi marketplace: https://www.agensi.io/creators/hunain-danish

## What's inside

- `SKILL.md` - the instructions your agent follows
- `scripts/transcript.py` - parse Zoom/Teams/Meet/Otter transcripts into a clean transcript, talk-time stats and candidate actions, decisions, dates and risks

## Author

Hunain Danish - Full-stack & AI engineer. [LinkedIn](https://www.linkedin.com/in/hunaindanish) · [Portfolio](https://hunain-danish.vercel.app)

## License

MIT
