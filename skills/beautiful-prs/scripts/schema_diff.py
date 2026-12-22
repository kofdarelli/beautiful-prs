"""Show what a branch changes in a SQLAlchemy schema, as Markdown for a PR description.

It compares the *models* (the SQLAlchemy MetaData) at two git revisions, not a database, so it
needs no database and works the same for SQLite and Postgres projects. Output: a Mermaid ER
diagram of the touched tables and the tables their new/changed foreign keys point to, and a
table of every change.

    python schema_diff.py git --base main --target models:db [--repo .]
    python schema_diff.py dump --target models:db [--repo DIR] > schema.json
    python schema_diff.py diff base.json head.json

--target is "module:attr", where attr is a MetaData, something with .metadata (a declarative
Base), or a Flask-SQLAlchemy `db` (uses db.Model.metadata / db.metadata).
`git` compares --base against the working tree (uncommitted model edits included); add
--head REF to compare two commits instead. --archify FILE also writes the diagram as input
for Archify, which draws a nicer one.
"""
import argparse
import importlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile

sys.dont_write_bytecode = True  # importing the models must not leave __pycache__ in the repo


# ---------------------------------------------------------------- dump

def _resolve_metadata(target):
    mod_name, _, attr = target.partition(":")
    obj = importlib.import_module(mod_name)
    for part in (attr or "metadata").split("."):
        obj = getattr(obj, part)
    from sqlalchemy import MetaData
    if isinstance(obj, MetaData):
        return obj
    for path in ("metadata", "Model.metadata"):
        cur = obj
        try:
            for part in path.split("."):
                cur = getattr(cur, part)
        except AttributeError:
            continue
        if isinstance(cur, MetaData):
            return cur
    raise SystemExit(f"{target} is not a MetaData, declarative Base or Flask-SQLAlchemy db")


def _type_str(col):
    try:
        return str(col.type)
    except Exception:
        return type(col.type).__name__


def _default_str(d):
    if d is None:
        return None
    arg = getattr(d, "arg", d)
    if callable(arg):
        return getattr(arg, "__name__", "callable") + "()"
    if hasattr(arg, "text"):
        return str(arg.text)
    from sqlalchemy.sql import ClauseElement
    if isinstance(arg, ClauseElement):  # true(), func.now(), ...: compare the SQL, not the object
        return str(arg)
    return repr(arg)


def dump(target, repo):
    os.chdir(repo)
    sys.path.insert(0, os.path.abspath(repo))
    md = _resolve_metadata(target)
    out = {}
    for _, t in sorted(md.tables.items()):
        cols = {}
        for c in t.columns:
            cols[c.name] = {
                "type": _type_str(c),
                "nullable": bool(c.nullable),
                "pk": bool(c.primary_key),
                "unique": bool(c.unique),
                "default": _default_str(c.default),
                "server_default": _default_str(c.server_default),
            }
        fks = sorted(
            {
                (tuple(fk.parent.name for fk in con.elements),
                 con.elements[0].column.table.name,
                 tuple(fk.column.name for fk in con.elements),
                 con.ondelete or "")
                for con in t.foreign_key_constraints
            }
        )
        from sqlalchemy import UniqueConstraint
        uniques = sorted(
            {",".join(c.name for c in con.columns) for con in t.constraints
             if isinstance(con, UniqueConstraint)}
        )
        indexes = sorted(
            {("UNIQUE " if ix.unique else "") + ",".join(
                getattr(e, "name", str(e)) for e in ix.expressions) for ix in t.indexes}
        )
        out[t.name] = {
            "columns": cols,
            "fks": [{"cols": list(a), "ref_table": b, "ref_cols": list(c), "ondelete": d}
                    for a, b, c, d in fks],
            "uniques": uniques,
            "indexes": indexes,
        }
    json.dump(out, sys.stdout, indent=1, sort_keys=True)


# ---------------------------------------------------------------- diff

def _fk_key(fk):
    return (tuple(fk["cols"]), fk["ref_table"], tuple(fk["ref_cols"]))


def _col_desc(c):
    parts = [c["type"], "NULL" if c["nullable"] else "NOT NULL"]
    if c["pk"]:
        parts.append("PK")
    if c["unique"]:
        parts.append("UNIQUE")
    if c["default"] is not None:
        parts.append(f"default {c['default']}")
    if c["server_default"] is not None:
        parts.append(f"server_default {c['server_default']}")
    return ", ".join(parts)


