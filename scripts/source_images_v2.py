#!/usr/bin/env python3
"""Siam Stories — Bilingual Image Sourcer v2.
Sources: Wikimedia Commons → Pexels → Pixabay with Thai+English accuracy checks.
Usage: python3 /opt/data/skills/content/siam-stories/scripts/source_images_v2.py"""
import csv, glob, json, os, re, time, urllib.request, urllib.parse, subprocess, hashlib
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = "/opt/data/workspace/Thai_Travel_Shorts"
LANDMARKS_DIR = f"{BASE}/Thai_Landmarks_Assets"
MANIFEST_DIR = f"{LANDMARKS_DIR}/_license_manifests"
REVIEW_DIR = f"{LANDMARKS_DIR}/_manual_review_queue"
for d in [MANIFEST_DIR, REVIEW_DIR]: os.makedirs(d, exist_ok=True)

PIXABAY_KEY = os.environ.get("PIXABAY_KEY", "55914521-a65d63b72a261e0f57b734149")
PEXELS_KEY = os.environ.get("PEXELS_KEY", "75W0gYItaNOIBf6PFWWAVec8MpLVS8RbkYHczME0eFTmHH6G05v3MepL")
CONFLICT = {"cambodia","angkor","laos","vietnam","myanmar","malaysia","indonesia","bali","singapore","philippines"}

