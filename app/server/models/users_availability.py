from typing import Optional

from app.server.models.generic import BaseModel
from app.server.static.enums import Weekdays, Weekends


class WeekDaysAvailability(BaseModel):
    start_time: int = 0
    end_time: int = 0
    days: list[Weekdays] = []


class WeekEndAvailability(BaseModel):
    start_time: int = 0
    end_time: int = 0
    days: list[Weekends] = 0


class UsersAvailabilityCreateRequest(BaseModel):
    timezone: str
    weekdays_avl: WeekDaysAvailability
    weekends_avl: WeekEndAvailability


class UsersAvailabilityUpdate(BaseModel):
    timezone: Optional[str]
    weekdays_avl: Optional[WeekDaysAvailability]
    weekends_avl: Optional[WeekEndAvailability]


class UsersAvailabilityCreateDB(BaseModel):
    user_id: str
    timezone: str
    weekdays_avl: WeekDaysAvailability = WeekDaysAvailability()
    weekends_avl: WeekEndAvailability = WeekEndAvailability()


class UsersAvailabilityUpdateDB(BaseModel):
    timezone: str
    weekdays_avl: Optional[WeekDaysAvailability]
    weekends_avl: Optional[WeekEndAvailability]
