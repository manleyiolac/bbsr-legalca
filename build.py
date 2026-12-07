#!/usr/bin/env python3
"""
build.py - Bhubaneswar CA & Legal Services Index static site generator.
Python 3 standard library only. Usage:  python3 build.py   (reads data.csv, writes dist/)
Set NO_PING=1 to skip the IndexNow ping.
"""
import csv, json, os, html, re, hashlib, random, urllib.request, datetime, threading, shutil, math

DOMAIN = "https://bbsr-legalca.netlify.app"
SITE_NAME = "Bhubaneswar CA & Legal Services Index"
SITE_TAG = "Chartered Accountants, GST/Company Registration, ITR & Property Legal Registration"
INDEXNOW_KEY = "7eb957f3545445daae0adcbab99f28df"
EMPIRE_WA = "919876543210"
COUPON = "VIP700LEGAL"
CHUNK = 4000
TODAY = datetime.date.today().isoformat()
MONTH_YEAR = datetime.date.today().strftime("%B %Y")
DIST = "dist"

SISTERS = ["bbsr-property", "bbsr-ivfclinic", "bbsr-borewell", "bbsr-studyabroad", "bbsr-logistics",
           "bbsr-homefix", "bbsr-dentalcare", "bbsr-pgfinder", "bbsr-packers", "bbsr-interiors",
           "bbsr-fitness", "bbsr-catering", "bbsr-security", "bbsr-petcare", "bbsr-tuition",
           "bbsr-photography", "bbsr-driving", "bbsr-eventplanner", "bbsr-travel"]

esc = lambda s: html.escape(str(s), quote=True)


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")