def _col_changes(a, b):
    out = []
    if a["type"] != b["type"]:
        out.append(f"type {a['type']} → {b['type']}")
    if a["nullable"] != b["nullable"]:
        out.append("now nullable" if b["nullable"] else "now NOT NULL")
    if a["unique"] != b["unique"]:
        out.append("now unique" if b["unique"] else "no longer unique")
    if a["pk"] != b["pk"]:
        out.append("now PK" if b["pk"] else "no longer PK")
    for k in ("default", "server_default"):
        if a[k] != b[k]:
            out.append(f"{k} {a[k]} → {b[k]}")
    return out


def compute(base, head):
    """Return (rows, marks): rows for the change table, marks[table][col] = comment."""
    rows, marks, fk_marks = [], {}, {}
    for t in sorted(set(base) | set(head)):
        if t not in base:
            rows.append((t, "", "table added", "", ""))
            marks[t] = {c: "NEW" for c in head[t]["columns"]}
            for fk in head[t]["fks"]:
                fk_marks[(t,) + _fk_key(fk)] = "NEW"
            continue
        if t not in head:
            rows.append((t, "", "table removed", "", ""))
            marks[t] = {c: "REMOVED" for c in base[t]["columns"]}
            continue
        bc, hc = base[t]["columns"], head[t]["columns"]
        tm = {}
        for c in sorted(set(bc) | set(hc)):
            if c not in bc:
                rows.append((t, c, "added", "", _col_desc(hc[c])))
                tm[c] = "NEW"
            elif c not in hc:
                rows.append((t, c, "removed", _col_desc(bc[c]), ""))
                tm[c] = "REMOVED"
            else:
                ch = _col_changes(bc[c], hc[c])
                if ch:
                    rows.append((t, c, "; ".join(ch), _col_desc(bc[c]), _col_desc(hc[c])))
                    tm[c] = "CHANGED: " + "; ".join(ch)
        bf = {_fk_key(f): f for f in base[t]["fks"]}
        hf = {_fk_key(f): f for f in head[t]["fks"]}
        for k in hf.keys() - bf.keys():
            rows.append((t, ",".join(k[0]), f"FK added → {k[1]}.{','.join(k[2])}", "", ""))
            fk_marks[(t,) + k] = "NEW"
            tm.setdefault(k[0][0], "FK added")
        for k in bf.keys() - hf.keys():
            rows.append((t, ",".join(k[0]), f"FK removed → {k[1]}.{','.join(k[2])}", "", ""))
            tm.setdefault(k[0][0], "FK removed")
        for k in hf.keys() & bf.keys():
            if hf[k]["ondelete"] != bf[k]["ondelete"]:
                rows.append((t, ",".join(k[0]), "FK ondelete changed",
                             bf[k]["ondelete"] or "-", hf[k]["ondelete"] or "-"))
        for kind in ("uniques", "indexes"):
            label = "unique constraint" if kind == "uniques" else "index"
            for v in sorted(set(head[t][kind]) - set(base[t][kind])):
                rows.append((t, v, f"{label} added", "", ""))
            for v in sorted(set(base[t][kind]) - set(head[t][kind])):
                rows.append((t, v, f"{label} removed", "", ""))
        if tm or any(r[0] == t for r in rows):
            marks[t] = tm
    return _fold(rows), marks, fk_marks


def _fold(rows):
    """One row per column: a new column's foreign key, or its unique rule, joins the column's row."""
    out = []
    for row in rows:
        table, col, change, was, now = row
        same = next((i for i, r in enumerate(out) if col and r[:2] == (table, col)), None)
        if same is not None:
            _, _, first, first_was, first_now = out[same]
            if change == "unique constraint added" and "UNIQUE" in first_now.split(", "):
                continue
            if change == "unique constraint removed" and "UNIQUE" in first_was.split(", "):
                continue
            if change.startswith("FK added → ") and first == "added":
                out[same] = (table, col, first, first_was, first_now + ", FK → " + change[11:])
                continue
        out.append(row)
    return out


def _ident(s):
    return re.sub(r"[^A-Za-z0-9_]", "_", s) or "_"


def _comment(s):
    return s.replace('"', "'")


