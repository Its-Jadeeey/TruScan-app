from typing import Optional

from fastapi import APIRouter, Header, HTTPException, Request
from models.schema import ScanRequest, ScanResponse
from service.machineLearning import (
    predict,
    HIGH_RISK_THRESHOLD,
    LOW_RISK_THRESHOLD,
)
from service.sourceCheck import check_source, adjust_tier
from service.scope import detect as detect_scope, supported as supported_categories
from service.rateLimit import enforce

router = APIRouter()

_PRED = {"HIGH": "scam", "MEDIUM": "suspicious", "LOW": "safe"}


# Scans per device / per network address / window (the app also caps input at 5000 characters)
SCAN_LIMIT = 40
SCAN_IP_LIMIT = 200
SCAN_WINDOW = 600


# A plain `def` (not `async def`): FastAPI runs it in a worker thread, so the CPU-bound
# model call does not block every other request.
@router.post("/", response_model=ScanResponse)
def analyze(http: Request, request: ScanRequest, x_device_id: Optional[str] = Header(default=None)):
    enforce(http, x_device_id, "scan", SCAN_LIMIT, SCAN_IP_LIMIT, SCAN_WINDOW,
            "Too many scans. Please wait a few minutes and try again.")
    text = request.text.strip()

    if not text or len(text) < 5:
        raise HTTPException(status_code=400, detail="Text too short to analyze.")

    result = predict(text)

    if result is None:
        raise HTTPException(
            status_code=503,
            detail="ML model not yet trained. Please train and export the model first."
        )

    return build_response(text, request.sender, result)


def build_response(text: str, sender, result: dict) -> ScanResponse:
    """Combine the model result with the verified-source check."""
    scam_probability = result["scam_probability"]
    _, model_level = get_tier(scam_probability)
    model_score = round(scam_probability * 100)

    check = check_source(text, sender)
    scope = detect_scope(text, sender, check)
    if not scope["in_scope"]:
        return out_of_scope_response(check, model_score, model_level, result)
    final_level, adjustment = adjust_tier(model_level, check)
    prediction = _PRED[final_level]
    risk_score = align_score(model_score, final_level)

    indicators = dict(result.get("indicators", {}))
    indicators["source"] = check["indicators"]
    indicators["source_status"] = check["status"]

    return ScanResponse(
        prediction       = prediction,
        confidence       = result["confidence"],
        risk_score       = risk_score,
        risk_level       = final_level,
        scam_type        = result.get("scam_type", "Scam Threat"),
        indicators       = indicators,
        source           = "ml_model",
        explanation      = build_explanation(prediction, risk_score, check),
        model_score      = model_score,
        model_risk_level = model_level,
        explanation_en   = build_explanation_en(prediction, risk_score, check),
        source_check     = check,
        adjustment       = adjustment,
        scope            = {"in_scope": True, "categories": scope["categories"], "limited": scope["limited"]},
    )


def out_of_scope_response(check, model_score, model_level, result) -> ScanResponse:
    """The message matches none of the scam categories TruScan covers: no verdict is given."""
    supported = supported_categories()
    return ScanResponse(
        prediction       = "out_of_scope",
        confidence       = 0,
        risk_score       = 0,
        risk_level       = "UNASSESSED",
        scam_type        = "Outside scope",
        indicators       = {"source": check["indicators"], "source_status": check["status"]},
        source           = "scope_check",
        explanation      = ("Labas sa saklaw ng TruScan ang mensaheng ito, kaya walang resulta. "
                            "Hindi ito nangangahulugang ligtas o delikado. Huwag mag-click ng link o magbigay "
                            "ng personal na impormasyon kung hindi ka sigurado, at iulat ito para mapalawak ang saklaw."),
        model_score      = model_score,
        model_risk_level = model_level,
        explanation_en   = ("This message is outside what TruScan covers, so no result is given. "
                            "That does not mean it is safe or unsafe. If you are unsure, do not click links or share "
                            "personal information, and file a report so TruScan's coverage can grow."),
        source_check     = check,
        adjustment       = "none",
        scope            = {"in_scope": False, "categories": [], "supported": supported},
    )


def align_score(model_score: int, level: str) -> int:
    """Keep the displayed score inside the band of the final risk level."""
    hi, lo = round(HIGH_RISK_THRESHOLD * 100), round(LOW_RISK_THRESHOLD * 100)
    if level == "HIGH":
        return max(model_score, hi)
    if level == "MEDIUM":
        return min(max(model_score, lo), hi - 1)
    return min(model_score, lo - 1)


def get_tier(scam_probability: float):
    """Map the model's scam probability (0-1) to (prediction, risk_level)."""
    if scam_probability >= HIGH_RISK_THRESHOLD:
        return "scam", "HIGH"
    if scam_probability >= LOW_RISK_THRESHOLD:
        return "suspicious", "MEDIUM"
    return "safe", "LOW"


def build_explanation(prediction: str, risk_score: int, check: dict = None) -> str:
    if prediction == "safe":
        text = (
            f"Walang malinaw na scam pattern ang natukoy ({risk_score}% scam risk). "
            f"Ang mensaheng ito ay mukhang lehitimo."
        )
    elif prediction == "suspicious":
        text = (
            f"Hindi tiyak ang resulta ({risk_score}% scam risk). "
            f"Mag-ingat: huwag mag-click ng links o magbahagi ng personal na "
            f"impormasyon hangga't hindi mo na-verify ang nagpadala."
        )
    else:
        text = (
            f"Natukoy na ito ay isang SCAM ({risk_score}% scam risk). "
            f"Huwag tumugon, mag-click ng links, o magbahagi ng personal na impormasyon."
        )
    if check and check.get("caution_fil"):
        text += " " + check["caution_fil"]
    return text


def build_explanation_en(prediction: str, risk_score: int, check: dict = None) -> str:
    if prediction == "safe":
        text = f"No clear scam pattern was found ({risk_score}% scam risk). The message looks legitimate."
    elif prediction == "suspicious":
        text = (f"The result is uncertain ({risk_score}% scam risk). Do not click links or share "
                f"personal information until you have verified the sender.")
    else:
        text = (f"This was identified as a SCAM ({risk_score}% scam risk). Do not reply, click links "
                f"or share personal information.")
    if check and check.get("caution_en"):
        text += " " + check["caution_en"]
    return text