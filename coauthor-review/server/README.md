# Authenticated EMSE review service

The public Pages entry links to this service’s sign-in page. The workbench, evidence, authenticated sessions and SQLite database are served from the private application. The original evidence remains in the private GitHub repository.

## Server configuration

Set `EMSE_EVIDENCE_ROOT` to a private checkout of the evidence package. Set `EMSE_DATABASE` and `EMSE_ACCOUNTS` to files on the server’s persistent disk outside that checkout. Set `EMSE_HOST` to the exact public HTTPS hostname and `EMSE_SESSION_SECRET` to a dedicated random secret. Account files and databases belong on the server.

```sh
python3 -m pip install -r requirements.txt
python3 review_service.py --set-accounts "$EMSE_ACCOUNTS"
python3 review_service.py --seed-database "$EMSE_DATABASE"
gunicorn --bind 127.0.0.1:8765 'review_service:create_app()'
```

Place the service behind an HTTPS reverse proxy that preserves the configured hostname. Check sign-in and archive access for both roles before setting the HTTPS origin in `docs/coauthor-review/portal-config.json`.

Bento can open the archived A records. Gustavo can record the independent B round and see A after closing B. The workspace generates individual reports and the combined HTML and CSV reports. Keep a backup of the live SQLite file on the server.

The online preview uses a separate SQLite copy marked `review_purpose=online-preview` in its metadata. Bento and Gustavo can clear that copy’s B round through the confirmation in **Online test controls**. The reset route stays unavailable for a study database.

For a local test, use `--local-test` to create a test-only account file and to run the service on loopback. Use a separate database for tests. The hosted service rejects test-only account files.
