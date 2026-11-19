"""Builds the publications pages of the site for indexing in Google Scholar and Semantic Scholar.

    python -I -X utf8 tools/build_publications.py <folder with the Zenodo record JSON files z_<id>.json>

The pages are written into the site source (committed and deployed like any other static page):
  * papers/<slug>/index.html: one landing page per paper, with the Highwire Press tags (citation_*) that Google Scholar
    reads, the abstract from the Zenodo record, and the full PDF in the same folder;
  * publications.html and ro/publications.html: the list of works (papers, code and data, popular science).

The PDFs are copied unchanged from D:\\Lucrari publicate, and each copy is checked against the MD5 checksum of the
file on Zenodo. A mismatch stops the build.
"""
import hashlib, html, json, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = 'https://danionici-creator.github.io'
PUB = Path(r'D:\Lucrari publicate')
AUTHOR, ORCID = 'Ionici, Ioan Daniel', 'https://orcid.org/0009-0009-8183-3656'

# record: version record on Zenodo; concept: concept DOI suffix; keep: abstract paragraphs to show (indices); notes:
# version-note paragraphs (indices)
PAPERS = [
    dict(slug='a-time-of-their-own', record='24188352', concept='23671714', kind='Perspective · preprint',
         kind_ro='Perspectivă · preprint', pdf='Pilot 2/3_Perspective_v1.4/Ionici_2026_A_Time_of_Their_Own_Perspective_v1.4.pdf',
         keep=[1], notes=[0, 2], bib='ionici2026perspective'),
    dict(slug='episode-trace-binding', record='23847602', concept='23666335', kind='Exploratory study · preprint',
         kind_ro='Studiu exploratoriu · preprint', pdf='Pilot 1/1_Studiu_inchis/Ionici_2026_Does_Explicit_Episode-Trace_Binding_Help_v1.3.pdf',
         keep=[0], notes=[1], bib='ionici2026study'),
    dict(slug='pilot-2-closure-report', record='24188374', concept='24188373', kind='Closure report',
         kind_ro='Raport de închidere', pdf='Pilot 2/2_Raport_inchidere/Ionici_2026_Pilot2_Closure_Report_v1.0.pdf',
         keep=[0, 1, 2, 3], notes=[], bib='ionici2026pilot2'),
]
OTHER = [  # listed on the publications pages only, linked to Zenodo
    dict(record='24188372', concept='24188371', group='code'),
    dict(record='23847723', concept='23667153', group='code'),
    dict(record='23703418', concept='23703417', group='popular'),
]

E = html.escape


def paras(desc):
    out = []
    for p in re.findall(r'<p>(.*?)</p>', desc, re.S):
        t = html.unescape(re.sub(r'<[^>]+>', '', p)).strip()
        t = re.sub(r'\s+', ' ', t)
        out.append(t)
    return out


def linkify(t):
    return re.sub(r'(https?://[^\s)]+)', r'<a href="\1">\1</a>', E(t, quote=False))


def style():
    page = (ROOT / 'index.html').read_text(encoding='utf-8')
    return page[page.index('<style>'):page.index('</style>') + 8]


def header(depth, lang, here):
    up = '../' * depth
    if lang == 'en':
        nav = (f'<a href="{up}index.html">Home</a><a href="{up}publications.html">Publications</a>'
               f'<a href="{up}blog/en/index.html">Blog</a>')
        sw = f'<a class="lang" href="{up}ro/publications.html" hreflang="ro" lang="ro">Română</a>'
    else:
        nav = (f'<a href="{up}ro/index.html">Acasă</a><a href="{up}ro/publications.html">Publicații</a>'
               f'<a href="{up}blog/index.html">Blog</a>')
        sw = f'<a class="lang" href="{up}publications.html" hreflang="en" lang="en">English</a>'
    if here is None:
        sw = ''
    return f'<header class="site"><div class="bar"><nav aria-label="Main">{nav}</nav>{sw}</div></header>'


def footer(lang):
    """The footer of the home page in the same language, so the AI-assistance statement and the licences stay identical."""
    page = (ROOT / ('index.html' if lang == 'en' else 'ro/index.html')).read_text(encoding='utf-8')
    return re.search(r'<footer>.*?</footer>', page, re.S).group(0)


def md5(path):
    return hashlib.md5(path.read_bytes()).hexdigest()


