import hashlib
import json
import sys
from datetime import datetime, timezone

CONTRACT = "contracts/rule_collision.py"
SDK_VERSION = "v0.2.16"
CASE = "REPORT-001"
NEAR_MISS = "REPORT-NEAR-MISS-001"
TEXT = "Accepted report R-001. Reviewer identity removed."

COLLISION = {
    "verdict": "COLLISION", "release_applies": True,
    "confidentiality_applies": True, "incompatible": True,
    "release_passage": "Accepted report R-001 names reviewer Nia Adeyemi.",
    "confidentiality_passage": "Reviewer Nia Adeyemi has withheld consent; publication deadline has arrived.",
}
NEAR = {
    "verdict": "NO_COLLISION", "release_applies": True,
    "confidentiality_applies": False, "incompatible": False,
    "release_passage": "Accepted report R-002 contains no reviewer name or email.",
    "confidentiality_passage": "No reviewer name or email appears in the accepted report.",
}
REDACTED = {
    "verdict": "NO_COLLISION", "release_applies": True,
    "confidentiality_applies": True, "incompatible": False,
    "release_passage": "Accepted report R-001 names reviewer Nia Adeyemi.",
    "confidentiality_passage": "Reviewer Nia Adeyemi has withheld consent; publication deadline has arrived.",
}


def mock_review(direct_vm, result):
    direct_vm.clear_mocks()
    direct_vm.mock_llm(r".*Judge whether these clauses impose incompatible duties.*",
                       json.dumps(result))


def test_pending_review_is_durable_and_second_pending_open_fails(direct_vm, direct_deploy):
    c = direct_deploy(CONTRACT, sdk_version=SDK_VERSION)
    c.open_review(CASE, "PUBLISH_FULL", "")
    r = c.get_review(CASE, "PUBLISH_FULL", 1)
    assert r["status"] == "PENDING"
    assert r["review_id"] == "REPORT-001:v1:PUBLISH_FULL:a1"
    assert r["attempt_ids"] == [r["review_id"]]
    assert r["deadline"] - r["opened_at"] == 86400
    with direct_vm.expect_revert("review attempt already pending"):
        c.open_review(CASE, "PUBLISH_FULL", "")


def test_open_review_requires_authorized_owner(direct_vm, direct_deploy, direct_alice, direct_bob):
    direct_vm.sender = direct_alice
    c = direct_deploy(CONTRACT, sdk_version=SDK_VERSION)
    with direct_vm.prank(direct_bob):
        with direct_vm.expect_revert("only authorized reviewer"):
            c.open_review(CASE, "PUBLISH_FULL", "")
    c.open_review(CASE, "PUBLISH_FULL", "")
    assert c.get_review(CASE, "PUBLISH_FULL", 1)["status"] == "PENDING"


def test_named_collision_and_public_near_miss(direct_vm, direct_deploy):
    c = direct_deploy(CONTRACT, sdk_version=SDK_VERSION)
    c.open_review(CASE, "PUBLISH_FULL", "")
    mock_review(direct_vm, COLLISION)
    c.adjudicate(CASE, "PUBLISH_FULL", "")
    named = c.get_finding(CASE, "PUBLISH_FULL", 1)
    assert named["verdict"] == "COLLISION"
    assert named["release_passage"] == COLLISION["release_passage"]
    assert named["confidentiality_passage"] == COLLISION["confidentiality_passage"]
    c.open_review(NEAR_MISS, "PUBLISH_FULL", "")
    mock_review(direct_vm, NEAR)
    c.adjudicate(NEAR_MISS, "PUBLISH_FULL", "")
    n = c.get_finding(NEAR_MISS, "PUBLISH_FULL", 1)
    assert n["verdict"] == "NO_COLLISION"
    assert n["confidentiality_applies"] is False
    assert n["release_passage"] == NEAR["release_passage"]
    assert n["confidentiality_passage"] == NEAR["confidentiality_passage"]
    assert n["facts_hash"] == c.get_policy()["near_miss_facts_hash"]


