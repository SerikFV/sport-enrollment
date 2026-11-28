from datetime import date, time
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Name = Annotated[str, Field(min_length=1, max_length=100)]
Id = Annotated[int, Field(gt=0)]


class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class Credentials(Input):
    email: str = Field(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: Annotated[str, StringConstraints(strip_whitespace=False, min_length=12, max_length=128)]

    @field_validator("email")
    @classmethod
    def normalize(cls, value):
        return value.lower()


class Register(Credentials):
    name: Name


class UserView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str
    role: str


class Token(BaseModel):
    token: str
    user: UserView


class SportData(Input):
    name: Name
    description: str = Field(min_length=1, max_length=1200)


class SportView(SportData):
    model_config = ConfigDict(from_attributes=True)
    id: int


class GroupData(Input):
    sport_id: Id
    coach_id: Id
    name: Name
    capacity: int = Field(gt=0, le=1000)
    active: bool = True


class GroupView(GroupData):
    id: int
    coach: str
    sport: str
    occupied: int
    available: int


class Application(Input):
    group_id: Id


class Decision(Input):
    status: Literal["accepted", "rejected"]
    reason: str = Field(min_length=1, max_length=500)


class EnrollmentView(BaseModel):
    id: int
    group_id: int
    student_id: int
    student: str
    group: str
    sport: str
    status: str
    reason: str | None


class ScheduleData(Input):
    group_id: Id
    weekday: int = Field(ge=1, le=7)
    starts: time
    ends: time
    venue: str = Field(min_length=1, max_length=120)


class ScheduleView(ScheduleData):
    id: int
    coach: str
    group: str
    sport: str


class AttendanceData(Input):
    enrollment_id: Id
    schedule_id: Id
    day: date
    present: bool


class AttendanceView(AttendanceData):
    model_config = ConfigDict(from_attributes=True)
    id: int


class NotificationView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    message: str


class Dashboard(BaseModel):
    groups: int
    occupied: int
    capacity: int
    pending: int


class AttendanceStats(BaseModel):
    present: int
    absent: int
    percentage: float | None
