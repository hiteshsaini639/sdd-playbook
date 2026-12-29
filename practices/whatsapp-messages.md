# WhatsApp messages from the business's own number

This is an app that sends by itself through Meta's WhatsApp Business
Platform (a receipt, a reminder) and shows what people write back. The
guide is in three parts, each read at its own moment:
- **this page**: what to settle, what to build and in which order;
- `whatsapp-setup.md`: the owner's steps at Meta, box by box;
- `whatsapp-screens.md`: the screens, and what makes them easy.

Learned on a school's app and a food business's app. The code to copy is
the school's: `apps/api/src/{core/whatsapp-meta.ts,features/whatsapp/,
features/conversations/}`, its two commands beside them, and
`packages/schema/src/whatsapp-*.ts`.

## Settle with the owner first
1. **Which number?** One that is in no WhatsApp app: a new SIM is simplest.
   Calls and SMS on it still work. The number people already write to stays
   in its app.
2. **Which messages, and what sets each off?** One press, or by itself?
3. **Who may be written to?** Ask each person, or a signed form that says it.
4. **Who answers what people write back,** and who sees the amounts there?
5. **What name do people see?** It should match the website or the
   registered name, since Meta reviews it.
6. **How many messages a month at most?**

## Rules
- **The number is in nobody's WhatsApp app.** What people write back shows
  only where the app shows it. Build the replies before the first message
  goes to a customer, or answers are lost. A website button that opens this
  number fills the same page.
- **Ask first, and keep the answer.** It belongs to the number, not to the
  record it was typed on. One word in a message stops them, and the app acts
  on it by itself.
- **Where a signed form is the yes,** only a no is kept: never write a yes
  that nobody gave. Then a lost no means a message to somebody who refused,
  so a database restore switches sending off before the app starts, until
  the noes since the copy are entered again [3].
- **Send the wordings to Meta by a command, from the code.** Typed in by
  hand, one went in under the wrong category and its name was held for 30
  days [1]. Changed words get a new name (`…_2`).
- **Give it a limit a month of its own,** which the owner can change. We
  found no page of Meta's that says where to set one [2]. Count from the kept
  messages, those waiting too, and leave answers to people out: those have
  1,000 free a month for each number, and are charged past it (Oct 2026).
- **Everything ships switched off,** and one press switches it on. What was
  saved before that press sends nothing.

## How a message goes
1. **A row first, Meta after.** The payment's own transaction writes a row
   "waiting"; the person at the screen is answered at once. Meta being down
   never fails a payment.
2. **One that goes by itself waits two minutes,** so a typing mistake put
   right at once is never read. A correction starts the time again.
3. **A loop takes what is due** and holds it, so two copies of the app never
   send one row. It asks again whether it may go: sending on, no "no", still
   true, room in the limit. It works out the words now, not when pressed.
4. **A document is uploaded to Meta,** never linked: a link opens for
   whoever has it.
5. **A refusal that may pass** (Meta busy, too many at once) is tried again
   after 1, 5 and 30 minutes. Any other ends at once with its reason.
6. **Meta's reports move it on:** sent, arrived, read, failed. They come in
   any order and more than once, so a state never goes back, and one can be
   here before the row holds Meta's id: look again after a moment.

**Meta's 200 means taken, not delivered.** Before you say a message works,
read its last state in the app's own table, not the reply to the send nor a
line that says Meta called back. One can still end as failed with 131049, "healthy
ecosystem engagement": Meta counts that template as Marketing, and the person
has had many lately from any business. Reword it plainly (what happened, no
greeting that sells), send it in as Utility under a new name, and show in the
settings what Meta bills each template as, since Meta changes it by itself [4].

One place in the code says why a message may not go. The button, the loop
and the screens all ask it.

## What Meta calls back
- **Check the signature over the raw bytes before reading anything.** An
  unsigned or malformed body is 401 and changes nothing. Then answer 200
  quickly: Meta repeats a failed call for up to 7 days.
- **Keep each message once,** by Meta's id.
- **A number may be missing:** people can hide it behind a username. Meta's
  id for the person is always there, so find them by it first.
- **Fetch a photo after answering,** with the token, from Meta's own hosts
  alone; its address lasts five minutes and its id seven days. Make it again
  smaller, without its place and camera, and serve it only inside the app.
- **A stranger can write too:** cap what one unknown person can send, and
  delete it after a set time that the privacy page names.

## Keep
| Table | Holds |
|---|---|
| answers | number, yes or no, who, when; added to, never changed |
| settings | on or off and since when, the month's limit, the test list |
| messages | kind, number, what it is about, state, reason, tries, Meta's id, the words as sent, each time, the press's key |
| conversations and their messages, photos apart | who wrote, what, whether it waits for an answer |

No name, number or word of a message goes in a log. Tests run against a fake
Meta; the real one is wired in the start file alone.

## Order of release
**(A)** The privacy page and the terms, which Meta asks for. **(B)** Sending,
switched off. **(C)** Replies. **(D)** The whole way on Meta's test number,
from a made-up tenant that writes only to listed phones and marks its
messages as a test. **(E)** The real number, the same try, then the switch.

## Where these rules came from
1. The food business's app, 2026: a wording entered as Marketing.
2. The school's app, 2026-12: the owner asked to try it before using the
   real number, and asked for a limit on what is spent. The test number
   answered both the same day.
3. The same month: messages went on for every parent until a no, on the day the
   server got a new backup job. The restored copy would have come up with
   sending on and the newest noes gone.
4. The food business's app, 2026-12: Meta had put three of its six wordings,
   sent in as Utility, under Marketing, and refused three messages to one
   person. One refusal was read as a delivery, from a callback in the web log.