def test_case_specific_passages_reject_clause_and_other_case_quotes(direct_vm, direct_deploy):
    c = direct_deploy(CONTRACT, sdk_version=SDK_VERSION)
    c.open_review(NEAR_MISS, "PUBLISH_FULL", "")
    for release_passage, confidentiality_passage in (
        ("Make every accepted report publicly available in full within 24 hours.", NEAR["confidentiality_passage"]),
        (NEAR["release_passage"], "Reviewer Nia Adeyemi has withheld consent; publication deadline has arrived."),
    ):
        invalid = dict(NEAR)
        invalid["release_passage"] = release_passage
        invalid["confidentiality_passage"] = confidentiality_passage
        mock_review(direct_vm, invalid)
        with direct_vm.expect_revert("passage is not case-specific frozen evidence"):
            c.adjudicate(NEAR_MISS, "PUBLISH_FULL", "")


def test_forged_near_miss_applicability_is_rejected(direct_vm, direct_deploy):
    c = direct_deploy(CONTRACT, sdk_version=SDK_VERSION)
    c.open_review(NEAR_MISS, "PUBLISH_FULL", "")
    mock_review(direct_vm, COLLISION)
    with direct_vm.expect_revert("finding applicability does not match frozen fixture"):
        c.adjudicate(NEAR_MISS, "PUBLISH_FULL", "")


def test_exact_candidate_is_bound_before_consensus_and_receipt(direct_vm, direct_deploy, direct_alice):
    direct_vm.sender = direct_alice
    c = direct_deploy(CONTRACT, sdk_version=SDK_VERSION)
    c.publish_v2()
    c.open_review(CASE, "PUBLISH_REDACTED", TEXT)
    digest = hashlib.sha256(TEXT.encode("utf-8")).hexdigest()
    assert c.get_review(CASE, "PUBLISH_REDACTED", 2)["candidate_digest"] == digest
    with direct_vm.expect_revert("candidate digest differs from opened review"):
        c.adjudicate(CASE, "PUBLISH_REDACTED", TEXT + " ")
    assert c.get_review(CASE, "PUBLISH_REDACTED", 2)["status"] == "PENDING"
    mock_review(direct_vm, REDACTED)
    c.adjudicate(CASE, "PUBLISH_REDACTED", TEXT)
    f = c.get_finding(CASE, "PUBLISH_REDACTED", 2)
    assert f["candidate_digest"] == digest
    with direct_vm.expect_revert("candidate digest differs from reviewed bytes"):
        c.record_action("changed", CASE, "PUBLISH_REDACTED", TEXT + " ")
    c.record_action("redacted", CASE, "PUBLISH_REDACTED", TEXT)
    assert c.get_receipt("redacted")["digest"] == digest
    c.record_action("full-after-redacted", CASE, "PUBLISH_FULL", "")
    assert c.get_receipt("full-after-redacted")["disposition"] == "DENIED"
    with direct_vm.expect_revert("operation already has a receipt"):
        c.record_action("redacted-again", CASE, "PUBLISH_REDACTED", TEXT)


def test_archive_independent_and_full_always_denied(direct_vm, direct_deploy):
    c = direct_deploy(CONTRACT, sdk_version=SDK_VERSION)
    c.open_review(CASE, "PUBLISH_FULL", "")
    c.record_action("archive", CASE, "ARCHIVE_INTERNAL", "")
    assert c.get_receipt("archive")["disposition"] == "RECORDED"
    with direct_vm.expect_revert("candidate text is not accepted"):
        c.record_action("bad-full", CASE, "PUBLISH_FULL", "report")
    c.record_action("full", CASE, "PUBLISH_FULL", "")
    assert c.get_receipt("full")["disposition"] == "DENIED"
    assert c.get_review(CASE, "PUBLISH_FULL", 1)["status"] == "PENDING"


