# WhatsApp in the app: the screens, and what makes them easy

The screens that go with `whatsapp-messages.md`, all of them live on the
school's app (the log since 2026-12-30).

**The aim:** staff never wonder whether a message went. Each place that could
send one says what will happen, what did happen, and what to do if it failed,
in the words they use at work.

## 1. Where it lives
| Screen | For | In the menu |
|---|---|---|
| WhatsApp | the owner: switch, limit, wordings | under Settings |
| Message log | "did it reach them?" | below it |
| Messages | what people wrote, and answers | with the daily work, with a count |
| A part on the person's record | may we write, and to which number | none |
| A part on the thing itself (payment, order) | how its message got on | none |

## 2. The WhatsApp page
- **One switch,** with who turned it and when. The question before it says
  what starts and what does not: "From now on each payment's receipt goes by
  itself… Payments already saved send nothing."
- **What is missing on the server,** as a list of ticks and crosses, never a
  value. The switch appears once all are there.
- **This month: "34 of 500",** and how many wait. Orange from 80%, red when
  full, and it says what now happens. The limit is changed beside it.
- **What the messages say,** as Meta holds them now, each with "Approved",
  "Waiting", "Refused", or "Meta holds other words than these". Say when Meta
  bills one as advertising. Read apart from the page, so that a slow Meta
  does not hold it up.
- **On the test tenant,** the list of phones it may write to.

## 3. On the person's record
For each number: on, yes or no, by whom and when; two buttons in plain words,
"They agreed" and "They said no"; and one line that ends all doubt: "Reminders
and receipts go to 98…". An answer holds for every record with that number,
and the note after saving says so.

## 4. Sending by a press
- **Show the message as it will arrive,** filled in, with the number it goes
  to. What the user approves is what is sent.
- **Warn, don't block:** "Paid two days ago", "Reminded on Monday". The
  button then reads **Send anyway**.
- **Send to all:** every person ticked, with the amount; a line that follows
  the ticks ("12 people, 10 messages, ₹84,000 in all"); a button that says the
  number, "Send 10 messages". People who share a number get one message.
- **After it,** say how many are on their way, and name who was left out and
  why.
- **When the business's number can't send** (off, limit reached), the same
  button opens WhatsApp on the user's own phone with the words written, and
  asks afterwards "Did you send it?". Work never stops.
- **One press sends one.** The window makes a key as it opens, and the
  server keeps it: a second press, or a retry on a bad line, sends nothing.

## 5. Messages that go by themselves
On the payment or order: "The receipt goes on WhatsApp in a minute or two",
then sent, arrived, read, each with its time. The page looks again by itself
a few times, then stops.
- **Not sent** gives the reason and **Send again.**
- **Corrected after it went:** "They hold the receipt from before this was
  corrected", beside Send again.
- While sending is off, say nothing here: it is no fault of this payment.

## 6. Messages: what people write
- **Waiting first,** with a count in the menu and on the start page.
- **Opening one does not clear it.** What the owner reads still waits for
  whoever answers. An answer clears it, or "Done, it needs no answer".
- **Say who it is:** the people on record with that number, each a link; "Not
  on record"; or "This person hides their number".
- **Show our own messages in the same thread,** so that "ok, tomorrow" makes
  sense.
- **The 24 hours:** under the box, "WhatsApp allows an answer until 5:40 pm".
  After that the box gives way to **Call**. What was half typed stays, to be
  read out.
- **A photo** opens large in place. A voice note, video or file is not kept:
  "Sent a voice note: ask them to write or call."
- **The word that stops messages** is acted on at once, answered once, and
  shown in the thread. The same person writing it in a sentence is not
  stopped.
- Look again quietly while it is open, without keeping the login alive.

## 7. The message log
One line for each message we sent: when and by whom, or "by itself"; the person and number;
what it is, linked to its payment; the state with its time, or why not; and,
opened, the words as sent.
- **Filters:** message, person or number, state, from, until. They stay when
  the user opens something and comes back: keep them in the browser's history
  entry (`history.replaceState`), not in the address, which browsers list and
  servers log. Keep the api's query out of the web log too. A new visit
  starts clean.
- **"Not sent" is one choice,** whoever refused it.
- **A count in the menu of those that failed,** so that nobody has to go
  looking, with "Mark as seen". Leave out what somebody chose: a no, or
  sending switched off. Count one still "Sent" after three days: it never
  arrived.

## 8. Words for the states
| State | Say |
|---|---|
| waiting | Waiting to go |
| sent | Sent |
| delivered | Arrived |
| read | Read |
| failed (Meta refused), skipped (we did not ask) | Not sent: and why |

Put Meta's codes in words once, in one table that every screen reads, and
say what to do: "This number is not on WhatsApp", "Meta wants a payment
method". A code nobody listed shows Meta's own words. Some people turn off
the blue ticks, so "Arrived" is success; never write "not read" as a fault.

## 9. The words people receive
Say who it is about, the amount, the date, and whom to call. Short lines, in
the language they speak at home, the same signature under each. Draw it as it
will look and let the owner change it before Meta sees it. On a test tenant
the name begins with "TEST".

## 10. Before it is called done
- 360 and 1280 px, with the longest names and the longest message.
- Loading, empty ("Nobody is waiting for an answer") and failed, on each.
- A user who may see one branch finds nothing of another's, by the address
  too.
- A no given while a message waits: it does not go.
- Two presses, one message. A changed sum: the new one goes.
- The whole way on the owner's own phone, from the test tenant.
