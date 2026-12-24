# API surfaces

How a product's server is shaped so that every client can share it and
no rule gets enforced in two places. Learned on a CMS rebuild with a public
site, an admin console and a planned storefront on one API.

## One database client
The API is the only thing that touches the database. The public site, the
admin and any later client (POS, mobile, a partner) reach data only through it.
The reason is enforcement, not speed: permissions, validation, workflow and
audit need exactly one place to live. Two apps that can each reach the tables
have two permission models, and one of them is wrong.

## Two surfaces, split by audience
```
/api/v1/<things>          anonymous · public data only · rate-limited · read-mostly
/api/v1/admin/<things>    token required · everything · permission-checked
```
- **"Public only" is a property of the endpoint, not of the caller.** No
  `?includeDrafts=true` that a privileged token unlocks: the public router
  applies the one visibility predicate and has no privileged caller.
- The public surface takes no token at all. Anything the browser holds is
  public, so a "public token" protects nothing.
- Staff identities and any future customer identities are **separate tables
  from day one**. Merging them later is a rebuild.
- Put the admin on its own host when the public side renders anything an
  editor authored. A script injected through content then cannot ride the
  admin's cookie.

## Shape
- Version the path from the first commit (`/v1`).
- Plural nouns. `PATCH` for partial update, no `PUT`. Delete is soft.
- **State changes with side effects are actions**, not field writes:
  `POST /orders/{id}/cancel`, `POST /pages/{id}/publish`. Each writes its own
  audit line and can carry its own permission.
- `snake_case` in the database, `camelCase` on the wire, translated once in the
  serialization layer.
- Lists: offset pagination with a total, which is what a screen with page
  numbers needs. Cursors only at a scale that needs them.
  `{ "data": [...], "meta": { "page", "perPage", "total", "totalPages" } }`
- Filter parameters come from the same declaration the list screen renders
  (`declarations.md`), so the API cannot accept a filter the UI lacks.
- The OpenAPI document is generated, never hand-maintained.

## Errors
One format for every error: RFC 9457 `application/problem+json`, with
field-level detail on validation, written so a form can show it as is:
```json
{ "title": "Validation failed", "status": 422,
  "errors": [{ "field": "slug", "code": "unique",
               "message": "Slug is already used by another product" }] }
```
| Code | For |
|---|---|
| 400 | malformed request |
| 401 | no or invalid token |
| 403 | authenticated, may see it, may not do this (`permissions.md`) |
| 404 | not found, **or** not permitted to know it exists |
| 409 | state conflict (cancelling a closed order) |
| 422 | validation failed |
| 429 | rate limited, with `Retry-After` |

A 500 that a person can cause by typing is a missing validation, and that is a bug.

**What the server will not keep, it refuses.** A field it does not know, a
list where one value belongs, or a body that is itself a list is answered
400 or 422, naming the field, never dropped. Dropped, the edit answers 200
and the person believes it was saved. Try each write route with an unknown
field, `["x"]` in a text box, `[]` in the same box, and a list as the whole
body. The empty list is the one that slips through: most "is it blank"
helpers say yes to it. (24 Dec 2026: a shop's back office needed three
passes, the last in review, to find every place that dropped one.)

## Rate limits
Login, password reset and every anonymous write are limited by IP **and** by
identifier. Write down where the counter lives: an in-process counter is
per-instance and resets on deploy, so the real one belongs in shared state or
the reverse proxy. A surface described as rate-limited and not limited is a
claim the code does not keep.

## Resends
A client on a weak signal sends, loses the answer, and sends again. By
then the user may have changed the words. Learned on a trip app used on
the road, where a corrected expense of 5,000 was silently kept as 500.
- The client gives each message one key and keeps sending under that key
  until a send is answered as stored. Only then does the form make a new
  key.
- If the same key arrives again with the same content, the server keeps
  one row and answers with it, as stored. "The same" means the stored
  value exactly, character for character.
- If the same key arrives with different content, the server stores
  nothing and answers that the message was already stored, giving the
  stored row. It never answers "stored" for words it did not store.
- The form keeps the new words, says the earlier message arrived and
  quotes it, and offers to send the new words as a new message under a
  new key.

## Acting on what the page shows
When adding a button that approves, accepts, discards or withdraws
something others can also change, the request says which version the page
shows, and the server refuses another (409). The page then shows what is
there now. An address that names only the parent ("this date's draft", "this
month's plan") acts on whatever is there by then, which nobody has read. The
id alone is not enough where the thing can be edited in place: send a version
that covers its content. (22 Dec 2026: a shop's back office approved, from a
tablet left open, a draft made since on the PC. Two older features had the
same fault.) A digest of the id and the content, made when the row is read,
is such a version and needs nothing stored. Check it under the row's own
lock, and hold it with a test that changes each field in turn: a field left
out of the digest shows no other way.

## Health
`/healthz` sits outside the versioned surface and **queries the database**.
A process that is listening is not a process that can serve, and a constant
`{ok: true}` lets a deploy with a wrong database password go green.
