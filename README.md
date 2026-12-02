# Rule Collision

A standalone GenLayer intelligent contract that asks whether two individually applicable duties conflict for a particular operation. Word overlap alone is not a collision. It uses fixed synthetic fixtures and synthetic action receipts; it never publishes a report.

## Current StudioNet revision

The citation repair finalized on StudioNet. The Explorer Code hash matches the local source, and the named collision, public near miss, independent archive and v2 redaction recovery all passed on the same contract. The [submission readiness draft](docs/submission-readiness.md) contains the current transaction links and reproducible Studio evidence. [GenLayer Explorer Contract](https://explorer-studio.genlayer.com/address/0x3fDE2c2d11c005b945Ef2E3869DD05c3CecD2A17)

## Scope and decision table

| Rule pair | Affected operation | Verdict | Permitted action |
|---|---|---|---|
| RELEASE v1 + CONFIDENTIALITY v1, named-reviewer case | PUBLISH_FULL | COLLISION | Hold; record a synthetic DENIED receipt |
| RELEASE v1 + CONFIDENTIALITY v1, named-reviewer case | ARCHIVE_INTERNAL | NO_COLLISION | Record a synthetic archive receipt independently |
| RELEASE v1 + CONFIDENTIALITY v1, public no-identity near miss | PUBLISH_FULL | NO_COLLISION | Full publication remains denied by deterministic policy |
| RELEASE v2 + CONFIDENTIALITY v2, named-reviewer case | PUBLISH_REDACTED | NO_COLLISION | Record only the reviewed candidate SHA-256 digest |

NO_COLLISION never grants permission by itself. Only deterministic action policy can record an action. Full publication stays denied while consent is withheld.

## Two-minute local reproduction

Requirements: Python, pytest, genlayer-test, genvm-linter and the pinned GenVM bundle v0.2.16. In PowerShell from this folder:

    $env:GENVM_VERSION = 'v0.2.16'
    $env:PYTHONIOENCODING = 'utf-8'
    .\.venv\Scripts\genvm-lint.exe check contracts/rule_collision.py
    .\.venv\Scripts\genvm-lint.exe schema contracts/rule_collision.py --output proof/abi.json
    python -m pytest tests/direct -q -p no:cacheprovider
    python scripts/verify.py

The direct suite covers pending and expired reviews, the named collision, the public near miss, ambiguity, owner-only v2, stale decisions, candidate-byte binding, denial, archive independence and replay prevention. Direct mode does not exercise validator consensus; validator logic reruns analysis in GenVM.

## Contract flow

- open_review(case_id, operation_id, candidate) allows the owner to open a numbered attempt for a case, policy version and operation with a 24-hour deadline. Once an attempt expires, the owner may open a fresh one and inspect older attempts with get_review_attempt(review_id).
- adjudicate(case_id, operation_id, candidate) requires a pending attempt and the exact opened candidate digest. Decisive findings carry the prescribed frozen fact quotes for that case. A consensus-agreed COLLISION, NO_COLLISION or INSUFFICIENT is final; protocol failure leaves the pending record.
- expire_review(case_id, operation_id, version) records EXPIRED after the deadline. Neither expiry nor INSUFFICIENT authorizes release.
- publish_v2() is owner-only and immutable. It gives confidentiality precedence and permits a redacted edition.
- record_action(receipt_id, case_id, operation_id, candidate) records internal archive, full-publication denial, or exact v2 redacted digest. Receipt IDs cannot replay the case/version/operation.

The fixed-field screen checks only the fixture's exact name and email. It cannot detect aliases, misspellings, transliteration, contextual re-identification or hidden metadata. SHA-256 proves byte identity for the candidate passed to the contract; it is not a general privacy review. All text is synthetic.

## Earlier StudioNet run

The revised source is deployed on StudioNet at 0x4919917500714791D6dAECd5A7D0Df22D13D991e. Its separate [GenLayer Explorer Contract entry](https://explorer-studio.genlayer.com/address/0x4919917500714791D6dAECd5A7D0Df22D13D991e) was opened and matched that historical contract address and network. The deployment transaction is [finalized and accepted](https://explorer-studio.genlayer.com/tx/0x2cb325d367dea8ae2dce9fce675c68747c45efc7ffbced10e6e9ace7fbd4a40a).

Live scenarios finalized on StudioNet:

- v1 named case: PUBLISH_FULL finalized as COLLISION; the synthetic full-publication receipt is DENIED.
- v1 independent action: ARCHIVE_INTERNAL produced a separate RECORDED synthetic receipt.
- Public near miss: PUBLISH_FULL finalized as NO_COLLISION.
- v2 amendment: owner-published v2 makes confidentiality take precedence and permits a redacted edition.
- Exact redacted candidate: v2 finalized as NO_COLLISION; its receipt stores only digest cbdc4299d8fdd012a35679a0e5577866551745b0016df1fcac214b6ddea7c623.
- Full publication remains DENIED under v2. A whitespace-changed candidate and a second receipt for the same case/version/operation both rolled back with the expected guard errors.
- Historical reads after v2 still return the v1 collision, full-denial receipt, and independent archive receipt.

Explorer transaction links, finalized state readbacks, expected rollbacks, and the earlier corrected archive attempt are recorded separately in proof/transactions.ndjson. Near-miss and exact-candidate adjudications each needed validator rotation before a successful output; the final transaction results are successful. Direct tests do not exercise validator consensus.

Independent review found two deployed-contract risks. Any caller can reserve the single v2 redacted review slot with a valid candidate, and an expired slot cannot be reopened; this can block redacted publication while archive remains available and full publication stays denied. The passage allowlists are not case-specific, and the stored live findings cite clause text or empty passages rather than frozen case facts. The deployed contract was not changed; a correction needs design confirmation and a fresh deployment.

All names, report text, actions and receipts are synthetic. The contract did not publish report data. The fixed-field filter checks only the fixture's exact name and email; it cannot detect aliases, misspellings, transliteration, hidden metadata or contextual re-identification. SHA-256 proves byte identity for the candidate passed to the contract; it is not a general privacy review.

The Explorer Contract tab Code text hashes to d014d693412978f8313cb783cfd4206b68a2eb6b140a1fb000c4e019c5dd0946, matching local contracts/rule_collision.py exactly. A separate public source URL is not included. The project has no Git repository, and repository visibility was not changed. Studio UI was used for writes because the installed GenLayer CLI 0.39.2 previously failed Studio v0.123.3 writes with FeesDistributionMissing.

## Earlier draft Portal fields

- Title: Rule Collision
- Summary: Operation-scoped detection of incompatible obligations with a versioned precedence amendment and deterministic synthetic action gate.
- Category: Governance / Policy
- Demo: scripts/demo.ps1 and finalized StudioNet evidence in proof/transactions.ndjson.
- Evidence: a separate GenLayer Explorer Contract address entry per deployed contract, deployment and decisive transaction links, plus finalized state readbacks in proof/transactions.ndjson.
- Source revision: local source SHA-256 d014d693412978f8313cb783cfd4206b68a2eb6b140a1fb000c4e019c5dd0946; no public source URL is included.
- Status: Draft only. Do not submit from this project.

## Review handoff

See docs/design-confirmation.md and docs/review-handoff.md. The invariant is: a verdict cannot authorize an action; only current deterministic policy can, and full publication remains barred while consent is absent.

