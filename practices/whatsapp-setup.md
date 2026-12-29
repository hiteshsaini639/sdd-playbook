# Setting up WhatsApp at Meta, step by step

The owner's part of `whatsapp-messages.md`: the owner clicks, one step at a
time, and the session gives the answer for each box and checks it through the
API afterwards. Learned on two setups in 2026 [1]; Meta renames its pages
often, so ask for a picture of the screen when a box differs.

**Never in the chat:** the app secret, the access token, the number's PIN,
card and bank details, codes by SMS, and a certificate that shows a tax or
bank number. They go in Meta's own page or the owner's own terminal.

## Before Meta
- A SIM that can take an SMS and has never been opened in WhatsApp, or was
  deleted there first.
- The registration certificate: exact legal name, address and number.
- Live on the website: a privacy page that names Meta and how to ask for
  deletion (at a fixed `#` place), terms, and the registered legal name in
  the footer, so that a reviewer can match it.
- A square logo, 1024 × 1024, with no transparent corners.

## 1. The business and the app
1. **Business portfolio** at `business.facebook.com`: its own for each
   business, not one shared with another project. Add a second full admin.
2. **App** at `developers.facebook.com/apps`: use case "Connect with
   customers through WhatsApp", linked to that portfolio.
3. **App settings → Basic:** icon, privacy address, terms address, data
   deletion instructions address, category. Then publish. Customers never
   see these; they see the number's profile (step 5).
4. **Business verification,** in Business settings → Security Centre. The
   legal name, address and number go in letter for letter. If the button is
   missing, fill in Business info first. One was found verified five days
   later. It raises the people written to in 24 hours from 250 to 2,000.

## 2. Meta's test number first
Meta makes a test account with the app. It needs no payment method and
writes only to phones added on **WhatsApp → API Setup → To**. Try the whole
way on it before anybody pays or a customer hears of it [2].

1. Press **Send message** there: "hello world" reaches the owner's phone.
2. **System user** in Business settings: role Employee. Assign it the app,
   and the test **and** the real WhatsApp and Messaging accounts, full
   control.
3. **Its token:** never expires; `business_management`,
   `whatsapp_business_management`, `whatsapp_business_messaging`. The one on
   API Setup dies within a day.
4. **The settings, typed on the server** in the owner's own terminal, secrets
   unseen, Enter keeping an answer already there: phone number id, account
   id, app id, app secret, token. The script makes the sixth, the callback's
   word, and shows it.
5. **WhatsApp → Configuration → Webhook:** the callback address, that word,
   and the field `messages` alone.
6. **Subscribe the app to the account** and **send the wordings**, both by
   the app's commands.

Two kinds of account: a *WhatsApp account* holds the number; a *Messaging
account* holds wordings, billing and subscriptions, and is the "business
account id" in the API. Both ids must belong together.

## 3. The try, on the owner's own phone
Before giving the steps, read in the code all that a send asks for, and
look whether the test tenant has it [3]. Then, one at a time, reading the
state on the server after each:
1. a message by a press; 2. one that goes by itself, with its document;
3. a text and a photo back, and an answer; 4. last, the word that stops it.

Settle the words now: each account approves its own, so they are sent again
for the real number.

## 4. The wordings
- Category Utility: a fact about something they already have with the
  business. No offer or news in it, or it is billed as Marketing.
- It can't begin or end with a filled-in part, and a value takes no line
  break. End each with the same signature.
- A document header needs an example file: a made-up one, no real person's.
- Approval came within an hour or so each time; Meta says up to 24.
- Meta may move one to Marketing later. The app shows the category it has.

## 5. The real number
1. **API Setup → Add phone number.** A new account, not the test one.
   **Currency: the country's own,** chosen now: changing it later means a new
   account. An Indian business billed in another gets nothing delivered from
   January 2027. Don't connect an existing WhatsApp Business app.
2. If several accounts were made by mistake, keep the one that shows the
   number, and remove the others one at a time [5].
3. **The two ids** on the server; the other answers stay.
4. **Look how it stands, then register what is missing.** Adding a number on
   the page may leave it unregistered, and saving a callback does not
   subscribe the app [4]. One number was found registered already [6].
   `register` takes a PIN of six digits the owner makes up; ten tries in 72 hours.
5. **Payment method:** Billing hub → Accounts → Messaging accounts → this
   account. Online and international payments on for the card.
6. **The profile:** WhatsApp Manager → Phone numbers → Profile. Picture,
   description, address, website. Leave the display name alone while it is
   under review: until it passes, people see the number.
7. **Send the wordings** to this account, and make the same try again.
8. **Two-step verification:** set a PIN, kept in a password manager.
9. **Switch on.** Tell the staff first.

## A card added is not yet a card that pays
The account's `health_status` turns to AVAILABLE as soon as a card is there,
and the first message can still be refused with 131042, a payment error. Say
"it works" only when a message from the real number has arrived. Refused soon
after: see that the card is on this Messaging account and not on the business
alone, wait an hour, and send again before changing anything [6].

## When it does not arrive
| Seen | Look at |
|---|---|
| 131042 | the card (above) |
| 131026 | the number is not on WhatsApp |
| 131030 | on the test number: that phone was not added at Meta |
| 132001 | the wording is not approved in this account |
| 131047 | free words after 24 hours: only a wording may go |
| 133010, 131045 | the number is not registered |
| Sent, never arrived | phone off, or the person blocked it |
| Nothing comes back | the app's subscription to the account |

## Where these rules came from
1. The food business's app, 2026: its setup was the first pass of this list.
2. The school's app, 2026-12: the owner asked to test before using the real
   number.
3. The test branch had no phone number, which the wording names.
4. The page showed all as saved while the app was not subscribed.
5. Two empty accounts made by pressing "create" again; the real one was told
   by its number.
6. The real number, 2026-12-29: added on the page some days before, it was
   registered and subscribed by the time it was read. Its owner was told the
   card worked, from the account's state; a test under forty minutes later was
   refused, and the same test 70 minutes after that arrived.