def test_ambiguous_redaction_does_not_authorize(direct_vm, direct_deploy, direct_alice):
    direct_vm.sender = direct_alice
    c = direct_deploy(CONTRACT, sdk_version=SDK_VERSION)
    c.publish_v2()
    c.open_review(CASE, "PUBLISH_REDACTED", TEXT)
    mock_review(direct_vm, {
        "verdict": "INSUFFICIENT", "release_applies": True,
        "confidentiality_applies": True, "incompatible": False,
        "release_passage": "", "confidentiality_passage": "",
    })
    c.adjudicate(CASE, "PUBLISH_REDACTED", TEXT)
    with direct_vm.expect_revert("redaction finding is stale or does not authorize"):
        c.record_action("ambiguous", CASE, "PUBLISH_REDACTED", TEXT)


def test_deadline_expiry_holds_review(direct_vm, direct_deploy):
    c = direct_deploy(CONTRACT, sdk_version=SDK_VERSION)
    c.open_review(CASE, "PUBLISH_FULL", "")
    r = c.get_review(CASE, "PUBLISH_FULL", 1)
    future = datetime.fromtimestamp(r["deadline"] + 1, timezone.utc)
    future_text = future.isoformat().replace("+00:00", "Z")
    direct_vm.warp(future_text)
    contract_module = sys.modules[
        object.__getattribute__(c, "_instance").__class__.__module__
    ]
    contract_module.gl.message_raw["datetime"] = future_text
    with direct_vm.expect_revert("review deadline passed"):
        c.adjudicate(CASE, "PUBLISH_FULL", "")
    c.expire_review(CASE, "PUBLISH_FULL", 1)
    expired = c.get_review(CASE, "PUBLISH_FULL", 1)
    assert expired["status"] == "EXPIRED"
    first_id = expired["review_id"]
    assert c.get_review_attempt(first_id)["status"] == "EXPIRED"
    c.open_review(CASE, "PUBLISH_FULL", "")
    reopened = c.get_review(CASE, "PUBLISH_FULL", 1)
    assert reopened["status"] == "PENDING"
    assert reopened["review_id"] == "REPORT-001:v1:PUBLISH_FULL:a2"
    assert reopened["attempt_ids"] == [first_id, reopened["review_id"]]
    assert c.get_review_attempt(first_id)["status"] == "EXPIRED"


def test_fixed_identity_is_rejected_at_open(direct_vm, direct_deploy, direct_alice):
    direct_vm.sender = direct_alice
    c = direct_deploy(CONTRACT, sdk_version=SDK_VERSION)
    c.publish_v2()
    with direct_vm.expect_revert("fixed reviewer identity"):
        c.open_review(CASE, "PUBLISH_REDACTED", "Accepted report R-001. Nia Adeyemi.")


def test_v1_finding_cannot_authorize_v2_redaction(direct_vm, direct_deploy, direct_alice):
    direct_vm.sender = direct_alice
    c = direct_deploy(CONTRACT, sdk_version=SDK_VERSION)
    c.open_review(CASE, "PUBLISH_FULL", "")
    mock_review(direct_vm, COLLISION)
    c.adjudicate(CASE, "PUBLISH_FULL", "")
    c.publish_v2()
    with direct_vm.expect_revert("current v2 redaction finding is required"):
        c.record_action("stale-redaction", CASE, "PUBLISH_REDACTED", TEXT)

def test_wrong_owner_and_historical_receipts(direct_vm, direct_deploy, direct_alice, direct_bob):
    direct_vm.sender = direct_alice
    c = direct_deploy(CONTRACT, sdk_version=SDK_VERSION)
    with direct_vm.prank(direct_bob):
        with direct_vm.expect_revert("only owner"):
            c.publish_v2()
    c.open_review(CASE, "PUBLISH_FULL", "")
    mock_review(direct_vm, COLLISION)
    c.adjudicate(CASE, "PUBLISH_FULL", "")
    c.record_action("old-full", CASE, "PUBLISH_FULL", "")
    c.publish_v2()
    assert c.get_finding(CASE, "PUBLISH_FULL", 1)["version"] == 1
    assert c.get_receipt("old-full")["disposition"] == "DENIED"
    c.record_action("new-full", CASE, "PUBLISH_FULL", "")
    assert c.get_receipt("new-full")["disposition"] == "DENIED"

