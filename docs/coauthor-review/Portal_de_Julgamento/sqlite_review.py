"""Offline portal backed by a local SQLite file. Run with Python 3.10 or newer."""

import argparse
from contextlib import closing
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
from urllib.parse import urlsplit
import webbrowser
import sqlite3


PORTAL = Path(__file__).resolve().parent
ROOT = PORTAL.parent
DATABASE = PORTAL / "Dados" / "EMSE_Julgamentos.sqlite"
WORKBENCH_PATH = "/Portal_de_Julgamento/INDEX.html"
API_PATH = "/api/review-state"

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE reviewers (id TEXT PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL);
CREATE TABLE answers (
    id TEXT PRIMARY KEY, repository_case TEXT NOT NULL, repository TEXT NOT NULL,
    condition TEXT NOT NULL, assessment_slot TEXT NOT NULL, original_answer_path TEXT NOT NULL
);
CREATE TABLE reference_items (
    repository_case TEXT NOT NULL, item_id TEXT NOT NULL, proposition TEXT NOT NULL,
    reference_label TEXT NOT NULL, PRIMARY KEY(repository_case, item_id)
);
CREATE TABLE original_a_item_judgments (
    answer_id TEXT NOT NULL REFERENCES answers(id), item_id TEXT NOT NULL,
    stance TEXT NOT NULL, reason TEXT NOT NULL, answer_lines_json TEXT,
    PRIMARY KEY(answer_id, item_id)
);
CREATE TABLE original_a_whole_answer_ratings (
    answer_id TEXT NOT NULL REFERENCES answers(id), dimension TEXT NOT NULL,
    score INTEGER NOT NULL CHECK(score BETWEEN 0 AND 2), reason TEXT NOT NULL, answer_lines_json TEXT,
    PRIMARY KEY(answer_id, dimension)
);
CREATE TABLE review_state (
    id INTEGER PRIMARY KEY CHECK(id = 1), revision INTEGER NOT NULL CHECK(revision >= 0),
    document TEXT NOT NULL CHECK(json_valid(document)), updated_at TEXT
);
CREATE VIEW item_judgments AS
    SELECT 'A' AS reviewer, answer_id, item_id, stance, reason,
           answer_lines_json AS answer_lines, NULL AS evidence_locator
    FROM original_a_item_judgments
    UNION ALL
    SELECT 'B', answer.key, item.key, json_extract(item.value,'$.stance'),
           json_extract(item.value,'$.reason'),json_extract(item.value,'$.answer_lines'),
           json_extract(item.value,'$.evidence_locator')
    FROM review_state, json_each(document,'$.profiles[1].items') AS answer, json_each(answer.value) AS item;
CREATE VIEW whole_answer_ratings AS
    SELECT 'A' AS reviewer, answer_id, dimension, score, reason, answer_lines_json AS answer_lines
    FROM original_a_whole_answer_ratings
    UNION ALL
    SELECT 'B', answer.key, rating.key, json_extract(rating.value,'$.score'),json_extract(rating.value,'$.reason'),NULL
    FROM review_state, json_each(document,'$.profiles[1].ratings') AS answer, json_each(answer.value) AS rating;
CREATE VIEW reviewer_b_queue AS
    SELECT a.id AS answer_id,a.repository_case,a.repository,a.condition,r.item_id,r.proposition,
           CASE WHEN j.item_id IS NULL THEN 'pending' ELSE 'recorded' END AS status
    FROM answers a JOIN reference_items r USING(repository_case)
    LEFT JOIN item_judgments j ON j.reviewer='B' AND j.answer_id=a.id AND j.item_id=r.item_id;
CREATE VIEW agreement_after_b_finishes AS
    SELECT a.answer_id,a.item_id,a.stance AS reviewer_a,b.stance AS reviewer_b,
           CASE WHEN a.stance=b.stance THEN 'agree' ELSE 'disagree' END AS agreement,
           a.reason AS reason_a,b.reason AS reason_b
    FROM item_judgments a
    JOIN item_judgments b ON b.answer_id=a.answer_id AND b.item_id=a.item_id AND b.reviewer='B'
    WHERE a.reviewer='A'
      AND (SELECT json_extract(document,'$.phase') FROM review_state WHERE id=1)='consensus';
