from typing import Any, Dict, List, Optional
from datetime import datetime, timezone
from schemas.lead import Lead, LeadStatus
from db.storage import SQLiteStorage
from config.settings import settings

_storage = SQLiteStorage(settings.db_file)
COLLECTION = "leads"


def _email_domain(email: str) -> str:
    return email.split("@")[-1].lower().strip() if "@" in email else ""


def save_lead(
    company_name: str,
    email: str,
    notes: Optional[str] = None,
    outreach_email: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Save a new lead to the CRM.
    Returns existing lead (with _duplicate=True) if same email domain already saved.
    """
    domain = _email_domain(email)
    if domain:
        existing = _storage.find_first(COLLECTION, "email", domain)
        if existing:
            return {**existing, "_duplicate": True}

    lead = Lead(
        company_name=company_name,
        email=email,
        notes=notes,
        outreach_email=outreach_email,
    )
    data = lead.model_dump(mode="json")
    _storage.append(COLLECTION, data)
    return data


def update_lead_status(lead_id: str, new_status: str) -> Dict[str, Any]:
    """Update the status of an existing lead."""
    try:
        status = LeadStatus(new_status)
    except ValueError:
        valid = [s.value for s in LeadStatus]
        return {"success": False, "error": f"Invalid status. Must be one of: {valid}"}

    try:
        _storage.update_by_id(
            COLLECTION,
            lead_id,
            {"status": status.value, "updated_at": str(datetime.now(timezone.utc))},
        )
        return {"success": True, "lead_id": lead_id, "new_status": status.value}
    except KeyError as e:
        return {"success": False, "error": str(e)}


def get_leads(status: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retrieve all leads, optionally filtered by status."""
    if status is not None:
        try:
            LeadStatus(status)
        except ValueError:
            return []
    leads = _storage.read(COLLECTION)
    if status:
        leads = [lead for lead in leads if lead.get("status") == status]
    return leads