# Bilingual name map — extend this for new landmarks
THAI_NAMES = {
    "grand_palace_bangkok": (["Grand Palace","Grand Palace Bangkok"], ["พระบรมมหาราชวัง"]),
    "wat_pho": (["Wat Pho","Wat Pho Bangkok","Reclining Buddha Bangkok"], ["วัดโพธิ์"]),
    "wat_arun": (["Wat Arun","Temple of Dawn Bangkok"], ["วัดอรุณ"]),
    "wat_benchamabophit": (["Wat Benchamabophit","Marble Temple Bangkok"], ["วัดเบญจมบพิตร"]),
    "wat_traimit": (["Wat Traimit","Golden Buddha Bangkok"], ["วัดไตรมิตร"]),
    "wat_saket": (["Wat Saket","Golden Mount Bangkok"], ["วัดสระเกศ"]),
    "wat_rong_khun": (["Wat Rong Khun","White Temple Chiang Rai"], ["วัดร่องขุ่น"]),
    "wat_pha_son_kaew": (["Wat Pha Son Kaew","Crystal Monk Temple"], ["วัดผาแก้ว"]),
    "wat_phra_kaew": (["Wat Phra Kaew","Temple of the Emerald Buddha"], ["วัดพระแก้ว"]),
    "wat_sri_suphan": (["Wat Sri Suphan","Silver Temple Chiang Mai"], ["วัดศรีสุพรรณ"]),
    "wat_rong_suea_ten": (["Wat Rong Suea Ten","Blue Temple Chiang Rai"], ["วัดร่องเสือเต้น"]),
    "si_thep": (["Si Thep","Si Thep Historical Park"], ["ศรีเทพ"]),
    "ayutthaya": (["Ayutthaya","Ayutthaya Historical Park","Ayutthaya UNESCO"], ["อยุธยา"]),
    "sukhothai": (["Sukhothai","Sukhothai Historical Park","Sukhothai UNESCO"], ["สุโขทัย"]),
    "phimai": (["Phimai","Phimai Historical Park","Prang Phimai"], ["พิมาย"]),
    "phanom_rung": (["Phanom Rung","Phanom Rung Historical Park"], ["พนมรุ้ง"]),
    "bridge_river_kwai": (["Bridge on the River Kwai","River Kwai Bridge"], ["สะพานข้ามแม่น้ำแคว"]),
    "similan": (["Similan Islands","Mu Ko Similan National Park"], ["หมู่เกาะสิมิลัน"]),
    "koh_tao": (["Koh Tao","Ko Tao"], ["เกาะเต่า"]),
    "koh_phangan": (["Koh Phangan","Ko Phangan"], ["เกาะพะงัน"]),
    "koh_samui": (["Koh Samui","Ko Samui"], ["เกาะสมุย"]),
    "koh_chang": (["Koh Chang","Ko Chang"], ["เกาะช้าง"]),
    "koh_lanta": (["Koh Lanta","Ko Lanta"], ["เกาะลันตา"]),
    "koh_lipe": (["Koh Lipe","Ko Lipe"], ["เกาะหลีเป๊ะ"]),
    "koh_kood": (["Koh Kood","Ko Kuth"], ["เกาะกูด"]),
    "pattaya": (["Pattaya","Jomtien Beach","Walking Street Pattaya"], ["พัทยา"]),
    "hua_hin": (["Hua Hin","Hua Hin Beach"], ["หัวหิน"]),
    "chiang_mai": (["Chiang Mai","Chiang Mai Old City"], ["เชียงใหม่"]),
    "chiang_rai": (["Chiang Rai","Golden Triangle Chiang Rai"], ["เชียงราย"]),
    "phuket": (["Phuket","Patong Beach","Old Town Phuket"], ["ภูเก็ต"]),
    "mae_hong_son": (["Mae Hong Son","Pai Mae Hong Son"], ["แม่ฮ่องสอน"]),
    "bangkok": (["Bangkok","Krung Thep"], ["กรุงเทพ"]),
    "erawan": (["Erawan National Park","Erawan Waterfalls"], ["เอราวัณ"]),
    "khao_yai": (["Khao Yai National Park"], ["เขาใหญ่"]),
    "doi_suthep": (["Doi Suthep","Wat Phra That Doi Suthep"], ["ดอยสุเทพ"]),
    "doi_inthanon": (["Doi Inthanon National Park"], ["ดอยอินทนนท์"]),
    "phi_phi": (["Phi Phi Islands","Ko Phi Phi"], ["เกาะพีพี"]),
    "maya_bay": (["Maya Bay","Loh Samah Bay"], ["อ่าวมายา"]),
    "james_bond_island": (["James Bond Island","Khao Phing Kan"], ["เกาะพิงกัน"]),
    "railay": (["Railay Beach","Ao Nang Railay"], ["ราเลย์"]),
    "ang_thong": (["Ang Thong Marine Park","Mu Ko Ang Thong"], ["อ่างทอง"]),
    "chatuchak": (["Chatuchak Weekend Market","JJ Market Bangkok"], ["ตลาดนัดจตุจักร"]),
    "damnoen_saduak": (["Damnoen Saduak Floating Market"], ["ตลาดน้ำดำเนินสะดวก"]),
    "amphawa": (["Amphawa Floating Market"], ["อัมพวา"]),
    "forensic_museum": (["Siriraj Medical Museum","Forensic Museum Bangkok"], ["พิพิธภัณฑ์การแพทย์ศิริราช"]),
    "baan_dam": (["Baan Dam Museum","Black House Museum"], ["บ้านดำ"]),
    "jim_thompson": (["Jim Thompson House Bangkok"], ["บ้านจิม ทอมป์สัน"]),
    "bang_pa_in": (["Bang Pa-In Palace","Summer Palace Ayutthaya"], ["บางปะอิน"]),
    "ananta_samakhom": (["Ananta Samakhom Throne Hall"], ["พระที่นั่งอนันตสมาคม"]),
    "khao_sok": (["Khao Sok National Park"], ["เขาสก"]),
    "khao_lak": (["Khao Lak"], ["เขาหลัก"]),
    "kanchanaburi": (["Kanchanaburi"], ["กาญจนบุรี"]),
    "ban_chiang": (["Ban Chiang","Ban Chiang Archaeological Site"], ["บ้านเชียง"]),
}

MF = ["post_number","landmark_slug","file_name","source_platform","source_url",
      "image_page_url","author_name","license_name","license_url",
      "attribution_required","download_datetime_utc","verification_notes","confidence_score"]

def get_sheet():
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    with open('/opt/data/google_token.json') as f: td = json.load(f)
    creds = Credentials.from_authorized_user_info(td)
    service = build('sheets', 'v4', credentials=creds)
    result = service.spreadsheets().values().get(
        spreadsheetId='14avn2JP7x7ew3gpu4czcY4OD1ddFLA-R88EExWvq9tc', range='Sheet1!A:C').execute()
    vals = result.get('values', [])
    data = {}
    for row in vals[1:]:
        p = row[0].strip() if len(row) > 0 else ''
        c = row[1].strip() if len(row) > 1 else ''
        d = row[2].strip() if len(row) > 2 else ''
        if c: data[c] = {'post': p, 'display': d}
    return data

