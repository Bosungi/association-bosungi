#!/usr/bin/env python3
"""Site multi-pages Bosungi : assemble template.html (sections v3) + sections.html (nouvelles) en 6 pages.
Sortie : site/ (pages + img/) — c'est le dossier à glisser dans Netlify.
"""
import re, shutil, pathlib, subprocess, os
THEME = os.environ.get('THEME', '')  # THEME=ciel -> variante bleu ciel dans site-ciel/
root = pathlib.Path(__file__).parent
T = (root / 'template.html').read_text(encoding='utf-8')
S = (root / 'sections.html').read_text(encoding='utf-8')

def blocks(src):
    parts = re.split(r'<!-- ===== ([A-Z_]+) ===== -->', src)
    return {parts[i]: parts[i + 1] for i in range(1, len(parts), 2)}

B = blocks(T[T.index('<!-- ===== NAV'):T.index('<!-- ===== FOOTER')])
B.update(blocks(S))
B['HERO'] = B['HERO']  # contient hero + chiffres + manifeste + bandeau défilant
for k in ('MISSION', 'CONTACT', 'SOUTENIR', 'EQUIPE'):
    pass
head = T[:T.index('<!-- ===== NAV')]
foot_start = T.index('<!-- ===== FOOTER')
foot = T[foot_start:T.index('<script>')]
script = T[T.index('<script>'):T.rindex('</body>')]
# l'ancienne équipe (3 cartes) est remplacée par la version complète de sections.html
B['EQUIPE'] = blocks(S)['EQUIPE']


# ---------- JOURNAL « Nos actions » (blog) : content/actions/*.md ----------
import html as _h
ARR = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'
MOIS = ['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre']
def lire_action(p):
    raw = p.read_text(encoding='utf-8')
    _, fm, corps = raw.split('---', 2)
    d = {}
    for l in fm.strip().splitlines():
        if ':' not in l: continue
        k, v = l.split(':', 1); v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] == '"': v = v[1:-1]
        d[k.strip()] = v
    d['slug'] = 'action-' + p.stem
    d.setdefault('resume', d.get('description', ''))
    d.setdefault('categorie', d.get('tag', 'Action'))
    d.setdefault('alt', d.get('title', ''))
    d.setdefault('citation', '')
    if not d.get('date_affichee'):
        y, m, j = (d['date'].split('-') + ['01', '01'])[:3]
        d['date_affichee'] = f"{int(j)} {MOIS[int(m) - 1]} {y}"
    corps = corps.strip()
    d['html'] = corps if corps.startswith('<') else ''.join(f'<p>{_h.escape(x.strip())}</p>' for x in corps.split('\n\n') if x.strip())
    d['photos'] = [x.strip() for x in d.get('photos', '').split(',') if x.strip()]
    return d

def src_img(v):
    """nom court (photos du site, dossier opt/) ou chemin envoyé par l'espace d'Annie (img/uploads/...)"""
    return v if '/' in v else f'__IMG_{v}__'

ACTIONS = sorted((lire_action(p) for p in (root / 'content' / 'actions').glob('*.md')), key=lambda a: a['date'], reverse=True)

def carte(a, i=0):
    return (f'<a class="j-card rv" style="--d:{(i % 3) * .08:.2f}s" href="{a["slug"]}.html" data-cat="{_h.escape(a["categorie"])}">'
            f'<div class="ph"><img src="{src_img(a["image"])}" alt="{_h.escape(a["alt"])}" loading="lazy"><span class="j-cat">{_h.escape(a["categorie"])}</span></div>'
            f'<div class="tx"><time datetime="{a["date"]}">{a["date_affichee"]}</time><h3>{_h.escape(a["title"])}</h3><p>{_h.escape(a["resume"])}</p>'
            f'<span class="j-more">Lire l\'action {ARR}</span></div></a>')

cats = []
for a in ACTIONS:
    if a['categorie'] not in cats: cats.append(a['categorie'])
