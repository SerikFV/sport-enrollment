from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe
from typing import Annotated, Literal

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from reporting.api import collect_report, export_report
from reporting.status_report import PLAN

from . import models as m
from . import schemas as s
from .auth_limits import client_identity, limit_attempt, prune_attempts
from .db import database

app = FastAPI(title="Спорт")
Db = Annotated[Session, Depends(database)]
bearer = HTTPBearer(auto_error=False)
passwords = PasswordHasher()
dummy = passwords.hash(token_urlsafe())


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError):
    issues = [{"loc": item["loc"], "type": item["type"], "msg": item["msg"]} for item in error.errors()]
    return JSONResponse(status_code=422, content={"detail": issues})


def now():
    return datetime.now(UTC).replace(tzinfo=None)


def hash_token(token):
    return sha256(token.encode()).hexdigest()


def fail(code, detail):
    raise HTTPException(code, detail)


def get(db, model, key, *, lock=False):
    row = db.get(model, key, with_for_update=lock)
    if row is None:
        fail(404, "Жазба табылмады")
    return row


def commit(db):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        fail(409, "Жазба қайталанады немесе шектеуге қайшы")


def current(db: Db, credential: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    login = db.get(m.Login, hash_token(credential.credentials)) if credential else None
    if login is None or login.expires <= now():
        fail(401, "Жүйеге кіріңіз")
    return get(db, m.User, login.user_id)


Actor = Annotated[m.User, Depends(current)]


def require(user, *roles):
    if user.role not in roles:
        fail(403, "Бұл әрекетке рұқсат жоқ")


def group_view(db, row):
    return s.GroupView(
        id=row.id, name=row.name, sport_id=row.sport_id, coach_id=row.coach_id,
        sport=get(db, m.Sport, row.sport_id).name, coach=get(db, m.User, row.coach_id).name,
        capacity=row.capacity, occupied=row.occupied, available=max(0, row.capacity - row.occupied)
        if row.active else 0, active=row.active,
    )


def enrollment_view(db, row):
    group = get(db, m.Group, row.group_id)
    return s.EnrollmentView(
        id=row.id, student_id=row.student_id, student=get(db, m.User, row.student_id).name,
        group_id=group.id, group=group.name, sport=get(db, m.Sport, row.sport_id).name,
        status=row.status, reason=row.reason,
    )


def schedule_view(db, row):
    group = get(db, m.Group, row.group_id)
    return s.ScheduleView(
        id=row.id, group_id=row.group_id, weekday=row.weekday, starts=row.starts, ends=row.ends,
        venue=row.venue, group=group.name, sport=get(db, m.Sport, group.sport_id).name,
        coach=get(db, m.User, group.coach_id).name,
    )


@app.get("/api/health")
def health(db: Db) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.post("/api/auth/register", status_code=201, response_model=s.UserView)
def register(data: s.Register, db: Db, request: Request):
    current_time = now()
    limit_attempt(db, "registration-peer", client_identity(request), current_time, limit=12)
    db.commit()
    return create_account(db, data, "student")


def create_account(db, data, role):
    user = m.User(email=data.email, name=data.name, username=data.username,
                  password=passwords.hash(data.password), role=role)
    db.add(user)
    commit(db)
    return user


def verify_password(stored, submitted, code, message):
    try:
        passwords.verify(stored, submitted)
    except VerifyMismatchError:
        fail(code, message)


@app.post("/api/auth/login", response_model=s.Token)
def login(data: s.Credentials, db: Db, request: Request):
    current_time = now()
    prune_attempts(db, current_time)
    limit_attempt(db, "login-peer", client_identity(request), current_time, limit=120)
    identifier = data.identifier.lower()
    field = m.User.email if "@" in identifier else m.User.username
    user = db.scalar(select(m.User).where(field == identifier).with_for_update())
    scope, identity = ("account", user.id) if user else ("unknown-account", identifier)
    limit_attempt(db, scope, identity, current_time, limit=8)
    try:
        verify_password(user.password if user else dummy, data.password, 401, "Логин, email немесе құпиясөз қате")
    except HTTPException:
        db.commit()
        raise
    if user is None:
        db.commit()
        fail(401, "Логин, email немесе құпиясөз қате")
    token = token_urlsafe(32)
    db.execute(delete(m.Login).where(m.Login.user_id == user.id, m.Login.expires <= now()))
    db.add(m.Login(digest=hash_token(token), user_id=user.id, expires=now() + timedelta(hours=8)))
    commit(db)
    return s.Token(token=token, user=s.UserView.model_validate(user))


@app.post("/api/auth/logout", status_code=204)
def logout(db: Db, user: Actor, credential: Annotated[HTTPAuthorizationCredentials, Depends(bearer)]):
    db.execute(delete(m.Login).where(m.Login.digest == hash_token(credential.credentials)))
    commit(db)
    return Response(status_code=204)


@app.get("/api/auth/me", response_model=s.UserView)
def me(user: Actor):
    return user


@app.put("/api/auth/me", response_model=s.UserView)
def update_profile(data: s.UpdateProfile, db: Db, user: Actor):
    db.refresh(user, with_for_update=True)
    verify_password(user.password, data.current_password, 400, "Қазіргі құпиясөз қате")
    user.name, user.email, user.username = data.name, data.email, data.username
    commit(db)
    return user


@app.put("/api/auth/me/password", status_code=204)
def change_password(
    data: s.ChangePassword, db: Db, user: Actor,
    credential: Annotated[HTTPAuthorizationCredentials, Depends(bearer)],
):
    db.refresh(user, with_for_update=True)
    verify_password(user.password, data.current_password, 400, "Қазіргі құпиясөз қате")
    user.password = passwords.hash(data.new_password)
    db.execute(delete(m.Login).where(
        m.Login.user_id == user.id, m.Login.digest != hash_token(credential.credentials),
    ))
    commit(db)
    return Response(status_code=204)


@app.get("/api/sports", response_model=list[s.SportView])
def sports(db: Db, user: Actor):
    return db.scalars(select(m.Sport).order_by(m.Sport.name)).all()


@app.post("/api/sports", status_code=201, response_model=s.SportView)
def create_sport(data: s.SportData, db: Db, user: Actor):
    require(user, "admin")
    row = m.Sport(**data.model_dump())
    db.add(row)
    commit(db)
    return row


@app.put("/api/sports/{key}", response_model=s.SportView)
def update_sport(key: int, data: s.SportData, db: Db, user: Actor):
    require(user, "admin")
    row = get(db, m.Sport, key)
    row.name, row.description = data.name, data.description
    commit(db)
    return row


@app.post("/api/coaches", status_code=201, response_model=s.UserView)
def create_coach(data: s.CreateCoach, db: Db, user: Actor):
    require(user, "admin")
    return create_account(db, data, "coach")


@app.get("/api/coaches", response_model=list[s.UserView])
def coaches(db: Db, user: Actor):
    require(user, "admin")
    return db.scalars(select(m.User).where(m.User.role == "coach").order_by(m.User.name)).all()


@app.get("/api/groups", response_model=list[s.GroupView])
def groups(db: Db, user: Actor):
    query = select(m.Group).order_by(m.Group.id)
    if user.role == "coach":
        query = query.where(m.Group.coach_id == user.id)
    elif user.role == "student":
        query = query.where(m.Group.active.is_(True))
    return [group_view(db, row) for row in db.scalars(query)]


def validate_group(db, data):
    get(db, m.Sport, data.sport_id)
    if get(db, m.User, data.coach_id).role != "coach":
        fail(422, "Жаттықтырушыны таңдаңыз")


@app.post("/api/groups", status_code=201, response_model=s.GroupView)
def create_group(data: s.GroupData, db: Db, user: Actor):
    require(user, "admin")
    validate_group(db, data)
    row = m.Group(**data.model_dump())
    db.add(row)
    commit(db)
    return group_view(db, row)


def schedule_lock(db):
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(302011)"))


def conflict(db, row, coach_id, skip=None):
    query = select(m.Schedule.venue, m.Group.coach_id).join(m.Group).where(
        m.Schedule.weekday == row.weekday, m.Schedule.starts < row.ends, m.Schedule.ends > row.starts,
    )
    if skip is not None:
        query = query.where(m.Schedule.id != skip)
    venue = row.venue.casefold()
    if any(other_coach == coach_id or other_venue.casefold() == venue
           for other_venue, other_coach in db.execute(query)):
        fail(409, "Зал немесе жаттықтырушы осы уақытта бос емес")


@app.put("/api/groups/{key}", response_model=s.GroupView)
def update_group(key: int, data: s.GroupData, db: Db, user: Actor):
    require(user, "admin")
    validate_group(db, data)
    schedule_lock(db)
    row = get(db, m.Group, key, lock=True)
    if data.sport_id != row.sport_id or data.capacity < row.occupied:
        fail(409, "Секцияны ауыстыруға немесе сыйымдылықты қатысушылар санынан төмендетуге болмайды")
    if data.coach_id != row.coach_id:
        for session in db.scalars(select(m.Schedule).where(m.Schedule.group_id == key)):
            conflict(db, session, data.coach_id, session.id)
    for field, value in data.model_dump().items():
        setattr(row, field, value)
    commit(db)
    return group_view(db, row)


@app.get("/api/enrollments", response_model=list[s.EnrollmentView])
def enrollments(db: Db, user: Actor):
    query = select(m.Enrollment).join(m.Group).order_by(m.Enrollment.id.desc())
    if user.role == "student":
        query = query.where(m.Enrollment.student_id == user.id)
    elif user.role == "coach":
        query = query.where(m.Group.coach_id == user.id, m.Enrollment.status == "accepted")
    return [enrollment_view(db, row) for row in db.scalars(query)]


@app.post("/api/enrollments", status_code=201, response_model=s.EnrollmentView)
def apply(data: s.Application, db: Db, user: Actor):
    require(user, "student")
    group = get(db, m.Group, data.group_id, lock=True)
    if not group.active or group.occupied == group.capacity:
        db.add(m.Notification(user_id=user.id, message=f"{group.name} тобында бос орын жоқ."))
        commit(db)
        fail(409, "Топта бос орын жоқ")
    row = m.Enrollment(student_id=user.id, group_id=group.id, sport_id=group.sport_id)
    db.add(row)
    commit(db)
    return enrollment_view(db, row)


@app.patch("/api/enrollments/{key}", response_model=s.EnrollmentView)
def decide(key: int, data: s.Decision, db: Db, user: Actor):
    require(user, "admin")
    row = get(db, m.Enrollment, key, lock=True)
    if row.status != "pending":
        fail(409, "Өтініштің шешімі бар")
    group = get(db, m.Group, row.group_id, lock=True)
    if data.status == "accepted":
        if not group.active or group.occupied >= group.capacity:
            fail(409, "Топта бос орын жоқ")
        group.occupied += 1
    row.status, row.reason = data.status, data.reason
    label = "қабылданды, топқа тіркелдіңіз" if row.status == "accepted" else "қабылданбады"
    db.add(m.Notification(user_id=row.student_id, message=f"{group.name}: өтініш {label}. {data.reason}"))
    commit(db)
    return enrollment_view(db, row)


@app.get("/api/schedules", response_model=list[s.ScheduleView])
def schedules(db: Db, user: Actor, mine: bool = False):
    query = select(m.Schedule).join(m.Group).order_by(m.Schedule.weekday, m.Schedule.starts)
    if user.role == "coach":
        query = query.where(m.Group.coach_id == user.id)
    elif user.role == "student":
        if mine:
            query = query.join(m.Enrollment, m.Enrollment.group_id == m.Group.id).where(
                m.Enrollment.student_id == user.id, m.Enrollment.status == "accepted"
            )
        else:
            query = query.where(m.Group.active.is_(True))
    return [schedule_view(db, row) for row in db.scalars(query)]


def validate_schedule(db, data, skip=None):
    if data.starts.tzinfo or data.ends.tzinfo or data.starts >= data.ends:
        fail(422, "Аяқталу уақыты басталу уақытынан кейін болуы керек")
    schedule_lock(db)
    group = get(db, m.Group, data.group_id)
    conflict(db, data, group.coach_id, skip)
    return group


@app.post("/api/schedules", status_code=201, response_model=s.ScheduleView)
def create_schedule(data: s.ScheduleData, db: Db, user: Actor):
    require(user, "admin")
    validate_schedule(db, data)
    row = m.Schedule(**data.model_dump())
    db.add(row)
    commit(db)
    return schedule_view(db, row)


@app.put("/api/schedules/{key}", response_model=s.ScheduleView)
def update_schedule(key: int, data: s.ScheduleData, db: Db, user: Actor):
    require(user, "admin")
    group = validate_schedule(db, data, key)
    row = get(db, m.Schedule, key)
    if row.group_id != data.group_id:
        fail(409, "Кестенің тобын ауыстыруға болмайды")
    if row.weekday != data.weekday and db.scalar(
        select(m.Attendance.id).where(m.Attendance.schedule_id == key).limit(1)
    ):
        fail(409, "Қатысу есебі бар жаттығудың күнін ауыстыруға болмайды")
    for field, value in data.model_dump().items():
        setattr(row, field, value)
    students = db.scalars(select(m.Enrollment.student_id).where(
        m.Enrollment.group_id == group.id, m.Enrollment.status == "accepted"
    ))
    db.add_all([m.Notification(user_id=student, message=f"{group.name} кестесі өзгерді.") for student in students])
    commit(db)
    return schedule_view(db, row)


def attendance_query(user):
    query = select(m.Attendance).join(m.Enrollment).join(m.Group)
    if user.role == "student":
        query = query.where(m.Enrollment.student_id == user.id)
    elif user.role == "coach":
        query = query.where(m.Group.coach_id == user.id)
    return query


@app.get("/api/attendance", response_model=list[s.AttendanceView])
def attendance(db: Db, user: Actor):
    return db.scalars(attendance_query(user).order_by(m.Attendance.day.desc())).all()


@app.get("/api/attendance/stats", response_model=s.AttendanceStats)
def attendance_stats(db: Db, user: Actor):
    require(user, "student")
    entries = db.scalars(attendance_query(user)).all()
    present = sum(row.present for row in entries)
    return s.AttendanceStats(
        present=present, absent=len(entries) - present,
        percentage=round(100 * present / len(entries), 1) if entries else None,
    )


@app.put("/api/attendance", response_model=s.AttendanceView)
def record_attendance(data: s.AttendanceData, db: Db, user: Actor):
    require(user, "coach", "admin")
    schedule_lock(db)
    entry = get(db, m.Enrollment, data.enrollment_id, lock=True)
    group = get(db, m.Group, entry.group_id)
    slot = get(db, m.Schedule, data.schedule_id)
    if user.role == "coach" and group.coach_id != user.id:
        fail(403, "Бұл топ сізге тағайындалмаған")
    if entry.status != "accepted" or slot.group_id != group.id or slot.weekday != data.day.isoweekday():
        fail(422, "Өтініш, топ және жаттығу күні сәйкес болуы керек")
    row = db.scalar(select(m.Attendance).where(
        m.Attendance.enrollment_id == entry.id, m.Attendance.schedule_id == slot.id, m.Attendance.day == data.day,
    ))
    if row is None:
        row = m.Attendance(**data.model_dump())
        db.add(row)
    else:
        row.present = data.present
    commit(db)
    return row


@app.get("/api/notifications", response_model=list[s.NotificationView])
def notifications(db: Db, user: Actor):
    return db.scalars(select(m.Notification).where(m.Notification.user_id == user.id)
                      .order_by(m.Notification.id.desc())).all()


@app.get("/api/admin/dashboard", response_model=s.Dashboard)
def dashboard(db: Db, user: Actor):
    require(user, "admin")
    count, occupied, capacity = db.execute(select(
        func.count(m.Group.id), func.coalesce(func.sum(m.Group.occupied), 0),
        func.coalesce(func.sum(m.Group.capacity), 0),
    )).one()
    pending = db.scalar(select(func.count(m.Enrollment.id)).where(m.Enrollment.status == "pending"))
    return s.Dashboard(groups=count, occupied=occupied, capacity=capacity, pending=pending)


@app.get("/api/admin/project-reports")
def project_report(start: date, end: date, user: Actor, db: Db, response: Response, ai: bool = False):
    require(user, "admin")
    response.headers["Cache-Control"] = "no-store"
    owner = user.id
    db.commit()  # Release the auth transaction before network calls.
    return collect_report(owner, start, end, ai)


@app.get("/api/admin/project-reports/plan")
def project_plan(user: Actor):
    require(user, "admin")
    return PLAN


@app.get("/api/admin/project-reports/{report_id}/{kind}")
def download_project_report(report_id: str, kind: Literal["json", "pdf", "xlsx"], user: Actor, db: Db):
    require(user, "admin")
    owner = user.id
    db.commit()
    return export_report(owner, report_id, kind)
