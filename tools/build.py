#!/usr/bin/env python3
# Bygger veterinarkartan.se som statisk sajt i repots rot. Datakällor: data/*.csv, content/*.json
import csv,json,os,re,html,shutil,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
def rd(f):
    with open('data/'+f,encoding='utf-8',newline='') as fh: return list(csv.DictReader(fh,delimiter=';'))
CFG={r['nyckel']:r['varde'] for r in rd('config.csv')}
DOM=CFG['domän'].rstrip('/')
esc=lambda x: html.escape(x or '',quote=True)
KOM=rd('kommuner.csv'); KN={k['slug']:k['kommun'] for k in KOM}
KL=[k for k in rd('kliniker.csv') if k['aktiv'].strip().lower()=='ja']
PROD=[p for p in rd('produkter.csv') if p['aktiv'].strip().lower()=='ja']
AFF={a['id']:a for a in rd('affiliate.csv') if a['aktiv']=='ja'}
POSTS=json.load(open('content/posts.json',encoding='utf-8'))
PAGES={p['slug']:p for p in json.load(open('content/pages.json',encoding='utf-8'))}
PAGES_URLS=[]
BYK={}
for k in KL:
    for s in [k['kommun_slug']]+[x for x in k['fler_kommuner'].split(',') if x]: BYK.setdefault(s,[]).append(k)
def write(path,content):
    p=path.strip('/')
    d=os.path.join(ROOT,p) if p else ROOT
    os.makedirs(d,exist_ok=True)
    open(os.path.join(d,'index.html'),'w',encoding='utf-8').write(content)
def lower(s): return s
AFFH=('pin.manypets.com','in.vetzoo.se','do.shop.firstvet.com','click.adrecord.com')
def ext(url):
    u=url if re.match(r'https?://',url) else 'http://'+url
    return u
NAV=[('/','Hem'),('/kommuner/','Kommuner'),('/blogg/','Blogg'),('/djurforsakring/','Djurförsäkring'),('/veterinar-online/','Veterinär online'),('/butik/','Butik'),('/anslut-klinik/','Anslut din klinik')]
def page(path,title,desc,body,schema=None,crumbs=None,noindex=False,og_img=''):
    nav=''.join('<a href="%s"%s>%s</a>'%(u,' class="on"' if (u==path or (u!='/' and path.startswith(u))) else '',t) for u,t in NAV)
    bc=''
    ld=[]
    if crumbs:
        parts=[('Hem','/')]+crumbs
        bc='<nav class="bc">%s</nav>'%' › '.join('<a href="%s">%s</a>'%(u,esc(t)) if u else '<span>%s</span>'%esc(t) for t,u in parts)
        ld.append({"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":i+1,"name":t,"item":DOM+(u or path)} for i,(t,u) in enumerate(parts)]})
    if schema: ld.append(schema)
    ldh=''.join('<script type="application/ld+json">%s</script>'%json.dumps(x,ensure_ascii=False) for x in ld)
    canon=DOM+path
    og='<meta property="og:image" content="%s">'%(DOM+og_img) if og_img else ''
    write(path,'''<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s</title><meta name="description" content="%s">%s<link rel="canonical" href="%s">
<meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:type" content="website"><meta property="og:locale" content="sv_SE">%s
<link rel="icon" href="/favicon.png" sizes="48x48" type="image/png"><link rel="icon" href="/favicon-192.png" sizes="192x192" type="image/png"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="stylesheet" href="/css/style.css">%s</head><body>
<header class="top"><div class="wrap"><a class="logo" href="/"><img src="/img/logo.png" alt="Veterinärkartan.se" width="105" height="40"></a><nav class="main">%s</nav></div></header>
<main>%s%s</main>
<footer><div class="wrap"><p class="flogo"><img src="/img/logo.png" alt="Veterinärkartan.se" width="105" height="40" loading="lazy"></p><p><b>Veterinärkartan.se</b> hjälper djurägare att hitta veterinär i sin kommun. Drivs av Molto Digital Handelsbolag.</p>
<p class="small">Vissa länkar på sajten är annonslänkar (märkta som sponsrade). Om du köper eller ansöker via en sådan länk kan Veterinärkartan få ersättning, utan extra kostnad för dig. Uppgifter om kliniker kan ändras, kontrollera alltid med kliniken.</p>
<p class="small"><a href="/kommuner/">Alla kommuner</a> · <a href="/anslut-klinik/">Anslut din klinik</a> · <a href="/kontakta-oss/">Kontakta oss</a></p></div></footer></body></html>'''%(
        esc(title),esc(desc),'<meta name="robots" content="noindex,follow">' if noindex else '',canon,esc(title),esc(desc),og,ldh,nav,bc,body))
    if not noindex: PAGES_URLS.append(path)
