"""The next council meetings and what is on their agendas, for the front page.

Reads the City's meeting portal (eScribe, pub-calgary.escribemeetings.com):
the calendar for the next few months, and for each upcoming meeting of
Council that has an agenda posted, the agenda's HTML page. Each agenda is
boiled down to its business: the reports, bylaws and motions council will
deal with, grouped by the agenda's own sections, leaving out the procedural
steps (call to order, confirming the agenda and minutes, adjournment).

The City lists a meeting only a few weeks ahead and posts its agenda about a
week before, so the file also says when no meeting or no agenda is posted
yet, and lists the next committee meetings as well.

Writes data/meetings/upcoming.json; scripts/build_meetings.py copies it to
the site. Usage: python collectors/meetings.py
"""

from __future__ import annotations

import datetime as dt
import json
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "meetings" / "upcoming.json"
PORTAL = "https://pub-calgary.escribemeetings.com"
USER_AGENT = "Mozilla/5.0 (compatible; TrackingOurCash-YYC/0.1; +https://github.com/TrackingOurCash/YYC)"
AHEAD_DAYS = 120
COUNCIL = re.compile(r"\bof Council\b", re.I)
# Agenda sections that are procedure, not business.
PROCEDURAL = re.compile(
    r"^(call to order|opening remarks|recognitions?|question period|confirmation of (the )?agenda|"
    r"confirmation of minutes|adjournment|declarations? of interest|in camera|roll call)\b", re.I)
REPORT_NO = re.compile(r",\s*([A-Z]{1,5}\d{4}-\d{3,5})\s*$")


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").replace("\u200b", "")).strip()


def calendar(s: requests.Session, start: dt.date, end: dt.date) -> list[dict]:
    """Meetings between two dates, a month of the calendar at a time."""
    out, day = [], start
    while day <= end:
        stop = min(day + dt.timedelta(days=31), end)
        r = s.post(f"{PORTAL}/MeetingsCalendarView.aspx/GetCalendarMeetings",
                   json={"calendarStartDate": day.isoformat(), "calendarEndDate": stop.isoformat()}, timeout=60)
        r.raise_for_status()
        out += r.json().get("d", [])
        day = stop + dt.timedelta(days=1)
    return out


def start_of(m: dict) -> str:
    """ "2027/01/13 09:30:00" -> "2027-01-13T09:30" (Calgary time)."""
    return m.get("StartDate", "").replace("/", "-").replace(" ", "T")[:16]


def agenda_link(m: dict, fmt: str) -> str:
    for d in m.get("MeetingDocumentLink") or []:
        if d.get("Type") == "Agenda" and d.get("Format", "").lower().lstrip(".") == fmt:
            return PORTAL + d["Url"] if d.get("Url", "").startswith("/") else d.get("Url", "")
    return ""


def is_heading(title: str) -> bool:
    """Section headings are in capitals ("CONSENT AGENDA"); items are not."""
    letters = [c for c in title if c.isalpha()]
    return bool(letters) and sum(c.isupper() for c in letters) / len(letters) > 0.9


def read_agenda(html: str) -> dict:
    """The agenda's business, grouped by its top-level sections."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for item in soup.select("div.AgendaItem"):
        counter = item.select_one(".AgendaItemCounter")
        title = item.select_one(".AgendaItemTitle")
        if not title:
            continue
        rows.append((clean(counter.get_text()) if counter else "", clean(title.get_text(" "))))
    sections: list[dict] = []
    heads: dict[str, str] = {}  # item number -> heading, at every level
    for number, title in rows:
        parts = [p for p in number.rstrip(".").split(".") if p]
        if not parts:
            continue
        if is_heading(title):
            heads[".".join(parts)] = title
            continue
        top = heads.get(parts[0], "")
        path = [heads.get(".".join(parts[:i]), "") for i in range(1, len(parts))]
        if PROCEDURAL.match(top) or any(re.search(r"minutes", h, re.I) for h in path):
            continue
        report = REPORT_NO.search(title)
        entry = {"number": ".".join(parts), "title": REPORT_NO.sub("", title).strip(" ,"),
                 "report": report.group(1) if report else ""}
        if any(re.search(r"confidential", h, re.I) for h in path):
            entry["confidential"] = True
        section = top.capitalize() if top else "Other business"
        if not sections or sections[-1]["name"] != section:
            sections.append({"name": section, "items": []})
        sections[-1]["items"].append(entry)
    return {"items": sum(len(s["items"]) for s in sections), "sections": sections}


def run() -> dict:
    s = requests.Session()
    s.headers["User-Agent"] = USER_AGENT
    today = dt.date.today()
    now = dt.datetime.now().strftime("%Y-%m-%dT%H:%M")
    found = calendar(s, today, today + dt.timedelta(days=AHEAD_DAYS))
    seen, upcoming = set(), []
    for m in sorted(found, key=start_of):
        if m["ID"] in seen or not start_of(m):
            continue
        seen.add(m["ID"])
        # Keep today's meetings all day, so a meeting in progress still shows.
        if start_of(m)[:10] < today.isoformat():
            continue
        upcoming.append(m)

    council, committees = [], []
    for m in upcoming:
        entry = {
            "id": m["ID"], "name": clean(m.get("MeetingName", "")), "start": start_of(m),
            "end": m.get("EndDate", "").replace("/", "-").replace(" ", "T")[:16],
            "location": clean(BeautifulSoup(m.get("Location") or "", "html.parser").get_text(" ")),
            "url": f"{PORTAL}/Meeting.aspx?Id={m['ID']}&lang=English",
            "agenda_url": agenda_link(m, "html"), "agenda_pdf": agenda_link(m, "pdf"),
        }
        if COUNCIL.search(entry["name"]):
            if entry["agenda_url"] and len([c for c in council if c.get("agenda")]) < 3:
                r = s.get(entry["agenda_url"], timeout=60)
                r.raise_for_status()
                entry["agenda"] = read_agenda(r.text)
                time.sleep(1)
            council.append(entry)
        else:
            committees.append(entry)

    data = {
        "checked": now,
        "source": PORTAL,
        "council": council[:6],
        "committees": committees[:8],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    return {"council": [f"{c['start']} {c['name']} ({c['agenda']['items'] if c.get('agenda') else 'no agenda yet'})" for c in council[:6]],
            "committees": len(committees)}


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