def jsonld(obj):
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def write(path, content):
    full = os.path.join(DIST, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8-sig") as f:
        f.write(content)


def schema_type(service):
    s = service.lower()
    if any(k in s for k in ("deed", "property", "title", "trademark", "legal", "registration of property")):
        return "LegalService"
    return "AccountingService"


CSS = """
:root{--g:#16a34a;--gd:#15803d;--ink:#111827;--mut:#4b5563;--bg:#f9fafb;--card:#fff;--line:#e5e7eb;--warn:#b45309}
*{box-sizing:border-box}body{margin:0;font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:var(--ink);background:var(--bg);padding-bottom:76px}
a{color:var(--gd)}.w{max-width:860px;margin:0 auto;padding:12px 14px}
header.top{background:#fff;border-bottom:1px solid var(--line)}header.top a{font-weight:700;text-decoration:none;color:var(--ink)}
h1{font-size:1.55rem;line-height:1.25;margin:.6rem 0}h2{font-size:1.2rem;margin:1.4rem 0 .5rem}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px;margin:12px 0}
.answer{border-left:5px solid var(--g);background:#f0fdf4}
.badge{display:inline-block;font-size:.8rem;background:#ecfdf5;color:var(--gd);border-radius:99px;padding:2px 10px}
.btn{display:block;text-align:center;background:var(--g);color:#fff!important;font-weight:700;text-decoration:none;border:0;border-radius:10px;padding:13px;font-size:1rem;cursor:pointer;width:100%}
.btn.alt{background:#fff;color:var(--gd)!important;border:2px solid var(--g)}
.opts{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}.opts button{flex:1 1 40%;padding:11px;border:2px solid var(--line);background:#fff;border-radius:10px;font-weight:600;cursor:pointer}
.opts button.on{border-color:var(--g);background:#f0fdf4}
table{width:100%;border-collapse:collapse;font-size:.92rem}th,td{border:1px solid var(--line);padding:8px;text-align:left;vertical-align:top}th{background:#f3f4f6}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;padding:0;list-style:none}
.grid a{display:block;background:#fff;border:1px solid var(--line);border-radius:8px;padding:9px;text-decoration:none}
.lock{border:2px dashed var(--g);background:#f0fdf4;text-align:center}.code{font:700 1.3rem monospace;letter-spacing:2px}
.sticky{position:fixed;left:0;right:0;bottom:0;display:flex;gap:8px;padding:8px;background:#fff;border-top:1px solid var(--line);z-index:50}
.sticky a{flex:1}footer{font-size:.85rem;color:var(--mut);padding-bottom:20px}footer a{margin-right:8px;display:inline-block}
.small{font-size:.85rem;color:var(--mut)}ul.l{padding-left:18px}
@media(min-width:700px){.grid{grid-template-columns:repeat(4,1fr)}.opts button{flex:1 1 20%}}
"""

# Page JS: globals, lead builder, coupon unlock. Placeholders are plain text, no f-string braces issues.
JS = r"""
(function(){
var B=document.body,D=B.dataset;
window.EMPIRE_ACTIVE_WA=D.defaultWa||"%WA%";
window.EMPIRE_ACTIVE_PHONE=D.defaultWa||"%WA%";
window.EMPIRE_COUPON="";
var tier="",slot="";
function msg(){
 var s=tier||D.service||"Other";
 var t="\uD83D\uDD25 NEW PRIORITY LEGAL/CA CLIENT \u2014 "+s+" in "+(D.locality||"Bhubaneswar")+" (PIN "+(D.pincode||"")+") \u2014 Tier: "+s+" \u2014 Timeline: "+(slot||"Not selected")+(window.EMPIRE_COUPON?" \u2014 Coupon: "+window.EMPIRE_COUPON:"")+" \u2014 Please share fee sheet + document checklist.";
 return t;
}
window.updateLead=function(){
 var wa="https://wa.me/"+window.EMPIRE_ACTIVE_WA+"?text="+encodeURIComponent(msg());
 var els=document.querySelectorAll("[data-wa-link]");for(var i=0;i<els.length;i++)els[i].href=wa;
 var ph=document.querySelectorAll("[data-call-link]");for(var j=0;j<ph.length;j++)ph[j].href="tel:+"+window.EMPIRE_ACTIVE_PHONE;
};
function pick(group,cb){
 var bs=document.querySelectorAll('[data-group="'+group+'"] button');
 for(var i=0;i<bs.length;i++)bs[i].addEventListener("click",function(){
  var all=this.parentNode.querySelectorAll("button");for(var k=0;k<all.length;k++)all[k].classList.remove("on");
  this.classList.add("on");cb(this.getAttribute("data-v"));window.updateLead();
 });
}
pick("tier",function(v){tier=v;var s2=document.getElementById("step2");if(s2)s2.style.display="block";});
pick("slot",function(v){slot=v;var f=document.getElementById("wa-final");if(f)f.style.display="block";});
var sh=document.getElementById("share-btn");
if(sh)sh.addEventListener("click",function(){
 var url=location.href.split("#")[0];
 var t="\u0928\u092E\u0938\u094D\u0924\u0947! Bhubaneswar \u092E\u0947\u0902 CA / GST / ITR / property registration \u0915\u0940 fees \u0915\u0948\u0938\u0947 check \u0915\u0930\u0947\u0902 \u2014 \u092F\u0939 guide \u0926\u0947\u0916\u093F\u090F, agent markup \u0938\u0947 \u092C\u091A\u093F\u090F: "+url;
 window.open("https://wa.me/?text="+encodeURIComponent(t),"_blank");
 setTimeout(function(){
  var c=document.getElementById("coupon-code"),l=document.getElementById("coupon-lock");
  if(c){c.textContent="%COUPON%";c.style.display="block";}
  if(l)l.style.display="none";
  window.EMPIRE_COUPON="%COUPON%";window.updateLead();
 },2500);
});
window.updateLead();
})();
"""


def footer_html():
    links = "".join(f'<a href="https://{s}.netlify.app/" rel="noopener">{esc(s)}</a>' for s in SISTERS)
    return (f'<footer class="w"><div class="card"><strong>Sister Bhubaneswar portals</strong><br>{links}</div>'
            f'<p>{esc(SITE_NAME)} is an independent directory and enquiry service. Fee ranges are indicative; confirm the '
            f'professional\'s ICAI / Bar Council registration and final quote in writing before paying.</p></footer>')


def head(title, desc, canon, graph, og_title=None):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">'
            f'<meta name="robots" content="index, follow">'
            f'<link rel="canonical" href="{canon}">'
            f'<meta property="og:type" content="website"><meta property="og:site_name" content="{esc(SITE_NAME)}">'
            f'<meta property="og:title" content="{esc(og_title or title)}"><meta property="og:description" content="{esc(desc)}">'
            f'<meta property="og:url" content="{canon}">'
            f'<style>{CSS}</style>'
            f'<script type="application/ld+json">{jsonld({"@context": "https://schema.org", "@graph": graph})}</script>'
            f'</head>')