def hero(h1,sub=''): return '<section class="hero"><div class="wrap"><h1>%s</h1>%s</div></section>'%(esc(h1),'<p>%s</p>'%esc(sub) if sub else '')
def clinic_card(k,kslug=None):
    tel=k['telefon']; 
    meta=[]
    if k['adress']: meta.append('<li>📍 %s</li>'%esc(k['adress']))
    if tel: meta.append('<li>📞 <a href="tel:%s">%s</a></li>'%(re.sub(r'[^\d+]','',tel),esc(tel)))
    if k['webb']: meta.append('<li>🌐 <a href="%s" rel="nofollow noopener" target="_blank">Webbplats</a></li>'%esc(ext(k['webb'])))
    extra=''
    if kslug and k['kommun_slug']!=kslug: extra='<p class="small">Huvudkommun: %s</p>'%esc(KN.get(k['kommun_slug'],''))
    return '<article class="card"><h3><a href="/veterinarer/%s/">%s</a></h3><ul class="meta">%s</ul>%s<a class="more" href="/veterinarer/%s/">Visa klinik</a></article>'%(k['slug'],esc(k['klinik']),''.join(meta),extra,k['slug'])
def aff_box(i):
    a=AFF.get(i)
    if not a: return ''
    return '<aside class="affbox"><h2>%s</h2><p>%s</p><p><a class="btn" href="%s" rel="sponsored nofollow noopener" target="_blank">Till %s</a></p><p class="small">Annonslänk: Veterinärkartan kan få ersättning om du köper eller ansöker via länken.</p></aside>'%(esc(a['rubrik']),esc(a['text']),esc(a['url']),esc(a['rubrik'].split(' hos ')[-1] if ' hos ' in a['rubrik'] else 'partnern'))
# ---------- brödtext från WordPress ----------
BLK=r'(?:h[1-6]|ul|ol|li|p|hr|table|thead|tbody|tr|td|th|div|blockquote|figure|figcaption|pre)'
def exists(src): return os.path.exists(os.path.join(ROOT,src.lstrip('/')))
def clean(b):
    b=re.sub(r'<!--.*?-->','',b,flags=re.S).replace('&nbsp;',' ').replace('\xa0',' ')
    b=re.sub(r'https?://(?:www\.)?veterinarkartan\.se','',b); b=b.replace('href="/nyhetsbrev/"','href="/"')
    def img(m):
        t=m.group(0); s=re.search(r'src="([^"]+)"',t)
        if not s: return ''
        src=re.sub(r'-\d+x\d+(\.\w+)$',r'\1',s.group(1))
        if not src.startswith('/') or not exists(src): return ''
        alt=re.search(r'alt="([^"]*)"',t)
        return '<img src="%s" alt="%s" loading="lazy">'%(src,alt.group(1) if alt else '')
    b=re.sub(r'<img [^>]*>',img,b)
    b=re.sub(r'<figure[^>]*>\s*</figure>','',b); b=re.sub(r'<a [^>]*>\s*</a>','',b)
    def a(m):
        t=m.group(0); h=re.search(r'href="([^"]+)"',t)
        if not h: return t
        u=h.group(1).replace('&amp;','&')
        if u.startswith('/') or u.startswith('#') or u.startswith('mailto:'): return t
        host=re.sub(r'https?://([^/]+).*',r'\1',u)
        rel='sponsored nofollow noopener' if host in AFFH else 'nofollow noopener'
        t=re.sub(r'\s(?:rel|target)="[^"]*"','',t)
        return t[:-1]+' rel="%s" target="_blank">'%rel
    b=re.sub(r'<a [^>]*>',a,b)
    if '<p' not in b:
        parts=[x.strip() for x in re.split(r'\n\s*\n',b) if x.strip()]
        b=''.join(x if re.match(r'<%s\b'%BLK,x) else '<p>%s</p>'%x.replace('\n','<br>') for x in parts)
    b=re.sub(r'<p>\s*</p>','',b); b=re.sub(r'(<br\s*/?>\s*)+(?=</?%s)'%BLK,'',b)
    b=re.sub(r'<h1','<h2',b); b=re.sub(r'</h1>','</h2>',b)
    b=re.sub(r'\s(?:style|class|id|width|height)="[^"]*"','',b)
    return b
def plain(b,n=160):
    t=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',clean(b)))).strip()
    return t if len(t)<=n else t[:n].rsplit(' ',1)[0]+'…'

def slugify(t):
    t=t.lower().replace('å','a').replace('ä','a').replace('ö','o')
    return re.sub(r'[^a-z0-9]+','-',t).strip('-')
