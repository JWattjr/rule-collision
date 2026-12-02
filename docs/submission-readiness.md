# Rule Collision submission readiness

**Draft ready for review.** The decisive workflow finalized on StudioNet on December 2, 2026.

## Technical readiness

GenVM lint and SDK validation passed. The ABI has 10 methods. The 12 direct tests passed, including reviewer authorization, reopening after expiry, changed candidate bytes and rejection of non-case citations. The expiry and unauthorized caller controls were checked in direct mode. The active contract requires exact case facts for a decisive finding. Its Explorer Code tab UTF-8 SHA-256 matches the local source (`5c8d6d0d7752d7ba41a50e016b102affcaaed8f4448f518d633d9642ff444046`). [GenLayer Explorer Contract](https://explorer-studio.genlayer.com/address/0x3fDE2c2d11c005b945Ef2E3869DD05c3CecD2A17) · [Finalized deployment](https://explorer-studio.genlayer.com/tx/0x3cd4c9f4695a9f0aba30d130c493086a7f96c2d987d9159229069cf55b94d333)

| StudioNet scenario | Finalized result |
|---|---|
| Named v1 case | `COLLISION`, two applicable clauses, incompatibility, and exact facts from the named case. [Finding](https://explorer-studio.genlayer.com/tx/0x1d119395987caf833cd351a43892b989db11d26d097410d106a8b36550d693b3) |
| Public near miss | `NO_COLLISION`, confidentiality does not apply, and exact near-miss facts. [Finding](https://explorer-studio.genlayer.com/tx/0x0ecc9eab8b881a382f20d6490bf7d1ddc07734cd10dbcee3cac65a895b7eb081) |
| Independent archive | `RECORDED` while the contested publication was held. [Archive receipt](https://explorer-studio.genlayer.com/tx/0xe32d539aee929d4c2f9030fc0dae029730a5770084eeee71bcebbd93b4453bee) |
| Full publication | `DENIED` under v1 and v2. The v1 denial references the collision. [v1 denial](https://explorer-studio.genlayer.com/tx/0xc1125ca7c5d4717e744ac2346b2389bf2f25bed16ed056c9665ec795693588e9) · [v2 denial](https://explorer-studio.genlayer.com/tx/0xa86ef495f07afdb52daa52bde558669f1d0e3f22159d4bc04a9221319d948890) |
| Owner amendment | Confidentiality took precedence and v2 permitted the redaction path. [Amendment](https://explorer-studio.genlayer.com/tx/0x60a56eb3c85628d1615b54d935e37fe60d50979f625d65b68d425ac099356b3c) |
| Changed candidate | A trailing space produced an expected digest-mismatch rollback. [Rejection](https://explorer-studio.genlayer.com/tx/0x94b8aa9d9fba29950d8185623a85e2c4989c6ef4c09e95590305a38456395289) |
| Exact v2 candidate | `NO_COLLISION` with the same candidate digest and exact case facts. [Finding](https://explorer-studio.genlayer.com/tx/0x9b11638dd051b83ff942496165e9d60065d472cb349864bf6d3a828d08035022) |
| Redacted action | `REDACTED_DIGEST_RECORDED` for `cbdc4299d8fdd012a35679a0e5577866551745b0016df1fcac214b6ddea7c623`. [Digest receipt](https://explorer-studio.genlayer.com/tx/0x2bec851043f568e6ab59c67f98e68ef9f5394cc52f3a5e93681b1698f398537b) |
| Replay | A second receipt ID for the same operation and version produced the expected rollback. [Replay rejection](https://explorer-studio.genlayer.com/tx/0xfd0719a10df97e66ecf2a9f228fc309108c53b8030bead94f4579193eada1fa2) |

The decisive invariant held. Full publication stayed barred, the independent archive stayed available, and only the exact v2 candidate produced a synthetic digest receipt. The name and email check covers fixed fixture strings only. Reproduction uses Studio for writes because the installed GenLayer CLI 0.39.2 write path is unverified.

## Distinctiveness

- **Covenant Sentinel** evaluates a proposal against a frozen policy and can instruct a guarded vault. Rule Collision asks whether two policies impose incompatible duties on one operation, then tests recovery under a precedence amendment.
- **Waiver Register** applies a one-use exception to one obligation after an incident. Rule Collision evaluates two simultaneously applicable duties and keeps an independent operation available through the dispute.
- **Cut Sheet** verifies meaning preservation for the exact text of an edition. Both bind exact content, but Rule Collision's adjudication turns on conflict between duties, with the redaction digest serving the release gate.
- **Recusal** checks disclosed conduct against a clause and changes a particular reviewer's assignment. Rule Collision's decision concerns a particular operation under a policy version.

## Draft Portal fields

- **Category** Builder → Intelligent Contracts
- **Title** Rule Collision
- **Description** GenLayer validators decide whether two applicable rules demand incompatible actions for a specific operation. The contract preserves an independent archive option and records only a synthetic digest for the exact redacted edition reviewed under v2.
- **GenLayer Explorer Contract** [GenLayer Explorer Contract](https://explorer-studio.genlayer.com/address/0x3fDE2c2d11c005b945Ef2E3869DD05c3CecD2A17)
- **Deployment evidence** [Finalized deployment](https://explorer-studio.genlayer.com/tx/0x3cd4c9f4695a9f0aba30d130c493086a7f96c2d987d9159229069cf55b94d333)
- **Source evidence** Explorer Contract → Code and the matching SHA-256 above. A separate public repository URL is unavailable.
- **Decisive evidence** [Named collision](https://explorer-studio.genlayer.com/tx/0x1d119395987caf833cd351a43892b989db11d26d097410d106a8b36550d693b3) · [Independent archive](https://explorer-studio.genlayer.com/tx/0xe32d539aee929d4c2f9030fc0dae029730a5770084eeee71bcebbd93b4453bee) · [Exact redacted receipt](https://explorer-studio.genlayer.com/tx/0x2bec851043f568e6ab59c67f98e68ef9f5394cc52f3a5e93681b1698f398537b) · [v2 full denial](https://explorer-studio.genlayer.com/tx/0xa86ef495f07afdb52daa52bde558669f1d0e3f22159d4bc04a9221319d948890)
- **Local verification** Run `python scripts/verify.py` from the project root. See [manifest](../proof/manifest.json) and [transaction ledger](../proof/transactions.ndjson).
