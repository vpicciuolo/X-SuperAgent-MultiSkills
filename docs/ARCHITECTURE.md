# Architecture

The 14 Markdown skills provide instructions to a client. The client supplies reasoning and any authorized research. The two Python tools operate locally.

- `oyyo_x.py` checks a draft or summarizes a CSV. Rates use the sum of counts divided by the sum of their paired denominators. Blank metrics remain missing.
- `oyyo_x_worker.py` creates state, records configuration and validates queue transitions. Read tasks start ready. Other tasks wait for approval. Approved or ready records can finish. Cancellation is final.
- `validate_pack.py` checks the distribution, manifests, skill names and supporting files.

Review the exact saved snapshot with `action show`. A digest binds a decision to a draft and context. It detects accidental changes. Anyone with file access can rewrite local state, so the queue provides neither access control nor a signed audit trail. A receipt records the operator’s report. It cannot prove delivery.

The CLI has no network transport. The official API doctor checks presence of a named environment variable, declared scopes and a budget flag without contacting X.
