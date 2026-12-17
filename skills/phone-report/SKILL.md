---
name: phone-report
description: Send the user a Markdown write-up (with its images, tables, code and math) as one self-contained HTML page to their Telegram, readable on the phone. Use when invoked as /phone-report, or when asked to send, push or share a .md file, report, notes or figures to Telegram or "to my phone".
---

# Phone report

The user reads on the phone. Markdown inside Telegram messages is unreadable
and a bare .md loses its images, so send one HTML file with everything
embedded. Tapping it in Telegram opens it formatted, with pictures, offline.

## Send

```sh
python3 ~/dotfiles/skills/phone-report/phone_report.py PATH.md [--title "T"] [--toc] [--caption "one line"]
```

- PATH can also be an existing .html file; it is sent as is.
- Images the Markdown links to (`![caption](fig.png)`) are resolved relative to
  the .md's folder and embedded. Use PNG, JPEG or SVG files on this Mac; a
  missing image stops the build instead of sending a broken page.
- Math in `$...$` / `$$...$$` renders natively (MathML), no network needed.
- Light and dark mode follow the phone.
- `--toc` adds a contents list; use it for long reports.
- `--to general` sends to the General topic. The default sends to this
  agent's own Telegram topic when it is connected, otherwise General.
- `--no-send` only builds and prints the HTML path, to check it first.

The script reads the bot token from Bridge's Telegram config and gives it to
curl on stdin. Never print, log or paste the token.

## Writing the page

If there is no .md yet, write one in the scratchpad or temp dir first. The
user reads it on a phone screen with a short attention span:

- Lead with the conclusion in two or three sentences.
- Short sections with plain headings; short paragraphs; lists over prose.
- Tables only when they really compare things; keep them narrow (they scroll
  sideways on the phone).
- Give every figure a caption that says what to look at.
- No internal agent context, invented labels or unexplained abbreviations.

## Report

Tell the user in one line what was sent and where (the script prints it).
If the send fails, show the script's error; do not retry through another
route, and do not fall back to pasting the Markdown into a message.
