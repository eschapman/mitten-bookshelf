import json,os,re
items=json.load(open(os.path.expanduser('~/data/all.json')))
keep=set("""804366 578580 242098 667756 599088 277782 648818 677991 499233 162987 564621 096135 084310 227214 537198 984618 343136 437092 759057 409133 801581 398319 985319 083384 349643 224177 776155 482541 057041 485785 134392 886293 793732 233865 835607 425874 218653 573241""".split())
def region(lat,lng):
    if lat>45.8: return 'upper-peninsula'
    if lat>=43.9: return 'northern-michigan'
    if lng< -85.3: return 'west-michigan' if lat>=42.55 else 'southwest-michigan'
    if lng< -83.9 or (lat>=42.55 and lng< -83.4): return 'mid-michigan' if lat>=42.55 else 'southwest-michigan'
    return 'southeast-michigan'
def slug(s): return re.sub(r'-+','-',re.sub(r'[^a-z0-9]+','-',s.lower().replace("&","and").replace("'",""))).strip('-')
days=['monday','tuesday','wednesday','thursday','friday','saturday','sunday']
def fmt(h):
    hr=h['hour'];m=h.get('minute',0);ap='am' if hr<12 else 'pm';hh=hr%12 or 12
    return f"{hh}{':%02d'%m if m else ''}{ap}"
out=[]
for i in items:
    if i['cid'][-6:] not in keep: continue
    a=i['address_info']
    wt=(i.get('work_time') or {}).get('work_hours') or {}
    tt=wt.get('timetable') or {}
    hours=None
    if tt:
        hours=[]
        for d in days:
            slots=tt.get(d)
            hours.append({'day':d.title()[:3],'hours':', '.join((f"{fmt(s['open'])} to {fmt(s['close'])}" if 'close' in s else 'Open 24 hours') for s in slots) if slots else 'Closed'})
    cats=[c.lower() for c in [i.get('category','')]+(i.get('additional_categories') or [])]
    used='used book store' in cats or 'second-hand book shop' in cats or 'sells_goods_used' in json.dumps(i.get('attributes',{}))
    new=any(c=='book store' for c in cats)
    if 'used' in i['title'].lower(): used,new=True,('both' if 'new' in i['title'].lower() else False)
    typ='both' if used and new else ('used' if used else 'new')
    status='temporarily_closed' if wt.get('current_status')=='temporarily_closed' else 'unverified'
    url=i.get('url') or None
    if url: url=re.sub(r'\?.*$','',url)
    out.append(dict(id=i['cid'],slug=slug(i['title']),name=i['title'],address=a.get('address'),city=a.get('city'),zip=a.get('zip'),
      region=region(i['latitude'],i['longitude']),lat=i['latitude'],lng=i['longitude'],phone=i.get('phone'),website=url,
      type=typ,hours=hours,description=None,status=status,source='dataforseo',last_verified_at=None,claimed=False))
out.sort(key=lambda s:(s['city'],s['name']))
json.dump(out,open(os.path.expanduser('~/site/src/data/stores.json'),'w'),indent=2,ensure_ascii=False)
from collections import Counter
print(len(out),Counter(s['region'] for s in out),Counter(s['type'] for s in out))
for s in out: print(s['region'][:6],s['city'],'|',s['name'],s['type'],s['status'])
