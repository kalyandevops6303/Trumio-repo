from enum import Enum

from fastapi import HTTPException, status

from app.server.static import localization


class BlockedAccount(int, Enum):
    ACCOUNT_BLOCKED_DURATION_MS = 30 * 60 * 1000  # 1 hour in milliseconds


class TokenType(str, Enum):
    BEARER = 'bearer'
    RESET_PASSWORD = 'reset_password'
    REFRESH = 'refresh'
    SIGN_UP = 'sign_up'
    FORGOT_PASSWORD = 'forgot_password'


class Role(str, Enum):
    SUPER_ADMIN = 'SUPER_ADMIN'
    TALENT = 'TALENT'
    CLIENT = 'CLIENT'
    ADMIN = 'ADMIN'
    FLEXTERN_CLIENT_DELEGATE = 'FLEXTERN_CLIENT_DELEGATE'
    CORPORATE_ADMIN = 'CORPORATE_ADMIN'
    FLEXTERN_CLIENT = 'FLEXTERN_CLIENT'
    DEPARTMENT_ADMIN = 'DEPARTMENT_ADMIN'
    PROJECT_ADVISOR = 'PROJECT_ADVISOR'
    FLEXTERN_TALENT = 'FLEXTERN_TALENT'
    PROJECT_DELEGATE = 'PROJECT_DELEGATE'
    DEPARTMENT_DELEGATE = 'DEPARTMENT_DELEGATE'


class AccountStatus(str, Enum):
    ACTIVE = 'ACTIVE'
    INACTIVE = 'INACTIVE'
    RESTRICTED = 'RESTRICTED'
    SIGN_UP = 'SIGN_UP'
    BLOCKED = 'BLOCKED'


class Gender(str, Enum):
    MALE = 'MALE'
    FEMALE = 'FEMALE'
    OTHER = 'OTHER'
    NON_BINARY = 'NON_BINARY'


class Weekdays(str, Enum):
    MONDAY = 'MONDAY'
    TUESDAY = 'TUESDAY'
    WEDNESDAY = 'WEDNESDAY'
    THURSDAY = 'THURSDAY'
    FRIDAY = 'FRIDAY'


class Weekends(str, Enum):
    SATURDAY = 'SATURDAY'
    SUNDAY = 'SUNDAY'


class OAuthType(str, Enum):
    GOOGLE = 'google'
    NONE = 'none'


class Checkpoint(str, Enum):
    MOBILE_VERIFICATION = 'MOBILE_VERIFICATION'
    CREATE_PASSWORD = 'CREATE_PASSWORD'
    ACCOUNT_DETAILS = 'ACCOUNT_DETAILS'
    PROFILE_DETAILS = 'PROFILE_DETAILS'
    COMPLETE = 'COMPLETE'


class CompanyStrength(int, Enum):
    NONE = 0
    UPTO_HUNDRED = 100
    UPTO_FIVE_HUNDRED = 500
    UPTO_THOUSAND = 1000
    MORE_THAN_THOUSAND = 1001


class UserStatus(str, Enum):
    REGISTERED = 'REGISTERED'
    UNREGISTERED = 'UNREGISTERED'


class InvitationType(str, Enum):
    PROJECT = 'PROJECT'
    TEAM = 'TEAM'
    PROJECT_TEAM = 'PROJECT_TEAM'
    CORPORATE_ADMIN = 'CORPORATE_ADMIN'
    DEPARTMENT_ADMIN = 'DEPARTMENT_ADMIN'
    PROJECT_ADVISOR = 'PROJECT_ADVISOR'
    FLEXTERN_TALENT = 'FLEXTERN_TALENT'


class InvitationStatus(str, Enum):
    PENDING = 'PENDING'
    ACCEPTED = 'ACCEPTED'
    DECLINED = 'DECLINED'


class ProfileType(str, Enum):
    SUPER_ADMIN = 'SUPER_ADMIN'
    TALENT = 'TALENT'
    CLIENT = 'CLIENT'
    TEAM = 'TEAM'


class Entity(str, Enum):
    TALENT = 'TALENT'
    CLIENT = 'CLIENT'
    TEAM = 'TEAM'
    CLUB = 'CLUB'
    SUPER_ADMIN = 'SUPER_ADMIN'
    CORPORATE_ADMIN = 'CORPORATE_ADMIN'
    DEPARTMENT_ADMIN = 'DEPARTMENT_ADMIN'


class TeamMemberStatusChange(str, Enum):
    PENDING = [InvitationStatus.ACCEPTED, InvitationStatus.DECLINED]
    ACCEPTED = None
    DECLINED = None

    @classmethod
    def get_allowed_changes(cls, current_status: str) -> list[str]:
        try:
            current_status_enum = cls[current_status.upper()]
            return current_status_enum.value
        except KeyError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_INVALID_STATUS) from exc