CREATE VIEW item_consensus AS
    SELECT answer.key AS answer_id,item.key AS item_id,
           json_extract(item.value,'$.stance') AS stance,json_extract(item.value,'$.reason') AS reason
    FROM review_state,json_each(document,'$.adjudication') AS answer,json_each(answer.value) AS item;
CREATE VIEW reasoning_findings AS
    SELECT CASE profile.key WHEN 0 THEN 'A' ELSE 'B' END AS reviewer,
           answer.key AS answer_id,json_extract(finding.value,'$.category_id') AS category_id,
           json_extract(finding.value,'$.lines') AS answer_lines,
           json_extract(finding.value,'$.request_part') AS request_part,
           json_extract(finding.value,'$.evidence_locator') AS evidence_locator,
           json_extract(finding.value,'$.evidence_relation') AS evidence_relation,
           json_extract(finding.value,'$.reason') AS reason
    FROM review_state,json_each(document,'$.profiles') AS profile,
         json_each(profile.value,'$.findings') AS answer,json_each(answer.value) AS finding;
CREATE VIEW category_consensus AS
    SELECT answer.key AS answer_id,category.key AS category_id,json_extract(category.value,'$.decision') AS decision,
           json_extract(category.value,'$.reason') AS reason
    FROM review_state,json_each(document,'$.findingAdjudication') AS answer,json_each(answer.value) AS category;
