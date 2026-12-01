# Phase 1: download all single-page / entry-point reference sites to pool
import os, csv, time, requests
POOL='/mnt/d/h-data/ur-pool'
H={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'}
URLS=[
 ('R01','home','https://gis.uro.taipei/'),
 ('R02','progress_form','https://gis.uro.taipei/r_progress.aspx'),
 ('R03','ua_frm_query','https://gis.uro.taipei/ua_frmEasyQuery.aspx'),
 ('R04','agenda_list','https://uro.gov.taipei/cp.aspx?n=BB5DBFD036524472'),
 ('R05','public_case_list','https://uro.gov.taipei/News.aspx?n=E610C53B71AA15CA&sms=28D96A39D4881924'),
 ('R06','area_announce','https://www.gov.taipei/News_Content.aspx?n=F0DDAF49B89E9413&s=2702403D18C5C308&sms=72544237BBE4C5F6'),
 ('R06','area_zone_hub','https://uro.gov.taipei/cp.aspx?n=3C7DB2F1081E962B'),
 ('R07','udd_planmap','https://bim.udd.gov.taipei/UDDPlanMap/'),
 ('R08','urban_renewal_estimator','https://cloud.land.gov.taipei/urland/urban.html'),
 ('R09','zone_lookup','https://zone.udd.gov.taipei/'),
 ('R10','land_cloud','https://cloud.land.gov.taipei/cloud/map/'),
 ('R11','permit_entry','https://www.gov.taipei/News_Content.aspx?n=F0DDAF49B89E9413&s=F93E0A16728C7234&sms=72544237BBE4C5F6'),
 ('R12','hazard_list_page','https://cmo.gov.taipei/cp.aspx?n=4B7B63655A6565E9'),
 ('R13','nchdb','https://nchdb.boch.gov.tw/'),
 ('R14','epaper','https://epaper.land.moi.gov.tw/Home/SNEpaperKind'),
 ('R15','lvr_list','https://lvr.land.moi.gov.tw/jsp/list.jsp'),
 ('R15','lvr_index','https://lvr.land.moi.gov.tw/'),
 ('R16','lvr_guide','https://olvr.land.moi.gov.tw/jsp/guide.jsp'),
 ('R17','ur_act_1278','https://uract.nlma.gov.tw/rule/detail/1278'),
 ('R18','tp_laws','https://uro.gov.taipei/News.aspx?n=F511910B5A36351D&sms=234E13F5FE7D88EA'),
 ('R19','ua_faq','https://uro.gov.taipei/News_Content.aspx?n=5E79553CBBAE8DFB&s=7FF98C6ACD50C199&sms=87415A8B9CE81B16'),
 ('R20','p7599_forms','https://uro.gov.taipei/News_Content.aspx?n=BB6B171E7164F2ED&s=4553574C52DC6453&sms=EC399FD855697A57'),
 ('R21','p7599_faq','https://uro.gov.taipei/News_Content.aspx?n=5E79553CBBAE8DFB&s=E7A01C3EAB3DBC5D&sms=87415A8B9CE81B16'),
 ('R22','p575_faq','https://uro.gov.taipei/News_Content.aspx?n=5E79553CBBAE8DFB&s=F951F6F63B489C6C&sms=87415A8B9CE81B16'),
 ('R23','p5099_note','https://uro.gov.taipei/News_Content.aspx?n=FDB0CAB1DD42E805&s=E0946179F1CA1C47&sms=72544237BBE4C5F6'),
 ('R24','data_tp_home','https://data.taipei/'),
 ('R24','data_tp_search','https://data.taipei/api/v1/dataset?qs=%E9%83%BD%E5%B8%82%E6%9B%B4%E6%96%B0&limit=20'),
 ('R25','cna_home','https://www.cna.com.tw/'),
 ('R26','sale591','https://sale.591.com.tw/'),
 ('R27','sinyi_buy','https://www.sinyi.com.tw/buy'),
 ('R28','yungching_buy','https://buy.yungching.com.tw/'),
 ('R29','permit_img','https://img2.gov.taipei/F100/F100.aspx'),
 ('R30','ppp_home','https://pppproject.gov.taipei/'),
 ('E01','case_zhishan_east','https://uro.gov.taipei/News_Content.aspx?n=E610C53B71AA15CA&s=F35451CB8A277E83&sms=28D96A39D4881924'),
 ('E02','case_xinxing_south','https://uro.gov.taipei/News_Content.aspx?n=E610C53B71AA15CA&s=7056DE8660EA2AD4&sms=28D96A39D4881924'),
 ('E03','fuhua_hist_deal','https://price.988house.com/detail/4199213'),
 ('E04','listing_7381MN','https://www.sinyi.com.tw/buy/house/7381MN'),
 ('E05','listing_7433BD','https://www.sinyi.com.tw/buy/house/7433BD'),
]
MAN=os.path.join(POOL,'manifest.csv')
new=not os.path.exists(MAN)
with open(MAN,'a',newline='',encoding='utf-8') as mf:
    w=csv.writer(mf)
    if new: w.writerow(['ref','tag','url','status','ctype','bytes','path','err'])
    for ref,tag,u in URLS:
        d=os.path.join(POOL,ref); os.makedirs(d,exist_ok=True)
        p=os.path.join(d,f'{tag}.html')
        st='';ct='';by=0;err=''
        try:
            r=requests.get(u,headers=H,timeout=45,verify=False)
            st=r.status_code; ct=r.headers.get('content-type','')[:60]; by=len(r.content)
            open(p,'wb').write(r.content)
        except Exception as e:
            err=type(e).__name__+':'+str(e)[:80]
        w.writerow([ref,tag,u,st,ct,by,p if by else '',err])
        print(f'{ref}/{tag}: {st} {by:,}B {err}')
        time.sleep(0.7)
print('P1 DONE')