class NotificationPriority(str, Enum):
    PRIORITY_1 = 'PRIORITY_1'
    PRIORITY_2 = 'PRIORITY_2'
    PRIORITY_3 = 'PRIORITY_3'
    PRIORITY_4 = 'PRIORITY_4'


class AvailabilityEnityType(str, Enum):
    TALENT = 'TALENT'
    CLIENT = 'CLIENT'
    TEAM = 'TEAM'


class NotificationStatus(str, Enum):
    READ = 'READ'
    UNREAD = 'UNREAD'


class NotificationType(str, Enum):
    TEAM_INVITATION = 'TEAM_INVITATION'
    PROJECT_INVITATION = 'PROJECT_INVITATION'
    # add more


class DocumentTypes(str, Enum):
    CONTRACT = 'CONTRACT'
    NDA = 'NDA'


class DocumentStatus(str, Enum):
    ACTIVE = 'ACTIVE'
    EXPIRED = 'EXPIRED'
    SIGNED = 'SIGNED'
    TERMINATED = 'TERMINATED'


class RequestType(str, Enum):
    INVITATION = 'INVITATION'
    JOIN = 'JOIN'


class RequestStatus(str, Enum):
    READ_ONLY = 'READ_ONLY'
    PENDING = 'PENDING'
    ACCEPTED = 'ACCEPTED'
    REJECTED = 'REJECTED'
    INACTIVE = 'INACTIVE'


class RequestAction(str, Enum):
    ACCEPT = 'ACCEPT'
    REJECT = 'REJECT'


class TeamJoinRequestStatus(str, Enum):
    PENDING = 'PENDING'
    ACCEPTED = 'ACCEPTED'
    REJECTED = 'REJECTED'


class BidStatus(str, Enum):
    DRAFT = 'DRAFT'
    NEW = 'NEW'
    ACTIVE = 'ACTIVE'
    REVIEWED = 'REVIEWED'
    ACCEPTED = 'ACCEPTED'
    DECLINED = 'DECLINED'
    REJECTED = 'REJECTED'
    DELETED = 'DELETED'


class RewardType(str, Enum):
    REFERRAL = 'REFERRAL'


class ReferralStatus(str, Enum):
    INVITED = 'INVITED'
    ACTIVE = 'ACTIVE'
    EXPIRED = 'EXPIRED'
    INACTIVE = 'INACTIVE'


class FavoriteTypes(str, Enum):
    TALENT = 'TALENT'
    CLIENT = 'CLIENT'
    TEAM = 'TEAM'
    PROJECT = 'PROJECT'


class UserReportReason(str, Enum):
    SPAM = 'SPAM'
    ABUSE = 'ABUSE'
    INAPPROPRIATE_BEHAVIOUR = 'INAPPROPRIATE_BEHAVIOUR'
    OTHER = 'OTHER'


class TeamType(str, Enum):
    TEAM = 'TEAM'
    CLUB = 'CLUB'


class TeamMemberType(str, Enum):
    MEMBER = 'MEMBER'
    ADMIN = 'ADMIN'


class TeamCreationStatus(str, Enum):
    DRAFT = 'DRAFT'
    SAVED = 'SAVED'


class ClubStatus(str, Enum):
    IN_REVIEW = 'IN_REVIEW'
    ACCEPTED = 'ACCEPTED'
    DECLINED = 'DECLINED'


class ReferralInvitationType(str, Enum):
    ORGANIC = 'ORGANIC'
    PROJECT = 'PROJECT'
    TEAM = 'TEAM'
    PROJECT_TEAM = 'PROJECT_TEAM'


class PaymentProfileStatus(str, Enum):
    ACTIVE = 'ACTIVE'
    INACTIVE = 'INACTIVE'


class ProjectLevel1Status(str, Enum):
    DRAFT = 'DRAFT'
    OPEN = 'OPEN'
    IN_REVIEW = 'IN_REVIEW'
    ACTIVE = 'ACTIVE'
    ON_GOING = 'ON_GOING'
    ONGOING = 'ONGOING'
    CLOSED = 'CLOSED'
    TERMINATED = 'TERMINATED'
    COMPLETED = 'COMPLETED'
    WITHDRAWN = 'WITHDRAWN'
    UPCOMING = 'UPCOMING'
    BLOCKED = 'BLOCKED'
    # @note Not stored in the DB. Calculated runtime.
    LISTING_EXPIRED = 'LISTING_EXPIRED'
    TO_BE_LISTED = 'TO_BE_LISTED'
    DISPUTED = 'DISPUTED'


