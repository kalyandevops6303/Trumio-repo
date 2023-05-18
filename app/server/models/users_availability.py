from typing import Optional, Union

from app.server.models.generic import BaseModel
from app.server.static.enums import Weekdays, Weekends


class DaysAvailability(BaseModel):
    start_time: str
    end_time: str
    days: Union[list[Weekdays], list[Weekends]]


class UsersAvailabilityCreateRequest(BaseModel):
    timezone: str
    weekdays_avl: DaysAvailability
    weekends_avl: DaysAvailability


class UsersAvailabilityUpdateRequest(BaseModel):
    timezone: Optional[str]
    weekdays_avl: Optional[DaysAvailability]
    weekends_avl: Optional[DaysAvailability]


class UsersAvailabilityCreateDB(BaseModel):
    user_id: str
    timezone: str
    weekdays_avl: DaysAvailability
    weekends_avl: DaysAvailability


class UsersAvailabilityUpdateDB(BaseModel):
    timezone: Optional[str]
    weekdays_avl: Optional[DaysAvailability]
    weekends_avl: Optional[DaysAvailability]
