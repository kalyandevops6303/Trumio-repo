import re
from typing import Any

from pydantic import GetCoreSchemaHandler
from pydantic_core import core_schema

pretty_email_regex = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')


class EmailStr(str):
    @classmethod
    def __get_pydantic_core_schema__(cls, _source: type[Any], _handler: GetCoreSchemaHandler) -> core_schema.CoreSchema:
        return core_schema.no_info_after_validator_function(cls.validate, core_schema.str_schema())

    @classmethod
    def __get_pydantic_json_schema__(cls, core_schema_value: core_schema.CoreSchema, handler: Any) -> dict[str, Any]:
        json_schema = handler(core_schema_value)
        json_schema.update(type='string', format='email', pattern=pretty_email_regex.pattern, examples=['user@example.com'])  # Add example for Swagger docs
        return json_schema

    @classmethod
    def validate(cls, value: Any) -> str:
        if not isinstance(value, str):
            raise TypeError('string required')
        if not pretty_email_regex.fullmatch(value.upper()):
            raise ValueError('invalid email format')
        return value.lower()