def mermaid(base, head, marks, fk_marks):
    touched = set(marks)
    lines, rels, drawn_fk_cols = ["erDiagram"], [], {}
    # Draw only the links the change is about: every FK of an added/removed table, and the FKs
    # of an existing table whose column changed or that were added/removed. Hub tables
    # (user, account) have dozens of FKs; drawing them all buries the change.
    for t in sorted(touched):
        whole = (t in head) != (t in base)
        hf = {_fk_key(f): f for f in head.get(t, {}).get("fks", [])}
        bf = {_fk_key(f): f for f in base.get(t, {}).get("fks", [])}
        for k, fk in list(hf.items()) + [(k, f) for k, f in bf.items() if k not in hf]:
            removed = k not in hf
            new = k not in bf and not whole
            if not (whole or new or removed or any(c in marks[t] for c in fk["cols"])):
                continue
            col = (head.get(t) or base[t])["columns"].get(fk["cols"][0]) or \
                base[t]["columns"].get(fk["cols"][0], {})
            many = "|o--o{" if col.get("nullable", True) else "||--o{"
            if col.get("unique"):
                many = many.replace("o{", "o|")
            label = ",".join(fk["cols"])
            if removed and t in head:
                label += " (REMOVED)"
            elif new:
                label += " (NEW)"
            rels.append(f'    {_ident(fk["ref_table"])} {many} {_ident(t)} : "{_comment(label)}"')
            drawn_fk_cols.setdefault(t, set()).update(fk["cols"])
    for t in sorted(touched):
        info = head.get(t) or base[t]
        cols = dict(info["columns"])
        if t in base and t in head:
            cols.update({c: v for c, v in base[t]["columns"].items() if c not in cols})
        fk_cols = {c for fk in info["fks"] for c in fk["cols"]}
        lines.append(f"    {_ident(t)} {{")
        for c, v in sorted(cols.items(), key=lambda kv: (not kv[1]["pk"], kv[0])):
            mark = marks[t].get(c)
            if not (mark or v["pk"] or c in drawn_fk_cols.get(t, ())):
                continue
            keys = [k for k, on in (("PK", v["pk"]), ("FK", c in fk_cols), ("UK", v["unique"])) if on]
            line = f"        {_ident(v['type'].split('(')[0].lower())} {_ident(c)}"
            if keys:
                line += " " + ", ".join(keys)
            if mark:
                line += f' "{_comment(mark)}"'
            lines.append(line)
        lines.append("    }")
    return "\n".join(lines + sorted(set(rels)))


def archify(base, head, marks):
    """The same picture as mermaid(), as input for Archify's `erd` diagram (archify.si)."""
    def fks(side, table):
        return {_fk_key(f) for f in side.get(table, {}).get("fks", [])}

    links = []
    for table in sorted(marks):
        was, now = fks(base, table), fks(head, table)
        for key in sorted(was | now):
            state = None if key in was and key in now else "added" if key in now else "removed"
            if state or any(col in marks[table] for col in key[0]):
                links.append((table, key, state))
    parents = {key[1] for _, key, _ in links}
    linked = {(table, col) for table, key, _ in links for col in key[0]}
    shown = {(key[1], col) for _, key, _ in links for col in key[2]}

    def state_of(table, col):
        in_base = col in base.get(table, {}).get("columns", {})
        in_head = col in head.get(table, {}).get("columns", {})
        if in_base and in_head:
            return "modified" if marks.get(table, {}).get(col, "").startswith("CHANGED") else None
        return "added" if in_head else "removed"

    entities, next_row = [], {}
    for table in sorted(set(marks) | parents):
        old, new = base.get(table, {}).get("columns", {}), head.get(table, {}).get("columns", {})
        attributes = []
        for col, info in sorted({**old, **new}.items(), key=lambda kv: (not kv[1]["pk"], kv[0])):
            state = state_of(table, col)
            if not (state or info["pk"] or (table, col) in linked | shown):
                continue
            kind = info["type"].lower() + ("" if info["nullable"] or info["pk"] else " not null")
            attribute = {"name": col, "type": kind}
            target = next((k for t, k, _ in links if t == table and col in k[0]), None)
            keys = [k for k, on in (("pk", info["pk"]), ("fk", target), ("uk", info["unique"])) if on]
            if keys:
                attribute["key"] = keys if len(keys) > 1 else keys[0]
            if target:
                attribute["references"] = f"{target[1]}.{target[2][target[0].index(col)]}"
            if state:
                attribute["change"] = state
            if state == "modified":
                was = old[col]["type"].lower() + ("" if old[col]["nullable"] else " not null")
                if was != kind:
                    attribute["previousType"] = was
            attributes.append(attribute)
        column = 0 if table in parents else 1
        row = next_row.get(column, 0)
        next_row[column] = row + 1
        entity = {"id": _ident(table), "label": table, "row": row, "col": column,
                  "width": 0, "attributes": attributes}
        # Archify refuses a box its text doesn't fit in: about 7 px a letter, plus the key column.
        text = [len(a["name"] + a["type"] + a.get("previousType", "")) + 4 for a in attributes]
        entity["width"] = max(240, 90 + 7 * max(text + [len(table)]))
        if table in marks:
            entity["change"] = "added" if table not in base else "removed" if table not in head else "modified"
        entities.append(entity)

    relationships = []
    for table, key, state in links:
        side = head if key in fks(head, table) else base
        info = side[table]["columns"][key[0][0]]
        link = {"from": _ident(key[1]), "to": _ident(table), "label": ",".join(key[0]),
                "fromCardinality": "one", "toCardinality": "one" if info["unique"] else "many",
                "fromOptional": info["nullable"], "toOptional": True}
        if state:
            link["change"] = state
        relationships.append(link)
    return {"schema_version": 1, "diagram_type": "erd",
            "meta": {"title": "Schema change", "feedback_links": False},
            "layout": {"mode": "grid", "gapX": 120, "gapY": 40},
            "entities": entities, "relationships": relationships}


