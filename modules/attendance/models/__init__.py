from .leave import (
    ApprovalDelegation,
    BalanceMovement,
    LeaveAttachment,
    LeaveBalance,
    LeaveRequest,
)
from .period import AlertSent, AttendancePeriod, Regularization, Timesheet
from .reference import (
    AbsenceType,
    AccrualRule,
    Holiday,
    HolidayCalendar,
    OvertimeRule,
    ScheduleDay,
    ScheduleSlot,
    WorkSchedule,
)
from .time import Anomaly, AttendanceDay, Correction, OvertimeEntry, Punch, ScheduleAssignment

# Fields that are personal, medical or salary related (docs/06 § dictionnaire): masked without the right.
SENSITIVE_FIELDS = {
    "LeaveRequest": ["reason", "attachment_name"],
    "LeaveAttachment": ["name", "file"],
}

__all__ = [
    "AbsenceType", "AccrualRule", "AlertSent", "Anomaly", "ApprovalDelegation", "AttendanceDay",
    "AttendancePeriod", "BalanceMovement", "Correction", "Holiday", "HolidayCalendar", "LeaveAttachment",
    "LeaveBalance", "LeaveRequest", "OvertimeEntry", "OvertimeRule", "Punch", "Regularization",
    "ScheduleAssignment", "ScheduleDay", "ScheduleSlot", "SENSITIVE_FIELDS", "Timesheet", "WorkSchedule",
]