def breadcrumb(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}


def sponsor_default(locality):
    return (f'<div id="empire-sponsor-slot"><div class="card" style="border:2px solid var(--g)">'
            f'<span class="badge">CA / Law Firm? List here</span>'
            f'<h2 style="margin-top:6px">Featured listing for {esc(locality)} is open / '
            f'{esc(locality)} \u092E\u0947\u0902 CA \u092F\u093E \u0915\u093E\u0928\u0942\u0928\u0940 \u092B\u0930\u094D\u092E \u0915\u0947 \u0932\u093F\u090F \u0932\u093F\u0938\u094D\u091F\u093F\u0902\u0917 \u0909\u092A\u0932\u092C\u094D\u0927</h2>'
            f'<ul class="l"><li>Receive pre-qualified enquiries (service, area, timeline) directly on WhatsApp</li>'
            f'<li>Your firm name, ICAI/Bar membership no. and contact shown on this page</li>'
            f'<li>Pay for the listing, not per lead &mdash; ask for current terms</li></ul>'
            f'<a class="btn" href="https://wa.me/{EMPIRE_WA}?text={urllib.request.quote("Hi, I am a CA/lawyer interested in the featured listing for " + locality + " on " + DOMAIN)}">'
            f'WhatsApp to claim this listing</a></div></div>')


def lead_builder():
    tiers = ["GST Filing", "ITR", "Company Reg", "Property Deed", "Other"]
    slots = ["Today", "This Week", "This Month"]
    tb = "".join(f'<button type="button" data-v="{t}">{t}</button>' for t in tiers)
    sb = "".join(f'<button type="button" data-v="{t}">{t}</button>' for t in slots)
    return (f'<div class="card"><h2 style="margin-top:0">Get a fee sheet on WhatsApp (2 taps)</h2>'
            f'<p class="small">Step 1: what do you need?</p><div class="opts" data-group="tier">{tb}</div>'
            f'<div id="step2" style="display:none"><p class="small">Step 2: when?</p><div class="opts" data-group="slot">{sb}</div></div>'
            f'<div id="wa-final" style="display:none"><a class="btn" data-wa-link href="#">Send on WhatsApp \u2192</a></div></div>')


def coupon_box():
    return ('<div class="card lock"><div>\U0001F512 <strong>VIP \u0915\u0942\u092A\u0928 \u0915\u094B\u0921</strong></div>'
            '<p id="coupon-lock">\u0905\u092A\u0928\u0947 family / office WhatsApp group \u092E\u0947\u0902 \u092F\u0939 Bhubaneswar CA &amp; legal fee guide share \u0915\u0930\u0947\u0902 \u2014 '
            '\u0926\u094B\u0938\u094D\u0924\u094B\u0902 \u0915\u094B agent markup \u0938\u0947 \u092C\u091A\u093E\u090F\u0901 \u0914\u0930 \u092A\u0939\u0932\u0940 consultation \u092A\u0930 \u20B9700 off + Free Compliance Checklist \u0915\u093E VIP \u0915\u094B\u0921 unlock \u0915\u0930\u0947\u0902\u0964</p>'
            '<div id="coupon-code" class="code" style="display:none"></div>'
            '<button id="share-btn" type="button" class="btn">WhatsApp \u092A\u0930 Share \u0915\u0930\u0947\u0902 &amp; Unlock</button></div>')


def compare_table():
    return ('<h2>Direct CA vs commission agent</h2><table><tr><th></th><th>Direct CA / advocate</th><th>Commission agent</th></tr>'
            '<tr><td>Who does the work</td><td>The professional you hire</td><td>Often re-assigned to someone else</td></tr>'
            '<tr><td>Fees</td><td>Itemised quote you can compare</td><td>Single bundled figure, markup unclear</td></tr>'
            '<tr><td>Accountability</td><td>Professional body membership you can verify</td><td>Usually none</td></tr>'
            '<tr><td>Your documents</td><td>Handled under professional confidentiality</td><td>Shared with intermediaries</td></tr></table>')


def checklist():
    return ('<h2>3-point verification checklist</h2><ul class="l">'
            '<li><strong>Registration:</strong> ask for the ICAI membership number (CA) or Bar Council enrolment number (advocate) and verify it on the official site.</li>'
            '<li><strong>GSTIN / PAN on invoice:</strong> insist on a proper GST invoice from the firm for the fees you pay.</li>'
            '<li><strong>Confidentiality:</strong> get a written NDA or confidentiality assurance before sharing Aadhaar, PAN, bank or property papers.</li></ul>')


