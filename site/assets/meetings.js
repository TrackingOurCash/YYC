// Front page: the next meeting of Council and a summary of its agenda, from
// data/meetings.json (collectors/meetings.py reads the City's meeting portal
// twice a day). Meetings that have already happened are skipped here too, so
// the notice stays right even if a day's update is late.
(() => {
  const box = document.getElementById("council-next");
  if (!box || !window.YYC) return;
  const { el } = YYC;
  const CALENDAR = "https://www.calgary.ca/council/meetings/council-calendars.html";
  const PER_SECTION = 5;

  // Today's date in Calgary, whatever the reader's own time zone.
  const today = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Edmonton", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date());
  const dayOf = (iso) => iso.slice(0, 10);
  const asDate = (iso) => new Date(dayOf(iso) + "T12:00");
  const addDays = (d, n) => { const x = new Date(d + "T12:00"); x.setDate(x.getDate() + n); return x.toISOString().slice(0, 10); };
  const longDay = (iso) => asDate(iso).toLocaleDateString("en-CA", { weekday: "long", month: "long", day: "numeric" });
  const shortDay = (iso) => asDate(iso).toLocaleDateString("en-CA", { weekday: "short", month: "short", day: "numeric" });
  const clock = (iso) => {
    let [h, m] = iso.slice(11, 16).split(":").map(Number);
    const half = h < 12 ? "a.m." : "p.m.";
    h = h % 12 || 12;
    return `${h}${m ? ":" + String(m).padStart(2, "0") : ""} ${half}`;
  };
  const when = (iso) => {
    const d = dayOf(iso);
    const name = d === today ? "Today" : d === addDays(today, 1) ? "Tomorrow" : longDay(iso);
    return iso.length > 10 ? `${name}, ${clock(iso)}` : name;
  };
  const titleCase = (s) => (s === s.toUpperCase() ? s.toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase()) : s);
  const link = (href, text) => el("a", { href, rel: "noopener" }, text);
  const set = (id, ...nodes) => document.getElementById(id).replaceChildren(...nodes);

  function links(m) {
    const out = [];
    if (m && m.agenda_url) out.push(link(m.agenda_url, "Full agenda on the City's meeting portal →"));
    if (m && m.agenda_pdf) out.push(link(m.agenda_pdf, "Agenda as a PDF"));
    if (m && !m.agenda_url) out.push(link(m.url, "This meeting on the City's portal →"));
    out.push(link(CALENDAR, "The City's council and committee calendar"));
    set("cn-links", ...out);
  }

  function soonList(meetings) {
    const ul = el("ul", { className: "cn-soon" });
    for (const m of meetings) {
      const li = el("li");
      li.append(el("b", {}, shortDay(m.start) + ": "));
      li.append(m.agenda_url ? link(m.agenda_url, m.name) : document.createTextNode(m.name));
      if (m.agenda_url) li.append(document.createTextNode(" (agenda posted)"));
      ul.append(li);
    }
    return ul;
  }

  function agenda(m) {
    const a = m.agenda;
    const lede = el("p", { className: "cn-lede" });
    if (!a.items) {
      lede.textContent = "The agenda is posted but lists no reports yet, only the usual procedural steps.";
      return [el("span", { className: "kicker" }, "On the agenda"), lede];
    }
    const open = a.sections.flatMap((s) => s.items).filter((i) => !i.confidential).length;
    lede.textContent = `${a.items} ${a.items === 1 ? "item" : "items"} of business` +
      (open < a.items ? `, ${a.items - open} of them in closed session` : "") +
      ". The headings are the agenda's own.";
    const wrap = el("div", { className: "cn-sections" });
    for (const s of a.sections) {
      const sec = el("section", { className: "cn-section" });
      sec.append(el("h3", {}, s.name));
      const ul = el("ul");
      for (const i of s.items.slice(0, PER_SECTION)) {
        const li = el("li", {}, i.title);
        if (i.confidential) li.append(el("span", { className: "cn-conf" }, " (closed session)"));
        ul.append(li);
      }
      if (s.items.length > PER_SECTION) ul.append(el("li", { className: "more" }, `and ${s.items.length - PER_SECTION} more`));
      sec.append(ul);
      wrap.append(sec);
    }
    return [el("span", { className: "kicker" }, "On the agenda"), lede, wrap];
  }

  fetch("data/meetings.json", { cache: "no-cache" })
    .then((r) => r.json())
    .then((d) => {
      const upcoming = (list) => (list || []).filter((m) => dayOf(m.start) >= today);
      const council = upcoming(d.council);
      const committees = upcoming(d.committees);
      const next = council[0];
      if (!next) {
        set("cn-date", document.createTextNode("Not on the City's calendar yet"));
        set("cn-meta", document.createTextNode("The City adds council meetings to its portal a few weeks ahead. This note updates twice a day."));
        links(null);
        const parts = [el("span", { className: "kicker" }, "Coming up at City Hall")];
        if (committees.length) parts.push(el("p", { className: "cn-lede" }, "Committee meetings on the calendar, where reports are debated before they go to council:"), soonList(committees.slice(0, 5)));
        else parts.push(el("p", { className: "cn-lede" }, "No meetings are on the City's portal yet."));
        set("cn-agenda", ...parts);
        return;
      }
      const lastDay = next.end && dayOf(next.end) > dayOf(next.start) && dayOf(next.end) <= addDays(dayOf(next.start), 14) ? dayOf(next.end) : "";
      set("cn-date", document.createTextNode(when(next.start) + (lastDay ? `, running to ${longDay(lastDay)} if needed` : "")));
      set("cn-meta", document.createTextNode([next.name, next.location && titleCase(next.location)].filter(Boolean).join(" · ")));
      links(next);
      if (next.agenda) {
        set("cn-agenda", ...agenda(next));
      } else {
        const before = committees.filter((m) => m.start < next.start).slice(0, 4);
        const parts = [el("span", { className: "kicker" }, "On the agenda"),
          el("p", { className: "cn-lede" }, "The City hasn't posted this meeting's agenda yet. It usually appears about a week ahead, and this note will summarize it then.")];
        if (before.length) parts.push(el("p", { className: "cn-lede" }, "Committees meeting before then, where most reports start:"), soonList(before));
        set("cn-agenda", ...parts);
      }
    })
    .catch(() => {
      set("cn-date", document.createTextNode("The meeting calendar could not be loaded."));
      links(null);
    });
})();