class TriggerType(str, Enum):
    AUTOMATED = 'AUTOMATED'
    MANUAL = 'MANUAL'


class Entities(str, Enum):
    TALENT = 'TALENT'
    CLIENT = 'CLIENT'
    SYSTEM = 'SYSTEM'
    ADMIN = 'ADMIN'
    OUTSIDER = 'OUTSIDER'
    CORPORATE_ADMIN = 'CORPORATE_ADMIN'
    DEPARTMENT_ADMIN = 'DEPARTMENT_ADMIN'


class NotificationFilter(int, Enum):
    PRIORITY_1 = 1
    PRIORITY_2 = 2
    PRIORITY_3 = 3
    PRIORITY_4 = 4


class FileScanningStatus(str, Enum):
    CLEAN = 'CLEAN'
    THREAT = 'THREAT'
    SCANNING = 'SCANNING'
    UNKNOWN = 'UNKNOWN'


class Event(str, Enum):
    SIGN_UP = 'SIGN_UP'
    PROJECT_LISTING = 'PROJECT_LISTING'
    BIDS_SUBMISSION = 'BIDS_SUBMISSION'
    INITIAL_PAYMENT_MADE = 'INITIAL_PAYMENT_MADE'
    FINAL_PAYMENT_MADE = 'FINAL_PAYMENT_MADE'


class SupportRequestType(str, Enum):
    EMAIL = 'EMAIL'
    FRESHDESK = 'FRESHDESK'


class ApprovalType(str, Enum):
    APPROVED = 'APPROVED'
    IN_PROCESS = 'IN_PROCESS'
    DENIED = 'DENIED'


class DropdownConfigTypes(str, Enum):
    SUPPORT_ISSUE_TYPE = 'SUPPORT_ISSUE_TYPE'
    SUPPORT_ISSUE_TYPE_FLEXTERNSHIP = 'SUPPORT_ISSUE_TYPE_FLEXTERNSHIP'


class SecondaryStatusSection(str, Enum):
    BIDS = 'BIDS'
    SIGN = 'SIGN'
    PAYMENT = 'PAYMENT'
    DISPUTE = 'DISPUTE'
    MILESTONE = 'MILESTONE'


class DelegateInvitationStatus(str, Enum):
    INVITED = 'INVITED'
    ACCEPTED = 'ACCEPTED'
    EXPIRED = 'EXPIRED'


class SecondaryStatus(str, Enum):
    BID_SUBMITTED = 'BID_SUBMITTED'
    BID_IN_REVIEW = 'BID_IN_REVIEW'
    BID_ACCEPTED = 'BID_ACCEPTED'
    BID_CHANGE_REQUEST = 'BID_CHANGE_REQUEST'
    SIGN_CONTRACT = 'SIGN_CONTRACT'
    SIGN_NDA = 'SIGN_NDA'
    PAYMENT_PENDING = 'PAYMENT_PENDING'
    COMPLETED = 'COMPLETED'


class ReportedEntityTypes(str, Enum):
    PROJECT = 'PROJECT'
    TALENT = 'TALENT'
    CLIENT = 'CLIENT'
    TEAM = 'TEAM'


class BidAction(str, Enum):
    BID_SUBMITTED = 'BID_SUBMITTED'
    BID_UPDATED = 'BID_UPDATED'
    BID_REVIEWED = 'BID_REVIEWED'
    BID_ACCEPTED = 'BID_ACCEPTED'
    BID_REJECTED = 'BID_REJECTED'
    BID_CHANGE_REQUEST = 'BID_CHANGE_REQUEST'
    BID_CHANGE_ACCEPTED = 'BID_CHANGE_ACCEPTED'
    BID_CHANGE_REJECTED = 'BID_CHANGE_REJECTED'


class SupportIssueTypesChoices(str, Enum):
    MISSING_TOOL = 'missing_tool'
    MISSING_SKILL = 'missing_skill'
    MISSING_ASSESSMENT = 'missing_assessment'
    MISSING_INSTITUTE = 'missing_institute'
    PAYMENTS = 'payments'
    CLUB_WEBSITE_NOT_AUTHORIZED = 'club_website_not_authorized'
    CLUB_UNIVERSITY_NOT_APPROVED = 'club_no_university_approval'
    REPORT = 'report'
    OTHERS = 'others'


class DelegateInvitationType(str, Enum):
    FULL_ACCESS = 'FULL_ACCESS'
    PAYMENT_DELEGATE = 'PAYMENT_DELEGATE'
    LEGAL_DELEGATE = 'LEGAL_DELEGATE'