LSHORT={'Stockholms län':'Stockholm','Södermanlands län':'Södermanland','Östergötlands län':'Östergötland','Jönköpings län':'Jönköping','Kronobergs län':'Kronoberg','Gotlands län':'Gotland','Hallands län':'Halland','Västra Götalands län':'Västra Götaland','Värmlands län':'Värmland','Västmanlands län':'Västmanland','Dalarnas län':'Dalarna','Gävleborgs län':'Gävleborg','Västernorrlands län':'Västernorrland','Jämtlands län':'Jämtland','Västerbottens län':'Västerbotten','Norrbottens län':'Norrbotten'}
def lan_short(l): return LSHORT.get(l) or re.sub(r' län$','',l)
LANS={}
for k in KOM: LANS.setdefault(k['lan'],[]).append(k)
LURL={l:'/veterinarer/lan/%s/'%slugify(lan_short(l)) for l in LANS}
def kommun_text(nm,n):
    N=esc(nm)
    if n: intro=('<p>Då har du kommit rätt! Veterinärkartan.se listar veterinärer och djurkliniker i %(N)s kommun. Här ser du kontaktuppgifter och kan besöka klinikernas webbplatser för att läsa mer, boka tid eller ringa.</p>'
        '<p>Veterinärkartan.se samlar veterinärer och djurkliniker i %(N)s på ett och samma ställe, så att du snabbt hittar en som passar dig och ditt djur.</p>')
    else: intro=('<p>Veterinärkartan.se samlar veterinärer och djurkliniker i Sverige. Vi har ännu ingen klinik registrerad i %(N)s kommun, men du kan söka bland <a href="/kommuner/">alla kommuner</a> för att hitta en klinik i närheten.</p>'
        '<p>Driver du en klinik i %(N)s? <a href="/anslut-klinik/">Anslut din klinik</a> så syns den här.</p>')
    return (
    '<div class="seotext">'
    '<h2>Letar du efter en veterinär eller djurklinik i %(N)s?</h2>'+intro+
    '<h2>Hitta rätt veterinär i %(N)s</h2>'
    '<p>Det som är viktigt när du kontaktar en veterinär i %(N)s är att veterinären kan just ditt djur. Vissa veterinärer är specialiserade på mindre husdjur, och andra har bäst koll på större djur som hästar. Kontrollera på klinikens webbplats vilka djur de tar emot.</p>'
    '<h2>Hur bokar du veterinär i %(N)s?</h2>'
    '<p>Du väljer den klinik som passar dig bäst, till exempel utifrån vilken som ligger närmast dig. Sedan bokar du tid genom att besöka klinikens hemsida, skicka e-post eller ringa kliniken.</p>'
    '<p>Vi på Veterinärkartan.se tar inte emot bokningar för veterinärbesök.</p>'
    '<h2>Vad kostar ett veterinärbesök i %(N)s?</h2>'
    '<p>Det råder fri prissättning för besök hos veterinären, vilket betyder att klinikerna själva sätter sina priser. Därför kan priserna skilja sig åt beroende på vilken veterinär du väljer.</p>'
    '<p>När du bokar tid hos en klinik i %(N)s betalar du som vanligt hos kliniken. Veterinärkartan.se kommer aldrig att be dig lämna ut några betal- eller personuppgifter.</p>'
    '<h2>Att tänka på före ett veterinärbesök</h2>'
    '<p>Inför ett veterinärbesök kan det vara mycket att hålla koll på som djurägare. Skriv gärna upp dina frågor i förväg och ta med dem till veterinären.</p>'
    '<ul><li>Har du besökt en veterinär tidigare, anteckna eventuella mediciner och allergier som ditt djur har.</li>'
    '<li>Har du hittat knölar på ditt djur kan det vara bra att märka ut dem redan hemma, eftersom de kan vara svåra att hitta under besöket när djuret är stressat. Använd en penna eller klipp bort päls på området där knölen sitter.</li>'
    '<li>Husdjur som hundar och katter kan bli stressade inför ett besök. Försök att lugna ditt djur så gott det går och undvik att själv bli stressad, eftersom djuret märker av det.</li>'
    '<li>För katter kan det vara bra att ställa fram buren någon dag tidigare, så att katten hinner vänja sig.</li>'
    '<li>För hundar kan det vara bra att gå en promenad före besöket, så att hunden inte har för mycket energi, och att låta hunden vara lite hungrig före och under besöket.</li>'
    '<li>Gör inget som du vet att ditt djur inte uppskattar före besöket. Om din hund eller katt till exempel inte gillar att få klorna klippta, gör inte det före besöket.</li>'
    '<li>Vet du att ditt djur brukar bli stressat hos veterinären kan du be veterinären skriva ut något lugnande, så att besöket blir hanterbart för både dig och djuret.</li></ul>'
    '<h2>Akut veterinärbesök i %(N)s</h2>'
    '<p>Behöver ditt djur komma till en veterinär akut i %(N)s, till exempel efter en allvarlig olycka eller om djuret mår dåligt? Då hänvisar vi dig till jourhavande djurklinik i ditt närområde. Vissa veterinärer har öppet även på obekväma tider som kvällar och helger, och en del dygnet runt. Kontakta kliniken först så att du vet att de kan ta emot ditt djur.</p>'
    '</div>')%{'N':N}
