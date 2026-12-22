# Schema changes

Use this when the PR adds or changes a migration or an ORM model. It is the hardest kind of
mistake to undo after a deploy, and nobody can see it in a screenshot.

## 1. Get the change

Read the migration that will run, and the models, on both branches. Write the table and the diagram
from that. Show only the tables the change touches: primary key, changed columns, and links that are
new, removed or on a changed column. If only code around the models changed and no table or column
did, say so in one line and stop here.

## 2. Draw it

GitHub draws a Mermaid diagram from text in the body, so there is nothing to upload. Write the change
in the column's comment.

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

Put the table of changes right under the picture, inside the same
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
