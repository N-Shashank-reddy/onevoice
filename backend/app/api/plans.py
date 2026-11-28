from fastapi import APIRouter

from ..models.schemas import ValidateSelectionRequest
from ..services import dth_recharge as dth

router = APIRouter(prefix="/api/dth", tags=["dth"])


@router.get("/plans")
def plans(region: str = None):
    return {"provider": dth.SUPPORTED_PROVIDER, "plans": dth.public_plans(dth.list_plans(region=region)),
            "notice": "Sample/demo data - not live Sun Direct offers."}


@router.post("/validate-selection")
def validate(req: ValidateSelectionRequest):
    ok, errors, plan, sub = dth.validate_selection(req.provider, req.plan_id, req.subscriber_ref)
    return {"valid": ok, "errors": errors, "plan": plan, "subscriber": sub}