# ---------- kommuner ----------
for k in KOM:
    cl=BYK.get(k['slug'],[]); n=len(cl); nm=k['kommun']
    path='/veterinarer/kommun/%s/'%k['slug']
    intro=('<p class="lede">Här hittar du %d veterinärklinik%s i %s kommun.</p>'%(n,'er' if n!=1 else '',nm)) if n else ('<p class="lede">Vi har ännu ingen veterinärklinik registrerad i %s kommun.</p><p>Driver du en klinik här? <a href="/anslut-klinik/">Anslut din klinik</a> så syns den på sidan. Du kan också titta bland <a href="/kommuner/">alla kommuner</a>.</p>'%nm)
    st='<div class="stadstext"><p>%s</p></div>'%esc(k['stadstext']) if k.get('stadstext','').strip() else ''
    cards='<div class="cards">%s</div>'%''.join(clinic_card(c,k['slug']) for c in cl) if cl else ''
    body=hero('Veterinär i %s'%nm)+'<div class="wrap content">'+intro+cards+st+kommun_text(nm,n)+aff_box('veterinar-online' if n==0 else '')+'<p class="small">Saknas din klinik eller stämmer inte uppgifterna? <a href="/anslut-klinik/">Skicka in en klinik eller rättning</a>.</p></div>'
    page(path,'Veterinär %s – kliniker och kontakt | Veterinärkartan.se'%nm if n else 'Veterinär %s | Veterinärkartan.se'%nm,('Veterinär i %s: %d klinik%s med adress, telefon och webbplats.'%(nm,n,'er' if n!=1 else '')) if n else 'Veterinär i %s: ingen klinik registrerad ännu.'%nm,body,crumbs=[('Kommuner','/kommuner/'),(lan_short(k['lan']),LURL[k['lan']]),(nm,None)],noindex=(n==0))
# ---------- län ----------
def lan_text(l):
    N=esc(lan_short(l))
    return ('<div class="seotext">'
    '<h2>Hitta veterinär i %(N)s</h2>'
    '<p>Här samlar Veterinärkartan.se veterinärer och djurkliniker i %(N)s län. Välj kommun i listan ovan för att se klinikerna på just din ort, eller titta bland alla kliniker i länet.</p>'
    '<h2>Så hittar du rätt veterinär i %(N)s</h2>'
    '<p>Det viktigaste är att veterinären kan just ditt djur. Vissa kliniker tar bara emot smådjur som hundar och katter, andra har inriktning på hästar eller lantbruksdjur. Läs på klinikens webbplats eller ring och fråga innan du bokar.</p>'
    '<h2>Bokning och priser</h2>'
    '<p>Du bokar tid direkt hos kliniken, via dess webbplats, e-post eller telefon. Veterinärkartan.se tar inte emot bokningar. Det är fri prissättning, så klinikerna sätter sina egna priser och de kan skilja sig åt.</p>'
    '<h2>Akut veterinär i %(N)s</h2>'
    '<p>Behöver ditt djur akut hjälp? Kontakta en klinik eller jourhavande djurklinik i närheten så fort som möjligt, och ring gärna först så att du vet att de kan ta emot ditt djur.</p>'
    '</div>')%{'N':N}
for l,ks in sorted(LANS.items()):
    nm=lan_short(l); ks=sorted(ks,key=lambda x:x['kommun'])
    seen={}; 
    for k in ks:
        for c in BYK.get(k['slug'],[]): seen.setdefault(c['slug'],(c,k['slug']))
    n=len(seen)
    chips='<div class="chips">%s</div>'%''.join('<a href="/veterinarer/kommun/%s/">%s%s</a>'%(k['slug'],esc(k['kommun']),' (%d)'%len(BYK[k['slug']]) if BYK.get(k['slug']) else '') for k in ks)
    cards='<h2>Kliniker i %s</h2><div class="cards">%s</div>'%(esc(nm),''.join(clinic_card(c,ks_) for c,ks_ in seen.values())) if n else ''
    lede='<p class="lede">Här hittar du %d veterinärklinik%s i %s län, fördelat på %d kommuner.</p>'%(n,'er' if n!=1 else '',esc(nm),len(ks)) if n else '<p class="lede">Vi har ännu ingen klinik registrerad i %s län.</p>'%esc(nm)
    body=hero('Veterinär i %s'%nm)+'<div class="wrap content">'+lede+'<h2>Välj kommun i %s län</h2>'%esc(nm)+chips+cards+lan_text(l)+aff_box('')+'<p class="small"><a href="/kommuner/">Alla kommuner</a> · <a href="/anslut-klinik/">Anslut din klinik</a></p></div>'
    page(LURL[l],'Veterinär %s – kliniker i hela länet | Veterinärkartan.se'%nm,'Veterinär i %s: hitta veterinärkliniker i %d kommuner i %s län, med adress, telefon och webbplats.'%(nm,len(ks),nm),body,crumbs=[('Kommuner','/kommuner/'),(nm,None)],noindex=(n==0))
