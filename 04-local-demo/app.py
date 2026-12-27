"""Local review console for fictional CRM records. Python standard library only."""
from __future__ import annotations

import argparse
import html
import secrets
import sqlite3
import sys
from collections import Counter
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

HERE = Path(__file__).resolve().parent
ANALYSIS = HERE.parent / "02-crm-data-quality"
sys.path.insert(0, str(ANALYSIS))
from run_analysis import DATA, ORIGINAL_FIELDS, load_csv, review  # noqa: E402

DECISIONS = {
    "verify": "Needs verification",
    "investigate": "Investigate duplicate or conflict",
    "no_action": "No action proposed",
}
PAGE_SIZE = 20
MAX_BODY = 8192


def esc(value):
    return html.escape(str(value or ""), quote=True)


def url(path="/", **params):
    return path + ("?" + urlencode(params) if params else "")


def pill(text, css="neutral"):
    return f'<span class="pill {css}">{esc(text)}</span>'


class ReviewApp:
    def __init__(self, db_path):
        self.db_path = Path(db_path)
        self.token = secrets.token_urlsafe(32)
        sources = load_csv(DATA / "source_leads.csv")
        crm = load_csv(DATA / "crm_export.csv")
        self.rows, self.controls, self.flags = review(sources, crm)
        self.sources = {r["lead_id"]: r for r in sources}
        self.by_id = {r["crm_id"]: r for r in self.rows}
        self.matches = Counter(r["source_match"] for r in self.rows)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS review_log (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              crm_id TEXT NOT NULL,
              decision TEXT NOT NULL,
              note TEXT NOT NULL,
              recorded_at TEXT NOT NULL
            )""")

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(str(self.db_path))) as db:
            db.row_factory = sqlite3.Row
            with db:
                yield db

    def log(self, crm_id, decision, note):
        if crm_id not in self.by_id:
            raise ValueError("Unknown CRM record.")
        if decision not in DECISIONS:
            raise ValueError("Choose a valid review decision.")
        note = note.strip()
        if not note or len(note) > 500:
            raise ValueError("Enter a note of 1 to 500 characters.")
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.connect() as db:
            db.execute("INSERT INTO review_log (crm_id, decision, note, recorded_at) VALUES (?, ?, ?, ?)",
                       (crm_id, decision, note, stamp))

    def history(self, crm_id=None):
        sql = "SELECT * FROM review_log"
        args = ()
        if crm_id is not None:
            sql += " WHERE crm_id = ?"
            args = (crm_id,)
        with self.connect() as db:
            return [dict(r) for r in db.execute(sql + " ORDER BY id DESC", args)]

    def latest_decisions(self):
        result = {}
        for event in self.history():
            result.setdefault(event["crm_id"], event)
        return result

    def filtered(self, query="", flag="", state=""):
        q = query.strip().casefold()
        decisions = self.latest_decisions()
        return [r for r in self.rows
                if (not flag or flag in r["review_flags"].split("|"))
                and (not q or any(q in r[k].casefold() for k in
                                  ("crm_id", "first_name", "last_name", "email", "city")))
                and (not state
                     or (state == "unreviewed" and r["crm_id"] not in decisions)
                     or (state == "reviewed" and r["crm_id"] in decisions))]


CSS = """
:root{color-scheme:light;--ink:#193248;--muted:#657587;--line:#e2e8ee;--bg:#f3f6f9;--accent:#166b64;--nav:#17354c}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}
header{background:var(--nav);color:#fff;padding:22px 5vw;display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}
header strong{font-size:20px;letter-spacing:-.4px}nav{display:flex;gap:20px}nav a{color:#d9e8f1;text-decoration:none;font-size:14px}
main{max-width:1320px;margin:auto;padding:30px 5vw 50px}h1{margin:0;font-size:32px;letter-spacing:-1px;line-height:1.2}h2{font-size:20px;margin:0 0 14px}h3{font-size:16px;margin:0 0 10px}
a{color:var(--accent)}p{margin:8px 0 14px}.muted{color:var(--muted)}.small{font-size:13px}.banner{background:#e4f3ef;color:#1c6055;border-radius:8px;padding:10px 14px;margin:16px 0 24px;font-size:14px}
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-bottom:22px}.stat,.card{background:white;border:1px solid var(--line);border-radius:10px;padding:18px;box-shadow:0 2px 5px #233b5110}
.stat b{display:block;font-size:30px;letter-spacing:-.8px}.stat span{font-size:13px;color:var(--muted)}.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-bottom:18px}
.bar-row{display:grid;grid-template-columns:minmax(110px,1.3fr) 1fr 35px;gap:8px;align-items:center;margin:10px 0;font-size:12px}.bar-bg{height:8px;border-radius:10px;background:#edf1f5;overflow:hidden}.bar{height:100%;background:#2c8b80;border-radius:10px}
.filters{display:flex;align-items:end;gap:12px;flex-wrap:wrap;margin:0 0 18px}label{display:flex;flex-direction:column;gap:5px;font-size:13px;font-weight:600;min-width:120px}input,select,textarea{font:inherit;color:var(--ink);border:1px solid #cdd8e1;border-radius:6px;background:white;padding:9px;max-width:100%}input[type=search]{min-width:220px}button,.button{background:var(--accent);color:white;border:0;border-radius:6px;padding:10px 16px;font:600 14px system-ui;cursor:pointer;text-decoration:none;white-space:nowrap}button:focus,a:focus,input:focus,select:focus,textarea:focus{outline:3px solid #e6ad5c;outline-offset:2px}
.table-wrap{overflow:auto}table{width:100%;border-collapse:collapse;text-align:left;font-size:13px}th{background:#f2f6f9;color:#526575;font-size:12px;text-transform:uppercase;letter-spacing:.25px}td,th{padding:11px 10px;border-bottom:1px solid var(--line);vertical-align:top}td:first-child{white-space:nowrap}td{overflow-wrap:anywhere}td a{font-weight:600;text-decoration:none}.pill{display:inline-block;padding:3px 8px;margin:1px;border-radius:14px;font-size:11px;font-weight:600;background:#eef2f6;color:#526575}.pill.warn{background:#fff0d7;color:#845407}.pill.good{background:#dff3e9;color:#266a4d}.pager{display:flex;align-items:center;gap:14px;justify-content:flex-end;margin-top:14px}.history{list-style:none;padding:0;margin:0}.history li{padding:14px 0;border-top:1px solid var(--line)}.history li p{white-space:pre-wrap;overflow-wrap:anywhere;margin:6px 0}.form{display:grid;gap:14px}.form textarea{width:100%;resize:vertical;min-height:100px}.error{background:#fae7e3;color:#a34333;padding:12px;border-radius:7px}.compare td:nth-child(2),.compare td:nth-child(3){min-width:120px}.diff{background:#fff6e7}.back{display:inline-block;margin-bottom:16px;text-decoration:none}.footer{color:var(--muted);font-size:12px;margin-top:24px}
@media(max-width:750px){.stats{grid-template-columns:1fr 1fr}.grid{grid-template-columns:1fr}main{padding:20px}.stat,.card{padding:14px}h1{font-size:25px}}
"""


def shell(title, content):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} | CRM review console</title><style>{CSS}</style></head>
<body><header><strong>CRM review console</strong><nav aria-label="Main navigation"><a href="/">Overview &amp; records</a><a href="/audit">Review history</a></nav></header>
<main>{content}<footer class="footer">Fictional portfolio dataset · Local review only · Source records remain unchanged</footer></main></body></html>"""


def chart(title, values):
    largest = max(values.values(), default=1) or 1
    rows = "".join(
        f'<div class="bar-row"><span>{esc(k.replace("_", " ").capitalize())}</span>'
        f'<div class="bar-bg" aria-hidden="true"><div class="bar" style="width:{v/largest*100:.2f}%"></div></div>'
        f'<strong>{v}</strong></div>'
        for k, v in sorted(values.items(), key=lambda x: -x[1])
    )
    return f'<section class="card"><h2>{esc(title)}</h2>{rows}</section>'


def options(choices, selected):
    return "".join(f'<option value="{esc(k)}"{" selected" if k == selected else ""}>{esc(v)}</option>'
                   for k, v in choices)


def dashboard(app, params):
    q = params.get("q", [""])[0][:200]
    flag = params.get("flag", [""])[0]
    state = params.get("state", [""])[0]
    if flag not in app.flags and flag != "PASS_PRELIMINARY":
        flag = ""
    if state not in ("reviewed", "unreviewed"):
        state = ""
    try:
        page = int(params.get("page", ["1"])[0])
    except ValueError:
        page = 1
    rows = app.filtered(q, flag, state)
    pages = max(1, (len(rows) + PAGE_SIZE - 1) // PAGE_SIZE)
    page = min(pages, max(1, page))
    recent = app.latest_decisions()
    controls = app.controls
    stats = (
        ("Source leads", controls["source_records"]),
        ("CRM records retained", controls["review_output_records"]),
        ("Flagged records", controls["rows_with_flags"]),
        ("Repeated-email groups", controls["duplicate_email_groups"]),
    )
    cards = "".join(f'<div class="stat"><span>{esc(label)}</span><b>{count:,}</b></div>' for label, count in stats)
    flags = [("", "All review flags"), ("PASS_PRELIMINARY", "Pass (preliminary)")] + [(k, k.replace("_", " ").title()) for k in app.flags]
    statuses = [("", "All review states"), ("unreviewed", "No local decision"), ("reviewed", "Decision recorded")]
    table = ""
    for row in rows[(page-1)*PAGE_SIZE:page*PAGE_SIZE]:
        crm_id = row["crm_id"]
        tags = "".join(pill(f.replace("_", " ").title(), "good" if f == "PASS_PRELIMINARY" else "warn")
                       for f in row["review_flags"].split("|"))
        decision = recent.get(crm_id)
        table += (
            f'<tr><td><a href="{esc(url("/record", id=crm_id))}">{esc(crm_id)}</a></td>'
            f'<td>{esc(row["first_name"])} {esc(row["last_name"])}<br><span class="muted">{esc(row["email"])}</span></td>'
            f'<td>{esc(row["city"])}</td><td>{tags}</td>'
            f'<td>{esc(DECISIONS.get(decision["decision"], decision["decision"])) if decision else "Not reviewed"}</td></tr>'
        )
    if not table:
        table = '<tr><td colspan="5" class="muted">No records match these filters.</td></tr>'
    pagination = ""
    for target, label in ((page-1, "Previous"), (page+1, "Next")):
        if 1 <= target <= pages:
            pagination += f'<a href="{esc(url("/", q=q, flag=flag, state=state, page=target))}">{label}</a>'
    body = f"""<h1>Contact data reconciliation</h1>
<p class="muted">Compare the original CRM export against source leads, investigate discrepancies and record local review notes.</p>
<div class="banner">Synthetic data only. Flags indicate possible issues and never authorize a merge, deletion or record update.</div>
<div class="stats">{cards}</div>
<div class="grid">{chart("Flag occurrences", app.flags)}{chart("Source-match outcomes", app.matches)}</div>
<section class="card"><h2>Review queue</h2>
<form class="filters" action="/" method="get"><label>Search<input name="q" type="search" maxlength="200" value="{esc(q)}" placeholder="ID, name, email or city"></label>
<label>Flag<select name="flag">{options(flags, flag)}</select></label><label>Review state<select name="state">{options(statuses,state)}</select></label>
<button type="submit">Apply filters</button><a class="small" href="/">Reset</a></form>
<p class="muted small">{len(rows):,} matching records · {len(recent):,} records with a local decision</p>
<div class="table-wrap"><table><thead><tr><th>ID</th><th>Contact</th><th>City</th><th>Review flags</th><th>Local decision</th></tr></thead><tbody>{table}</tbody></table></div>
<div class="pager"><span class="muted small">Page {page} of {pages}</span>{pagination}</div></section>"""
    return shell("Overview", body)


def events_html(events, link=False):
    if not events:
        return '<p class="muted">No decisions recorded.</p>'
    items = ""
    for entry in events:
        anchor = (f'<a href="{esc(url("/record", id=entry["crm_id"]))}">{esc(entry["crm_id"])}</a> · ' if link else "")
        items += (f'<li>{anchor}<strong>{esc(DECISIONS.get(entry["decision"], entry["decision"]))}</strong>'
                  f'<p>{esc(entry["note"])}</p><span class="small muted">{esc(entry["recorded_at"])} · Event {entry["id"]}</span></li>')
    return '<ul class="history">' + items + '</ul>'


def record_detail(app, row, error=""):
    crm_id = row["crm_id"]
    source = app.sources.get(row["matched_source_id"])
    tags = "".join(pill(f.replace("_"," ").title(),"good" if f == "PASS_PRELIMINARY" else "warn")
                   for f in row["review_flags"].split("|"))
    normalized = {"email": row["normalized_email"], "phone": row["normalized_phone"],
                  "province": row["normalized_province"]}
    comparison = ""
    for field in ORIGINAL_FIELDS:
        if field == "crm_id":
            continue
        original = row[field]
        src = source[field] if source else ""
        diff = ' class="diff"' if source and original != src else ""
        comparison += (f'<tr{diff}><th scope="row">{esc(field.replace("_"," ").title())}</th>'
                       f'<td>{esc(original) or "—"}</td><td>{esc(src) or "—"}</td>'
                       f'<td>{esc(normalized.get(field)) or "—"}</td></tr>')
    peers = [r for r in app.rows
             if row["normalized_email"] and r["normalized_email"] == row["normalized_email"]
             and r["crm_id"] != crm_id]
    peer_links = ("<h3>Other records with this email</h3><p>" +
                  ", ".join(f'<a href="{esc(url("/record", id=peer["crm_id"]))}">{esc(peer["crm_id"])}</a>'
                            for peer in peers) +
                  "</p><p class='small muted'>Review the possible duplicate records separately. No merge is implied.</p>") if peers else ""
    warning = f'<div class="error" role="alert">{esc(error)}</div>' if error else ""
    source_label = (f'Source trace: {esc(row["matched_source_id"])}. One matching email is not proof of identity.'
                    if source else "No unique source trace is available. Verify the record independently.")
    body = f"""<a href="/" class="back">← Review queue</a><h1>{esc(crm_id)} · {esc(row["first_name"])} {esc(row["last_name"])}</h1>
<p class="muted">{source_label}</p><div class="banner">Fictional records. A review decision adds a local note; it never changes either input file.</div>
<div class="grid"><section class="card"><h2>Record status</h2>{tags}<p class="small muted">Source match: {esc(row["source_match"].replace("_"," ").title())}</p>
{peer_links}<h3>Review history</h3>{events_html(app.history(crm_id))}</section>
<section class="card"><h2>Record a review decision</h2>{warning}
<form action="/decision" method="post" class="form">
<input type="hidden" name="token" value="{esc(app.token)}"><input type="hidden" name="id" value="{esc(crm_id)}">
<label>Proposed action<select name="decision" required>{options([("", "Choose a decision")]+list(DECISIONS.items()),"")}</select></label>
<label>Review note<textarea name="note" required maxlength="500" placeholder="Explain the reason for this decision"></textarea></label>
<button>Save local decision</button></form></section></div>
<section class="card"><h2>Source comparison</h2><p class="muted small">Shaded rows show literal differences; formatting alone may explain them.</p>
<div class="table-wrap"><table class="compare"><thead><tr><th>Field</th><th>Original CRM</th><th>Source lead</th><th>Suggested format</th></tr></thead>
<tbody>{comparison}</tbody></table></div></section>"""
    return shell(crm_id, body)


class Handler(BaseHTTPRequestHandler):
    server_version = "CRMReview"
    sys_version = ""

    def host_ok(self):
        port = self.server.server_address[1]
        return self.headers.get("Host", "").lower() in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def send_html(self, status, body):
        payload = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(payload)

    def error_page(self, status, message):
        self.send_html(status, shell("Error", f'<h1>{status}</h1><p>{esc(message)}</p><a href="/">Return to review queue</a>'))

    def do_GET(self):
        if not self.host_ok():
            self.error_page(403, "Use the local dashboard address.")
            return
        app = self.server.app
        try:
            parsed = urlsplit(self.path)
        except ValueError:
            self.error_page(400, "Invalid request target.")
            return
        if not self.path.startswith("/") or parsed.scheme or parsed.netloc:
            self.error_page(400, "Invalid request target.")
            return
        try:
            params = parse_qs(parsed.query, max_num_fields=20)
        except ValueError:
            self.error_page(400, "Too many query fields.")
            return
        if parsed.path == "/":
            self.send_html(200, dashboard(app, params))
        elif parsed.path == "/record":
            row = app.by_id.get(params.get("id", [""])[0])
            if row is None:
                self.error_page(404, "CRM record not found.")
            else:
                self.send_html(200, record_detail(app, row))
        elif parsed.path == "/audit":
            self.send_html(200, shell("Review history", f'<h1>Review history</h1><p class="muted">Local decisions, newest first. These are not CRM changes.</p><section class="card">{events_html(app.history(), link=True)}</section>'))
        else:
            self.error_page(404, "Page not found.")

    def do_POST(self):
        if not self.host_ok():
            self.error_page(403, "Use the local dashboard address.")
            return
        if self.path != "/decision":
            self.error_page(404, "Page not found.")
            return
        if self.headers.get_content_type() != "application/x-www-form-urlencoded":
            self.error_page(415, "Expected a review form.")
            return
        try:
            length = int(self.headers.get("Content-Length", ""))
            if not 0 < length <= MAX_BODY:
                raise ValueError
            params = parse_qs(self.rfile.read(length).decode("utf-8"), max_num_fields=10)
        except (ValueError, UnicodeError):
            self.error_page(400, "Invalid review form.")
            return
        app = self.server.app
        if not secrets.compare_digest(params.get("token", [""])[0].encode(), app.token.encode()):
            self.error_page(403, "Review form expired or invalid.")
            return
        crm_id = params.get("id", [""])[0]
        row = app.by_id.get(crm_id)
        if not row:
            self.error_page(404, "CRM record not found.")
            return
        try:
            app.log(crm_id, params.get("decision", [""])[0], params.get("note", [""])[0])
        except ValueError as exc:
            self.send_html(400, record_detail(app, row, str(exc)))
            return
        self.send_response(303)
        self.send_header("Location", url("/record", id=crm_id))
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, format, *args):
        # Avoid logging search values or review URLs.
        pass


def make_server(app, port=0):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.app = app
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765, help="Loopback HTTP port")
    args = parser.parse_args()
    db_path = Path.home() / ".crm-portfolio-demo" / "review.sqlite3"
    app = ReviewApp(db_path)
    with make_server(app, args.port) as server:
        print(f"CRM review console: http://127.0.0.1:{server.server_address[1]}/")
        print(f"Local review notes: {db_path}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