filtres = '<button class="on" data-j="all">Toutes</button>' + ''.join(f'<button data-j="{_h.escape(c)}">{_h.escape(c)}</button>' for c in cats)
B['JOURNAL'] = f"""<section class="sec j-sec" id="journal">
  <div class="wrap">
    <div class="sec-head">
      <span class="eyebrow rv">Le journal de terrain</span>
      <h2 class="wr" data-wr>Ce que nous avons fait, <span class="accent">action par action.</span></h2>
      <p class="rv">Rentrées scolaires, ateliers, journées avec les familles, ouverture de la maison : chaque action a sa page, avec ses photos.</p>
    </div>
    <div class="gal-bar j-bar rv" role="group" aria-label="Filtrer les actions">{filtres}</div>
    <div class="j-grid" id="jgrid">{''.join(carte(a, i) for i, a in enumerate(ACTIONS))}</div>
  </div>
</section>
<script>document.querySelectorAll('.j-bar button').forEach(function(b){{b.addEventListener('click',function(){{document.querySelectorAll('.j-bar button').forEach(function(x){{x.classList.toggle('on',x===b)}});var f=b.dataset.j;document.querySelectorAll('#jgrid .j-card').forEach(function(c){{c.style.display=(f==='all'||c.dataset.cat===f)?'':'none'}})}})}});</script>
"""
B['JOURNAL_TEASER'] = f"""<section class="sec j-sec j-teaser">
  <div class="wrap">
    <div class="j-head">
      <div class="sec-head" style="margin-bottom:0">
        <span class="eyebrow rv">Nos dernières actions</span>
        <h2 class="wr" data-wr>Sur le terrain, <span class="accent">chaque semaine.</span></h2>
      </div>
      <a href="actions.html#journal" class="btn btn-primary rv">Toutes nos actions {ARR}</a>
    </div>
    <div class="j-grid">{''.join(carte(a, i) for i, a in enumerate(ACTIONS[:3]))}</div>
  </div>
</section>
"""

EXTRA_CSS = open(root / 'site.css', encoding='utf-8').read()
if THEME: EXTRA_CSS += '\n' + open(root / f'couleur-{THEME}.css', encoding='utf-8').read()
head = head.replace('</style>', EXTRA_CSS + '\n</style>')

PAGES = [
    ('index.html', 'Accueil', None, ['HERO', 'VOIX', 'MISSION', 'CONTEXTE', 'MAISON_TEASER', 'POLES_TEASER', 'JOURNAL_TEASER', 'TEMOIGNAGES', 'PRES_TEASER', 'IMPACT', 'SAMARITAIN', 'CONVICTION', 'CONTACT']),
    ('association.html', "L'association", ("Qui sommes-nous", "Du ghetto <span class='accent'>à l'espoir.</span>", "Fondée en mars 2021 par Annie Kiamuangana-Boloko, Bosungi aide les orphelines et les jeunes filles vulnérables de Kinshasa à se reconstruire.", 'fs_groupe'),
        ['PRESIDENTE', 'ANNIE_TERRAIN', 'MUKWEGE', 'HISTOIRE', 'APPROCHE', 'EQUIPE', 'DROIT_IMAGE', 'SUITE']),
    ('constat.html', 'Le constat', ("Le constat", "Pourquoi c'est <span class='accent'>urgent.</span>", "À Kinshasa, les filles orphelines ou issues de familles très précaires sont les premières à quitter l'école et à être exposées aux violences.", 'kin_rue'),
        ['CONSTAT', 'PREVENTION', 'APPEL']),
    ('actions.html', 'Nos actions', ("Nos actions", "Cinq pôles pour <span class='accent'>se relever.</span>", "Éducation, aide sociale, suivi psycho-médical, ateliers et sensibilisations, soutien aux familles et à la communauté : un accompagnement complet, du premier jour à l'autonomie.", 'remise'),
        ['JOURNAL', 'POLES']),
    ('maison.html', "La maison d'accueil", ("La maison d'accueil", "Une maison <span class='accent'>pour elles.</span>", "Inaugurée le 16 août 2026 et ouverte aux jeunes filles le 2 septembre, au 5B, 1ère rue, quartier Kimbangu, à Kalamu.", 'maison'),
        ['MAISON_REPONSE', 'PORTE', 'MAISON', 'PREMIER_JOUR', 'METHODE', 'TERRAIN', 'BESOINS']),
    ('transparence.html', 'Où va votre argent', ("Où va votre argent", "Chaque euro <span class='accent'>a une adresse.</span>", "Bosungi est une structure de terrain, sans intermédiaire : l'argent arrive directement dans la Maison d'accueil de Kimbangu.", 'kits2026'),
        ['TRANSPARENCE', 'STATUT', 'HELLOASSO']),
    ('partenaires.html', 'Partenaires', ("Partenaires", "Construisons <span class='accent'>ensemble.</span>", "Entreprises, fondations, écoles, associations : financez un chantier entier ou une part, et suivez ses résultats sur place.", 'groupe'),
        ['CHANTIERS', 'PARTENARIAT']),
    ('galerie.html', 'Galerie', ("Galerie", "Retour <span class='accent'>en images.</span>", "Rentrées scolaires, ateliers, journées avec les familles, ouverture de la maison : cinq ans d'actions en photos et en vidéos.", 'kits2026'),
        ['GALERIE', 'MEDIAS', 'TEMOIGNAGES', 'MOTS']),
    ('contact.html', 'Contact', ("Contact", "Restons en <span class='accent'>contact.</span>", "Une question, une envie d'aider, une visite de la maison d'accueil ? Écrivez-nous, nous répondons à chaque message.", 'groupe'),
        ['CONTACT_PAGE']),
    ('mentions-legales.html', 'Mentions légales et confidentialité', ("Informations légales", "Mentions légales <span class='accent'>et confidentialité.</span>", "Qui édite ce site, où il est hébergé, et comment nous protégeons vos données.", 'groupe'),
        ['MENTIONS']),
    ('soutenir.html', 'Nous aider', ("Nous aider", "Ne passez pas <span class='accent'>votre chemin.</span>", "Un don, un kit, une heure de votre temps, un partenariat : chaque geste compte pour changer la vie d'une fille.", 'hero4'),
        ['SAMARITAIN', 'GESTE', 'HELLOASSO', 'IMPACT', 'SOUTENIR', 'CONTACT']),
]