# ---------- kliniker ----------
for k in KL:
    nm=KN.get(k['kommun_slug'],''); path='/veterinarer/%s/'%k['slug']
    MAPJS=("<script>document.querySelectorAll('.mapbox .mapbtn').forEach(function(b){b.addEventListener('click',function(){var m=b.parentNode,f=document.createElement('iframe');f.src=m.getAttribute('data-src');f.loading='lazy';f.title='Karta';f.setAttribute('referrerpolicy','no-referrer-when-downgrade');m.insertBefore(f,m.firstChild);b.style.display='none'})})</script>") if k['adress'] else ''
    rows=''.join('<tr><th>%s</th><td>%s</td></tr>'%(a,b) for a,b in [('Adress',esc(k['adress'])),('Telefon','<a href="tel:%s">%s</a>'%(re.sub(r'[^\d+]','',k['telefon']),esc(k['telefon'])) if k['telefon'] else ''),('Webbplats','<a href="%s" rel="nofollow noopener" target="_blank">%s</a>'%(esc(ext(k['webb'])),esc(re.sub(r'^https?://(www\.)?','',k['webb']).rstrip('/'))) if k['webb'] else ''),('E-post','<a href="mailto:%s">%s</a>'%(esc(k['epost']),esc(k['epost'])) if k['epost'] else ''),('Kommun','<a href="/veterinarer/kommun/%s/">%s</a>'%(k['kommun_slug'],esc(nm)))] if b)
    others=[c for c in BYK.get(k['kommun_slug'],[]) if c['slug']!=k['slug']][:4]
    oth='<h2>Fler veterinärer i %s</h2><div class="cards">%s</div>'%(esc(nm),''.join(clinic_card(c) for c in others)) if others else ''
    desc=k['beskrivning']
    sch={"@context":"https://schema.org","@type":"VeterinaryCare","name":k['klinik'],"url":DOM+path}
    if k['adress']: sch["address"]={"@type":"PostalAddress","streetAddress":k['adress'],"addressCountry":"SE"}
    if k['telefon']: sch["telephone"]=k['telefon']
    if k['beskrivning']: sch["description"]=k['beskrivning'][:300]
    from urllib.parse import quote_plus
    mapq=quote_plus('%s, %s, Sverige'%(k['klinik'],k['adress'])) if k['adress'] else ''
    mapbox=('<div class="mapbox" data-src="https://www.google.com/maps?q=%s&amp;output=embed"><button type="button" class="btn mapbtn">Visa karta</button> <a class="btn btn-out" href="https://www.google.com/maps/dir/?api=1&amp;destination=%s" rel="nofollow noopener" target="_blank">Vägbeskrivning</a><p class="small">När du klickar på Visa karta laddas en karta från Google Maps. Google kan då sätta cookies.</p></div>'%(mapq,mapq)) if mapq else ''
    body=hero(k['klinik'],'Veterinär i %s'%nm)+'<div class="wrap content"><table class="facts">%s</table>%s%s%s%s<p class="small">Uppgifterna kan ha ändrats, kontrollera med kliniken. Fel uppgifter? <a href="/anslut-klinik/">Meddela oss</a>. Senast uppdaterad %s.</p></div>'%(rows,mapbox,'<h2>Om kliniken</h2><p>%s</p>'%esc(desc) if desc else '',oth,MAPJS,esc(k['verifierad']))
    page(path,'%s – veterinär i %s | Veterinärkartan.se'%(k['klinik'],nm),('%s i %s. %s'%(k['klinik'],nm,k['adress']+'. ' if k['adress'] else '')+(plain(desc,90) if desc else 'Kontaktuppgifter och information.'))[:158],body,schema=sch,crumbs=[('Kommuner','/kommuner/'),(nm,'/veterinarer/kommun/%s/'%k['kommun_slug']),(k['klinik'],None)])
# ---------- listor ----------
LCHIPS=''.join('<a href="%s">%s</a>'%(LURL[l],esc(lan_short(l))) for l in sorted(LANS))
byl={}
for k in sorted(KOM,key=lambda x:x['kommun']): byl.setdefault(k['kommun'][0].upper(),[]).append(k)
lst=''.join('<h2>%s</h2><ul class="cols">%s</ul>'%(l,''.join('<li><a href="/veterinarer/kommun/%s/">%s</a> <span class="n">%s</span></li>'%(k['slug'],esc(k['kommun']),len(BYK.get(k['slug'],[])) or '') for k in ks)) for l,ks in byl.items())
page('/kommuner/','Veterinär i alla Sveriges kommuner | Veterinärkartan.se','Hitta veterinär i din kommun. Alla 290 kommuner med veterinärkliniker, adress och telefon.',hero('Veterinär i din kommun','Välj kommun så ser du veterinärerna där')+'<div class="wrap content"><h2>Välj län</h2><div class="chips">%s</div>'%LCHIPS+lst+'</div>',crumbs=[('Kommuner',None)])
page('/veterinarer/','Alla veterinärkliniker | Veterinärkartan.se','Alla veterinärkliniker på Veterinärkartan, sorterade efter kommun.',hero('Alla veterinärkliniker')+'<div class="wrap content"><div class="cards">%s</div></div>'%''.join(clinic_card(k) for k in KL),crumbs=[('Kliniker',None)])
# ---------- blogg ----------
CATN={'hund':'Hund','katt':'Katt','hast':'Häst','kanin':'Kanin','recept':'Hundmat recept','nyheter':'Nyheter','okategoriserade':'Övrigt'}
def pcard(p):
    th='<a href="/%s/"><img src="%s" alt="" loading="lazy"></a>'%(p['slug'],p['thumb']) if p['thumb'] and exists(p['thumb']) else ''
    return '<article class="pcard">%s<h3><a href="/%s/">%s</a></h3><p class="small">%s</p><p>%s</p></article>'%(th,p['slug'],esc(p['title']),p['date'],esc(plain(p['body'],130)))