def sticky(default_phone):
    return ('<div class="sticky"><a class="btn alt" data-call-link href="tel:+' + default_phone + '">\U0001F4DE Call</a>'
            '<a class="btn" data-wa-link href="https://wa.me/' + default_phone + '">WhatsApp</a></div>')


def script_block():
    return "<script>" + JS.replace("%WA%", EMPIRE_WA).replace("%COUPON%", COUPON) + "</script>"


def main():
    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST)

    with open("data.csv", mode="r", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if r.get("slug")]

    by_loc, by_svc, loc_count, pin_count = {}, {}, {}, {}
    pin_of_loc = {}
    for r in rows:
        r["_ls"] = slugify(r["locality"])
        by_loc.setdefault(r["locality"], []).append(r)
        by_svc.setdefault(r["service"], []).append(r)
        loc_count[r["locality"]] = loc_count.get(r["locality"], 0) + 1
        pin_count[r["pincode"]] = pin_count.get(r["pincode"], 0) + 1
        pin_of_loc.setdefault(r["locality"], r["pincode"])

    top_locs = [l for l, _ in sorted(loc_count.items(), key=lambda x: (-x[1], x[0]))[:50]]
    top_pins = [p for p, _ in sorted(pin_count.items(), key=lambda x: (-x[1], x[0]))[:25]]
    loc_set, pin_set = set(top_locs), set(top_pins)

    urls = [DOMAIN + "/"]

    # ---------- landing pages ----------
    for r in rows:
        slug, svc, loc, pin = r["slug"], r["service"], r["locality"], r["pincode"]
        city = r.get("city") or "Bhubaneswar"
        rng = random.Random(slug)
        same_loc = [x for x in by_loc[loc] if x["slug"] != slug and x["service"] != svc]
        same_svc = [x for x in by_svc[svc] if x["locality"] != loc]
        rel = rng.sample(same_loc, min(3, len(same_loc))) + rng.sample(same_svc, min(3, len(same_svc)))
        mesh = "".join(f'<li><a href="/{esc(x["slug"])}/">{esc(x["service"])} in {esc(x["locality"])}</a></li>' for x in rel)

        canon = f"{DOMAIN}/{slug}/"
        title = f"{svc} in {loc}, {city} ({pin}) \u2013 Fees & Process | {MONTH_YEAR}"
        desc = f"{svc} in {loc}, {city} {pin}: indicative fee {r['price_range']}, typical turnaround {r['turnaround']}. Compare, verify credentials and request a fee sheet on WhatsApp."
        answer = (f"{svc} in {loc}, {city} (PIN {pin}, near {r['landmark']}) typically costs {r['price_range']} with a turnaround of "
                  f"{r['turnaround']}. Ask any CA or advocate for their ICAI / Bar Council number and an itemised written quote before paying.")
        phone = re.sub(r"\D", "", r.get("whatsapp") or r.get("phone") or "") or EMPIRE_WA

        graph = [
            breadcrumb([("Home", DOMAIN + "/"), (loc, f"{DOMAIN}/area/{r['_ls']}/" if loc in loc_set else DOMAIN + "/"), (svc, canon)]),
            {"@type": schema_type(svc), "@id": canon + "#service", "name": f"{svc} in {loc}", "url": canon,
             "priceRange": r["price_range"], "address": {"@type": "PostalAddress", "addressLocality": loc, "addressRegion": "Odisha",
                                                          "postalCode": pin, "addressCountry": "IN"},
             "areaServed": [{"@type": "Place", "name": f"{loc}, {city}", "address": {"@type": "PostalAddress", "postalCode": pin, "addressLocality": city}}],
             "geo": {"@type": "GeoCoordinates", "latitude": 20.2961, "longitude": 85.8245}},
            {"@type": "WebPage", "@id": canon + "#page", "url": canon, "name": title, "dateModified": TODAY, "inLanguage": "en-IN"},
            {"@type": "FAQPage", "dateModified": TODAY, "mainEntity": [
                {"@type": "Question", "name": r["faq_q"], "acceptedAnswer": {"@type": "Answer", "text": r["faq_a"]}}]},
        ]
        body = (
                f'<body data-slug="{esc(slug)}" data-locality="{esc(loc)}" data-service="{esc(svc)}" data-pincode="{esc(pin)}" '
                f'data-landmark="{esc(r["landmark"])}" data-default-wa="{esc(phone)}">'
                f'<header class="top"><div class="w"><a href="/">{esc(SITE_NAME)}</a></div></header><main class="w">'
                f'<nav class="small"><a href="/">Home</a> \u203A '
                + (f'<a href="/area/{r["_ls"]}/">{esc(loc)}</a>' if loc in loc_set else esc(loc)) + f' \u203A {esc(svc)}</nav>'
                f'<h1>{esc(svc)} in {esc(loc)}, {esc(city)} ({esc(pin)})</h1>'
                f'<p class="small"><span class="badge">Page reviewed: {TODAY}</span> Fees reviewed for {MONTH_YEAR}</p>'
                f'<div class="card answer"><strong>Quick answer:</strong> {esc(answer)}</div>'
                + sponsor_default(loc) + lead_builder() +
                f'<div class="card"><h2 style="margin-top:0">Details</h2><ul class="l">'
                f'<li><strong>Service:</strong> {esc(svc)}</li><li><strong>Area:</strong> {esc(loc)}, near {esc(r["landmark"])} (PIN {esc(pin)})</li>'
                f'<li><strong>Indicative fee:</strong> {esc(r["price_range"])}</li><li><strong>Turnaround:</strong> {esc(r["turnaround"])}</li></ul>'
                f'<p class="small">Fees are indicative ranges and vary with scope, turnover and documents. Always get a written quote.</p></div>'
                + compare_table() + checklist() + coupon_box() +
                f'<h2>FAQ</h2><div class="card"><strong>{esc(r["faq_q"])}</strong><p>{esc(r["faq_a"])}</p></div>'
                f'<h2>Related</h2><ul class="l">{mesh}</ul>'
                + (f'<p class="small"><a href="/pincode/{esc(pin)}/">All services in {esc(pin)}</a></p>' if pin in pin_set else '')
                + '</main>' + footer_html() + sticky(phone) + script_block() + '</body></html>')
        write(f"{slug}/index.html", head(title, desc, canon, graph, f"{svc} in {loc} \u2013 {r['price_range']}") + body)
        urls.append(canon)

    # ---------- hubs ----------
    def hub(kind, key, label, items, extra):
        canon = f"{DOMAIN}/{kind}/{key}/"
        title = f"{label} \u2013 CA & Legal Services Directory | {MONTH_YEAR}"
        desc = f"Browse {len(items)} CA, GST, ITR, company registration and property legal service pages for {label}."
        graph = [breadcrumb([("Home", DOMAIN + "/"), (label, canon)]),
                 {"@type": "CollectionPage", "@id": canon + "#page", "url": canon, "name": title, "dateModified": TODAY}]
        li = "".join(f'<li><a href="/{esc(x["slug"])}/">{esc(x["service"])} \u2013 {esc(x["locality"])}</a></li>' for x in items)
        body = (f'<body data-slug="{kind}-{esc(key)}" data-locality="{esc(extra["loc"])}" data-service="" data-pincode="{esc(extra["pin"])}" '
                f'data-landmark="" data-default-wa="{EMPIRE_WA}"><header class="top"><div class="w"><a href="/">{esc(SITE_NAME)}</a></div></header>'
                f'<main class="w"><h1>{esc(label)}</h1><p class="small"><span class="badge">Page reviewed: {TODAY}</span></p>'
                f'<div class="card answer">{len(items)} service pages covering {esc(label)}. Compare indicative fees and request a written quote.</div>'
                + sponsor_default(extra["loc"] or "Bhubaneswar") + f'<ul class="grid">{li}</ul>' + '</main>'
                + footer_html() + sticky(EMPIRE_WA) + script_block() + '</body></html>')
        write(f"{kind}/{key}/index.html", head(title, desc, canon, graph) + body)
        urls.append(canon)

    for loc in top_locs:
        hub("area", slugify(loc), f"CA & Legal Services in {loc}, Bhubaneswar", by_loc[loc], {"loc": loc, "pin": pin_of_loc[loc]})
    by_pin = {}
    for r in rows:
        by_pin.setdefault(r["pincode"], []).append(r)
    for pin in top_pins:
        hub("pincode", pin, f"CA & Legal Services in PIN {pin}, Bhubaneswar", by_pin[pin], {"loc": "", "pin": pin})

    # ---------- homepage ----------
    canon = DOMAIN + "/"
    title = f"{SITE_NAME} | {MONTH_YEAR}"
    desc = f"Find Chartered Accountants and legal service providers in Bhubaneswar & Khordha for GST, ITR, company registration and property deeds. {SITE_TAG}."
    graph = [{"@type": "WebSite", "@id": canon + "#site", "url": canon, "name": SITE_NAME, "inLanguage": "en-IN"},
             {"@type": "CollectionPage", "url": canon, "name": title, "dateModified": TODAY},
             breadcrumb([("Home", canon)])]
    la = "".join(f'<li><a href="/area/{slugify(l)}/">{esc(l)}</a></li>' for l in top_locs)
    pa = "".join(f'<li><a href="/pincode/{esc(p)}/">{esc(p)}</a></li>' for p in top_pins)
    body = (f'<body data-slug="home" data-locality="Bhubaneswar" data-service="" data-pincode="" data-landmark="" data-default-wa="{EMPIRE_WA}">'
            f'<header class="top"><div class="w"><a href="/">{esc(SITE_NAME)}</a></div></header><main class="w">'
            f'<h1>CA &amp; Legal Services in Bhubaneswar &amp; Khordha</h1>'
            f'<p class="small"><span class="badge">Directory reviewed: {TODAY}</span></p>'
            f'<div class="card answer">Find chartered accountants and legal professionals for GST, ITR, company/LLP registration, ROC compliance, '
            f'property title checks, sale/gift deeds and trademarks. Compare indicative fees by locality and request a fee sheet on WhatsApp.</div>'
            + sponsor_default("Bhubaneswar") + lead_builder() + coupon_box() +
            f'<h2>Browse by locality</h2><ul class="grid">{la}</ul><h2>Browse by pincode</h2><ul class="grid">{pa}</ul>'
            + checklist() + '</main>' + footer_html() + sticky(EMPIRE_WA) + script_block() + '</body></html>')
    write("index.html", head(title, desc, canon, graph) + body)

    # ---------- sitemaps / robots / headers / indexnow ----------
    n = math.ceil(len(urls) / CHUNK)
    for i in range(n):
        part = urls[i * CHUNK:(i + 1) * CHUNK]
        xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               + "".join(f"<url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>\n" for u in part) + "</urlset>\n")
        write(f"sitemap-{i + 1}.xml", xml)
    idx = ('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
           + "".join(f"<sitemap><loc>{DOMAIN}/sitemap-{i + 1}.xml</loc><lastmod>{TODAY}</lastmod></sitemap>\n" for i in range(n))
           + "</sitemapindex>\n")
    write("sitemap-index.xml", idx)
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap-index.xml\n")
    write("_headers", "/*\n  X-Robots-Tag: index, follow\n  Cache-Control: public, max-age=3600, must-revalidate\n  X-Content-Type-Options: nosniff\n"
                      "/*.xml\n  Cache-Control: public, max-age=3600\n")
    write(f"{INDEXNOW_KEY}.txt", INDEXNOW_KEY)

    print(f"Built {len(rows)} landing pages, {len(top_locs)} area hubs, {len(top_pins)} pincode hubs, {n} sitemaps in ./{DIST}")

    if os.environ.get("NO_PING") != "1":
        def ping():
            for i in range(0, len(urls), 10000):
                payload = json.dumps({"host": "bbsr-legalca.netlify.app", "key": INDEXNOW_KEY,
                                      "keyLocation": f"{DOMAIN}/{INDEXNOW_KEY}.txt", "urlList": urls[i:i + 10000]}).encode()
                req = urllib.request.Request("https://api.indexnow.org/indexnow", data=payload, method="POST",
                                             headers={"Content-Type": "application/json; charset=utf-8"})
                try:
                    with urllib.request.urlopen(req, timeout=15) as resp:
                        print("IndexNow status:", resp.status)
                except Exception as e:
                    print("IndexNow ping skipped:", e)
        t = threading.Thread(target=ping, daemon=True)
        t.start()
        t.join(timeout=20)
        # Note: IndexNow only succeeds after the site (incl. key file) is live on Netlify.


if __name__ == "__main__":
    main()
