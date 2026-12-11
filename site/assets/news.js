// "Watching City Hall" panel (a full panel, or one column on the front page): dedicated City Hall news sources, each with a
// link preview. LiveWire Calgary and The Sprawl show their latest stories with
// pictures (data/news.json, refreshed daily by collectors/news.py). The X
// accounts use X's own timeline embed; if X shows nothing (it sometimes
// doesn't for visitors who aren't signed in), a plain link card stays.
(() => {
  const box = document.getElementById("city-hall-news");
  if (!box) return;
  const { el, dayName } = YYC;
  const perSource = +box.dataset.items || 4; // headlines shown per source
  const SOURCES = [
    { key: "livewire", name: "LiveWire Calgary", url: "https://livewirecalgary.com/", about: "Independent Calgary news site with daily City Hall coverage." },
    { key: "sprawl", name: "The Sprawl and Sprawlcast", url: "https://www.sprawlcalgary.com/sprawlcast", about: "Calgary's in-depth municipal journalism and podcast, including a council vote tracker." },
    { x: "AdamMacVicar", name: "Adam MacVicar", url: "https://x.com/AdamMacVicar", about: "Global News Calgary City Hall reporter." },
    { x: "KybrdWrrr", name: "@KybrdWrrr", url: "https://x.com/KybrdWrrr", about: "Posts on Calgary City Hall and council." },
    { x: "PlainSightyyc", name: "@PlainSightyyc", url: "https://x.com/PlainSightyyc", about: "Watches Calgary City Hall." },
  ];
  const open = (a) => Object.assign(a, { target: "_blank", rel: "noopener" });
  const dark = () => {
    const t = document.documentElement.getAttribute("data-theme");
    return t ? t === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  };

  function picture(src, cls) {
    const img = el("img", { className: cls, src, alt: "", loading: "lazy", referrerPolicy: "no-referrer" });
    img.addEventListener("error", () => img.remove());
    return img;
  }

  function newsCard(src, items) {
    const c = el("div", { className: "news-src" });
    const h = el("h3");
    h.append(open(el("a", { href: src.url }, src.name)));
    c.append(h, el("p", { className: "sub" }, src.about));
    const shown = (items || []).slice(0, perSource);
    shown.forEach((it, i) => {
      const meta = [it.kind && it.kind !== "Story" ? it.kind : "", it.date ? dayName(it.date) : ""].filter(Boolean).join(" · ");
      if (i === 0) {
        // Lead story as a link preview: picture, headline, date, standfirst.
        const lead = open(el("a", { className: "news-lead", href: it.url }));
        if (it.image) lead.append(picture(it.image, "news-lead-img"));
        lead.append(el("span", { className: "news-lead-title" }, it.title));
        if (meta) lead.append(el("span", { className: "news-meta" }, meta));
        if (it.summary) lead.append(el("span", { className: "news-sum" }, it.summary));
        c.append(lead);
        return;
      }
      const row = open(el("a", { className: "news-row", href: it.url }));
      if (it.image) row.append(picture(it.image, "news-thumb"));
      const txt = el("span", { className: "news-row-text" });
      txt.append(el("span", {}, it.title));
      if (meta) txt.append(el("span", { className: "news-meta" }, meta));
      row.append(txt);
      c.append(row);
    });
    c.append(open(el("a", { className: "more", href: src.url }, `Visit ${src.name} →`)));
    return c;
  }

  function xCard(src) {
    const c = el("div", { className: "news-src news-x" });
    const h = el("h3");
    h.append(open(el("a", { href: src.url }, `${src.name} on X`)));
    c.append(h, el("p", { className: "sub" }, src.about));
    const embed = el("div", { className: "x-embed" });
    const a = el("a", { className: "twitter-timeline", href: `https://twitter.com/${src.x}` }, `Posts by @${src.x}`);
    a.setAttribute("data-height", box.classList.contains("compact") ? "320" : "420");
    a.setAttribute("data-chrome", "noheader nofooter transparent");
    a.setAttribute("data-dnt", "true");
    a.setAttribute("data-theme", dark() ? "dark" : "light");
    embed.append(a);
    const fallback = el("p", { className: "news-meta x-fallback" }, "Latest posts load from X. If none show, open the account on X.");
    c.append(embed, fallback, open(el("a", { className: "more", href: src.url }, `Follow @${src.x} on X →`)));
    return c;
  }

  // X's widget script turns each twitter-timeline link into an embedded
  // timeline. Loaded once; if it's blocked, the links remain.
  function loadX() {
    if (!box.querySelector(".twitter-timeline")) return;
    const done = () => box.querySelectorAll(".news-x").forEach((c) => {
      if (c.querySelector("iframe")) c.querySelector(".x-fallback")?.remove();
    });
    if (window.twttr && window.twttr.widgets) {
      window.twttr.widgets.load(box).then(done);
    } else if (!document.getElementById("x-widgets")) {
      const s = el("script", { id: "x-widgets", async: true, src: "https://platform.twitter.com/widgets.js", charset: "utf-8" });
      s.addEventListener("load", () => window.twttr && window.twttr.ready((t) => t.events.bind("rendered", done)));
      document.body.append(s);
    }
    setTimeout(done, 8000);
  }

  // Front page: one newspaper column. Latest headlines from both news sites,
  // newest first, then plain links to the X accounts (no embeds).
  function renderColumn(data) {
    const sources = (data && data.sources) || {};
    const items = SOURCES.filter((s) => !s.x).flatMap((s) => (sources[s.key] || []).map((it) => ({ ...it, src: s.key === "sprawl" ? "The Sprawl" : s.name })));
    items.sort((a, b) => (b.date || "").localeCompare(a.date || ""));
    const list = el("div", { className: "watch-list" });
    for (const it of items.slice(0, +box.dataset.items || 5)) {
      const row = el("div", { className: "watch-item" });
      row.append(el("span", { className: "src" }, [it.src, it.date ? dayName(it.date) : ""].filter(Boolean).join(" · ")), open(el("a", { href: it.url }, it.title)));
      list.append(row);
    }
    if (!items.length) list.append(el("p", { className: "news-meta" }, "Headlines could not be loaded today."));
    const x = el("div", { className: "watch-x" });
    x.append(el("span", { className: "kicker" }, "Follow on X"));
    const ul = el("ul");
    for (const s of SOURCES.filter((s) => s.x)) {
      const li = el("li");
      li.append(open(el("a", { href: s.url }, `@${s.x}`)), " ", el("span", { className: "about" }, s.about));
      ul.append(li);
    }
    x.append(ul);
    const also = el("p", { className: "news-meta" });
    also.append("Also: ", open(el("a", { href: "https://www.sprawlcalgary.com/sprawlcast" }, "Sprawlcast")), ", ", open(el("a", { href: "https://livewirecalgary.com/" }, "LiveWire Calgary")), ".");
    x.append(also);
    box.replaceChildren(el("h2", {}, "Watching City Hall"),
      el("p", { className: "sub" }, "What independent local reporters filed" + (data && data.read_on ? `, as of ${dayName(data.read_on)}` : "")),
      list, x);
  }

  function render(data) {
    if (box.dataset.mode === "column") return renderColumn(data);
    const sources = (data && data.sources) || {};
    const grid = el("div", { className: "news-grid" });
    for (const s of SOURCES) grid.append(s.x ? xCard(s) : newsCard(s, sources[s.key]));
    box.replaceChildren(el("h2", {}, "Watching City Hall"),
      el("p", { className: "sub" }, "Reporters who cover Calgary City Hall day to day, often before the City posts its own records." +
        (data && data.read_on ? ` Headlines as of ${dayName(data.read_on)}.` : "")),
      grid);
    loadX();
  }
  fetch("data/news.json", { cache: "no-cache" }).then((r) => r.json()).then(render).catch(() => render(null));
})();