page('/blogg/','Blogg om hund, katt och veterinärer | Veterinärkartan.se','Artiklar om hundar, katter, veterinärbesök, djurförsäkring och mycket mer.',hero('Blogg','Artiklar för dig som har djur')+'<div class="wrap content"><div class="chips">%s</div><div class="pgrid">%s</div></div>'%(''.join('<a href="/kategori/%s/">%s</a>'%(c,n) for c,n in CATN.items() if any(c in p['cats'] for p in POSTS)),''.join(pcard(p) for p in POSTS)),crumbs=[('Blogg',None)])
for c,n in CATN.items():
    ps=[p for p in POSTS if c in p['cats']]
    if ps: page('/kategori/%s/'%c,'%s – artiklar | Veterinärkartan.se'%n,'Artiklar i kategorin %s.'%n,hero(n)+'<div class="wrap content"><div class="pgrid">%s</div></div>'%''.join(pcard(p) for p in ps),crumbs=[('Blogg','/blogg/'),(n,None)])
AFFMAP=[(('katt','vattenfont'),'butik'),(('djurforsakring','forsakring'),'djurforsakring')]
for p in POSTS:
    body=clean(p['body'])
    th='<img class="feat" src="%s" alt="" loading="lazy">'%p['thumb'] if p['thumb'] and exists(p['thumb']) else ''
    related=[q for q in POSTS if q['slug']!=p['slug'] and set(q['cats'])&set(p['cats'])][:3]
    rel='<h2>Fler artiklar</h2><div class="pgrid">%s</div>'%''.join(pcard(q) for q in related) if related else ''
    box=''
    if 'katt' in p['cats']: box='<aside class="affbox"><h2>Tips till katten</h2><p>Se vårt urval av vattenfontäner och tillbehör till katt.</p><p><a class="btn" href="/produkt-kategori/vattenfontan-katt/">Till butiken</a></p></aside>'
    elif 'hund' in p['cats']: box=aff_box('djurforsakring')
    sch={"@context":"https://schema.org","@type":"Article","headline":p['title'],"datePublished":p['date'],"author":{"@type":"Organization","name":"Veterinärkartan.se"},"publisher":{"@type":"Organization","name":"Veterinärkartan.se"},"mainEntityOfPage":DOM+'/%s/'%p['slug']}
    if p['thumb'] and exists(p['thumb']): sch['image']=DOM+p['thumb']
    page('/%s/'%p['slug'],p['mtitle'] or p['title']+' | Veterinärkartan.se',p['mdesc'] or plain(p['body']),hero(p['title'])+'<article class="wrap content post">%s<p class="small">Publicerad %s</p>%s%s</article><section class="wrap content">%s</section>'%(th,p['date'],body,box,rel),schema=sch,crumbs=[('Blogg','/blogg/'),(p['title'],None)],og_img=p['thumb'] if p['thumb'] and exists(p['thumb']) else '')
# ---------- sidor ----------
PURL={'beagle':'/hundraser/beagle/'}
for sl,pg in PAGES.items():
    if sl=='kontakta-oss': continue
    extra=aff_box('djurforsakring') if sl=='djurforsakring' else aff_box('veterinar-online') if sl=='veterinar-online' else ''
    page(PURL.get(sl,'/%s/'%sl),'%s | Veterinärkartan.se'%pg['title'],plain(pg['body']),hero(pg['title'])+'<div class="wrap content">%s%s</div>'%(clean(pg['body']),extra),crumbs=[(pg['title'],None)])