def diff(base, head, archify_file=None):
    rows, marks, fk_marks = compute(base, head)
    if not rows:
        return "No schema change.\n"
    if archify_file:
        with open(archify_file, "w", encoding="utf-8") as f:
            json.dump(archify(base, head, marks), f, indent=2)
    out = ["```mermaid", mermaid(base, head, marks, fk_marks), "```", "",
           "| Table | Column | Change | Before | After |", "|---|---|---|---|---|"]
    for r in rows:
        out.append("| " + " | ".join(f"`{x}`" if i < 2 and x else (x or "") for i, x in enumerate(r)) + " |")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- git

def _dump_at(target, repo):
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "dump", "--target", target,
                        "--repo", repo], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"dump failed in {repo}:\n{r.stderr[-2000:]}")
    return json.loads(r.stdout)


def _ref_dump(repo, ref, target):
    """Export only the .py files at `ref` into a temp folder and dump there.

    A worktree or a full checkout would also copy every image and PDF, which is slow in a big
    repo; `git archive` of the .py paths takes a second and leaves nothing in the repo behind.
    """
    with tempfile.TemporaryDirectory(prefix="schema_") as tmp:
        tar = subprocess.run(["git", "-C", repo, "archive", "--format=tar", ref, "--", "*.py"],
                             capture_output=True, check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(tar)) as tf:
            tf.extractall(tmp, filter="data")
        return _dump_at(target, tmp)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dump")
    d.add_argument("--target", required=True)
    d.add_argument("--repo", default=".")
    f = sub.add_parser("diff")
    f.add_argument("base")
    f.add_argument("head")
    g = sub.add_parser("git")
    g.add_argument("--base", required=True, help="git ref to compare from, e.g. main")
    g.add_argument("--head", help="git ref to compare to (default: the working tree)")
    g.add_argument("--target", required=True)
    g.add_argument("--repo", default=".")
    for command in (f, g):
        command.add_argument("--archify", metavar="FILE", help="also write the diagram as Archify input")
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # the Windows console default can't print "→"
    if a.cmd == "dump":
        dump(a.target, a.repo)
    elif a.cmd == "diff":
        with open(a.base) as fb, open(a.head) as fh:
            sys.stdout.write(diff(json.load(fb), json.load(fh), a.archify))
    else:
        repo = os.path.abspath(a.repo)
        base = _ref_dump(repo, a.base, a.target)
        head = _ref_dump(repo, a.head, a.target) if a.head else _dump_at(a.target, repo)
        sys.stdout.write(diff(base, head, a.archify))


if __name__ == "__main__":
    main()