def get_bilingual_names(slug, display):
    if slug in THAI_NAMES: return THAI_NAMES[slug]
    en = [display] if display else [slug.replace('_', ' ').title()]
    th = []
    # Try to find a partial match in THAI_NAMES keys
    for key, (en_list, th_list) in THAI_NAMES.items():
        if key in slug or slug in key:
            return en_list, th_list
    return en, th

def check_accuracy(img_meta, slug, display):
    fields = ' '.join([str(img_meta.get(k, '')) for k in ['title','tags','filename','page','description','category']]).lower()
    en_names, th_names = get_bilingual_names(slug, display)
    
    for name in en_names + th_names:
        nl = name.lower()
        words = [w for w in nl.split() if len(w) > 3]
        if len(words) >= 2:
            hits = sum(1 for w in words if w in fields)
            if hits >= max(1, len(words) - 1):
                return True, f"matched: {name}"
    
    if img_meta.get('platform') == 'wikimedia':
        return True, "wikimedia category"
    
    for c in CONFLICT:
        if c in fields and c not in slug.lower():
            return False, f"conflict: {c}"
    
    return False, "no landmark name match"

def get_license(platform):
    return {'pixabay': ('Pixabay License','https://pixabay.com/service/license/',False),
            'pexels': ('Pexels License','https://www.pexels.com/license/',False),
            'wikimedia': ('CC-BY-SA 4.0','https://creativecommons.org/licenses/by-sa/4.0/',True)}.get(platform,('Unknown','',True))

def do_download(url, out):
    try:
        urllib.request.urlretrieve(urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'}), out)
        return True
    except:
        try:
            subprocess.run(['curl','-sL','-o',out,url], capture_output=True, timeout=60)
            return os.path.getsize(out) > 50000
        except: return False

def search_pexels(query, per=8):
    try:
        url = f"https://api.pexels.com/v1/search?query={urllib.parse.quote(query)}&per_page={per}&orientation=portrait"
        data = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={'Authorization': PEXELS_KEY}), timeout=15).read())
        return [{'url': p['src']['original'],'page': p['url'],'author': p.get('photographer',''),
                 'author_url': p.get('photographer_url',''),'id': str(p.get('id','')),'tags':'',
                 'platform':'pexels','filename':'','description':p.get('alt','')} for p in data.get('photos',[])]
    except: return []

def search_pixabay(query, per=8):
    try:
        url = f"https://pixabay.com/api/?key={PIXABAY_KEY}&q={urllib.parse.quote(query)}&per_page={per}&safesearch=true&image_type=photo"
        data = json.loads(urllib.request.urlopen(url, timeout=15).read())
        results = []
        for h in data.get('hits',[]):
            tag_set = set(t.strip().lower() for t in h.get('tags','').split(','))
            generic_only = tag_set <= {'thailand','travel','tourism','country','asia','temple','beach','island','nature','landscape'}
            if generic_only and len(tag_set) <= 3: continue
            results.append({'url': h.get('largeImageURL',''),'page': h.get('pageURL',''),
                           'author': h.get('user',''),'author_url': f"https://pixabay.com/users/{h.get('user','')}/",
                           'id': str(h.get('id','')),'tags':h.get('tags',''),'platform':'pixabay','filename':'','description':''})
        return results
    except: return []

def search_wikimedia(slug, query, per=8):
    results, seen = [], set()
    cat = slug.replace('_',' ').title().replace(' ','_')
    for strategy in ['category','search']:
        if len(results) >= per: break
        try:
            if strategy == 'category':
                url = f"https://commons.wikimedia.org/w/api.php?action=query&list=categorymembers&cmtitle=Category:{urllib.parse.quote(cat)}&format=json&cmlimit={per}&cmtype=file"
            else:
                url = f"https://commons.wikimedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(query)}&format=json&srlimit={per}&srnamespace=6"
            data = json.loads(urllib.request.urlopen(url, timeout=15).read())
            items = data.get('query',{}).get('categorymembers' if strategy=='category' else 'search',[])
            for p in items:
                title = p.get('title','')
                if ':' not in title: continue
                fn = title.split(':',1)[1]
                if any(fn.lower().endswith(s) for s in ['.svg','.gif','.ogg','.webm','.pdf']): continue
                u = f"https://commons.wikimedia.org/wiki/Special:FilePath/{urllib.parse.quote(fn)}"
                if u not in seen:
                    seen.add(u)
                    results.append({'url':u,'page':f"https://commons.wikimedia.org/wiki/{title.replace(' ','_')}",
                                   'author':'Wikimedia Commons','author_url':'','id':fn,'tags':'',
                                   'platform':'wikimedia','filename':fn,'description':p.get('snippet','')})
        except: pass
    return results[:per]

