# Auth and sessions

Login, tokens and expiry for a staff-facing console, independent of
framework. Each rule below cost a real project time when it was missing.

## Tokens
- **Access token**: a short-lived signed JWT (about 15 minutes) returned in the
  response body and **held in memory** by the client. Sent as a bearer header.
  Never in `localStorage`, `sessionStorage` or a readable cookie.
- **Refresh token**: an opaque random value, not a JWT, stored **hashed** in the
  database. It sits in a cookie that is `HttpOnly`, `Secure`,
  `SameSite=Strict`, host-scoped, and `Path` set to the auth routes only. Then
  the refresh endpoint is the only cookie-authenticated route, so CSRF has
  nothing to aim at.
- It is opaque because everything it says has to be checked against the
  database anyway: revoked, expired, account still active.
- **The token carries identity, not permissions.** Permissions are resolved per
  request (`permissions.md`). A permission-version claim stamped on the user
  row lets one bump kill every access token that user holds.
- **The access token names its session**, and each request checks that the
  session is live. Without it, "signed out everywhere" leaves every copied
  token working for its last 15 minutes. [1]
- **Rotation with reuse detection was tried and withdrawn.** Its alarm, "the
  same token arrived twice", is exactly what two open tabs produce, so it
  signed people out for ordinary use. "One column" became a hundred lines and
  a bug that deleted live sessions. The host-scoped cookie already closes the
  copy threat. Revocation (`revoked_at`) is what ends sessions.

## Expiry
| | |
|---|---|
| access | ~15 min |
| refresh, idle | one working shift (e.g. 8 h) |
| refresh, absolute | e.g. 7 days from login |
| reset token | 60 min, single use |

- The client refreshes ahead of expiry while in use.
- **A timer is not use.** Before adding a count or a list that reads itself every
  minute, make its request use the token at hand and never renew it, or an open
  tab on an empty desk stays signed in until the absolute limit. When the token
  has run out it skips the read, and reads again when the window gets the focus.
  Test it with the clock moved past the idle limit and nobody touching the page. [3]
- When a session does end, a **re-login dialog opens over the current
  screen** and the unsaved form survives. A redirect that throws away
  half-typed work is how a tool earns a bad name.
- A password change, a reset or a disabled account revokes every refresh token
  of that user at once.
- **A tab holds back its token renewal while its own password change waits for
  its answer.** The change ends the session the tab's old cookie names. A
  renewal sent meanwhile carries that cookie and is refused, and the refusal
  clears the cookie the change has just set: the person who changed their
  password is signed out. Any screen that polls sends one. [2]

## Login
- Throttle on three axes: IP, identifier, and the IP-and-identifier pair. Add
  delay on failures and lock an identifier briefly (about 15 minutes).
  **Never lock durably**: a permanent lock is a denial of service anyone can
  trigger against a known name.
- **Count the attempt before checking the password.** Counted after, guesses
  sent at the same moment all find the counter at zero. Test the limit with
  30 guesses at once, not in turn. [1]
- **Hold an attempt under way apart from the wrong ones**, and refuse when
  the two together reach the limit. It then becomes a wrong one or is let go,
  in a `finally`, so an error leaves nothing held. **Only a wrong one moves
  the window.** Counted as wrong and taken back, each right sign-in still
  pushes a shared address's window forward, so a busy shop's typing mistakes
  of a day add up and lock everyone out. [2]
- **Open the session only if the password checked is still the stored one**,
  under the row's lock, or a sign-in under way outlives the change. [1]
- Log what was typed as the name only if it has a name's form: people type
  their password in the wrong box, and an audit log is kept for good. [1]
- One answer for "no such user", "wrong password" and "disabled", with as
  close to the same timing as possible.
- Audit every attempt, success or failure, with IP and user agent.
- Passwords: bcrypt (or better) with a configured cost, minimum length, a small
  blocklist, and no composition rules. Length carries the strength.

## Reset and handover
- Forgot-password: a random token whose hash is stored with an expiry, mailed
  as a link. The response is identical whether or not the account exists.
  Using it consumes it, revokes sessions, and sends a confirmation mail.
- **The mailer is a port** with one method. Development and tests use an
  adapter that writes mail to a file the tests read. Nobody sends real mail
  from a test run.
- A migration hands over one temporary credential with `must_change_password`.
  An administrator **set password** action lets a colleague unblock someone
  without waiting for email.

## Bootstrap
A seed command creates the first administrator from the environment. There
must be a way in that is not a SQL console, or the SQL console becomes the way.

## Where these rules came from
1. A school's new admin, 22 Dec 2026, before it was hosted: its sign-in had
   passed every test. A review by hand, each attack written as a test first,
   found 18 of 30 simultaneous guesses checked where 5 were allowed, tokens
   that outlived a password change, and text typed in the wrong box logged.
2. A shop's back office, 22 Dec 2026, carrying the same fixes across. Its plan
   read the first version of the counter and saw what a day of right sign-ins
   from one router would do. The renewal was seen in a test that sent a request
   while a password change was under way.
3. A school's new admin, 23 Dec 2026: a menu count of new inquiries, read each
   minute, renewed the session each time, so the eight-hour idle limit never
   came. Found in the review before the merge; every test had passed.
