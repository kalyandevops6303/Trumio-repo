from typing import Optional

from pydantic import Field

from app.server.models.generic import BaseModel
from app.server.static.enums import AvailabilityEnityType, Weekdays, Weekends


class WeekDaysAvailability(BaseModel):
    start_time: int
    end_time: int
    days: list[Weekdays] = Field(..., min_items=1)


class WeekEndAvailability(BaseModel):
    start_time: int
    end_time: int
    days: list[Weekends] = Field(..., min_items=1)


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
    entity: AvailabilityEnityType = AvailabilityEnityType.TALENT
    timezone: str
    weekdays_avl: WeekDaysAvailability = {}
    weekends_avl: WeekEndAvailability = {}


class UsersAvailabilityUpdateDB(BaseModel):
    timezone: str
    weekdays_avl: Optional[WeekDaysAvailability] = {}
    weekends_avl: Optional[WeekEndAvailability] = {}