def main():
    src = Path(sys.argv[1])
    css = style()
    rec = {}
    for p in PAPERS + OTHER:
        rec[p['record']] = json.loads((src / f"z_{p['record']}.json").read_text(encoding='utf-8'))
    urls = []

    for p in PAPERS:
        r = rec[p['record']]; m = r['metadata']
        title, date, ver = m['title'], m['publication_date'], m.get('version', '')
        pdf_src = PUB / p['pdf']
        want = next(f['checksum'] for f in r['files'] if f['key'] == pdf_src.name).split(':')[1]
        if md5(pdf_src) != want:
            sys.exit(f'MD5 mismatch for {pdf_src.name}: local file differs from Zenodo')
        out = ROOT / 'papers' / p['slug']; out.mkdir(parents=True, exist_ok=True)
        shutil.copy2(pdf_src, out / pdf_src.name)
        assert md5(out / pdf_src.name) == want
        ps = paras(m['description'])
        abstract = [ps[i] for i in p['keep']]
        notes = [ps[i] for i in p['notes']]
        doi = f"10.5281/zenodo.{p['concept']}"
        page_url = f"{BASE}/papers/{p['slug']}/"
        pdf_url = f"{page_url}{pdf_src.name}"
        kw = '; '.join(k.strip() for kk in m.get('keywords', []) for k in kk.split(';'))
        desc = abstract[0][:300].rsplit(' ', 1)[0] + '…'
        n_pages = len(re.findall(rb'/Type\s*/Page[^s]', pdf_src.read_bytes()))
        tags = '\n'.join([
            f'<meta name="citation_title" content="{E(title)}">',
            f'<meta name="citation_author" content="{E(AUTHOR)}">',
            f'<meta name="citation_author_institution" content="Independent Researcher, Oradea, Romania">',
            f'<meta name="citation_publication_date" content="{date.replace("-", "/")}">',
            f'<meta name="citation_online_date" content="{date.replace("-", "/")}">',
            f'<meta name="citation_publisher" content="Zenodo">',
            f'<meta name="citation_doi" content="{doi}">',
            f'<meta name="citation_language" content="en">',
            f'<meta name="citation_keywords" content="{E(kw)}">',
            f'<meta name="citation_abstract_html_url" content="{page_url}">',
            f'<meta name="citation_pdf_url" content="{pdf_url}">',
        ])
        bib = (f"@misc{{{p['bib']},\n  author    = {{Ionici, Ioan Daniel}},\n  title     = {{{title}}},\n"
               f"  year      = {{2026}},\n  publisher = {{Zenodo}},\n  version   = {{{ver}}},\n  doi       = {{{doi}}},\n"
               f"  url       = {{https://doi.org/{doi}}}\n}}")
        body = [
            f'<div class="hero"><h1>{E(title)}</h1>',
            f'<p class="role"><a href="{ORCID}">Ioan Daniel Ionici</a> · Independent Researcher, Oradea, Romania</p></div>',
            f'<p class="meta">{E(p["kind"])} · version {E(ver)} · {date} · {n_pages} pages</p>',
            '<div class="row">'
            f'<a href="{E(pdf_src.name)}">Full text (PDF)</a>'
            f'<a href="https://doi.org/{doi}">DOI: {doi}</a>'
            f'<a href="https://zenodo.org/records/{p["record"]}">Zenodo record</a></div>',
            '<section><h2>Abstract</h2>' + ''.join(f'<p>{linkify(a)}</p>' for a in abstract) + '</section>',
        ]
        if notes:
            body.append('<section><h2>Version notes</h2>' + ''.join(f'<p>{linkify(n)}</p>' for n in notes)
                        + '<p class="meta">Earlier versions are on Zenodo; the DOI above always leads to the latest.</p></section>')
        body.append('<section><h2>Cite</h2>'
                    f'<p>Ionici, I. D. (2026). <em>{E(title)}</em> (Version {E(ver)}). Zenodo. '
                    f'<a href="https://doi.org/{doi}">https://doi.org/{doi}</a></p><pre>{E(bib)}</pre></section>')
        page = (f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">'
                f'<meta name="viewport" content="width=device-width,initial-scale=1">\n'
                f'<title>{E(title)} · Ioan Daniel Ionici</title>\n'
                f'<meta name="description" content="{E(desc)}">\n<link rel="canonical" href="{page_url}">\n'
                f'{tags}\n{css}\n</head>\n<body>\n{header(2, "en", None)}\n<main>\n' + '\n'.join(body)
                + f'\n</main>\n{footer("en")}\n</body>\n</html>\n')
        (out / 'index.html').write_text(page, encoding='utf-8', newline='\n')
        urls.append(page_url)
        p.update(title=title, ver=ver, date=date, doi=doi, n=n_pages, pdf_name=pdf_src.name, desc=desc)

    for lang in ('en', 'ro'):
        up = '' if lang == 'en' else '../'
        L = (dict(title='Publications', intro='Papers, code and data, and popular science. Every work is open access '
                  'on Zenodo; the full texts of the papers are also hosted here.', papers='Papers', code='Code and data',
                  popular='Popular science', pdf='Full text (PDF)', page='Abstract and citation', ver='version',
                  pages='pages')
             if lang == 'en' else
             dict(title='Publicații', intro='Lucrări, cod și date, popularizare. Toate sunt în acces deschis pe Zenodo; '
                  'textele complete ale lucrărilor sunt găzduite și aici.', papers='Lucrări', code='Cod și date',
                  popular='Popularizare', pdf='Textul complet (PDF)', page='Rezumat și citare', ver='versiunea',
                  pages='pagini'))
        cards = []
        for p in PAPERS:
            cards.append(f'<article class="card"><h3><a href="{up}papers/{p["slug"]}/index.html">{E(p["title"])}</a></h3>'
                         f'<p class="meta">{E(p["kind"] if lang == "en" else p["kind_ro"])} · {L["ver"]} {E(p["ver"])} · '
                         f'{p["date"]} · {p["n"]} {L["pages"]}</p><p>{E(p["desc"])}</p><div class="row">'
                         f'<a href="{up}papers/{p["slug"]}/{E(p["pdf_name"])}">{L["pdf"]}</a>'
                         f'<a href="{up}papers/{p["slug"]}/index.html">{L["page"]}</a>'
                         f'<a href="https://doi.org/{p["doi"]}">DOI: {p["doi"]}</a></div></article>')
        groups = {'code': [], 'popular': []}
        for o in OTHER:
            m = rec[o['record']]['metadata']; doi = f"10.5281/zenodo.{o['concept']}"
            groups[o['group']].append(f'<article class="card"><h3>{E(m["title"])}</h3><p class="meta">'
                                      f'{L["ver"]} {E(m.get("version", ""))} · {m["publication_date"]}</p><div class="row">'
                                      f'<a href="https://doi.org/{doi}">DOI: {doi}</a></div></article>')
        canon = f'{BASE}/publications.html' if lang == 'en' else f'{BASE}/ro/publications.html'
        page = (f'<!doctype html>\n<html lang="{lang}">\n<head>\n<meta charset="utf-8">'
                f'<meta name="viewport" content="width=device-width,initial-scale=1">\n'
                f'<title>{L["title"]} · Ioan Daniel Ionici</title>\n<meta name="description" content="{E(L["intro"])}">\n'
                f'<link rel="canonical" href="{canon}">\n'
                f'<link rel="alternate" hreflang="en" href="{BASE}/publications.html">'
                f'<link rel="alternate" hreflang="ro" href="{BASE}/ro/publications.html">\n{css}\n</head>\n<body>\n'
                f'{header(0 if lang == "en" else 1, lang, True)}\n<main>\n'
                f'<div class="hero"><h1>{L["title"]}</h1><p class="role"><a href="{ORCID}">Ioan Daniel Ionici</a></p></div>\n'
                f'<p>{E(L["intro"])}</p>\n<section><h2>{L["papers"]}</h2>{"".join(cards)}</section>\n'
                f'<section><h2>{L["code"]}</h2>{"".join(groups["code"])}</section>\n'
                f'<section><h2>{L["popular"]}</h2>{"".join(groups["popular"])}</section>\n</main>\n{footer(lang)}\n</body>\n</html>\n')
        (ROOT / ('publications.html' if lang == 'en' else 'ro/publications.html')).write_text(page, encoding='utf-8', newline='\n')
        urls.append(canon)

    sm = ROOT / 'sitemap.xml'; t = sm.read_text(encoding='utf-8')
    add = ''.join(f'  <url><loc>{u}</loc></url>\n' for u in urls if u not in t)
    sm.write_text(t.replace('</urlset>', add + '</urlset>'), encoding='utf-8', newline='\n')
    print('pages:', *urls, sep='\n  ')


if __name__ == '__main__':
    main()
