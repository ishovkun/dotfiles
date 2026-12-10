---
name: one-thing
description: Walk the user through a list of open questions, decisions or issues one item at a time, explaining each from scratch and settling it before moving on. Use when invoked as /one-thing, or when asked to go through a multi-item report, review, or list of decisions one by one.
---

# One thing at a time

The user has a list of things to settle (decisions, review threads, open
questions, bugs). If you dump all of them at once, they forget item 1 by the
time you answer item 5. So you take them one at a time.

## Setup (once, silently)

1. Find the list. It is usually the last long message in the chat: a report
   from you, a pasted report from another agent, or review comments. If the
   user named a different source, use that. If it is unclear which list, ask.
2. Split it into separate items. Every decision, question or action the user
   has to weigh in on is an item. Drop pure status lines ("tests pass") unless
   they need a reply.
3. Order them: blockers first, then whatever later items depend on, then the
   rest. Keep the original order when there is no reason to change it.
4. Do not show the whole list. Say only how many items there are, in one line
   ("5 things. Here's the first."), then go straight to item 1.

## Presenting an item

Explain it as if the user has never seen this conversation:

- **Header:** `Item N of M: <plain title>`.
- **Context:** what part of the system this is about and how it works today,
  in a few sentences. Assume no memory of earlier messages, file names or
  labels. Define every term the first time.
- **The problem:** what goes wrong, with a concrete example (inputs, what
  happens, what the user would see).
- **Options:** each one with what it costs (code size, speed, risk, breaking
  changes). Mark the one you recommend and why.
- **The question:** end with exactly one clear question the user can answer
  in a few words.

Keep it short. No references to other items unless they truly depend on each
other, and if they do, explain the link in plain words.

## Iterating

- Answer the user's clarifying questions about the current item only. If they
  are unrelated or about another item, park them and say you will come back
  to them.
- If answering needs research (reading code, running something), do it, but
  stay on this item.
- Do not start implementing the decision unless the user says so. Record it
  and move on.
- When the item is settled, sum up the decision in one line
  ("Decided: refuse with a 400.") and ask `Next?`.
- The user may say "next" at any time; it means settled (or skipped). If it
  is not clear what they decided, say what you think they decided in one line.

## Next item

Only after the user confirms, present the next item the same way, from
scratch. Never show two items in one message.

## Wrap-up

After the last item, print a short list of all decisions, one line each,
including skipped items marked as skipped. Then ask whether to act on them
now (or send them to the agent that wrote the report, if there is one).
