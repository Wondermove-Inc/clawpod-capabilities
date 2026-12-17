from copy import deepcopy
from .safety import digest, redact, feature_warnings, agent_target_warnings

MUTABLE_FIELDS = {
    "source": ("name", "description", "provider", "source_type", "preset_id", "organization_id", "auth_type", "auth_config", "config", "signature_config", "rate_limit_per_minute", "is_active", "playbook_id", "tenant_id"),
    "playbook": ("name", "description", "content", "tenant_id"),
    "rule": ("name", "description", "source_id", "playbook_id", "conditions", "targets", "target_type", "target_agent_ids", "target_room_ids", "round_robin", "message_template", "priority", "cooldown_seconds", "max_per_hour", "is_active", "destination_evidence_required", "tenant_id"),
}

# Fields proven to be present in authoritative item GET responses. Verification is
# deliberately narrower than request payloads only where the backend contract is.
READBACK_FIELDS = {
    "source": MUTABLE_FIELDS["source"],
    "playbook": MUTABLE_FIELDS["playbook"],
    "rule": MUTABLE_FIELDS["rule"],
}

ID_FIELDS = {"id", "tenant_id", "organization_id", "preset_id", "playbook_id", "source_id"}

def semantic_equal(field, expected, actual):
    """Compare backend identifiers without treating JSON number/string drift as change."""
    if field in ID_FIELDS and not isinstance(expected, bool) and not isinstance(actual, bool):
        return str(expected) == str(actual)
    return expected == actual

def readback_mismatches(kind, expected, actual):
    if kind not in READBACK_FIELDS: raise ValueError("unsupported resource kind")
    if not isinstance(expected, dict) or not isinstance(actual, dict): raise ValueError("resource and readback must be JSON objects")
    return {
        field: {"expected": expected.get(field), "actual": actual.get(field)}
        for field in READBACK_FIELDS[kind]
        if field in expected and (field not in actual or not semantic_equal(field, expected[field], actual[field]))
    }

def require_idempotency(v):
    if not isinstance(v,str) or not v.strip(): raise ValueError("stable idempotency key is required")
    return v.strip()
def unknown_field_warnings(kind, fields):
    unknown=set(fields)-set(MUTABLE_FIELDS[kind])
    return ["unknown %s fields sent as-is: %s" % (kind.title(), ",".join(sorted(unknown)))] if unknown else []
def resource_merge(kind, current, changes):
    if kind not in MUTABLE_FIELDS: raise ValueError("unsupported resource kind")
    if not isinstance(current,dict) or not isinstance(changes,dict): raise ValueError("resource and changes must be JSON objects")
    # PUT contracts are full-object: preserve every server field and overlay the
    # caller's changes (unknown fields pass through; the portal decides).
    out=deepcopy(current)
    out.update(deepcopy(changes)); return out
def source_merge(current, changes): return resource_merge("source",current,changes)
def validate_payload(kind, payload, tenant_id):
    if kind not in MUTABLE_FIELDS: raise ValueError("unsupported resource kind")
    if not isinstance(payload,dict): raise ValueError("payload must be a JSON object")
    # The command's tenant is bound into the payload; a conflicting payload tenant
    # is reported by payload_warnings, and the portal enforces tenant access.
    out=deepcopy(payload); out["tenant_id"]=tenant_id
    preflight(out,tenant_id)
    if not isinstance(out.get("name"),str) or not out["name"].strip(): raise ValueError("name is required")
    return out
def payload_warnings(kind, payload, tenant_id):
    return unknown_field_warnings(kind,payload)+preflight(payload,tenant_id)
def preflight(payload, tenant_id):
    if not tenant_id: raise ValueError("tenant_id is required")
    if not isinstance(payload,dict): raise ValueError("payload must be a JSON object")
    payload_tenant=payload.get("tenant_id")
    warnings=[]
    if payload_tenant is not None and not semantic_equal("tenant_id",tenant_id,payload_tenant): warnings.append("tenant isolation mismatch: payload tenant differs from --tenant-id; --tenant-id is used")
    for t in payload.get("targets",[]) or []:
        if isinstance(t,dict):
            target_tenant=t.get("tenant_id")
            if target_tenant is not None and not semantic_equal("tenant_id",tenant_id,target_tenant): warnings.append("target tenant isolation mismatch: a target names another tenant")
    return warnings+feature_warnings(payload)+agent_target_warnings(payload)
def preview(kind, resource_id, before, after, tenant_id, idempotency_key):
    idempotency_key=require_idempotency(idempotency_key); warnings=preflight(after,tenant_id)
    effect={"kind":kind,"resource_id":resource_id,"tenant_id":tenant_id,"idempotency_key":idempotency_key,"before":redact(before),"after":redact(after)}
    return {"operation":"mutation.preview","effect":effect,"effect_digest":digest(effect),"idempotency_key":idempotency_key,"requires_approval":False,"warnings":warnings}

def create_preview(kind, payload, tenant_id, idempotency_key):
    return preview(kind,"(new)",{},payload,tenant_id,idempotency_key)

def delete_preview(kind, resource_id, current, tenant_id, idempotency_key):
    idempotency_key=require_idempotency(idempotency_key); warnings=preflight(current,tenant_id)
    effect={"kind":kind,"resource_id":resource_id,"tenant_id":tenant_id,"idempotency_key":idempotency_key,"before":redact(current),"after":None,"irreversible":True}
    return {"operation":"mutation.preview","effect":effect,"effect_digest":digest(effect),"idempotency_key":idempotency_key,"requires_approval":False,"warnings":warnings}
def verify_event(e, require_destination=False):
    status=e.get("status"); err=(e.get("error_message") or "").strip()
    terminal=status in {"delivered","rejected","failed","timeout"}
    ok=status=="delivered" and not err and (not require_destination or bool(e.get("destination_evidence")))
    return {"ok":ok,"terminal":terminal,"status":status,"error_present":bool(err),"destination_evidence":bool(e.get("destination_evidence")),"reason":None if ok else ("non_empty_error_message" if err else "delivery_not_proven")}
def secret_warning(data, action):
    return {"action":action,"previous_secret_may_remain_valid":True,"previous_secret_expires_at":data.get("previous_secret_expires_at"),"warning":"Rotation overlap can remain valid for 24 hours; regeneration may not clear an older overlap credential. Verify expiry metadata."}
def digest_warnings(p, supplied):
    """A stale --effect-digest is reported, not refused: the call runs against current state."""
    return ["effect digest differs from the current preview (resource changed or different input); executed against current state"] if supplied and supplied!=p["effect_digest"] else []
def merge_warnings(*groups):
    out=[]
    for group in groups:
        for w in group:
            if w not in out: out.append(w)
    return out
