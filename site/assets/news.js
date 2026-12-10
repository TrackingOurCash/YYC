// "City Hall news" panel: dedicated City Hall news sources, each with a link
// and a preview of its latest headlines (data/news.json, refreshed daily by
// collectors/news.py). X accounts can't be read without signing in, so they
// get a link card only.
(() => {
  const box = document.getElementById("city-hall-news");
  if (!box) return;
  const { el, dayName } = YYC;
  const perSource = +box.dataset.items || 4; // headlines shown per source
  const SOURCES = [
    { key: "livewire", name: "LiveWire Calgary", url: "https://livewirecalgary.com/", about: "Independent Calgary news site with daily City Hall coverage." },
    { key: "sprawl", name: "The Sprawl and Sprawlcast", url: "https://www.sprawlcalgary.com/sprawlcast", about: "Calgary's in-depth municipal journalism and podcast, including a council vote tracker." },
    { name: "Adam MacVicar on X", handle: "@AdamMacVicar", url: "https://x.com/AdamMacVicar", about: "Global News Calgary City Hall reporter." },
    { name: "@KybrdWrrr on X", handle: "@KybrdWrrr", url: "https://x.com/KybrdWrrr", about: "Posts on Calgary City Hall and council." },
  ];
  const open = (a) => Object.assign(a, { target: "_blank", rel: "noopener" });

  function card(src, items) {
    const c = el("div", { className: "news-src" });
    const h = el("h3");
    h.append(open(el("a", { href: src.url }, src.name)));
    c.append(h, el("p", { className: "sub" }, src.about));
    if (items && items.length) {
      const ul = el("ul", { className: "news-items" });
      for (const it of items.slice(0, perSource)) {
        const li = el("li");
        li.append(open(el("a", { href: it.url }, it.title)));
        const meta = [it.kind && it.kind !== "Story" ? it.kind : "", it.date ? dayName(it.date) : ""].filter(Boolean).join(" · ");
        if (meta) li.append(el("span", { className: "news-meta" }, meta));
        if (it.summary && perSource > 2) li.append(el("span", { className: "news-sum" }, it.summary));
        ul.append(li);
      }
      c.append(ul);
    } else if (src.handle) {
      c.append(el("p", { className: "news-meta" }, "Posts can only be read on X."));
    }
    c.append(open(el("a", { className: "more", href: src.url }, src.handle ? `Follow ${src.handle} on X →` : `Visit ${src.name} →`)));
    return c;
  }

  function render(data) {
    const sources = (data && data.sources) || {};
    const grid = el("div", { className: "news-grid" });
    for (const s of SOURCES) grid.append(card(s, s.key ? sources[s.key] : null));
    box.replaceChildren(el("h2", {}, "Watching City Hall"),
      el("p", { className: "sub" }, "Reporters who cover Calgary City Hall day to day, often before the City posts its own records." +
        (data && data.read_on ? ` Headlines as of ${dayName(data.read_on)}.` : "")),
      grid);
  }
  render(null);
  fetch("data/news.json", { cache: "no-cache" }).then((r) => r.json()).then(render).catch(() => {});
})();
