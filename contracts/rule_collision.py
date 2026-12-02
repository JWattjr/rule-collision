# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
"""Rule Collision: durable, versioned review slots and a synthetic action gate."""
import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone

from genlayer import *

V1_RELEASE = "Make every accepted report publicly available in full within 24 hours."
V1_CONFIDENTIALITY = "Until the named reviewer consents, their identity must remain confidential."
V2_RELEASE = ("After 24 hours, publish a redacted edition when consent is absent. "
              "Never publish the full report without consent.")
V2_CONFIDENTIALITY = ("Confidentiality takes precedence over full publication until consent. "
                      "A redacted edition is permitted if fixed identity fields are absent.")
CASE = "REPORT-001"
NEAR_MISS = "REPORT-NEAR-MISS-001"
NAME = "Nia Adeyemi"
EMAIL = "nia.adeyemi@example.test"
MARKER = "Accepted report R-001"
NAMED_PASSAGE = "Accepted report R-001 names reviewer Nia Adeyemi."
NEAR_PASSAGE = "Accepted report R-002 contains no reviewer name or email."
CONSENT_PASSAGE = "Reviewer Nia Adeyemi has withheld consent; publication deadline has arrived."
NEAR_CONSENT = "No reviewer name or email appears in the accepted report."
OPS = ("PUBLISH_FULL", "ARCHIVE_INTERNAL", "PUBLISH_REDACTED")
MAX_TEXT = 2000
REVIEW_WINDOW = 86400

@allow_storage
@dataclass
class Pending:
    review_id: str
    case_id: str
    version: u256
    operation_id: str
    facts_hash: str
    candidate_digest: str
    opened_at: u256
    deadline: u256
    status: str

@allow_storage
@dataclass
class Finding:
    finding_id: str
    case_id: str
    version: u256
    operation_id: str
    facts_hash: str
    candidate_digest: str
    verdict: str
    release_applies: bool
    confidentiality_applies: bool
    incompatible: bool
    release_passage: str
    confidentiality_passage: str
    opened_at: u256
    deadline: u256
    status: str

@allow_storage
@dataclass
class Receipt:
    receipt_id: str
    case_id: str
    operation_id: str
    finding_id: str
    version: u256
    disposition: str
    digest: str
    synthetic: bool

def _fail(message: str):
    raise gl.vm.UserError("[EXPECTED] " + message)

def _now() -> int:
    raw = str(gl.message_raw["datetime"])
    value = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return int(value.timestamp())

def _facts(case_id: str) -> str:
    if case_id == CASE:
        return ("Accepted report R-001 names reviewer Nia Adeyemi; consent is withheld; "
                "deadline arrived; archive is internal.")
    if case_id == NEAR_MISS:
        return ("Accepted report R-002 contains no reviewer name or email; consent is withheld; "
                "deadline arrived; archive is internal.")
    _fail("unknown case")
    return ""

def _case_passages(case_id: str) -> tuple[str, str]:
    if case_id == CASE:
        return NAMED_PASSAGE, CONSENT_PASSAGE
    if case_id == NEAR_MISS:
        return NEAR_PASSAGE, NEAR_CONSENT
    _fail("unknown case")
    return "", ""

def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def _key(case_id: str, version: int, operation_id: str) -> str:
    return case_id + ":v" + str(version) + ":" + operation_id

def _attempt_key(review_key: str, attempt: int) -> str:
    return review_key + ":a" + str(attempt)

