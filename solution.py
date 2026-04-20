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
    duration: int  # duration in minutes
    end_time: time = None  # default value will be set in __post_init__

    def __post_init__(self):
        # Calculate end_time after the Slot instance is created
        start_minutes = time_to_minutes(self.start_time)
        end_minutes = start_minutes + self.duration
        object.__setattr__(self, 'end_time', minutes_to_time(end_minutes))

    def __repr__(self):
        return f"Slot({self.start_time}, {self.end_time})"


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

    # Convert working hours and busy intervals to minutes
    working_start = time_to_minutes(working_hours.start)
    working_end = time_to_minutes(working_hours.end)
    busy_intervals_minutes = [
        (time_to_minutes(interval.start), time_to_minutes(interval.end))
        for interval in busy_intervals
    ]
    
    # If candidate window is provided, convert it to minutes
    candidate_start = time_to_minutes(candidate_window.start) if candidate_window else working_start
    candidate_end = time_to_minutes(candidate_window.end) if candidate_window else working_end
    
    # Helper function to check if a time range overlaps with busy intervals
    def overlaps_with_busy(start_time, end_time, busy_intervals, buffer):
        for busy_start, busy_end in busy_intervals:
            # Check if the slot (including buffer) overlaps with any busy interval
            if not (end_time + buffer <= busy_start or start_time >= busy_end + buffer):
                return True
        return False
    
    # Helper function to check if the time range lies within the allowed working hours and candidate window
    def is_within_allowed_window(start_time, end_time, working_hours, candidate_window):
        candidate_start = time_to_minutes(candidate_window.start) if candidate_window else working_hours[0]
        candidate_end = time_to_minutes(candidate_window.end) if candidate_window else working_hours[1]

        if start_time < working_hours[0] or end_time > working_hours[1]:
            return False
        if candidate_window:
            if start_time < candidate_start or end_time > candidate_end:
                return False
        return True
    
    # Generate the list of potential slots
    slots = []
    current_time = candidate_start
    
    # Loop over time slots, adding duration and buffer as necessary
    while current_time + duration <= candidate_end:
        end_time = current_time + duration
        
        # Check if the slot is within working hours and doesn't overlap busy intervals
        if is_within_allowed_window(current_time, end_time, (working_start, working_end), candidate_window) and not overlaps_with_busy(current_time, end_time, busy_intervals_minutes, buffer):
            start_time_obj = minutes_to_time(current_time)  # Convert current_time to time object
            slots.append(Slot(start_time_obj, duration))
        
        # Increment current_time by duration + buffer, but avoid slots within busy intervals
        current_time += duration  # Move time by the meeting duration
        current_time += buffer  # Apply buffer after each slot

        # Check if the next slot still overlaps with busy intervals
        if overlaps_with_busy(current_time, current_time + duration, busy_intervals_minutes, buffer):
            # Skip the current time until we find a valid slot that does not overlap
            continue
    
    # Sort slots by start_time (this should naturally be in order as we're incrementing minute-by-minute)
    slots.sort(key=lambda slot: slot.start_time)
    
    # If 'n' is provided, limit the number of suggested slots
    if n > 0:
        slots = slots[:n]
    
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