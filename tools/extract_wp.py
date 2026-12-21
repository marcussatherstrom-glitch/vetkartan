# Plockar ut data ur WordPress-exporten (körs en gång). Användning: python3 tools/extract_wp.py export.xml
import re,html,json,csv,sys,os
src=sys.argv[1]
s=open(src,encoding='utf-8',errors='replace').read()
items=re.findall(r'<item>(.*?)</item>',s,re.S)
cd=lambda x: re.sub(r'^<!\[CDATA\[(.*)\]\]>$',r'\1',x.strip(),flags=re.S)
g=lambda i,t:(lambda m:cd(m.group(1)) if m else '')(re.search(r'<%s>(.*?)</%s>'%(t,t),i,re.S))
def meta(i): return {cd(k):cd(v) for k,v in re.findall(r'<wp:meta_key>(.*?)</wp:meta_key>\s*<wp:meta_value>(.*?)</wp:meta_value>',i,re.S)}
att={}
for i in items:
    if g(i,'wp:post_type')=='attachment':
        u=re.search(r'<wp:attachment_url>(.*?)</wp:attachment_url>',i); att[g(i,'wp:post_id')]=cd(u.group(1)) if u else ''
names={n:html.unescape(cd(t)) for n,t in re.findall(r'<category domain="listing_category" nicename="(.*?)">(.*?)</category>',s,re.S)}
tid={}
for t in re.findall(r'<wp:term>(.*?)</wp:term>',s,re.S):
    a=re.search(r'<wp:term_id>(\d+)',t); b=re.search(r'<wp:term_slug><!\[CDATA\[(.*?)\]\]>',t); tx=re.search(r'<wp:term_taxonomy><!\[CDATA\[(.*?)\]\]>',t)
    if a and b and tx and tx.group(1)=='listing_category': tid[a.group(1)]=b.group(1)
DROP={'software','overtarnea','saknar-du-en-klinik-i-denna-kommun'}
kom=sorted(((sl,nm) for sl,nm in names.items() if sl not in DROP),key=lambda x:x[1])
with open('data/kommuner.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f,delimiter=';'); w.writerow(['slug','kommun','stadstext'])
    for sl,nm in kom: w.writerow([sl,nm,''])
RENAME={'sprinkles-cupcakes-4':'ockelbo-veterinarpraktik'}
rows=[]
for i in items:
    if g(i,'wp:post_type')!='listing' or g(i,'wp:status')!='publish' or not g(i,'title'): continue
    m=meta(i); cats=[n for n in re.findall(r'<category domain="listing_category" nicename="(.*?)">',i)]
    if len(cats)>100: continue
    cats=[c for c in cats if c not in DROP]+(['overtornea'] if 'overtarnea' in cats and 'overtornea' not in cats else [])
    if not cats: continue
    prim=tid.get(m.get('_yoast_wpseo_primary_listing_category',''))
    k=prim if prim in cats else cats[0]
    txt=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',g(i,'content:encoded')))).strip()
    sl=g(i,'wp:post_name'); sl=RENAME.get(sl,sl)
    rows.append([html.unescape(g(i,'title')),sl,k,','.join(c for c in cats if c!=k),m.get('address',''),m.get('phone',''),m.get('website',''),m.get('email',''),txt,'ja',g(i,'wp:post_modified')[:10]])
rows.sort(key=lambda r:(names.get(r[2],r[2]),r[0]))
with open('data/kliniker.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f,delimiter=';'); w.writerow(['klinik','slug','kommun_slug','fler_kommuner','adress','telefon','webb','epost','beskrivning','aktiv','verifierad']); w.writerows(rows)
def up(u): return re.sub(r'-\d+x\d+(\.\w+)$',r'\1',re.sub(r'https?://veterinarkartan\.se','',u))
posts=[]
for i in items:
    if g(i,'wp:post_type')!='post' or g(i,'wp:status')!='publish': continue
    m=meta(i); th=att.get(m.get('_thumbnail_id',''),'')
    posts.append(dict(slug=g(i,'wp:post_name'),title=html.unescape(g(i,'title')),date=g(i,'wp:post_date')[:10],body=g(i,'content:encoded'),thumb=up(th) if th else '',cats=re.findall(r'domain="category" nicename="(.*?)"',i),mtitle=m.get('_yoast_wpseo_title',''),mdesc=m.get('_yoast_wpseo_metadesc','')))
posts.sort(key=lambda p:p['date'],reverse=True)
json.dump(posts,open('content/posts.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
KEEP={'veterinar-online','veterinaren-nu','djurforsakring','hundraser','beagle','kontakta-oss'}
pages=[dict(slug=g(i,'wp:post_name'),title=html.unescape(g(i,'title')) or g(i,'wp:post_name'),body=g(i,'content:encoded')) for i in items if g(i,'wp:post_type')=='page' and g(i,'wp:status')=='publish' and g(i,'wp:post_name') in KEEP]
json.dump(pages,open('content/pages.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
prods=[]
for i in items:
    if g(i,'wp:post_type')!='product' or g(i,'wp:status')!='publish': continue
    m=meta(i)
    prods.append(dict(slug=g(i,'wp:post_name'),namn=html.unescape(g(i,'title')),kategori=(re.findall(r'domain="product_cat" nicename="(.*?)"',i) or [''])[0],pris=m.get('_price',''),lank=m.get('_product_url',''),text=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',g(i,'content:encoded')))).strip(),aktiv='ja'))
with open('data/produkter.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f,delimiter=';'); w.writerow(list(prods[0].keys())); [w.writerow(list(p.values())) for p in prods]
print(len(kom),'kommuner',len(rows),'kliniker',len(posts),'inlägg',len(pages),'sidor',len(prods),'produkter')
