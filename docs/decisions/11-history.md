# Keep editable state in the browser

A slow response must not replace the result of a newer edit. Restarting the local server should leave a recoverable design.

Keep a bounded timeline of parameter documents. Recompile on restore. Ignore stale responses and disable export while a change is pending.

A server-side database would require session ownership and migration. Local history is specific to the browser origin. The JSON document is the portable handoff.

[Implementation](../../solid/web/app.js) · [Editable diagram](../diagrams/11-history.dot)

![Keep editable state in the browser](../diagrams/11-history.svg)