# ---------- pages article du journal ----------
for i, a in enumerate(ACTIONS):
    prev_a = ACTIONS[i + 1] if i + 1 < len(ACTIONS) else None   # plus ancienne
    next_a = ACTIONS[i - 1] if i > 0 else None                   # plus récente
    paras = a['html']
    cit = f'<blockquote class="art-quote">« {_h.escape(a["citation"].strip("«» "))} »</blockquote>' if a.get('citation') and not a['citation'].startswith('#') else (f'<p class="art-tag">{_h.escape(a["citation"])}</p>' if a.get('citation') else '')
    pics = ''.join(f'<figure class="rv-img"><img src="{src_img(p)}" alt="{_h.escape(a["title"])}" loading="lazy"></figure>' for p in a['photos'])
    nav_art = '<nav class="art-nav" aria-label="Autres actions">'
    nav_art += (f'<a href="{prev_a["slug"]}.html" class="prev"><small>Action précédente</small><b>{_h.escape(prev_a["title"])}</b></a>' if prev_a else '<span></span>')
    nav_art += (f'<a href="{next_a["slug"]}.html" class="next"><small>Action suivante</small><b>{_h.escape(next_a["title"])}</b></a>' if next_a else '<span></span>')
    nav_art += '</nav>'
    B['ART_' + a['slug']] = f"""<section class="sec art-sec">
  <div class="wrap art-wrap">
    <a href="actions.html#journal" class="art-back">← Toutes nos actions</a>
    <div class="art-meta"><time datetime="{a['date']}">{a['date_affichee']}</time><span class="j-cat">{_h.escape(a['categorie'])}</span></div>
    <figure class="art-main rv-img"><img src="{src_img(a['image'])}" alt="{_h.escape(a['alt'])}"></figure>
    <div class="art-body">{paras}{cit}</div>
    {'<div class="art-pics">' + pics + '</div>' if pics else ''}
    {nav_art}
  </div>
</section>
"""
    PAGES.append((a['slug'] + '.html', a['title'], (a['date_affichee'] + ' · ' + a['categorie'], _h.escape(a['title']), _h.escape(a['resume']), a['image']), ['ART_' + a['slug'], 'HELLOASSO']))

