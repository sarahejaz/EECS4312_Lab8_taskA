## Student Name: Sarah Ejaz
## Student ID: 220259834

"""
Task A: Appointment Timeslot Recommender (Stub)

In this lab, you will design and implement an Appointment Slot Recommender using an LLM assistant
as your primary programming collaborator.

You are asked to implement a Python module that recommends available meeting slots within a
defined working window.

The system must:
  • Accept working hours (start and end time).
  • Accept a list of existing busy intervals.
  • Accept a required meeting duration.
  • Accept an optional buffer time between meetings.
  • Optionally restrict suggestions to a candidate time window.
  • Return chronologically ordered appointment slots that satisfy all constraints.

The system must ensure that:
  • Suggested slots fall within working hours.
  • Suggested slots do not overlap busy intervals.
  • Buffer time is respected when evaluating availability.
  • Output ordering is deterministic under identical inputs.

The module must preserve the following invariants:
  • Returned slots must be at least as long as the required duration.
  • No returned slot may violate buffer constraints.
  • The returned list must reflect the current system state.

The system must correctly handle non-trivial scenarios such as:
  • Adjacent busy intervals.
  • Very small gaps between meetings.
  • Buffers eliminating otherwise valid availability.
  • Overlapping or unsorted busy intervals.
  • A meeting duration longer than any available gap.
  • No availability within the working window.

Output:
  The output consists of the next N valid appointment suggestions in chronological order.
  Behavior must be deterministic under ties (if any).

See the lab handout for full requirements.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta, time
from typing import List, Optional, Tuple

# ---------------- Helper Functions ----------------

# Helper function to convert time to minutes since midnight
def time_to_minutes(t: time) -> int:
    return t.hour * 60 + t.minute

# Helper function to convert minutes since midnight to time
def minutes_to_time(minutes: int) -> time:
    hours = minutes // 60
    minutes = minutes % 60
    return time(hours, minutes)

# ---------------- Data Models ----------------

@dataclass(frozen=True)
class TimeWindow:
    """
    A daily time window.
    Assumption (unless stated otherwise in handout): non-wrapping window where start < end.
    """
    start: time
    end: time


@dataclass(frozen=True)
class BusyInterval:
    """
    A busy interval on the given day.
    Invariant: start < end
    """
    start: time
    end: time


@dataclass(frozen=True)
class Slot:
    """
    A recommended appointment slot.

    start_time is a time-of-day within the working window.
    Deterministic ordering: sort by start_time ascending.
    """
    start_time: time
    end_time: time


class InfeasibleSchedule(Exception):
    """Raised when no valid slots can be produced (if required by handout)."""
    pass




# ---------------- Core Function ----------------

def suggest_slots(
    day: date,
    working_hours: TimeWindow,
    busy_intervals: List[BusyInterval],
    duration: timedelta,
    n: int,
    buffer: timedelta = timedelta(0),
    candidate_window: Optional[TimeWindow] = None
) -> List[Slot]:
    """
    Suggest up to the next n valid appointment slots (start times) for the given day.

    Args:
        day: the calendar day for which to suggest slots.
        working_hours: the allowed working window for meetings (start < end).
        busy_intervals: list of busy time intervals (may be overlapping / unsorted).
        duration: required meeting length (must be > 0).
        n: maximum number of slot suggestions to return (n >= 0).
        buffer: optional buffer time required between meetings (buffer >= 0).
        candidate_window: optional extra restriction on suggestions (must lie within this window too).

    Returns:
        A list of Slot objects, sorted by start_time ascending, deterministic under identical inputs.
        If no suitable time slots are available, return an empty list.

    Notes:
        - Suggested slots must fall within working_hours (and candidate_window if provided).
        - Suggested slots must not overlap busy_intervals, considering buffer time.
        - You are free to choose internal representation; inputs use time-of-day.
        - See lab handout for required slot granularity (e.g., 5-min/15-min steps), if any.
    """

    ##################################################################
    # TODO: Implement as per lab handout requirements and constraints.
    ##################################################################

    # -------------------------
    # Normalize inputs
    # -------------------------
    if isinstance(day, str):
        day = datetime.strptime(day, "%Y-%m-%d").date()

    if isinstance(duration, int):
        duration = timedelta(minutes=duration)

    if isinstance(buffer, int):
        buffer = timedelta(minutes=buffer)

    # -------------------------
    # C10: Input validation
    # -------------------------
    if duration <= timedelta(0):
        raise ValueError("Meeting duration must be greater than 0.")

    if buffer < timedelta(0):
        raise ValueError("Buffer time cannot be negative.")

    if n < 0:
        raise ValueError("n must be >= 0.")

    if working_hours.start >= working_hours.end:
        raise ValueError("Working hours must have start < end.")

    if candidate_window and candidate_window.start >= candidate_window.end:
        raise ValueError("Candidate window must have start < end.")

    # -------------------------
    # Helper
    # -------------------------
    def to_dt(t):
        if isinstance(t, str):
            t = datetime.strptime(t, "%H:%M").time()
        return datetime.combine(day, t)

    # -------------------------
    # Step 1: Working window
    # -------------------------
    work_start = to_dt(working_hours.start)
    work_end = to_dt(working_hours.end)

    if candidate_window:
        cand_start = to_dt(candidate_window.start)
        cand_end = to_dt(candidate_window.end)

        work_start = max(work_start, cand_start)
        work_end = min(work_end, cand_end)

        if work_start >= work_end:
            return []

    # -------------------------
    # Step 2: Normalize busy intervals
    # Apply buffer BOTH sides (FIX)
    # -------------------------
    normalized = []
    for b in busy_intervals:
        if b.start >= b.end:
            continue

        start = to_dt(b.start) - buffer
        end = to_dt(b.end) + buffer

        if end <= work_start or start >= work_end:
            continue

        start = max(start, work_start)
        end = min(end, work_end)

        normalized.append((start, end))

    # -------------------------
    # Step 3: Merge intervals
    # -------------------------
    normalized.sort(key=lambda x: (x[0], x[1]))

    merged = []
    for interval in normalized:
        if not merged:
            merged.append(interval)
        else:
            prev_start, prev_end = merged[-1]
            curr_start, curr_end = interval

            if curr_start <= prev_end:
                merged[-1] = (prev_start, max(prev_end, curr_end))
            else:
                merged.append(interval)

    # -------------------------
    # Step 4: Free intervals
    # -------------------------
    free_intervals = []
    cursor = work_start

    for start, end in merged:
        if cursor < start:
            free_intervals.append((cursor, start))
        cursor = max(cursor, end)

    if cursor < work_end:
        free_intervals.append((cursor, work_end))

    # -------------------------
    # Step 5: Generate slots
    # -------------------------
    slots = []
    step = timedelta(minutes=1)

    for free_start, free_end in free_intervals:
        current = free_start

        while current + duration <= free_end:
            slot = Slot(
                start_time=current.time(),
                end_time=(current + duration).time()
            )
            slots.append(slot)

            if len(slots) >= n:
                return slots

            current += step

    return slots

    raise NotImplementedError("suggest_slots has not been implemented yet")



# Example usage:
working_hours = TimeWindow(start=time(9, 0), end=time(17, 0))  # 9:00 AM to 5:00 PM
busy_intervals = [BusyInterval(start=time(10, 0), end=time(11, 0)), 
                  BusyInterval(start=time(13, 0), end=time(14, 0))]  # 10:00-11:00, 13:00-14:00
duration = 30  # 30-minute meeting
buffer = 10  # 10 minutes buffer between meetings
candidate_window = TimeWindow(start=time(8, 0), end=time(18, 0))  # Optional extra window (8:00 AM to 6:00 PM)

# Suggest slots
suggested_slots = suggest_slots("2026-04-20", working_hours, busy_intervals, duration, n=5, buffer=buffer, candidate_window=candidate_window)
for slot in suggested_slots:
    print(slot)