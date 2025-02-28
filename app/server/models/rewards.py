from typing import Optional

from app.server.models.generic import BaseModel
from app.server.static import enums
from app.server.utils.schema_util import ObjectId


class ReferralFrom(BaseModel):
    user_id: ObjectId = ''
    # This field is default for the person who was referred.
    user_type: enums.Role = enums.Role.TALENT


class ReferralTo(ReferralFrom):
    email: str
    joined_date: int = 0


class CreateReferralInvitationDB(BaseModel):
    referral_from: ReferralFrom
    referral_to: ReferralTo
    invitation_type: enums.ReferralInvitationType = enums.ReferralInvitationType.ORGANIC
    redirect_url: Optional[str] = None


class CreateReferralConversionDB(BaseModel):
    referral_from: ReferralFrom
    referral_to: ReferralTo
    status: enums.ReferralStatus = enums.ReferralStatus.ACTIVE
    # Min Validity of the referral would be for 180 days and if
    # the amount is still zero after the min validity has passed,
    # the referral would become EXPIRED.
    min_validity: int
    # Max Validity of the referral would be for 2 years
    max_validity: int
    amount: float = 0.0
    invitation_type: enums.ReferralInvitationType = enums.ReferralInvitationType.ORGANIC
