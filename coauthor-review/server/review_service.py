"""Authenticated server for the existing EMSE judgment workbench."""

import argparse
from contextlib import closing
from datetime import timedelta
from getpass import getpass
from html import escape
import importlib.util
import json
import os
from pathlib import Path
from secrets import compare_digest, token_urlsafe
from time import time

from flask import Flask, abort, jsonify, redirect, render_template_string, request, send_from_directory, session
from werkzeug.security import check_password_hash, generate_password_hash


USERS = {"bento", "gustavo"}
STANCES = {"SUPPORTED", "CONTRADICTED", "INDETERMINATE", "ABSENT", "UNRATABLE"}
DIMENSIONS = {"traceability", "fidelity", "coverage", "clarity"}
WORKBENCH = "Portal_de_Julgamento/INDEX.html"
EVIDENCE_FOLDERS = {"01_Original_Answers", "02_Evidence_Packages", "03_Evaluation_References", "05_Supplementary_Evidence"}
WORKBENCH_ASSETS = {
    "CALIBRATION.html", "calibration.js", "portal.css", "workbench.css", "study-data.js", "review-core.js",
    "workbench-data.js", "request-data.js", "sqlite-bridge.js", "review-recovery.js", "review-reports.js",
    "judgment-workbench.js", "workbench.js",
}
LOGIN = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Author sign-in · EMSE</title><link rel="stylesheet" href="/login.css">
<main><p>Empirical Software Engineering</p><h1>Author sign-in</h1>
<p>Sign in to review the study evidence and record judgments.</p>
{% if error %}<p role="alert">{{ error }}</p>{% endif %}
<form method="post">
<input type="hidden" name="csrf" value="{{ csrf }}">
<label>Username<input name="username" autocomplete="username" required maxlength="64"></label>
<label>Password<input name="password" type="password" autocomplete="current-password" required maxlength="256"></label>
<button>Sign in</button></form></main></html>"""
LOGIN_CSS = """
body{padding:1rem;background:#eef1f5;color:#142439;font:1rem/1.45 system-ui,sans-serif}
main{max-width:25rem;margin:9vh auto;padding:1.5rem;background:white;border:1px solid #d7dfe8;border-radius:.65rem}
h1{margin:.25rem 0}label{display:block;margin-top:1rem}
input:not([type=hidden]){display:block;box-sizing:border-box;width:100%;padding:.6rem;font:inherit}
button{margin-top:1rem;padding:.55rem .85rem;background:#19554f;color:white;border:0;border-radius:.35rem;font:inherit}
"""


def load_store(root):
    spec = importlib.util.spec_from_file_location("emse_archive_store", root / "Portal_de_Julgamento" / "sqlite_review.py")
    store = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(store)
    return store


def set_accounts(path, local):
    hashes = {}
    passwords = set()
    for username in sorted(USERS):
        password = getpass(f"Password for {username}: ")
        if not local and (len(password) < 16 or password in passwords):
            raise SystemExit("Use a separate password of at least 16 characters for each online account.")
        if not password:
            raise SystemExit("A password is required.")
        hashes[username] = generate_password_hash(password)
        passwords.add(password)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w") as handle:
        json.dump({"local_test_only": local, "hashes": hashes}, handle)


def valid_review(board, expected, sealed):
    if set(board) - {"items", "ratings", "findings", "complete", "drafts", "cursor"}:
        return False
    items, ratings, findings = (board.get(key) for key in ("items", "ratings", "findings"))
    complete = board.get("complete")
    if not all(isinstance(group, dict) and set(group) <= expected.keys() for group in (items, ratings, findings)):
        return False
    if not isinstance(complete, list) or not all(isinstance(v, str) and v in expected for v in complete):
        return False
    for answer, records in items.items():
        if not isinstance(records, dict) or set(records) - expected[answer]:
            return False
        for entry in records.values():
            if not isinstance(entry, dict) or not isinstance(entry.get("stance"), str) or entry["stance"] not in STANCES:
                return False
            if not isinstance(entry.get("reason"), str) or not entry["reason"].strip():
                return False
    for records in ratings.values():
        if not isinstance(records, dict) or set(records) - DIMENSIONS:
            return False
        if any(not isinstance(v, dict) or type(v.get("score")) is not int or not 0 <= v["score"] <= 2
               for v in records.values()):
            return False
    if any(not isinstance(records, list) or not all(isinstance(v, dict) for v in records) for records in findings.values()):
        return False
    if sealed:
        return set(complete) == expected.keys() and all(set(items.get(a, {})) == refs for a, refs in expected.items())
    return True


def create_app():
    root = Path(os.environ["EMSE_EVIDENCE_ROOT"]).resolve(strict=True)
    database = Path(os.environ["EMSE_DATABASE"]).resolve()
    local = os.environ.get("EMSE_LOCAL_TEST") == "1"
    accounts_path = Path(os.environ["EMSE_ACCOUNTS"]).resolve()
    if database.is_relative_to(root) or accounts_path.is_relative_to(root):
        raise RuntimeError("Keep the database and account file outside the evidence directory.")
    accounts = json.loads(accounts_path.read_text())
    if set(accounts["hashes"]) != USERS or (accounts.get("local_test_only") and not local):
        raise RuntimeError("Provision separate online accounts before starting the hosted server.")
    hashes = accounts["hashes"]
    secret = os.environ["EMSE_SESSION_SECRET"]
    if len(secret) < 32:
        raise RuntimeError("Set a dedicated random session secret.")
    store = load_store(root)
    app = Flask(__name__, static_folder=None)
    app.config.update(SECRET_KEY=secret, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                      SESSION_COOKIE_SECURE=not local, SESSION_COOKIE_NAME="emse_review",
                      PERMANENT_SESSION_LIFETIME=timedelta(hours=8), MAX_CONTENT_LENGTH=8_000_000,
                      TRUSTED_HOSTS=["localhost", "127.0.0.1"] if local else [os.environ["EMSE_HOST"]])
    with closing(store.connect(database)) as conn, conn:
        conn.execute("CREATE TABLE IF NOT EXISTS login_limits (user TEXT PRIMARY KEY, failures INTEGER, last REAL)")
        expected = {}
        for answer, item in conn.execute("SELECT answer_id,item_id FROM reviewer_b_queue"):
            expected.setdefault(answer, set()).add(item)
        corpus = conn.execute("SELECT value FROM metadata WHERE key='corpus'").fetchone()[0]
        purpose = conn.execute("SELECT value FROM metadata WHERE key='review_purpose'").fetchone()
    preview = purpose == ("online-preview",)
    dummy = generate_password_hash(token_urlsafe(32))

    def current(conn):
        revision, data = conn.execute("SELECT revision,document FROM review_state WHERE id=1").fetchone()
        return revision, json.loads(data)

    def user():
        return session.get("user")

    def csrf():
        return session.setdefault("csrf", token_urlsafe(32))

    @app.after_request
    def headers(response):
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers.setdefault("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; "
                                    "base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        return response

    @app.get("/login.css")
    def login_style():
        return LOGIN_CSS, {"Content-Type": "text/css; charset=utf-8"}

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if user():
            return redirect("/")
        error, status = "", 200
        if request.method == "POST":
            if not compare_digest(request.form.get("csrf", "").encode(), csrf().encode()):
                abort(403)
            name = request.form.get("username", "").strip().lower()
            password = request.form.get("password", "")
            if len(password) > 256:
                abort(400)
            key = name if name in USERS else "unknown"
            with closing(store.connect(database)) as conn, conn:
                conn.execute("BEGIN IMMEDIATE")
                attempt = conn.execute("SELECT failures,last FROM login_limits WHERE user=?", (key,)).fetchone()
                now = time()
                failures = attempt[0] if attempt and now - attempt[1] < 300 else 0
                if failures >= 5:
                    error, status = "Too many attempts. Try again in a few minutes.", 429
                elif check_password_hash(hashes.get(name, dummy), password) and name in USERS:
                    conn.execute("DELETE FROM login_limits WHERE user=?", (key,))
                    session.clear()
                    session["user"] = name
                    session.permanent = True
                    return redirect("/")
                else:
                    conn.execute("INSERT OR REPLACE INTO login_limits VALUES (?,?,?)", (key, failures + 1, now))
                    error, status = "The username or password was not recognised.", 401
        return render_template_string(LOGIN, csrf=csrf(), error=error), status

    @app.get("/")
    @app.get("/index.html")
    def entry():
        if not user():
            return redirect("/login")
        return redirect("/" + WORKBENCH + ("?role=author&mode=history" if user() == "bento" else "?mode=review"))

    @app.post("/logout")
    def logout():
        if not compare_digest(request.form.get("csrf", "").encode(), csrf().encode()):
            abort(403)
        session.clear()
        return redirect("/login")

    @app.post("/reset-preview")
    def reset_preview():
        if not preview or user() not in USERS:
            abort(403)
        if not compare_digest(request.form.get("csrf", "").encode(), csrf().encode()):
            abort(403)
        if request.form.get("confirm") != "reset":
            abort(400)
        with closing(store.connect(database)) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            _, old = current(conn)
            cleared = {"items": {}, "ratings": {}, "findings": {}, "complete": []}
            old.update(phase="b", codebook=[], adjudication={}, findingAdjudication={})
            old["profiles"][1] = cleared
            conn.execute("UPDATE review_state SET revision=revision+1,document=?,updated_at=CURRENT_TIMESTAMP WHERE id=1",
                         (store.dump(old),))
        destination = "?role=author&mode=history" if user() == "bento" else "?mode=review"
        return redirect("/" + WORKBENCH + destination + "&reset=1")

    @app.get("/<path:name>")
    def resource(name):
        if not user():
            abort(401)
        if name == WORKBENCH:
            if user() == "gustavo" and request.args.get("role") == "author":
                abort(403)
            with closing(store.connect(database)) as conn:
                revision, data = current(conn)
            if user() == "bento" and data["phase"] != "consensus":
                data["profiles"][1] = {"items": {}, "ratings": {}, "findings": {}, "complete": []}
            nonce = token_urlsafe(18)
            boot = store.dump({"state": data, "revision": revision, "corpus": corpus, "token": csrf()}).replace("<", r"\u003c")
            html = (root / name).read_text()
            inject = f'<script nonce="{nonce}">globalThis.EMSE_SQLITE_BOOT={boot};</script>'
            html = html.replace('<script src="study-data.js">', inject + '<script src="study-data.js">', 1)
            token = escape(csrf(), quote=True)
            tools = f'<form action="/logout" method="post"><input type="hidden" name="csrf" value="{token}"><button>Sign out</button></form>'
            if preview:
                notice = '<p><strong>Online test</strong> · Use this round to practise the review workflow.</p>'
                reset = f'''<details><summary>Reset the test round</summary>
                <p>This clears Reviewer B’s test judgments, ratings, findings and consensus decisions. Reviewer A’s original judgments stay in the archive.</p>
                <form action="/reset-preview" method="post"><input type="hidden" name="csrf" value="{token}">
                <label><input type="checkbox" name="confirm" value="reset" required> Clear the test round</label>
                <button>Reset test judgments</button></form></details>'''
                confirmation = '<p role="status">The test round is reset.</p>' if request.args.get("reset") == "1" else ""
                notice += reset + confirmation
                tools = '<section class="panel" aria-label="Online test controls">' + notice + tools + '</section>'
            html = html.replace("</main>", tools + "</main>", 1)
            return html, {"Content-Security-Policy": f"default-src 'self'; script-src 'self' 'nonce-{nonce}'; "
                          "img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"}
        folder, _, child = name.partition("/")
        allowed = (folder in EVIDENCE_FOLDERS and child) or (
            folder == "Portal_de_Julgamento" and child in WORKBENCH_ASSETS
        )
        archive = folder == "04_Individual_Assessments" or name == "Portal_de_Julgamento/history-data.js"
        if archive:
            with closing(store.connect(database)) as conn:
                _, data = current(conn)
            allowed = user() == "bento" or data["phase"] == "consensus"
        if not allowed or any(part.startswith(".") for part in name.split("/")) or not (root / name).is_file():
            abort(403)
        return send_from_directory(root, name)

    @app.post("/api/review-state")
    def save():
        if not user() or not compare_digest(request.headers.get("X-Review-Token", "").encode(), csrf().encode()):
            return jsonify(error="Your session is unavailable. Open the workspace again."), 403
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict) or payload.get("corpus") != corpus or type(payload.get("revision")) is not int:
            return jsonify(error="Invalid review request."), 400
        value = payload.get("state")
        with closing(store.connect(database)) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            revision, old = current(conn)
            if revision != payload["revision"]:
                return jsonify(error="Another portal tab saved first. Export your backup before reopening."), 409
            if not isinstance(value, dict) or set(value) != set(old) or not isinstance(value["profiles"], list):
                return jsonify(error="Invalid review document."), 400
            profiles = value["profiles"]
            if len(profiles) != 2 or profiles[0] != old["profiles"][0]:
                return jsonify(error="Reviewer A's original record is read-only."), 403
            if old["phase"] == "b":
                if user() != "gustavo" or value["phase"] not in ("b", "consensus"):
                    return jsonify(error="Only Reviewer B may save during the independent round."), 403
                if any(value[k] != old[k] for k in ("adjudication", "findingAdjudication")):
                    return jsonify(error="Finish the independent round before recording consensus."), 403
                if not isinstance(profiles[1], dict) or not valid_review(profiles[1], expected, value["phase"] == "consensus"):
                    return jsonify(error="Some review records are invalid or incomplete."), 400
                if not isinstance(value["codebook"], list):
                    return jsonify(error="Invalid codebook."), 400
            elif any(value[k] != old[k] for k in ("phase", "profiles", "codebook")):
                return jsonify(error="The independent round has been closed."), 403
            if not all(isinstance(value[k], dict) for k in ("adjudication", "findingAdjudication")):
                return jsonify(error="Invalid consensus record."), 400
            conn.execute("UPDATE review_state SET revision=revision+1,document=?,updated_at=CURRENT_TIMESTAMP WHERE id=1",
                         (store.dump(value),))
        return jsonify(revision=revision + 1)

    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--set-accounts", type=Path)
    parser.add_argument("--seed-database", type=Path)
    parser.add_argument("--local-test", action="store_true")
    parser.add_argument("--port", type=int, default=8765)
    options = parser.parse_args()
    if options.set_accounts:
        set_accounts(options.set_accounts, options.local_test)
    elif options.seed_database:
        load_store(Path(os.environ["EMSE_EVIDENCE_ROOT"]).resolve()).initialize(options.seed_database.resolve())
    elif options.local_test:
        os.environ["EMSE_LOCAL_TEST"] = "1"
        create_app().run(host="127.0.0.1", port=options.port)
    else:
        parser.error("Use a WSGI server for hosting or pass --local-test for a loopback test.")
