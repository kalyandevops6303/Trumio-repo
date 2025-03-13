from typing import Optional

from pydantic import Field

from app.server.models.generic import BaseModel
from app.server.static.enums import AvailabilityEnityType, Weekdays, Weekends
from app.server.utils.schema_util import ObjectId


class WeekDaysAvailability(BaseModel):
    start_time: int
    end_time: int
    days: list[Weekdays] = Field(..., min_length=1)


class WeekEndAvailability(BaseModel):
    start_time: int
    end_time: int
    days: list[Weekends] = Field(..., min_length=1)


class UsersAvailabilityCreateRequest(BaseModel):
    timezone: str
    weekdays_avl: Optional[WeekDaysAvailability] = []
    weekends_avl: Optional[WeekEndAvailability] = []


class UsersAvailabilityUpdate(BaseModel):
    timezone: Optional[str] = None
    weekdays_avl: Optional[WeekDaysAvailability] = []
    weekends_avl: Optional[WeekEndAvailability] = []


class UsersAvailabilityCreateDB(BaseModel):
    user_id: ObjectId
    entity: AvailabilityEnityType = AvailabilityEnityType.TALENT
    timezone: str
    weekdays_avl: Optional[WeekDaysAvailability] = []
    weekends_avl: Optional[WeekEndAvailability] = []


class UsersAvailabilityUpdateDB(BaseModel):
    timezone: str
    weekdays_avl: Optional[WeekDaysAvailability] = []
    weekends_avl: Optional[WeekEndAvailability] = []


class FlexternsAvailabilityUpdate(BaseModel):
    timezone: str


class FlexternsAvailabilityCreateDB(BaseModel):
    user_id: ObjectId
    entity: AvailabilityEnityType = AvailabilityEnityType.TALENT
    timezone: str


class FlexternsAvailabilityUpdateDB(BaseModel):
    timezone: str