class FlexternInvitationType(str, Enum):
    FLEXTERN_TALENT = 'FLEXTERN_TALENT'
    FLEXTERN_CLIENT = 'FLEXTERN_CLIENT'
    FLEXTERN_CLIENT_DELEGATE = 'FLEXTERN_CLIENT_DELEGATE'
    FLEXTERN_PROJECT = 'FLEXTERN_PROJECT'
    CORPORATE_ADMIN = 'CORPORATE_ADMIN'
    DEPARTMENT_ADMIN = 'DEPARTMENT_ADMIN'


class PermissionType(str, Enum):
    # TODO: Remove UI2 permission type once the response format is fixed
    API = 'API'
    UI = 'UI'
    UI2 = 'UI2'


class MilestoneStatus(str, Enum):
    CREATED = 'CREATED'
    DRAFT = 'DRAFT'
    ON_GOING = 'ON_GOING'
    YET_TO_START = 'YET_TO_START'
    IN_PROGRESS = 'IN_PROGRESS'
    IN_REVIEW = 'IN_REVIEW'
    COMPLETED = 'COMPLETED'
    TERMINATED = 'TERMINATED'
    DELETED = 'DELETED'
    ON_HOLD = 'ON_HOLD'
    SUBMITTED = 'SUBMITTED'


class FeedbackType(str, Enum):
    MANAGER_TO_PEER = 'MANAGER_TO_PEER'
    PEER_TO_PEER = 'PEER_TO_PEER'
    SELF = 'SELF'
    MANAGER_TO_TEAM = 'MANAGER_TO_TEAM'


class FeedbackStatus(str, Enum):
    COMPLETED = 'COMPLETED'
    PENDING = 'PENDING'


class DefaultSocialLinks(str, Enum):
    LINKEDIN = 'linkedin'
    GITHUB = 'github'


class EmailOtpType(str, Enum):
    FORGOT_PASSWORD = 'FORGOT_PASSWORD'
    SIGN_UP = 'SIGN_UP'


class FreshdeskTicketPriority(int, Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4


class FreshdeskTicketStatus(int, Enum):
    OPEN = 2
    PENDING = 3
    RESOLVED = 4
    CLOSED = 5


class DocumentType(str, Enum):
    TERMS_AND_CONDITIONS = 'TERMS_AND_CONDITIONS'
    PRIVACY_POLICY = 'PRIVACY_POLICY'


class DocumentStage(str, Enum):
    ONBOARDING = 'ONBOARDING'


class OrganizationUnitType(str, Enum):
    DEPARTMENT = 'department'
    COHORT = 'cohort'
    ORGANISATION = 'organisation'
    PROJECT = 'flextern_projects'


class OrganizationUnitStatus(str, Enum):
    ACTIVE = 'ACTIVE'
    INACTIVE = 'INACTIVE'


class OrganizationUnitStatusFilter(str, Enum):
    ACTIVE = 'ACTIVE'
    INACTIVE = 'INACTIVE'
    ALL = 'ALL'


class OrganizationUnitHistoryStatus(str, Enum):
    ASSIGNED = 'ASSIGNED'
    UNASSIGNED = 'UNASSIGNED'


class OrganisationUserRole(str, Enum):
    CORPORATE_ADMIN = 'CORPORATE_ADMIN'
    DEPARTMENT_ADMIN = 'DEPARTMENT_ADMIN'
    PROJECT_ADVISOR = 'PROJECT_ADVISOR'
    CORPORATE_USER = 'CORPORATE_USER'
    FLEXTERN_TALENT = 'FLEXTERN_TALENT'


class CohortStatus(str, Enum):
    ACTIVE = 'ACTIVE'
    COMPLETED = 'COMPLETED'
    INACTIVE = 'INACTIVE'


class TalentStatus(str, Enum):
    INVITED = 'INVITED'
    INVITE_EXPIRED = 'INVITE_EXPIRED'
    ASSIGNED_TO_DEPARTMENT = 'ASSIGNED_TO_DEPARTMENT'
    ASSIGNED_TO_COHORT = 'ASSIGNED_TO_COHORT'
    ASSIGNED_TO_PROJECT = 'ASSIGNED_TO_PROJECT'
    ONGOING_PROJECT = 'ONGOING_PROJECT'
    PROJECT_COMPLETED = 'PROJECT_COMPLETED'
    DEACTIVATED = 'DEACTIVATED'
    UNASSIGNED = 'UNASSIGNED'


class UserListStatus(str, Enum):
    EXPIRED = 'EXPIRED'
    INVITATION_SENT = 'INVITATION_SENT'