ko=clean(PAGES['kontakta-oss']['body'])
page('/kontakta-oss/','Kontakta oss | Veterinärkartan.se','Kontakta Veterinärkartan.se.',hero('Kontakta oss')+'<div class="wrap content">%s</div>'%ko,crumbs=[('Kontakta oss',None)])
form=CFG.get('klinikformulär','').strip()
fb=('<p><a class="btn" href="%s" target="_blank" rel="noopener">Anslut eller rätta din klinik</a></p>'%esc(form)) if form else '<p class="small">Formuläret öppnar snart. Under tiden kan du höra av dig via <a href="/kontakta-oss/">Kontakta oss</a>.</p>'
page('/anslut-klinik/','Anslut din veterinärklinik | Veterinärkartan.se','Anslut din veterinärklinik till Veterinärkartan.se. Skicka in uppgifterna så granskar vi och lägger upp kliniken.',hero('Anslut din klinik','Gratis. Vi granskar uppgifterna innan kliniken publiceras.')+'<div class="wrap content"><p>På Veterinärkartan hittar djurägare veterinärer i sin kommun. Skicka in uppgifterna om din klinik så granskar vi dem och lägger upp kliniken på rätt kommunsida.</p><h2>Så går det till</h2><ol><li>Fyll i formuläret med klinikens namn, kommun, adress, telefon, webbplats, e-post och en kort beskrivning.</li><li>Vi granskar uppgifterna.</li><li>När de är godkända publiceras kliniken på sin kommunsida och får en egen sida.</li></ol><h2>Rätta uppgifter</h2><p>Har din klinik redan en sida men uppgifterna stämmer inte? Skicka in samma formulär med rättningen.</p>'+fb+'</div>',crumbs=[('Anslut din klinik',None)])
# ---------- butik ----------
PCAT={'vattenfontan-katt':'Vattenfontän till katt','promenad':'Promenad'}
def prod(p): return '<article class="card prod"><h3>%s</h3>%s<p>%s</p><p><a class="btn" href="%s" rel="sponsored nofollow noopener" target="_blank">Till butiken</a></p></article>'%(esc(p['namn']),'<p class="price">%s kr</p>'%esc(p['pris'].split('.')[0]) if p['pris'] else '',esc(plain(p['text'],120)),esc(p['lank']))
cats=[c for c in PCAT if any(p['kategori']==c for p in PROD)]
page('/butik/','Butik – tillbehör till hund och katt | Veterinärkartan.se','Vårt urval av produkter till hund och katt, bland annat vattenfontäner till katt.',hero('Butik','Utvalda produkter till hund och katt')+'<div class="wrap content"><p class="small">Produkterna säljs av externa butiker. Länkarna är annonslänkar.</p><div class="chips">%s</div></div>'%''.join('<a href="/produkt-kategori/%s/">%s (%d)</a>'%(c,PCAT[c],sum(1 for p in PROD if p['kategori']==c)) for c in cats),crumbs=[('Butik',None)])
for c in cats:
    page('/produkt-kategori/%s/'%c,'%s | Veterinärkartan.se'%PCAT[c],'Utvalda produkter i kategorin %s.'%PCAT[c].lower(),hero(PCAT[c])+'<div class="wrap content"><p class="small">Produkterna säljs av externa butiker. Länkarna är annonslänkar.</p><div class="cards grid3">%s</div></div>'%''.join(prod(p) for p in PROD if p['kategori']==c),crumbs=[('Butik','/butik/'),(PCAT[c],None)])
# ---------- startsida ----------
TOP=['stockholm','goteborg','malmo','uppsala','linkoping','norrkoping','orebro','helsingborg','jonkoping','lund','halmstad']
search=json.dumps([[k['kommun'],k['slug']] for k in KOM],ensure_ascii=False)
home=('<section class="hero big"><div class="wrap"><h1>Hitta veterinär i din kommun</h1><p>Adress, telefon och webbplats till veterinärkliniker i hela Sverige.</p>'
 '<div class="search"><input id="q" type="search" placeholder="Skriv din kommun, till exempel Stockholm" autocomplete="off" aria-label="Sök kommun"><ul id="res"></ul></div></div></section>'
 '<section class="wrap content"><h2>Populära orter</h2><div class="chips">%s</div>'%''.join('<a href="/veterinarer/kommun/%s/">Veterinär %s</a>'%(s,KN[s]) for s in TOP if s in KN)
 +'<p><a href="/kommuner/">Visa alla %d kommuner</a></p>'%len(KOM)
 +'<h2>Veterinär i ditt län</h2><div class="chips">%s</div>'%LCHIPS
 +'<h2>Senaste artiklarna</h2><div class="pgrid">%s</div>'%''.join(pcard(p) for p in POSTS[:6])
 +'<div class="cta"><h2>Driver du en veterinärklinik?</h2><p>Anslut din klinik gratis så hittar djurägare dig.</p><p><a class="btn" href="/anslut-klinik/">Anslut din klinik</a></p></div></section>'
 '<script>var K=%s;var q=document.getElementById("q"),r=document.getElementById("res");function n(s){return s.toLowerCase()}q.addEventListener("input",function(){var v=n(q.value.trim());r.innerHTML="";if(!v)return;K.filter(function(k){return n(k[0]).indexOf(v)===0}).slice(0,8).forEach(function(k){var li=document.createElement("li"),a=document.createElement("a");a.href="/veterinarer/kommun/"+k[1]+"/";a.textContent="Veterinär "+k[0];li.appendChild(a);r.appendChild(li)})});</script>'%search)