# Menu organisé en 5 rubriques (sous-menus) + Contact + bouton don
CHEV = '<svg class="chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>'
MENU = [
    ('index.html', 'Accueil', None),
    ('association.html', "L'association", [('association.html', 'Qui sommes-nous', 'Notre histoire et notre mission'),
                                           ('association.html#presidente', 'La présidente', 'Annie Kiamuangana-Boloko'),
                                           ('association.html#equipe', "L'équipe", 'Les personnes derrière Bosungi'),
                                           ('constat.html', 'Pourquoi nous agissons', 'La situation des filles à Kinshasa')]),
    ('maison.html', "La Maison d'accueil", None),
    ('actions.html', 'Nos actions', [('actions.html', 'Toutes nos actions', 'Le journal de terrain, action par action'),
                                     ('actions.html#poles', 'Nos 5 pôles', 'Éducation, social, santé, ateliers, familles'),
                                     ('galerie.html', 'Photos et vidéos', 'Retour en images')]),
    ('soutenir.html', 'Nous aider', [('soutenir.html', 'Faire un don', 'Kits, dons, bénévolat'),
                                     ('partenaires.html', 'Devenir partenaire', 'Entreprises, fondations, écoles'),
                                     ('transparence.html', 'Où va votre argent', 'Nos comptes, en toute clarté')]),
    ('contact.html', 'Contact', None),
]
PAGE_GROUPE = {'constat.html': 'association.html', 'galerie.html': 'actions.html',
               'partenaires.html': 'soutenir.html', 'transparence.html': 'soutenir.html'}

def nav(active):
    actif = PAGE_GROUPE.get(active, active)
    cur = ' class="current" aria-current="page"'
    links = ''
    for h, t, sous in MENU:
        if not sous:
            links += f'<a href="{h}"{cur if h == actif else ""}>{t}</a>'
        else:
            items = ''.join(f'<a href="{sh}"><b>{st}</b><small>{sd}</small></a>' for sh, st, sd in sous)
            links += (f'<div class="dd"><a href="{h}" class="dd-t{" current" if h == actif else ""}" aria-haspopup="true">{t}{CHEV}</a>'
                      f'<div class="dd-m">{items}</div></div>')
    n = B['NAV']
    n = re.sub(r'<nav class="menu" id="menu"[^>]*>.*?</nav>',
               f'<nav class="menu" id="menu" aria-label="Navigation principale">{links}<a href="soutenir.html" class="btn btn-sun">Faire un don</a></nav>', n, flags=re.S)
    n += ('<script>document.querySelectorAll(".menu .dd-t").forEach(function(t){t.addEventListener("click",function(e){'
          'if(window.matchMedia("(max-width:1100px)").matches){e.preventDefault();e.stopImmediatePropagation();t.parentNode.classList.toggle("open")}},true)});</script>')
    return n.replace('href="#top"', 'href="index.html"')

def page_hero(eyebrow, title, lead, img):
    return f'''<section class="phero">
  <div class="phero-bg" aria-hidden="true"><img src="{img if '/' in img else '__IMG_' + img + '__'}" alt=""></div>
  <div class="wrap phero-in">
    <svg class="phero-sun" viewBox="0 0 1300 700" aria-hidden="true"><g class="phero-rays"></g></svg>
    <span class="eyebrow light rv">{eyebrow}</span>
    <h1 class="wr" data-wr>{title}</h1>
    <p class="rv" style="--d:.4s">{lead}</p>
  </div>
</section>
'''

# liens internes : anciens #ancres de la page unique vers les bonnes pages
LINKS = {'#soutenir': 'soutenir.html', '#maison': 'maison.html', '#presidente': 'association.html#presidente',
         '#association': 'association.html', '#histoire': 'association.html#histoire', '#galerie': 'galerie.html',
         '#actions': 'actions.html', '#contact': 'contact.html', '#manifeste': '#manifeste'}

