# Schema changes

Use this when the PR adds or changes a migration or an ORM model. It is the hardest kind of
mistake to undo after a deploy, and nobody can see it in a screenshot.

## 1. Get the change

**SQLAlchemy** (Flask-SQLAlchemy included): run this from the repo, with the Python that runs the
project. It imports the models, reads the base branch by itself (no worktree), and needs no
database. Without a remote, use the local base branch instead of `origin/main`.

```bash
python <this skill>/scripts/schema_diff.py git --base origin/main --target models:db \
  --archify "$PR/schema.json"
```

`--target` is `module:name`, where the name is a `db`, a declarative `Base` or a `MetaData`.
It prints a Mermaid diagram and a table of changes, and writes the same diagram for Archify. Use
one diagram, not both.
"No schema change." means the edit only touched Python code: say so in one line and stop here.

**Anything else** (Prisma, Django, Rails, Drizzle, plain SQL): read the migration that will run,
and write the table and the diagram from that. Show only the tables the change touches: primary
key, changed columns, and links that are new, removed or on a changed column.

## 2. Draw it

**With [Archify](https://github.com/tt-a1i/archify), if it is installed.** It colours added, changed
and removed columns, so this is the better picture. It needs Node 18+ and Chrome.

```bash
node <archify skill>/bin/archify.mjs export-svg erd "$PR/schema.json" "$PR/schema" --theme light --json
```

That writes `$PR/schema.svg`. Look at it in a browser, put `![Schema: <what changes>](./schema.svg)` in the
picture's place, and attach it like a screenshot. If it reports an error, its message says what to
change in the JSON. Without a script to write the JSON, use this shape:

```json
{
  "schema_version": 1, "diagram_type": "erd",
  "meta": { "title": "Schema change", "feedback_links": false },
  "layout": { "mode": "grid", "gapX": 120, "gapY": 40 },
  "entities": [
    { "id": "customer", "label": "customer", "row": 0, "col": 0,
      "attributes": [{ "name": "id", "type": "integer", "key": "pk" }] },
    { "id": "invoice", "label": "invoice", "row": 0, "col": 1, "width": 420, "change": "modified",
      "attributes": [
        { "name": "id", "type": "integer", "key": "pk" },
        { "name": "customer_id", "type": "integer", "key": "fk", "references": "customer.id", "change": "added" },
        { "name": "total", "type": "numeric not null", "previousType": "numeric", "change": "modified" },
        { "name": "coupon", "type": "varchar(20)", "change": "removed" }] }
  ],
  "relationships": [
    { "from": "customer", "to": "invoice", "label": "customer_id",
      "fromCardinality": "one", "toCardinality": "many", "change": "added" }
  ]
}
```

Don't install Archify yourself. If it's missing, use Mermaid, and tell the user once that it exists.

**With Mermaid, otherwise.** GitHub draws it from text in the body, so there is nothing to upload.
Write the change in the column's comment.

````markdown
```mermaid
erDiagram
    customer {
        integer id PK
    }
    invoice {
        integer id PK
        integer customer_id FK "NEW"
        numeric total "CHANGED: now NOT NULL"
        varchar coupon "REMOVED"
    }
    customer ||--o{ invoice : "customer_id (NEW)"
```
````

**Either way,** put the table of changes right under the picture, inside the same
`beautiful-prs:picture` comments: the picture shows where, the table shows exactly what. Then
"What changes" covers only what the two can't show: why, and what the app now allows or refuses. More than eight tables is unreadable: draw the ones that matter and say which
you left out.

| Table | Column | Change | Before | After |
|---|---|---|---|---|
| `invoice` | `customer_id` | added | | INTEGER, NOT NULL |
| `invoice` | `total` | now NOT NULL | NUMERIC, NULL | NUMERIC, NOT NULL |

## 3. Check it before you open the PR

The migration is what runs in production. If it disagrees with the models, fix whichever is wrong
before opening the PR. **If the models changed and there is no migration,** tell the user before
opening it. If they go ahead, make it the first line of **Before you merge**.

Run the ones that apply with the project's own migration tool. Report them under **Checked**, and
the risks under **Before you merge**.

- **Up, down, up** passes, on the same kind of database as production. SQLite passing says little
  about Postgres.
- **One head:** two branches with migrations haven't left two "latest" ones.
- **Existing rows:** a new required column has a default or a backfill. A narrower type or a new
  unique rule fits the data that is already there.
- **Data loss:** say plainly if a column or table with data is dropped, and that rolling back
  won't bring the data back.
- **Locks:** a new index or a type change on a large table can block writes while it runs.
