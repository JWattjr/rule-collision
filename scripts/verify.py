"""Read-only local proof manifest verification; no chain calls or writes."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "proof" / "manifest.json"
SOURCE = ROOT / "contracts" / "rule_collision.py"
ADDRESS_RE = re.compile(r"0x[0-9a-fA-F]{40}")


def fail(message):
    print(message)
    return 1


def main():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    actual = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    if actual != manifest.get("source_sha256"):
        return fail(f"SOURCE_HASH_MISMATCH expected={manifest.get('source_sha256')} actual={actual}")

    evidence = manifest.get("evidence", [])
    deployments = manifest.get("deployments", [])
    for deployment in deployments:
        address = deployment.get("contract_address", "")
        network = deployment.get("network", "")
        if not ADDRESS_RE.fullmatch(address):
            return fail(f"INVALID_CONTRACT_ADDRESS role={deployment.get('role')}")
        if network != "studionet":
            return fail("UNSUPPORTED_OR_MISSING_NETWORK")
        expected_url = f"https://explorer-studio.genlayer.com/address/{address}"
        if deployment.get("explorer_url", "").lower() != expected_url.lower():
            return fail(f"INVALID_DIRECT_EXPLORER_URL address={address}")
        matches = [
            item for item in evidence
            if item.get("type") == "GenLayer Explorer Contract"
            and item.get("network") == network
            and item.get("contract_address", "").lower() == address.lower()
            and item.get("url", "").lower() == expected_url.lower()
        ]
        if len(matches) != 1:
            return fail(f"EXPECTED_ONE_EXPLORER_EVIDENCE_FOR_EACH_DEPLOYMENT address={address}")

    if manifest.get("status") == "deployed":
        active = manifest.get("contract_address", "")
        if not ADDRESS_RE.fullmatch(active):
            return fail("INVALID_ACTIVE_CONTRACT_ADDRESS")
        if not any(
            d.get("contract_address", "").lower() == active.lower()
            and d.get("source_sha256") == actual
            and d.get("role") == "active"
            for d in deployments
        ):
            return fail("ACTIVE_DEPLOYMENT_DOES_NOT_MATCH_CURRENT_SOURCE")
    elif manifest.get("contract_address"):
        return fail("NONDEPLOYED_REVISION_MUST_NOT_CLAIM_AN_ACTIVE_ADDRESS")

    print(f"source_sha256={actual}")
    print(f"deployment_status={manifest.get('status')}")
    print(f"network={manifest.get('network') or 'unset'}")
    print(f"active_contract_address={manifest.get('contract_address') or 'pending'}")
    print(f"verified_deployments={len(deployments)}")
    print("read_only=true")
    return 0


if __name__ == "__main__":
    sys.exit(main())

