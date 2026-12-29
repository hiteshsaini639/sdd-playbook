# WhatsApp messages from the business's own number

This is an app that sends by itself through Meta's WhatsApp Business
Platform: a receipt, a reminder. Read it before planning one, and again
before the first real number. Learned on a school's app and a food
business's app.

## Before it is built
- **The number is in nobody's WhatsApp app.** What people write back shows
  only where the app shows it. Build the replies before the first message
  goes to a customer, or answers are lost.
- **Ask first, and keep the answer.** Each number has a yes or a no, with
  who asked and when. One word in the message stops them, and the app acts
  on it by itself.
- **Where a signed form is the yes,** as on an admission, only a no is kept: never
  write a yes that nobody gave. Then a lost no means a message to somebody
  who refused. The steps of a database restore switch sending off before the app
  starts, until the noes since the copy are entered again [5].
- **Send the wordings to Meta by a command, from the code.** Typed in by
  hand, one went in under the wrong category and its name was held for 30
  days [1]. The admin says when the words at Meta differ from the code's.
- **Give it a limit a month of its own,** which the owner can change beside
  the count of what went. We found no page of Meta's that says where to set
  one [2]. Count from the kept messages, those waiting too, and leave
  answers to people out.

## Meta's test number first
It needs no payment method and writes only to phones added on its page, so
the whole way can be tried by the owner before anybody pays or a customer
hears of it [2]:
1. a message by a press, and one that goes by itself;
2. the marks: sent, delivered, read;
3. a text and a photo back, and an answer to them;
4. the word that stops the messages.

Before giving the owner the steps, read in the code everything a send asks
for, and look whether the test account has it. A phone number missing on
one record would have refused the first try [3].

Wordings are approved for each account, so they are sent again for the real
number. Settle the words while still on the test number.

## Two steps Meta's page does not do
A number added and checked on Meta's page may still not be able to send, and
a callback saved there does not subscribe the app to the account [4]. Both
are done through the API, so give the app a command that first shows how the
number stands and then does only what is missing. Look before asking the
owner for a PIN: one number was found registered already [6]:
- **register the number** (`POST /<phone number id>/register`) with a PIN of
  six digits that the owner chooses and types unseen. Ten wrong tries block
  it for three days;
- **subscribe the app to the account** (`POST /<account id>/subscribed_apps`).
  Meta checks the callback's address and says it is saved whether or not the
  app is subscribed, so ask for the subscription itself.

## A card added is not yet a card that pays
The account's `health_status` turns to AVAILABLE as soon as a card is there,
and the first message can still be refused with 131042, a payment error.
Say "it works" only when a message from the real number has arrived. Refused
soon after the card was added: check that the card is on this messaging
account and not on the business alone, wait an hour, and send again before
changing anything [6].

## Where these rules came from
1. The food business's app, 2026: a wording entered as Marketing.
2. The school's app, 2026-12: the owner asked to try it before using the
   real number, and asked for a limit on what is spent. The test number
   answered both the same day.
3. The same day: the test branch had no phone number, which the reminder's
   wording names. Found by reading the data before the press.
4. The same week: the page showed the number as added and the callback as
   saved. Reading the account's state through the API showed that the app
   was not subscribed.
5. The same month: messages went on for every parent until a no, on the day the
   server got a new backup job. The restored copy would have come up with
   sending on and the newest noes gone.
6. The real number, 2026-12-29: added on the page some days before, it was
   registered and subscribed by the time it was read. Its owner was told the
   card worked, from the account's state; a test under forty minutes later was
   refused, and the same test 70 minutes after that arrived.
