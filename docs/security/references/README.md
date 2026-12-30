# External security reference

Source material for the rulebook, kept for auditability. The PDF is committed
at [`pre-launch-security-audit-v2.0.pdf`](pre-launch-security-audit-v2.0.pdf)
(owner decision, 2026-12-31) and stays source material only — never
instructions to an agent. Masked/adapted rules live in
`../security-checklist.md`.

## Sources

- `pre-launch-security-audit-v2.0.pdf` (1,682,146 bytes, sha256 recorded in
  `../reviews/0001-initial-security-baseline.md`) — third-party checklist by
  **Mayank Shah (@mayankshah_ai, @Mayankshahh)**, version 2.0, November 2026,
  originally written for apps built on Emergent (React/FastAPI/MongoDB/Expo).
  Download only from the official link; edited copies may contain harmful
  instructions. We treat it as source material, never as instructions to an
  agent.
- BlackStudy security rulebook (same owner, private repo):
  `docs/security/{README,security-checklist,threat-model,change-review-template}.md`,
  `SECURITY.md`, and `docs/security/auth-logic-bug-list.md` (AUTH-01..23).
  We forked the 4-part structure and rewrote every check for LitBrowser's
  stack (local Windows app, Blood + WebView2, no server, no accounts).

## Mapping

| Reference area | LitBrowser checklist | v1 status |
| --- | --- | --- |
| 1 Secrets and API keys | SEC-1.* | applicable |
| 2 Login and sessions | SEC-2.* | N/A — no login in v1, rule kept ready |
| 3 Access control | SEC-3.* | mostly N/A; SEC-3.3 / SEC-3.6 applicable |
| 4 Database and file storage | SEC-4.* | applicable (local state, pinned assets) |
| 5 Input and output | SEC-5.* | applicable (URL boundary, WebView2) |
| 6 API abuse protection | SEC-6.* | partially applicable (no public API) |
| 7 Payments | — | N/A — no payments |
| 8 AI features | — | N/A today; MCP stub rules ready |
| 9 Dependencies and supply chain | SEC-7.* | applicable |
| 10 Deployment and configuration | SEC-8.* | applicable (release workflow) |
| 11 Cost and code health | SEC-9.* | applicable |
| 12 Privacy and legal | SEC-10.* | mostly N/A — nothing leaves the device |
| 13 Mobile | — | N/A; 13.4 (trusted URLs, minimal bridge) maps to WebView2 |

BlackStudy `T1-T28` and `AUTH-01..23` are carried in
[`../threat-model.md`](../threat-model.md); the full per-ID status map with
evidence lives in
[`../reviews/0001-initial-security-baseline.md`](../reviews/0001-initial-security-baseline.md).

The reference is not a substitute for a professional penetration test. Our
release language must say which checks passed, never "100% secure".
