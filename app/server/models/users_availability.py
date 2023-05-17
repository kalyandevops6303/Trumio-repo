from typing import Optional

from app.server.models.generic import BaseModel
from app.server.static.enums import Weekdays, Weekends


class WeekdaysAvailability(BaseModel):
    start_time: str
    end_time: str
    days: list[Weekdays]


class WeekendsAvailability(BaseModel):
    start_time: str
    end_time: str
    days: list[Weekends]


class UsersAvailabilityCreateRequest(BaseModel):
    timezone: str
    weekdays_avl: WeekdaysAvailability
    weekends_avl: WeekendsAvailability


class UsersAvailabilityUpdateRequest(BaseModel):
    timezone: Optional[str]
    weekdays_avl: Optional[WeekdaysAvailability]
    weekends_avl: Optional[WeekendsAvailability]


class UsersAvailabilityCreateDB(BaseModel):
    user_id: str
    timezone: str
    weekdays_avl: WeekdaysAvailability
    weekends_avl: WeekendsAvailability


class UsersAvailabilityUpdateDB(BaseModel):
    timezone: Optional[str]
    weekdays_avl: Optional[WeekdaysAvailability]
    weekends_avl: Optional[WeekendsAvailability]
