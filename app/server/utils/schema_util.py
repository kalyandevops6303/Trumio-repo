import inspect

from fastapi import Form
from pydantic.fields import ModelField

from app.server.models.generic import BaseModel


def as_form(cls: type[BaseModel]):
    new_parameters = []

    for _field_name, model_field in cls.__fields__.items():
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
        for field in fields:
            _cls.__fields__[field].required = False
        return _cls

    if fields and inspect.isclass(fields[0]) and issubclass(fields[0], BaseModel):
        cls = fields[0]
        fields = cls.__fields__
        return dec(cls)

    return dec
