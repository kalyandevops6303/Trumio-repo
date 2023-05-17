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


class OAuthType(str, Enum):
    GOOGLE = 'google'
    FACEBOOK = 'facebook'
    NONE = 'none'
