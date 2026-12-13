"""Native calendars with opt-in consent. Availability fails closed on incomplete pages."""

from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from urllib.parse import quote
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, BaseModel, ConfigDict, EmailStr, Field

from .actions import Id, segment
from .gateway import CAL, EDIT, check, operation
from .native_providers import GRAPH, _page_url
from .provider_http import ProviderError, authorized, calendar_granted

GOOGLE = "https://www.googleapis.com/calendar/v3"


class Selection(BaseModel):
    account_id: Id
    calendar_id: Id = "primary"


class Event(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Annotated[str, Field(min_length=1, max_length=500)]
    start: AwareDatetime
    end: AwareDatetime
    location: str | None = None
    description: str | None = None
    attendees: list[EmailStr] | None = Field(None, max_length=100)


def calendar_account(ident, scope=CAL):
    a = check(ident, scope)
    if not calendar_granted(a["kind"], a["config"]):
        raise ProviderError(403, "Connect Google or Microsoft with calendar consent first")
    return a


def base(a, cal):
    if a["kind"] == "gmail":
        if cal in (".", ".."):
            raise ProviderError(400, "Invalid calendar")
        return GOOGLE + "/calendars/" + quote(cal, safe="")
    return GRAPH + ("/calendar" if cal == "primary" else "/calendars/" + segment(cal))


def iso(dt):
    return dt.astimezone(UTC).isoformat().replace("+00:00", "Z")


def graph_time(dt):
    return {"dateTime": iso(dt)[:-1], "timeZone": "UTC"}


def window(start, end):
    if not start < end <= start + timedelta(days=90):
        raise ProviderError(400, "Choose a positive window of up to 90 days")


def page(a, url, params, cursor):
    if a["kind"] == "gmail":
        if cursor:
            params["pageToken"] = cursor
        data = authorized(a, "GET", url, params=params)
        return {"items": data.get("items", []), "next_page_token": data.get("nextPageToken")}
    data = authorized(
        a,
        "GET",
        _page_url(url, cursor),
        params=None if cursor else params,
        headers={"Prefer": 'outlook.timezone="UTC"'},
    )
    return {"items": data["value"], "next_page_token": data.get("@odata.nextLink")}


@operation(CAL)
def list_calendars(account_id: Id, cursor: str | None = None):
    """List calendars for one account. Use primary for its default calendar."""
    a = calendar_account(account_id)
    return page(
        a, GOOGLE + "/users/me/calendarList" if a["kind"] == "gmail" else GRAPH + "/calendars", {}, cursor
    )


@operation(CAL)
def calendar_view(
    account_id: Id,
    start: AwareDatetime,
    end: AwareDatetime,
    calendar_id: Id = "primary",
    cursor: str | None = None,
):
    """List occurrences and exceptions in a bounded time range. Provide timestamps with explicit offsets."""
    a = calendar_account(account_id)
    window(start, end)
    url = base(a, calendar_id)
    if a["kind"] == "gmail":
        return page(
            a,
            url + "/events",
            dict(
                timeMin=iso(start),
                timeMax=iso(end),
                singleEvents="true",
                orderBy="startTime",
                maxResults=100,
            ),
            cursor,
        )
    return page(
        a,
        url + "/calendarView",
        {
            "startDateTime": iso(start),
            "endDateTime": iso(end),
            "$top": 100,
            "$select": "id,subject,start,end,showAs,responseStatus,isCancelled,isAllDay,location,attendees,organizer,type,seriesMasterId",
        },
        cursor,
    )


def busy(a, cal, start, end):
    if a["kind"] == "gmail":
        data = authorized(
            a,
            "POST",
            GOOGLE + "/freeBusy",
            json_body=dict(timeMin=iso(start), timeMax=iso(end), items=[{"id": cal}]),
        )
        item = data["calendars"][cal]
        if item.get("errors"):
            raise ProviderError(409, "Calendar availability unavailable")
        return [(datetime.fromisoformat(e["start"]), datetime.fromisoformat(e["end"])) for e in item["busy"]]

    def instant(value):
        if value["timeZone"] != "UTC":
            raise ProviderError(409, "Expected UTC from Graph")
        return datetime.fromisoformat(value["dateTime"]).replace(tzinfo=UTC)

    intervals = []
    cursor = None
    for _ in range(50):
        data = calendar_view(a["id"], start, end, cal, cursor)
        for event in data["items"]:
            if (
                event.get("isCancelled")
                or event.get("showAs") == "free"
                or event.get("responseStatus", {}).get("response") == "declined"
            ):
                continue
            intervals.append((instant(event["start"]), instant(event["end"])))
        cursor = data["next_page_token"]
        if not cursor:
            return intervals
    raise ProviderError(409, "Availability incomplete. Shorten the window.")


@operation(CAL)
def suggest_times(
    calendars: Annotated[list[Selection], Field(min_length=1, max_length=10)],
    start: AwareDatetime,
    end: AwareDatetime,
    timezone: str,
    duration_minutes: Annotated[int, Field(ge=5, le=720)] = 30,
    work_start: Annotated[int, Field(ge=0, le=23)] = 9,
    work_end: Annotated[int, Field(ge=1, le=24)] = 17,
    weekdays: Annotated[list[Annotated[int, Field(ge=0, le=6)]], Field(min_length=1)] = [0, 1, 2, 3, 4],
):
    """Find up to ten conflict-free options across selected calendars in an IANA zone. Monday is 0. Only selected calendars are checked."""
    window(start, end)
    zone = ZoneInfo(timezone)
    selections = [(calendar_account(c.account_id), c.calendar_id) for c in calendars]
    blocks = sorted([pair for a, cal in selections for pair in busy(a, cal, start, end)])
    step = timedelta(minutes=15)
    current = start.astimezone(UTC).replace(second=0, microsecond=0)
    current += timedelta(minutes=(-current.minute) % 15)
    if current < start:
        current += step
    slots = []
    index = 0
    while (stop := current + timedelta(minutes=duration_minutes)) <= end and len(slots) < 10:
        while index < len(blocks) and blocks[index][1] <= current:
            index += 1
        local = current.astimezone(zone)
        last = (stop - timedelta(microseconds=1)).astimezone(zone)
        if (
            local.weekday() in weekdays
            and local.date() == last.date()
            and local.hour >= work_start
            and last.hour < work_end
            and local.utcoffset() == last.utcoffset()
            and (index == len(blocks) or stop <= blocks[index][0])
        ):
            slots.append(dict(start=local.isoformat(), end=stop.astimezone(zone).isoformat()))
        current += step
    return dict(
        slots=slots,
        busy=[dict(start=iso(x), end=iso(y)) for x, y in blocks],
        timezone=timezone,
        booked=False,
    )


@operation(EDIT)
def save_event(account_id: Id, event: Event, calendar_id: Id = "primary", event_id: Id | None = None):
    """Create or reschedule a timed event. Invitations and changes can notify attendees. An explicit attendee list replaces the list."""
    a = calendar_account(account_id, EDIT)
    if event.start >= event.end:
        raise ProviderError(400, "End must be after start")
    url = base(a, calendar_id) + "/events" + ("/" + segment(event_id) if event_id else "")
    opts = {}
    if a["kind"] == "gmail":
        body = {
            "summary": event.title,
            "start": {"dateTime": iso(event.start)},
            "end": {"dateTime": iso(event.end)},
            "location": event.location,
            "description": event.description,
        }
        opts["params"] = {"sendUpdates": "all"}
        if event.attendees is not None:
            body["attendees"] = [{"email": x} for x in event.attendees]
    else:
        body = {"subject": event.title, "start": graph_time(event.start), "end": graph_time(event.end)}
        if event.location is not None:
            body["location"] = {"displayName": event.location}
        if event.description is not None:
            body["body"] = {"contentType": "text", "content": event.description}
        if event.attendees is not None:
            body["attendees"] = [
                {"emailAddress": {"address": x}, "type": "required"} for x in event.attendees
            ]
    item = authorized(
        a,
        "PATCH" if event_id else "POST",
        url,
        json_body={k: v for k, v in body.items() if v is not None},
        **opts,
    )
    return dict(event_id=item["id"], provider_accepted=True, notifications_verified=False)


@operation(EDIT)
def cancel_event(account_id: Id, event_id: Id, calendar_id: Id = "primary"):
    """Delete an organizer event. Can send cancellations. Verify event or instance ID first."""
    a = calendar_account(account_id, EDIT)
    url = base(a, calendar_id) + "/events/" + segment(event_id)
    item = authorized(a, "GET", url)
    if not (item.get("isOrganizer") or item.get("organizer", {}).get("self")):
        raise ProviderError(409, "Organizer status required. Use RSVP for an invitation.")
    authorized(a, "DELETE", url, params={"sendUpdates": "all"} if a["kind"] == "gmail" else None)
    return dict(provider_accepted=True, notifications_verified=False)


@operation(EDIT)
def respond_invitation(
    account_id: Id,
    event_id: Id,
    response: Literal["accepted", "tentative", "declined"],
    calendar_id: Id = "primary",
):
    """RSVP as the selected account and notify the organizer."""
    a = calendar_account(account_id, EDIT)
    url = base(a, calendar_id) + "/events/" + segment(event_id)
    if a["kind"] == "gmail":
        item = authorized(a, "GET", url)
        me = next((x for x in item.get("attendees", []) if x.get("self") and not x.get("organizer")), None)
        if not me or me["email"].lower() != a["email"].lower():
            raise ProviderError(409, "Attendee identity not confirmed")
        authorized(
            a,
            "PATCH",
            url,
            params={"sendUpdates": "all"},
            json_body={
                "attendeesOmitted": True,
                "attendees": [{"email": me["email"], "responseStatus": response}],
            },
        )
    else:
        action = {"accepted": "accept", "declined": "decline", "tentative": "tentativelyAccept"}[response]
        authorized(a, "POST", url + "/" + action, json_body={"sendResponse": True})
    return dict(response=response, provider_accepted=True, organizer_state_verified=False)
