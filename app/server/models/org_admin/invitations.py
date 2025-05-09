from typing import Optional

from pydantic import Field

from app.server.models.custom_types import EmailStr
from app.server.models.generic import BaseModel
from app.server.models.invitations import InvitedBy, OrgInvitee
from app.server.static import enums
from app.server.utils.schema_util import ObjectId


class OrganisationAdminInvitationRequest(BaseModel):
    emails_to_invite: list[EmailStr] = Field(..., description='List of emails to invite', examples=[['user1@gmail.com', 'user2@gmail.com']])


class OrganisationAdminInvitationCreateDB(BaseModel):
    user_status: enums.UserStatus = Field(default=enums.UserStatus.UNREGISTERED, description='User status', examples=[enums.UserStatus.UNREGISTERED.value])
    invited_by: InvitedBy = Field(..., description='Invited by', examples=[InvitedBy(entity=enums.Entity.CLIENT, user_id='67dbc45dc5bace9f1a3457c3').model_dump()])
    invitee: OrgInvitee = Field(
        ...,
        description='Invitee',
        examples=[
            OrgInvitee(
                entity=enums.Entity.CLIENT,
                user_id='666666666666666666666666',
                app_role=enums.Role.DEPARTMENT_ADMIN,
                list_of_department_id=['666666666666666666666666', '666666666666666666666666'],
                token='666666666666666666666666',
            ).model_dump()
        ],
    )
    invitation_type: enums.InvitationType = Field(default=enums.FlexternInvitationType.CORPORATE_ADMIN, description='Invitation type', examples=[enums.InvitationType.CORPORATE_ADMIN.value])
    org_slug_id: ObjectId = Field(..., description='Organisation slug id', examples=['67dbc45dc5bace9f1a3457c3'])
    bulk_upload_id: Optional[ObjectId] = Field(None, description='If the invitation is part of a bulk upload, the id of the bulk upload', examples=['67dbc45dc5bace9f1a3457c3'])


class OrganisaationInvitationCheck(BaseModel):
    email: EmailStr = Field(..., description='Email to check for Invitation', examples=['user@gmail.com'])


class EmailRole(BaseModel):
    email: EmailStr = Field(..., description='Email', examples=['user@gmail.com'])
    app_role: enums.Role = Field(
        ..., description='Role of the user', examples=[enums.Role.CORPORATE_ADMIN.value, enums.Role.DEPARTMENT_ADMIN.value, enums.Role.PROJECT_ADVISOR.value, enums.Role.FLEXTERN_TALENT.value]
    )
    list_of_department_id: Optional[list[ObjectId]] = Field(
        None, description='list of department id\'s of the department which the user is a part of', examples=[['67dbc45dc5bace9f1a3457c3', '67dbc45dc5bace9f1a3457c3']]
    )
    first_name: Optional[str] = Field(None, description='First name of the user', examples=['John'])
    last_name: Optional[str] = Field(None, description='Last name of the user', examples=['Doe'])


class OrganisationUserInvitationRequest(BaseModel):
    list_of_email_role: list[EmailRole] = Field(
        ...,
        description='List of emails with roles to invite',
        examples=[
            [
                EmailRole(email='user1@gmail.com', app_role=enums.Role.CORPORATE_ADMIN),
                EmailRole(email='user2@gmail.com', app_role=enums.Role.DEPARTMENT_ADMIN, list_of_department_id=['67dbc45dc5bace9f1a3457c3', '67dbc45dc5bace9f1a3457c3']),
                EmailRole(email='user3@gmail.com', app_role=enums.Role.PROJECT_ADVISOR, list_of_department_id=['67dbc45dc5bace9f1a3457c3', '67dbc45dc5bace9f1a3457c3']),
                EmailRole(email='user4@gmail.com', app_role=enums.Role.FLEXTERN_TALENT, list_of_department_id=['67dbc45dc5bace9f1a3457c3']),
            ]
        ],
    )
    bulk_upload_id: Optional[ObjectId] = Field(None, description='If the invitation is part of a bulk upload, the id of the bulk upload', examples=['67dbc45dc5bace9f1a3457c3'])
