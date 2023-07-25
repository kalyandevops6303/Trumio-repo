from enum import Enum


class TokenType(str, Enum):
    BEARER = 'bearer'
    RESET_PASSWORD = 'reset_password'
    REFRESH = 'refresh'


class Role(str, Enum):
    SUPER_ADMIN = 'SUPER_ADMIN'
    TALENT = 'TALENT'
    CLIENT = 'CLIENT'


class AccountStatus(str, Enum):
    ACTIVE = 'ACTIVE'
    INACTIVE = 'INACTIVE'


class Gender(str, Enum):
    MALE = 'MALE'
    FEMALE = 'FEMALE'
    OTHER = 'OTHER'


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
    CREATE_PASSWORD = 'CREATE_PASSWORD'
    MOBILE_VERIFICATION = 'MOBILE_VERIFICATION'
    ACCOUNT_DETAILS = 'ACCOUNT_DETAILS'
    PROFILE_DETAILS = 'PROFILE_DETAILS'
    # TODO: Add "PAYMENT_DETAILS"
    COMPLETE = 'COMPLETE'


class CompanyStrength(int, Enum):
    NONE = 0
    UPTO_HUNDRED = 100
    UPTO_FIVE_HUNDRED = 500
    UPTO_THOUSAND = 1000
    MORE_THAN_THOUSAND = 1001


class InvitationStatus(str, Enum):
    REGISTERED = 'REGISTERED'
    UNREGISTERED = 'UNREGISTERED'


class InvitationType(str, Enum):
    PROJECT = 'PROJECT'
    TEAM = 'TEAM'


class AvailabilityEnityType(str, Enum):
    TALENT = 'TALENT'
    CLIENT = 'CLIENT'
    TEAM = 'TEAM'