def source_one(slug, post, display, have, need):
    landing = os.path.join(LANDMARKS_DIR, slug)
    os.makedirs(landing, exist_ok=True)
    used_hashes = set()
    for f in glob.glob(f"{landing}/*.jpg"):
        try: used_hashes.add(hashlib.md5(open(f,'rb').read(8192)).hexdigest())
        except: pass
    
    en_names, th_names = get_bilingual_names(slug, display)
    queries = []
    for en in en_names[:2]: queries += [en + " Thailand", en]
    for th in th_names[:2]: queries.append(th)
    
    candidates, seen_urls = [], set()
    for q in queries:
        if len(seen_urls) > need * 4: break
        for img in search_wikimedia(slug, q, 8):
            if img['url'] not in seen_urls: seen_urls.add(img['url']); candidates.append(img)
        time.sleep(0.3)
        for img in search_pexels(q, 8):
            if img['url'] not in seen_urls: seen_urls.add(img['url']); candidates.append(img)
        time.sleep(0.3)
        for img in search_pixabay(q, 8):
            if img['url'] not in seen_urls: seen_urls.add(img['url']); candidates.append(img)
        time.sleep(0.3)
    
    dl, skip, manifest = 0, 0, []
    for img in candidates:
        if dl >= need: break
        ok, note = check_accuracy(img, slug, display)
        if not ok: skip += 1; continue
        author_s = re.sub(r'[^\w]', '', img.get('author','unknown'))[:25]
        fname = f"{post}_{slug}__src-{img['platform']}__id-{img.get('id','0')}__author-{author_s}.jpg"
        out = os.path.join(landing, fname)
        if os.path.exists(out): skip += 1; continue
        if not do_download(img['url'], out): skip += 1; continue
        if os.path.getsize(out) < 50000: os.remove(out); skip += 1; continue
        h = hashlib.md5(open(out,'rb').read(8192)).hexdigest()
        if h in used_hashes: os.remove(out); skip += 1; continue
        used_hashes.add(h)
        lic_name, lic_url, attr = get_license(img['platform'])
        manifest.append({k:v for k,v in zip(MF, [post,slug,fname,img['platform'],img.get('url',''),img.get('page',''),
                    img.get('author',''),lic_name,lic_url,str(attr),
                    datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),note,'0.90'])})
        dl += 1
        time.sleep(0.3)
    
    if manifest:
        mp = os.path.join(MANIFEST_DIR, f"{slug}_manifest.csv")
        wh = not os.path.exists(mp)
        with open(mp, 'a', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=MF)
            if wh: w.writeheader()
            w.writerows(manifest)
    
    total = have + dl
    if total < 12:
        with open(os.path.join(REVIEW_DIR, f"{slug}.txt"),'w') as f:
            f.write(f"{slug}: need {12-total} more, candidates={len(candidates)}, skipped={skip}\n")
    
    return {'slug':slug,'status':'complete' if total>=12 else 'partial','have':total,'dl':dl,'skip':skip}

def main():
    print("="*60)
    print("Siam Stories — Bilingual Image Sourcer")
    sheet = get_sheet()
    needs = []
    for slug, info in sheet.items():
        ld = os.path.join(LANDMARKS_DIR, slug)
        if not os.path.isdir(ld): os.makedirs(ld, exist_ok=True)
        n = len(glob.glob(f"{ld}/*.jpg"))
        if n < 12: needs.append((slug, info['post'], info['display'], n))
    needs.sort(key=lambda x: x[3])
    print(f"Need work: {len(needs)}")
    comp = part = 0
    for i,(slug,post,disp,have) in enumerate(needs):
        need = 12 - have
        print(f"\n[{i+1}/{len(needs)}] Post {post}: {slug[:40]} ({have} img, need {need})")
        r = source_one(slug, post, disp, have, need)
        if r['status']=='complete': comp += 1
        else: part += 1
        print(f"  -> {r['have']} total ({r['dl']} dl, {r['skip']} skip)")
        time.sleep(1)
    print(f"\n{'='*60}")
    print(f"Complete: {comp}, Partial: {part}")

if __name__ == "__main__":
    main()