"""


def dump(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"))


def connect(database=DATABASE):
    db = sqlite3.connect(database, timeout=5)
    db.execute("PRAGMA foreign_keys = ON")
    return db


def initialize(database):
    if database.exists():
        raise SystemExit(f"Database already exists: {database}")
    raw_a = (ROOT / "04_Individual_Assessments/Reviewer_A_Original.json").read_bytes()
    archive = json.loads(raw_a)
    ledger = json.loads((ROOT / "02_Evidence_Packages/Run_Index.json").read_bytes())
    cases = {
        row["repository_case"]: next((r for r in ledger if r["answer_id"] == row["answer_id"]))
        for row in archive["answers"]
    }
    sources = {row["answer_id"]: row for row in ledger if row["answer_id"]}
    assert archive["reviewer"]["id"] == "A" and len(cases) == 8
    empty = lambda: {"items": {}, "ratings": {}, "findings": {}, "complete": []}
    initial = {"phase": "b", "codebook": [], "adjudication": {}, "findingAdjudication": {},
               "profiles": [empty(), empty()]}
    database.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(database)) as db:
        db.executescript(SCHEMA)
        with db:
            db.executemany("INSERT INTO metadata VALUES (?,?)", [
                ("corpus", archive["corpus"]), ("reviewer_a_json_sha256", sha256(raw_a).hexdigest()),
                ("description", "Original Reviewer A and a pending independent Reviewer B round."),
            ])
            db.executemany("INSERT INTO reviewers VALUES (?,?,?)", [
                ("A", archive["reviewer"]["name"], "Original archived review"),
                ("B", "Reviewer B", "Independent review"),
            ])
            for case, row in cases.items():
                packet = json.loads((ROOT / row["evaluation_reference_path"]).read_bytes())
                db.executemany("INSERT INTO reference_items VALUES (?,?,?,?)",
                               [(case, item["id"], item["proposition_translation"], item["final_author_label_English"]) for item in packet["items"]])
            for a in archive["answers"]:
                answer_id = a["answer_id"]
                db.execute("INSERT INTO answers VALUES (?,?,?,?,?,?)", (answer_id, a["repository_case"],
                    a["repository"], a["condition"], a["original_assessment_slot"], sources[answer_id]["answer_path"]))
                db.executemany("INSERT INTO original_a_item_judgments VALUES (?,?,?,?,?)",
                    [(answer_id, j["item_id"], j["stance"], j["reason"], dump(j["answer_lines_as_recorded"])) for j in a["item_judgments"]])
                db.executemany("INSERT INTO original_a_whole_answer_ratings VALUES (?,?,?,?,?)",
                    [(answer_id, j["dimension"], j["score"], j["reason"], dump(j["answer_lines_as_recorded"])) for j in a["whole_answer_ratings"]])
            db.execute("INSERT INTO review_state(id,revision,document) VALUES (1,0,?)",(dump(initial),))
            assert db.execute("SELECT count(*) FROM original_a_item_judgments").fetchone()[0] == 221
            assert db.execute("SELECT count(*) FROM original_a_whole_answer_ratings").fetchone()[0] == 116
            assert db.execute("SELECT count(*) FROM reviewer_b_queue WHERE status='pending'").fetchone()[0] == 221
            assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    print(database, flush=True)


class PortalHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def allowed_host(self):
        port=self.server.server_port
        return self.headers.get("Host") in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def send_payload(self, status, data, mime):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def json_reply(self, status, payload):
        self.send_payload(status, dump(payload).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        if not self.allowed_host():
            self.send_error(403)
            return
        path=urlsplit(self.path).path
        if path!=WORKBENCH_PATH:
            super().do_GET()
            return
        with closing(connect(self.server.database)) as db:
            revision,raw=db.execute("SELECT revision,document FROM review_state WHERE id=1").fetchone()
            corpus=db.execute("SELECT value FROM metadata WHERE key='corpus'").fetchone()[0]
        boot=dump({"revision":revision,"state":json.loads(raw),"corpus":corpus,"token":self.server.token})
        boot=boot.replace("<","\\u003c")
        original=(PORTAL/"INDEX.html").read_text(encoding="utf-8")
        script=f"<script>globalThis.EMSE_SQLITE_BOOT={boot};</script>"
        html=original.replace('<script src="study-data.js">',script+'<script src="study-data.js">',1)
        self.send_payload(200,html.encode(),"text/html; charset=utf-8")

    def do_POST(self):
        if not self.allowed_host() or self.headers.get("X-Review-Token")!=self.server.token:
            self.json_reply(403,{"error":"Open the portal from this local server."})
            return
        if urlsplit(self.path).path!=API_PATH:
            self.json_reply(404,{"error":"Unknown endpoint."})
            return
        try:
            length=int(self.headers.get("Content-Length","0"))
            if not 0<length<=8_000_000:
                raise ValueError("Invalid review size.")
            payload=json.loads(self.rfile.read(length))
            state,revision,corpus=payload["state"],payload["revision"],payload["corpus"]
            if type(revision) is not int or revision<0 or not isinstance(state,dict):
                raise ValueError("Invalid review revision.")
            if state.get("phase") not in ("b","consensus") or not isinstance(state.get("profiles"),list) or len(state["profiles"])!=2:
                raise ValueError("Invalid review state.")
            if not all(isinstance(p,dict) for p in state["profiles"]):
                raise ValueError("Invalid reviewer state.")
        except (ValueError, KeyError, TypeError,UnicodeError) as error:
            self.json_reply(400,{"error":str(error)})
            return
        try:
            with closing(connect(self.server.database)) as db:
                expected=db.execute("SELECT value FROM metadata WHERE key='corpus'").fetchone()[0]
                if expected!=corpus:
                    self.json_reply(400,{"error":"The review belongs to a different study corpus."})
                    return
                with db:
                    result=db.execute(
                        "UPDATE review_state SET revision=revision+1, document=?, updated_at=CURRENT_TIMESTAMP WHERE id=1 AND revision=?",
                        (dump(state),revision),
                    )
                    updated=result.rowcount==1
                if not updated:
                    self.json_reply(409,{"error":"Another portal tab saved first. Export your backup before reopening."})
                    return
        except sqlite3.Error:
            self.json_reply(503,{"error":"SQLite could not save the review. Download a portable backup."})
            return
        self.json_reply(200,{"revision":revision+1})


def run():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=0,help="Local port; 0 chooses a free port.")
    parser.add_argument("--no-browser",action="store_true",help="Print the local address without opening it.")
    parser.add_argument("--database",type=Path,default=DATABASE)
    parser.add_argument("--initialize",action="store_true",help="Create a fresh database from the archived files.")
    args=parser.parse_args()
    database=args.database.resolve()
    if args.initialize:
        initialize(database)
        return
    if not database.is_file():
        raise SystemExit(f"Database missing: {database}")
    with ThreadingHTTPServer(("127.0.0.1",args.port),PortalHandler) as server:
        server.database=database
        server.token=secrets.token_urlsafe(32)
        address=f"http://127.0.0.1:{server.server_port}/index.html"
        print(f"EMSE local portal: {address}",flush=True)
        print(f"Database: {database}",flush=True)
        if not args.no_browser:
            webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    run()
