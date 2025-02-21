import inspect
from typing import Annotated, Optional, Union, get_args, get_origin

from bson import ObjectId as _ObjectId
from fastapi import Form
from pydantic.functional_validators import AfterValidator
from pydantic.v1.fields import ModelField

from app.server.models.generic import BaseModel


def as_form(cls: type[BaseModel]):
    new_parameters = []

    for _field_name, model_field in cls.model_fields.items():
        model_field: ModelField  # type: ignore

        if not model_field.required:
            new_parameters.append(inspect.Parameter(model_field.alias, inspect.Parameter.POSITIONAL_ONLY, default=Form(model_field.default), annotation=model_field.outer_type_))
        else:
            new_parameters.append(inspect.Parameter(model_field.alias, inspect.Parameter.POSITIONAL_ONLY, default=Form(...), annotation=model_field.outer_type_))

    async def as_form_func(**data):
        return cls(**data)

    sig = inspect.signature(as_form_func)
    sig = sig.replace(parameters=new_parameters)
    as_form_func.__signature__ = sig  # type: ignore
    setattr(cls, 'as_form', as_form_func)
    return cls


def optional(*fields):
    """Decorator function used to modify a pydantic model's fields to all be optional."""

    def dec(_cls):
        annotations = _cls.__annotations__
        for field in fields:
            if field in annotations:
                orig_type = annotations[field]
                # If the field's type is not already Optional, update it to Optional.
                if not (get_origin(orig_type) is Union and type(None) in get_args(orig_type)):
                    annotations[field] = Optional[orig_type]
                # Setting the attribute to None makes the field optional.
                setattr(_cls, field, None)
        return _cls

    if fields and inspect.isclass(fields[0]) and issubclass(fields[0], BaseModel):
        cls = fields[0]
        fields = cls.model_fields
        return dec(cls)

    return dec


def check_object_id(value: str) -> str:
    if value and not _ObjectId.is_valid(value):
        raise ValueError('Invalid ObjectId')
    return value


ObjectId = Annotated[str, AfterValidator(check_object_id)]