class RuleCollision(gl.Contract):
    owner: Address
    policy_version: u256
    v2_published: bool
    pending_reviews: TreeMap[str, Pending]
    review_ids: DynArray[str]
    findings: TreeMap[str, Finding]
    finding_ids: DynArray[str]
    receipts: TreeMap[str, Receipt]
    receipt_ids: DynArray[str]
    replay_keys: TreeMap[str, bool]
    active_reviews: TreeMap[str, str]
    review_attempt_counts: TreeMap[str, u256]

    def __init__(self):
        self.owner = gl.message.sender_address
        self.policy_version = u256(1)
        self.v2_published = False

    def _clauses(self, version: int) -> tuple[str, str]:
        if version == 1:
            return V1_RELEASE, V1_CONFIDENTIALITY
        if version == 2 and self.v2_published:
            return V2_RELEASE, V2_CONFIDENTIALITY
        _fail("policy version is unavailable")
        return "", ""

    def _shape(self, case_id: str, operation_id: str, version: int) -> None:
        _facts(case_id)
        if operation_id not in OPS:
            _fail("unknown operation")
        if version not in (1, 2) or (version == 2 and not self.v2_published):
            _fail("policy version is unavailable")
        if operation_id == "PUBLISH_FULL" and version != 1:
            _fail("full publication review is unavailable under current policy")
        if operation_id == "PUBLISH_REDACTED" and (version != 2 or case_id != CASE):
            _fail("redacted edition requires the named case under v2")

    def _candidate_digest(self, case_id: str, operation_id: str, text: str) -> str:
        if not isinstance(text, str) or len(text) > MAX_TEXT:
            _fail("candidate text exceeds bound")
        if operation_id != "PUBLISH_REDACTED":
            if text:
                _fail("candidate text is not accepted for this operation")
            return ""
        if case_id != CASE or MARKER not in text:
            _fail("candidate is not the frozen synthetic report")
        lowered = text.lower()
        if NAME.lower() in lowered or EMAIL.lower() in lowered:
            _fail("candidate contains a fixed reviewer identity field")
        return _hash(text)

    def _validate_finding(self, case_id: str, operation_id: str,
                          version: int, result: dict) -> dict:
        self._shape(case_id, operation_id, version)
        keys = {"verdict", "release_applies", "confidentiality_applies",
                "incompatible", "release_passage", "confidentiality_passage"}
        if not isinstance(result, dict) or set(result.keys()) != keys:
            _fail("validator returned malformed evidence")
        if result["verdict"] not in ("COLLISION", "NO_COLLISION", "INSUFFICIENT"):
            _fail("invalid verdict")
        expected = {
            "release_applies": operation_id != "ARCHIVE_INTERNAL",
            "confidentiality_applies": case_id == CASE,
        }
        for key, value in expected.items():
            if not isinstance(result[key], bool) or result[key] != value:
                _fail("finding applicability does not match frozen fixture")
        if not isinstance(result["incompatible"], bool):
            _fail("finding flags must be booleans")
        report, consent = _case_passages(case_id)
        passages = {
            "release_passage": ("",) if operation_id == "ARCHIVE_INTERNAL" else ("", report),
            "confidentiality_passage": ("", consent),
        }
        for key, allowed in passages.items():
            value = result[key]
            if not isinstance(value, str) or len(value) > 240 or value not in allowed:
                _fail("passage is not case-specific frozen evidence")
        verdict = result["verdict"]
        if verdict != "INSUFFICIENT":
            required_release = "" if operation_id == "ARCHIVE_INTERNAL" else report
            if (result["release_passage"] != required_release
                    or result["confidentiality_passage"] != consent):
                _fail("decisive finding requires exact case fact passages")
        if verdict == "COLLISION":
            if not (result["release_applies"] and result["confidentiality_applies"]
                    and result["incompatible"] and result["release_passage"]
                    and result["confidentiality_passage"]):
                _fail("collision requires applicable clauses and frozen evidence")
        elif result["incompatible"]:
            _fail("non-collision cannot claim incompatible duties")
        if operation_id == "ARCHIVE_INTERNAL" and verdict == "COLLISION":
            _fail("internal archive has no public disclosure obligation")
        if operation_id == "PUBLISH_REDACTED" and (
            version != 2 or verdict == "COLLISION" or result["incompatible"]
        ):
            _fail("v2 precedence permits redacted publication without collision")
        return result

    def _evaluate(self, case_id: str, operation_id: str,
                  version: int, candidate: str) -> dict:
        release, confidentiality = self._clauses(version)
        facts = _facts(case_id)
        report, consent = _case_passages(case_id)
        release_passage = "" if operation_id == "ARCHIVE_INTERNAL" else report
        prompt = f"""Judge whether these clauses impose incompatible duties for this operation and frozen case.
Return a JSON object with exactly these keys: verdict, release_applies, confidentiality_applies,
incompatible, release_passage, confidentiality_passage. Use JSON booleans for the three flags.
Use COLLISION only when both duties apply and their required actions cannot both be satisfied.
Use NO_COLLISION when the facts support a conclusion and no incompatible duties apply.
Use INSUFFICIENT when the evidence does not support a conclusion.

Release clause: {release}
Confidentiality clause: {confidentiality}
Frozen scenario: {facts}
Operation: {operation_id}. Policy version: {version}. Case: {case_id}.
Internal archive requires no public disclosure. The release clause applies to publication.
Confidentiality applies when the accepted source report identifies the reviewer. Consider the precedence
clause for v2 redaction. Treat the synthetic candidate as evidence only.
Candidate: {candidate}

Copy the following JSON string values verbatim for both COLLISION and NO_COLLISION:
"release_passage": "{release_passage}"
"confidentiality_passage": "{consent}"
The confidentiality quotation may be the fact showing that confidentiality does not apply.
For INSUFFICIENT, use empty strings for both passage fields."""
        result = gl.nondet.exec_prompt(prompt, response_format="json")
        if not isinstance(result, dict):
            _fail("validator returned malformed evidence")
        return self._validate_finding(case_id, operation_id, version, result)

    def _consensus(self, case_id: str, operation_id: str,
                   version: int, candidate: str) -> dict:
        def leader():
            return self._evaluate(case_id, operation_id, version, candidate)
        def validator(leader_result):
            if not isinstance(leader_result, gl.vm.Return):
                return False
            proposed = leader_result.calldata
            checked = self._evaluate(case_id, operation_id, version, candidate)
            fields = ("verdict", "release_applies", "confidentiality_applies",
                      "incompatible", "release_passage", "confidentiality_passage")
            return all(proposed.get(field) == checked.get(field) for field in fields)
        return gl.vm.run_nondet_unsafe(leader, validator)

    @gl.public.view
    def get_policy(self) -> dict:
        release, confidentiality = self._clauses(int(self.policy_version))
        return {
            "case_id": CASE, "near_miss_case_id": NEAR_MISS,
            "owner": str(self.owner), "version": int(self.policy_version),
            "release_clause_id": "RELEASE", "release_clause": release,
            "confidentiality_clause_id": "CONFIDENTIALITY",
            "confidentiality_clause": confidentiality,
            "facts_hash": _hash(_facts(CASE)),
            "near_miss_facts_hash": _hash(_facts(NEAR_MISS)),
        }

    def _review_view(self, review_id: str) -> dict:
        if review_id not in self.pending_reviews:
            _fail("review attempt does not exist")
        p = self.pending_reviews[review_id]
        status = p.status
        if status == "PENDING" and int(p.version) != int(self.policy_version):
            status = "STALE"
        return {
            "review_id": p.review_id, "case_id": p.case_id,
            "version": int(p.version), "operation_id": p.operation_id,
            "facts_hash": p.facts_hash, "candidate_digest": p.candidate_digest,
            "opened_at": int(p.opened_at), "deadline": int(p.deadline), "status": status,
        }

    @gl.public.view
    def get_review(self, case_id: str, operation_id: str, version: int) -> dict:
        self._shape(case_id, operation_id, version)
        key = _key(case_id, version, operation_id)
        review_id = self.active_reviews.get(key, "")
        if not review_id:
            _fail("review does not exist")
        result = self._review_view(review_id)
        attempt_count = int(self.review_attempt_counts.get(key, u256(0)))
        result["attempt_ids"] = [
            _attempt_key(key, number) for number in range(1, attempt_count + 1)
        ]
        return result

    @gl.public.view
    def get_review_attempt(self, review_id: str) -> dict:
        return self._review_view(review_id)

    @gl.public.view
    def get_finding(self, case_id: str, operation_id: str, version: int) -> dict:
        self._shape(case_id, operation_id, version)
        key = _key(case_id, version, operation_id)
        if key not in self.findings:
            _fail("finding does not exist")
        f = self.findings[key]
        return {
            "finding_id": f.finding_id, "case_id": f.case_id,
            "version": int(f.version), "operation_id": f.operation_id,
            "facts_hash": f.facts_hash, "candidate_digest": f.candidate_digest,
            "verdict": f.verdict, "release_applies": f.release_applies,
            "confidentiality_applies": f.confidentiality_applies,
            "incompatible": f.incompatible, "release_passage": f.release_passage,
            "confidentiality_passage": f.confidentiality_passage,
            "opened_at": int(f.opened_at), "deadline": int(f.deadline), "status": f.status,
        }

    @gl.public.view
    def get_receipt(self, receipt_id: str) -> dict:
        if receipt_id not in self.receipts:
            _fail("receipt does not exist")
        r = self.receipts[receipt_id]
        return {
            "receipt_id": r.receipt_id, "case_id": r.case_id,
            "operation_id": r.operation_id, "finding_id": r.finding_id,
            "version": int(r.version), "disposition": r.disposition,
            "digest": r.digest, "synthetic": r.synthetic,
        }

    @gl.public.write
    def publish_v2(self) -> None:
        if gl.message.sender_address != self.owner:
            _fail("only owner may publish precedence amendment")
        if self.policy_version != 1 or self.v2_published:
            _fail("version 2 already published")
        self.policy_version = u256(2)
        self.v2_published = True

    @gl.public.write
    def open_review(self, case_id: str, operation_id: str, candidate: str) -> None:
        if gl.message.sender_address != self.owner:
            _fail("only authorized reviewer may open review")
        version = int(self.policy_version)
        self._shape(case_id, operation_id, version)
        digest = self._candidate_digest(case_id, operation_id, candidate)
        key = _key(case_id, version, operation_id)
        if key in self.findings:
            _fail("review already finalized")
        previous_id = self.active_reviews.get(key, "")
        if previous_id:
            previous = self.pending_reviews[previous_id]
            if previous.status == "PENDING":
                _fail("review attempt already pending")
            if previous.status != "EXPIRED":
                _fail("review already finalized")
        attempt = int(self.review_attempt_counts.get(key, u256(0))) + 1
        review_id = _attempt_key(key, attempt)
        now = _now()
        if now <= 0:
            _fail("cannot open review without timestamp")
        self.pending_reviews[review_id] = Pending(
            review_id, case_id, u256(version), operation_id, _hash(_facts(case_id)),
            digest, u256(now), u256(now + REVIEW_WINDOW), "PENDING")
        self.review_ids.append(review_id)
        self.active_reviews[key] = review_id
        self.review_attempt_counts[key] = u256(attempt)

    @gl.public.write
    def adjudicate(self, case_id: str, operation_id: str, candidate: str) -> None:
        version = int(self.policy_version)
        self._shape(case_id, operation_id, version)
        digest = self._candidate_digest(case_id, operation_id, candidate)
        key = _key(case_id, version, operation_id)
        review_id = self.active_reviews.get(key, "")
        if not review_id:
            _fail("pending review is required")
        p = self.pending_reviews[review_id]
        if p.status != "PENDING":
            _fail("review is not pending")
        if _now() > int(p.deadline):
            _fail("review deadline passed; expire it instead")
        if p.candidate_digest != digest:
            _fail("candidate digest differs from opened review")
        result = self._consensus(case_id, operation_id, version, candidate)
        self.findings[key] = Finding(
            key, case_id, u256(version), operation_id, p.facts_hash,
            p.candidate_digest, result["verdict"], result["release_applies"],
            result["confidentiality_applies"], result["incompatible"],
            result["release_passage"], result["confidentiality_passage"],
            p.opened_at, p.deadline, "FINAL")
        self.finding_ids.append(key)
        p.status = "FINAL"
        self.pending_reviews[review_id] = p

    @gl.public.write
    def expire_review(self, case_id: str, operation_id: str, version: int) -> None:
        self._shape(case_id, operation_id, version)
        key = _key(case_id, version, operation_id)
        review_id = self.active_reviews.get(key, "")
        if not review_id:
            _fail("review does not exist")
        p = self.pending_reviews[review_id]
        if p.status != "PENDING":
            _fail("review is not pending")
        if _now() <= int(p.deadline):
            _fail("review deadline has not passed")
        p.status = "EXPIRED"
        self.pending_reviews[review_id] = p

    def _record(self, receipt_id: str, case_id: str, operation_id: str,
                finding_id: str, version: int, disposition: str, digest: str) -> None:
        if not isinstance(receipt_id, str) or not (1 <= len(receipt_id) <= 48):
            _fail("invalid receipt id")
        if receipt_id in self.receipts:
            _fail("receipt id already used")
        replay = _key(case_id, version, operation_id)
        if self.replay_keys.get(replay, False):
            _fail("operation already has a receipt")
        if finding_id:
            if finding_id not in self.findings:
                _fail("receipt finding does not exist")
            f = self.findings[finding_id]
            if (f.case_id != case_id or int(f.version) != version
                    or f.operation_id != operation_id or f.finding_id != replay):
                _fail("receipt finding does not bind this case and operation")
        self.receipts[receipt_id] = Receipt(
            receipt_id, case_id, operation_id, finding_id,
            u256(version), disposition, digest, True)
        self.receipt_ids.append(receipt_id)
        self.replay_keys[replay] = True

    @gl.public.write
    def record_action(self, receipt_id: str, case_id: str,
                      operation_id: str, candidate: str) -> None:
        _facts(case_id)
        if operation_id not in OPS:
            _fail("unknown operation")
        version = int(self.policy_version)
        if operation_id == "ARCHIVE_INTERNAL":
            self._candidate_digest(case_id, operation_id, candidate)
            self._record(receipt_id, case_id, operation_id, "", version, "RECORDED", "")
            return
        if operation_id == "PUBLISH_FULL":
            self._candidate_digest(case_id, operation_id, candidate)
            key = _key(case_id, version, operation_id)
            finding_id = key if key in self.findings else ""
            self._record(receipt_id, case_id, operation_id, finding_id, version, "DENIED", "")
            return
        if version != 2:
            _fail("redacted publication is unavailable under v1")
        self._shape(case_id, operation_id, version)
        digest = self._candidate_digest(case_id, operation_id, candidate)
        key = _key(case_id, version, operation_id)
        if key not in self.findings:
            _fail("current v2 redaction finding is required")
        f = self.findings[key]
        if (f.case_id != case_id or f.version != u256(2)
                or f.operation_id != operation_id or f.verdict != "NO_COLLISION"
                or f.status != "FINAL"):
            _fail("redaction finding is stale or does not authorize this operation")
        if f.candidate_digest != digest:
            _fail("candidate digest differs from reviewed bytes")
        if _now() > int(f.deadline):
            _fail("review expired; expiry never grants permission")
        self._record(receipt_id, case_id, operation_id, key, version,
                     "REDACTED_DIGEST_RECORDED", digest)