page('/','Veterinärkartan.se – hitta veterinär i din kommun','Hitta veterinär i din kommun. Veterinärkliniker i hela Sverige med adress, telefon och webbplats.',home,schema={"@context":"https://schema.org","@type":"WebSite","name":"Veterinärkartan.se","url":DOM+"/"})
# ---------- 404, robots, sitemap, htaccess ----------
_p404=hero('Sidan finns inte','Vi hittar inte sidan du letar efter. Den kan ha flyttat eller tagits bort.')+'<div class="wrap content"><p>Hitta rätt veterinär genom att välja ort eller län här nedan.</p><p><a class="btn" href="/">Till startsidan</a> <a class="btn" href="/kommuner/">Alla kommuner</a></p><h2>Populära orter</h2><div class="chips">%s</div><h2>Välj län</h2><div class="chips">%s</div><p><a href="/kommuner/">Alla kommuner</a> · <a href="/blogg/">Blogg</a> · <a href="/kontakta-oss/">Kontakta oss</a></p></div>'%(''.join('<a href="/veterinarer/kommun/%s/">Veterinär %s</a>'%(s_,KN[s_]) for s_ in TOP if s_ in KN),LCHIPS)
page('/_404/','Sidan finns inte | Veterinärkartan.se','Sidan finns inte.',_p404,noindex=True)
shutil.move('_404/index.html','404.html'); shutil.rmtree('_404')
open('robots.txt','w').write('User-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n'%DOM)
open('sitemap.xml','w',encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n'%''.join('<url><loc>%s%s</loc></url>\n'%(DOM,u) for u in sorted(set(PAGES_URLS))))
R=[('/veterinarer/sprinkles-cupcakes-4','/veterinarer/ockelbo-veterinarpraktik/'),('/veterinarer/kommun/overtarnea','/veterinarer/kommun/overtornea/'),('/nyhetsbrev','/'),('/lediga-jobb-veterinarer','/'),('/publicera-jobb-for-veterinarer','/'),('/jobb-dashboard','/'),('/login','/'),('/search-for','/'),('/sitemap_index.xml','/sitemap.xml'),('/veterinarer/saknar-du-en-klinik-i-denna-kommun','/anslut-klinik/'),('/veterinarer/kommun/software','/kommuner/'),('/veterinarer/kommun/dessert','/kommuner/'),('/veterinarer/kommun/partners','/kommuner/'),('/veterinarer/kommun/nossebro','/veterinarer/kommun/essunga/'),('/veterinarer/kommun/hammerdal','/veterinarer/kommun/stromsund/'),('/veterinarer/kommun/orbyhus','/veterinarer/kommun/tierp/'),('/veterinarer/kommun/saknar-du-en-klinik-i-denna-kommun','/kommuner/'),('/veterinarer/kommun','/kommuner/'),('/hundraser/beagle','/hundraser/beagle/'),('/veterinaren-nu','/veterinaren-nu/')]
ht='ErrorDocument 404 /404.html\nErrorDocument 403 /404.html\nOptions -Indexes\nRewriteEngine On\nRewriteCond %{HTTPS} !=on\nRewriteRule ^ https://%{HTTP_HOST}%{REQUEST_URI} [L,R=301]\n'+''.join('Redirect 301 %s %s\n'%r for r in R if r[0] not in('/veterinaren-nu','/hundraser/beagle','/veterinarer/kommun'))+'RedirectMatch 301 ^/veterinarer/(lan|kommun)/?$ /kommuner/\nRedirectMatch 301 ^/produkt/.* /butik/\nRedirectMatch 301 ^/listing-pricing-plan/.* /anslut-klinik/\nRedirectMatch 301 ^/ninja-table/.* /\nRedirectMatch 301 ^/category/([a-z0-9-]+)/?$ /kategori/$1/\nRedirectMatch 301 ^/(?:tag|author)/.* /blogg/\nRedirectMatch 301 ^/blogg/page/.* /blogg/\n'+'# Testdomänen ska inte indexeras\nSetEnvIfNoCase Host ^test\\. NOINDEX\n<IfModule mod_headers.c>\nHeader set X-Robots-Tag "noindex, nofollow" env=NOINDEX\n</IfModule>\nRewriteCond %{HTTP_HOST} ^test\\. [NC]\nRewriteRule ^robots\\.txt$ /robots-test.txt [L]\n'
open('.htaccess','w').write(ht)
open('robots-test.txt','w').write('User-agent: *\nDisallow: /\n')
print('sidor',len(set(PAGES_URLS)),'kliniker',len(KL),'kommuner',len(KOM),'tomma kommuner',sum(1 for k in KOM if not BYK.get(k['slug'])),'inlägg',len(POSTS),'produkter',len(PROD))