COOKIES = """<div id="ck" role="dialog" aria-label="Cookies" hidden style="position:fixed;left:16px;right:16px;bottom:16px;z-index:9999;max-width:520px;margin:0 auto;background:#fff;color:#2b1d14;border-radius:18px;box-shadow:0 12px 40px rgba(0,0,0,.18);padding:18px 20px;font-size:15px;line-height:1.45">
<p style="margin:0 0 12px">Nous aimerions compter les visites du site avec Google Analytics, de façon anonyme, pour mieux faire connaître l'association. <a href="mentions-legales.html" style="text-decoration:underline">En savoir plus</a></p>
<div style="display:flex;gap:10px;flex-wrap:wrap"><button type="button" data-ck="1" style="flex:1;min-width:120px;padding:11px 16px;border-radius:999px;border:0;background:#e8a33d;color:#2b1d14;font-weight:700;cursor:pointer">Accepter</button><button type="button" data-ck="0" style="flex:1;min-width:120px;padding:11px 16px;border-radius:999px;border:1px solid #c9b9a8;background:#fff;color:#2b1d14;font-weight:600;cursor:pointer">Refuser</button></div></div>
<script>(function(){var K='bosungi-cookies',b=document.getElementById('ck');function get(){try{return localStorage.getItem(K)}catch(e){return null}}function set(v){try{localStorage.setItem(K,v)}catch(e){}}
function load(){if(window.__ga)return;window.__ga=1;window.dataLayer=window.dataLayer||[];window.gtag=function(){dataLayer.push(arguments)};gtag('js',new Date());var s=document.createElement('script');s.async=1;s.src='https://www.googletagmanager.com/gtm.js?id=GTM-PN87M7K9';document.head.appendChild(s)}
var c=get();if(c==='1')load();else if(c===null)b.hidden=false;
b.addEventListener('click',function(e){var v=e.target.getAttribute('data-ck');if(v===null)return;set(v);b.hidden=true;if(v==='1')load()});
document.addEventListener('click',function(e){if(e.target.closest('[data-cookies-reglages]')){e.preventDefault();b.hidden=false}})})();</script>
"""
DEF_DESC = "L'association Bosungi accueille, protège et accompagne les orphelines et les jeunes filles vulnérables à Kinshasa. Maison d'accueil ouverte depuis le 2 septembre 2026."
import json as _json
JSONLD = '<script type="application/ld+json">' + _json.dumps({
    "@context": "https://schema.org", "@type": "NGO", "name": "Association Bosungi",
    "alternateName": "Bosungi", "url": "https://bosungi.org/", "logo": "https://bosungi.org/img/emblem.webp",
    "description": DEF_DESC, "foundingDate": "2021-03", "email": "contact.bosungi@gmail.com",
    "founder": {"@type": "Person", "name": "Annie Kiamuangana-Boloko"},
    "address": {"@type": "PostalAddress", "streetAddress": "5B, 1ère rue, quartier Kimbangu", "addressLocality": "Kalamu, Kinshasa", "addressCountry": "CD"},
    "areaServed": "Kinshasa"}, ensure_ascii=False) + '</script>\n'
