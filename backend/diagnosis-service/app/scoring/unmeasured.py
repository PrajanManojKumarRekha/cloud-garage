"""The result of a diagnosis that nothing benchmarked: no numbers, no winner, and it says so."""

from app.scoring.decision import VARIANT_ORDER
from app.spec import LockedSpec

NOT_MEASURED = ("These variants were not measured: nothing could benchmark them, so there are no numbers and no "
                "winner. The recommendations' expected gains are the model's estimates, and the variants show how "
                "the fixes would be tested together.")


def not_measured_result(locked: LockedSpec) -> dict:
    """A contract-valid DiagnosisResult with source "none" and every variant notMeasured."""
    return {
        "specHash": locked.spec_hash,
        "source": "none",
        "workloadKind": "synthetic",
        "runsPerVariant": locked.spec["runs"],
        "variants": [{"variantId": variant, "disposition": "notMeasured", "runCount": 0} for variant in VARIANT_ORDER],
        "decision": {"result": "notMeasured", "variantIds": []},
        "explanation": NOT_MEASURED,
    }
