# Offline review portal

Open the package’s root `index.html` to review in the browser. The study files stay in the five numbered folders, so a researcher can inspect the original answers, requests, reference items, individual judgments and attachments directly.

## Browser storage and portable backups

Opening `index.html` directly saves reviews and item drafts in the browser. Use **Offline backups and recovery** to save a portable JSON backup. **Open saved backup from this device** reads that file locally, and also accepts the Reviewer B judgments JSON exported by this portal. Use the Agreement workspace after a completed B review to generate a self-contained HTML comparison or a CSV for independent analysis.

## Local SQLite mode

Run this command from the package directory with Python 3.10 or newer:

```sh
python3 Portal_de_Julgamento/sqlite_review.py
```

On macOS, the `Iniciar_Portal_SQLite.command` launcher runs the same command. Keep the terminal open while using the portal. The portal opens in the browser and shows **Storage: local SQLite database**. Both the browser and the server run on your own computer. The portal writes to `Portal_de_Julgamento/Dados/EMSE_Julgamentos.sqlite`. Use the local backup control to move a browser-stored draft into SQLite mode.

The supplied database contains Reviewer A’s archived 221 item decisions and 116 whole-answer ratings. Reviewer B starts with 221 pending items mapped to the original answers and propositions. SQL views for later analysis include `item_judgments`, `whole_answer_ratings`, `reviewer_b_queue`, `agreement_after_b_finishes`, `reasoning_findings`, `item_consensus` and `category_consensus`. The application saves each review separately from the archived judgments. For manual inspection, use a copy of the SQLite file or the original study folders.
