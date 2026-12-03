"""KYC Verification Assistant - laptop version from the data science team.

POST /verify  reads a KYC document (plain text from OCR), extracts fields, checks them
              and returns a verification summary with a confidence score.
GET  /health  simple health check.

SYNTHETIC DATA ONLY. Never send real customer documents to this service.

Known gaps (your job in the capstone):
  - logs are print() statements, with no structure and no correlation ID
  - only runs on a laptop: no container best practice, no pipeline, no Kubernetes manifests
"""
import os
import re
from datetime import date, datetime

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from app.screening import screen_watchlist

APP_VERSION = os.getenv("APP_VERSION", "dev")
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.85"))
API_KEY = os.getenv("API_KEY", "")  # if set, callers must send it in the x-api-key header

app = FastAPI(title="KYC Verification Assistant", version=APP_VERSION)


class VerifyRequest(BaseModel):
    document_type: str = Field(pattern="^(passport|national_id|driving_licence)$")
    document_text: str = Field(min_length=10, max_length=5000)


ID_PATTERNS = {
    "passport": r"\b[A-Z][0-9]{7}\b",
    "national_id": r"\b[0-9]{4}-[0-9]{4}-[0-9]{4}\b",
    "driving_licence": r"\b[A-Z]{2}[0-9]{6}\b",
}


def extract_fields(doc_type: str, text: str) -> dict:
    def find(pattern):
        m = re.search(pattern, text, re.IGNORECASE)
        return m.group(1).strip() if m else None

    id_match = re.search(ID_PATTERNS[doc_type], text)
    return {
        "name": find(r"name\s*[:=]\s*([A-Za-z .'-]{2,60})"),
        "date_of_birth": find(r"(?:dob|date of birth)\s*[:=]\s*(\d{4}-\d{2}-\d{2})"),
        "expiry_date": find(r"(?:expiry|expires)\s*[:=]\s*(\d{4}-\d{2}-\d{2})"),
        "document_number": id_match.group(0) if id_match else None,
    }


def _parse(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date() if value else None
    except ValueError:
        return None


def score(fields: dict, watchlist_hit: bool) -> tuple[float, list[str]]:
    """Weighted checks. Returns confidence (0-1) and the list of failed checks."""
    weights, failed, today = [], [], date.today()

    def check(name, weight, ok):
        weights.append(weight if ok else 0)
        if not ok:
            failed.append(name)

    dob = _parse(fields["date_of_birth"])
    expiry = _parse(fields["expiry_date"])
    check("name_present", 0.2, bool(fields["name"]))
    check("document_number_valid", 0.3, bool(fields["document_number"]))
    check("adult", 0.2, bool(dob) and (today - dob).days >= 18 * 365)
    check("not_expired", 0.3, bool(expiry) and expiry > today)
    if watchlist_hit:
        failed.append("watchlist_hit")
        return 0.0, failed
    return round(sum(weights), 2), failed


@app.get("/health")
def health():
    return {"status": "ok", "version": APP_VERSION}


@app.post("/verify")
def verify(body: VerifyRequest, x_api_key: str = Header(default="")):
    if API_KEY and x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="invalid api key")
    print("verify called", body.document_type)
    fields = extract_fields(body.document_type, body.document_text)
    screening = screen_watchlist(fields["name"])
    confidence, failed = score(fields, screening["hit"])
    # The service never rejects a customer by itself: low confidence goes to a human reviewer.
    decision = "verified" if confidence >= CONFIDENCE_THRESHOLD else "needs_human_review"
    print("decision", decision, confidence)
    return {
        "document_type": body.document_type,
        "fields_found": {k: v is not None for k, v in fields.items()},
        "confidence": confidence,
        "decision": decision,
        "failed_checks": failed,
        "screening_source": screening["source"],
        "summary": f"{len(failed)} check(s) failed; decision: {decision}",
        "version": APP_VERSION,
    }