out = root / ('site-' + THEME if THEME else 'site')
if out.exists(): shutil.rmtree(out)
(out / 'img').mkdir(parents=True)
used = set()
for fname, title, ph, secs in PAGES:
    body = ''
    if ph: body += page_hero(*ph)
    body += ''.join(B[s] for s in secs)
    if fname == 'maison.html': body = re.sub(r'<blockquote class="door rv">.*?</blockquote>', '', body, flags=re.S)  # la phrase est déjà sur la porte
    body += B['SIGNATURE']
    html = head.replace('<title>Association Bosungi — Un espoir, un avenir · Kinshasa</title>',
                        f'<title>{title} · Association Bosungi</title>' if fname != 'index.html' else '<title>Association Bosungi — Ensemble pour elles · Kinshasa</title>')
    # --- référencement : description, canonical, aperçu réseaux sociaux ---
    SITE = 'https://bosungi.org/'
    url = SITE + ('' if fname == 'index.html' else fname)
    desc = DEF_DESC if (fname == 'index.html' or not ph) else (re.sub(r'<[^>]+>', '', _h.unescape(ph[2])).strip() or DEF_DESC)
    ogimg = 'fs_groupe' if fname == 'index.html' else (ph[3] if ph else 'fs_groupe')
    ogsrc = ogimg if '/' in ogimg else f'__IMG_{ogimg}__'
    ttl = re.search(r'<title>(.*?)</title>', html).group(1)
    html = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{_h.escape(desc)}">', html, count=1)
    seo = (f'<link rel="canonical" href="{url}">\n'
           f'<meta property="og:type" content="website">\n<meta property="og:site_name" content="Association Bosungi">\n<meta property="og:locale" content="fr_FR">\n'
           f'<meta property="og:title" content="{ttl}">\n<meta property="og:description" content="{_h.escape(desc)}">\n'
           f'<meta property="og:url" content="{url}">\n<meta property="og:image" content="{SITE}{ogsrc}">\n'
           f'<meta name="twitter:card" content="summary_large_image">\n')
    if fname == 'index.html': seo += JSONLD
    html = html.replace('</head>', seo + '</head>', 1)
    html += nav('actions.html' if fname.startswith('action-') else fname) + '\n<main id="top">\n' + body + '\n</main>\n' + foot + script + '</body>\n</html>\n'
    html = html.replace('</body>', COOKIES + '</body>', 1)
    for a, b in LINKS.items():
        html = html.replace(f'href="{a}"', f'href="{b}"')
    # page courante : les liens vers soi redeviennent des ancres
    html = html.replace(f'href="{fname}#', 'href="#')
    first = 'sourire' if fname == 'index.html' else ph[3]
    if '/' not in first: html = html.replace('</head>', f'<link rel="preload" as="image" href="img/{first}.webp" fetchpriority="high">\n</head>', 1)
    used |= set(re.findall(r'__IMG_([a-z0-9_]+)__', html))
    html = re.sub(r'__IMG_([a-z0-9_]+)__', lambda m: f'img/{m.group(1)}.' + ('webp' if (root / 'opt' / f'{m.group(1)}.webp').exists() else 'jpg'), html)
    (out / fname).write_text(html, encoding='utf-8')
shutil.copytree(root / 'clips', out / 'clips')
for n in sorted(used):
    ext = 'webp' if (root / 'opt' / f'{n}.webp').exists() else 'jpg'
    shutil.copy(root / 'opt' / f'{n}.{ext}', out / 'img' / f'{n}.{ext}')

if (root / 'img' / 'uploads').exists(): shutil.copytree(root / 'img' / 'uploads', out / 'img' / 'uploads', dirs_exist_ok=True)
badge = root / 'outils' / 'ajouter_badge.py'
if os.environ.get('BADGE', '1') == '1' and badge.exists():
    subprocess.run(['python3', str(badge), str(out), '--campagne', 'bosungi', '--jours', os.environ.get('JOURS', '6')], check=True)
if (root / 'admin').exists():
    shutil.copytree(root / 'admin', out / 'admin', dirs_exist_ok=True)
    adm = out / 'admin' / 'index.html'
    coffre = (root / 'admin' / 'coffre.txt').read_text().strip() if (root / 'admin' / 'coffre.txt').exists() else ''
    adm.write_text(adm.read_text().replace('__REPO__', os.environ.get('GITHUB_REPOSITORY', 'COMPTE/bosungi-site')).replace('__COFFRE__', coffre))
    for f in ('coffre.txt',):
        (out / 'admin' / f).unlink(missing_ok=True)
    # raccourcis faciles à retenir
    for alias in ('ecrire', 'publier', 'espace'):
        (out / alias).mkdir(exist_ok=True)
        (out / alias / 'index.html').write_text('<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url=../admin/"><a href="../admin/">Espace de publication</a>')
    assert 'Espace de publication' in adm.read_text() and 'refresh' not in adm.read_text()
# robots.txt + sitemap.xml
import datetime as _dt
_today = _dt.date.today().isoformat()
(out / 'robots.txt').write_text("User-agent: *\nDisallow: /admin/\nDisallow: /ecrire/\nDisallow: /publier/\nDisallow: /espace/\n\nSitemap: https://bosungi.org/sitemap.xml\n")
_urls = ''.join(f"  <url><loc>https://bosungi.org/{'' if f == 'index.html' else f}</loc><lastmod>{_today}</lastmod><priority>{'1.0' if f == 'index.html' else ('0.6' if f.startswith('action-') else '0.8')}</priority></url>\n" for f, *_ in PAGES)
(out / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + _urls + '</urlset>\n')
size = sum(f.stat().st_size for f in out.rglob('*') if f.is_file())
print(f'{len(PAGES)} pages, {len(used)} images, {size/1024/1024:.1f} Mo')
