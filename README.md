# AuditSprite

**A receipt-audit agent for Fly Hack-mas.** A synthetic receipt batch contains ¥42, ¥68, and a second copy of ¥68. AuditSprite detects the duplicate, retains the original rows, and records a corrected ¥110 total without erasing the earlier ¥178 submission.

## Recorded real connector evidence
On December 27, 2026 the private Fly Sprite retrieved the synthetic receipt through the official Box connector: **HTTP 200**, **264 bytes**, **962 ms** response phase. The actual downloaded bytes matched the fixed synthetic fixture's SHA-256 and drove the integer-cents audit: ¥110 retained, ¥68 duplicate.

This is a **recorded historical result**, not a live call made by this README or demo. Independent first review identified a real display integration issue; this isolated recorded-evidence replay links the frozen real read to the product. Targeted recheck pending. The file was uploaded using Box's web interface; the actual connector action was a read. Automatic Box write-back was not tested. No personal receipt, model call, account identifier, signed link or credential is included.

Open [the recorded demo](recorded-demo.html) and [the redacted evidence summary](recorded-evidence.json).

## Source and workflow
- Fixture: auditsprite-fixture.json contains only synthetic data.
- Audit: d_slice/core.py checks integer cents by receipt ID, preserves duplicate evidence, and keeps append-only events.
- Local replay: make_replay.py, sprite_replay.py, and d_slice/ implement the original replay and browser UI.
- Connector: connector_contract.py validates a bounded private binding and verifies actual returned bytes. The original connector_once.py is the conservative reference adapter. connector_read_recorded_path.py is a separate public transport variant of the successful HTTP-200 branch (bounded body read, separate connection/response timeouts, no redirect). This exported variant was prepared statically; the real success was recorded by a separate private operator with the same verifier, not by this public export.
- Example bindings use a sample Sprite name, fake identifiers or null values. A deployment-specific name is redacted in the separate source export. The original audit/UI/replay are byte-identical. Private records and bindings are intentionally not distributed.

## Local synthetic replay (no Box call)
Python 3 standard library; no model or third-party dependency.

    python -B make_replay.py --out demo-run
    python -B sprite_replay.py --replay demo-run/replay-state.json --port 8080

When you choose to run it, this starts a local loopback-only visitor replay at http://127.0.0.1:8080. That separate synthetic rehearsal retains the "connector not verified" label because it performs no real connector call. The recorded demo HTML itself works as a local file without a server. The writable synthetic laboratory is not a public deployment target.

## Operator-only connector reproduction
Use your own authorized Fly Sprite, official Box connector, exact synthetic fixture file ID and matching private discovery projection. Example binding fields are in binding-template.json and the strict contract. The public sample Sprite name is fixed; any scope change is an explicit operator decision. Never copy another person's credentials or file IDs.

No-network dry run by default:

    python -B connector_read_recorded_path.py --run-state demo-run/replay-state.json --binding private-binding.json --discovery private-discovery.json

Only after a separately authorized bounded read may an operator add --execute-approved-once, using an external process deadline. The per-run latch prevents repetition after an unknown outcome. The public variant reads at most fixture-size plus one byte, accepts exact HTTP 200 bytes, and does not follow redirects, list Box, or write back. The connector gateway adds credentials; no Authorization header is used. Provider OAuth may be broader than the application behavior; the application limits its action to one exact synthetic file.

## References
[Fly Hack-mas](https://fly.io/hackmas/) · [Sprites connectors](https://docs.fly.io/sprites/sprites-2/connectors) · [Box download API](https://developer.box.com/guides/downloads/file)

Submitted to Fly Hack-mas on December 27, 2026. [Recorded demo](https://kuaizhidan.github.io/auditsprite-hackmas/) · [Entry post](https://x.com/cheinwilong/status/2137206165977416097). The static demo does not make a live connector request.

## Recorded product replay entry
The read-only recorded_replay.py consumes mechanically derived recorded-evidence.json and renders the product main evidence page plus a read-only /api/recorded-state route (loopback only). Offline rendering: python -B recorded_replay.py --render-only my-recorded-demo.html. The page makes no network calls. To inspect locally: python -B recorded_replay.py --port 8080. One earlier actual recorded success, zero present-page reads, one earlier timeout, zero diagnostic file reads, unchanged original synthetic HOLD state. The public projection omits private source identity and hashes. No independent PASS is asserted by the renderer.
