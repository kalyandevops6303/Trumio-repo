from app.server.models.custom_types import EmailStr
from app.server.models.generic import BaseModel
from app.server.static.enums import FreshdeskTicketPriority, FreshdeskTicketStatus


class FreshDeskTicketCreateRequest(BaseModel):
    email: EmailStr
    type: str
    description: str
    subject: str
    priority: FreshdeskTicketPriority
    status: FreshdeskTicketStatus
