"""건축 영상 두 편: 햇살이 드는 도심 거실(12초, 네 컷), 푸른 저녁의 수영장 빌라(12초, 네 컷). 전문가가 완성한 형태를 받아 빛과 재질과 정원을 새로 입힌다.
실제 건축 영상과 섞은 숨김 심사에서 두 편 모두 평균이 높았다: 거실 7.4(7.0~8.0), 빌라 7.2(6.7~7.7), 실제 작품 6.3~6.6. 컷마다 멈춘 그림 한 장을 본 점수다. 까닭은 references/buildings.md.
준비(모두 연결된 컴퓨터에서, Blender 4 이상): STAGE="get"으로 받는다. 집 두 채의 파일(fbx, glb)은 맥에서 $TMPDIR/FabLibrary/번호/에 놓인다. 편집기가 그것을 들여오느라 멈춰 있으면 파일을 복사해 두고 ue.py stop, start로 다시 연다.
  blender -b -Y --python scripts/split_set.py -- modern_living_room_interior_scene.fbx ~/unreal/sets/living
  blender -b -Y --python scripts/split_set.py -- olive_court_villa_garden_night_blender.glb ~/unreal/sets/villa --topiary --drop "sz__coastal*,villa_garden__pinnae*,*trunk_10,*trunk_11,*trunk_12,*trunk_5,*live_flame"
SET: living 또는 villa. STAGE: get / look(컷마다 한가운데 한 장, 완성본 화질, 1~2분. 나무를 처음 불러올 때는 10분) / film(전편). 끝나면 scripts/finish.py --cuts 3,6,9 --mood calm
다른 집: LOOKS의 이름을 set.json의 materials로 바꾼다. 나머지 빛과 카메라는 그대로 두고 자리만 옮긴다."""
from kit.land import *; from kit import fab
import random, shutil
STAGE=globals().get("STAGE","look"); SET=globals().get("SET","living"); SETS=globals().get("SETS","~/unreal/sets/"); v4=lambda *x:unreal.Vector4(*x,1); M="mint_5220"; T="Date_palm__continuous_trunk"
GET=[('7d91d59e-ec1f-4084-9e6b-5467d68809d9', 'Modern Living Room Interior Scene', {'assetFormat': 'fbx'}), ('64fe3d2c-d279-4181-8b28-175ee8800fb0', 'Olive Court Villa - Night Garden Blender Scene', {'assetFormat': 'converted-files'}), ('a441387b-c3e0-4982-82c4-5f661ccca6dd', 'Megaplants: Aleppo Pine', {'assetFormat': 'unreal-engine', 'engineVersion': 'UE_5.8', 'distributionMethod': 'asset_pack'}), ('53f033c3-00ec-425b-b44e-65c04fdbd2b0', 'Megaplants: Ginkgo', {'assetFormat': 'unreal-engine', 'engineVersion': 'UE_5.8', 'distributionMethod': 'asset_pack'}), ('52eee7ec-6597-4046-a708-b41c81dc1206', 'Megaplants: Lavender', {'assetFormat': 'unreal-engine', 'engineVersion': 'UE_5.8', 'distributionMethod': 'asset_pack'}), ('5d88b60a-524c-4774-a9d7-7e1cd4510be6', 'Megaplants: Common Heather', {'assetFormat': 'unreal-engine', 'engineVersion': 'UE_5.8', 'distributionMethod': 'asset_pack'}), ('9b1a35f6-3e81-4548-a322-28b942f46214', 'Wild Grass', {'assetFormat': 'gltf'})]
def living():
    L={M+"001":"paint #DAD8D4 rough",M+"004":"paint #1B1714 matt",M+"005":"herringbone_parquet 210 satin",M+"156":"rough_linen 120 #A9A7A2 fabric rough chunky",M+"157":"rough_linen 60 #4B4038 fabric rough",M+"163":"rough_linen 95 #DEDAD2 fabric rough chunky",M+"169":"rough_linen 95 #DEDAD2 fabric rough chunky",M+"162":"rough_linen 95 #8E8C86 fabric rough chunky",M+"158":"velour_velvet 60 #A8603C rough",
     M+"075":"smoked_walnut_veneer 62 satin",M+"074":"paint #2B2522 gloss",M+"168":"smoked_walnut_veneer 60 satin",M+"166":"rough_linen 30 #E8E2D6 fabric rough",M+"132":"leather_white 90 #6A5B4C",M+"135":"sheer #EDEDEC .8",M+"003":"glass",M+"133":"smoked_walnut_veneer 70 satin",M+"055":"paint #171412 satin",M+"056":"paint #171412 satin",M+"064":"paint #171412 satin",M+"002":"smoked_walnut_veneer 70 satin",M+"006":"paint #B8AC9C honed",M+"059":"smoked_walnut_veneer 90 satin",M+"070":"rough_linen 50 #8A7A68 fabric",M+"111":"brass satin",M+"112":"paint #3A322B matt",M+"164":"brass satin",M+"165":"paint #2B2522 gloss",M+"119":"book_pattern 30 #3C4A3E",M+"115":"rough_linen 20 #7A2E1E fabric",M+"124":"rough_linen 20 #1E2A38 fabric",M+"122":"paint #E9E4D8 matt",M+"142":"mirror steel",M+"146":"smoked_walnut_veneer 90 satin",M+"147":"marble_01 200 honed","Mat_tKhLvsSf_0107":"smoked_walnut_veneer 60 satin","Mat_qRzHbokI_0099":"paint #DAD8D4 rough"}
    w=World("건축 거실"); d=w.bring(SETS+"living",L)
    P={q["piece"]:q for q in d["pieces"]}; B=lambda m:[(q["low"],q["high"]) for q in P.values() if m in q["materials"] and len(q["materials"])==1]
    cl,ch=max(B(M+"158"),key=lambda q:q[1][2]-q[0][2])      # 앞을 막는 안락의자는 뺀다
    for q in d["pieces"]:
        if all(q["low"][i]>cl[i]-25 and q["high"][i]<ch[i]+25 for i in (0,1)): w.remove(f"세트 {q['piece']}")
    k=w.hdri("kloofendal_48d_partly_cloudy_puresky",3,turn=60); k.light_component.recapture_sky(); D=w.dome("sunset_jhbcentral",power=9,turn=60,tint="#F4F6FA",grey=.45); D.set_actor_scale3d(V(600,600,600)); D.set_actor_location(V(-700,-300,2600),False,False)
    sun=w.add("해",unreal.DirectionalLight,(0,0,3000),R(-27,62)).light_component; put(sun,intensity=55.0,use_temperature=True,temperature=4900.0,light_source_angle=3.2,atmosphere_sun_light=False)
    for i,(at,size,yaw) in enumerate((((-760,-818,150),(230,170),90),((-1048,-520,150),(260,190),0),((-1048,-150,150),(200,190),0))): w.panel(f"창빛 {i}",size,at,yaw,900,6600,1300)      # 창으로 드는 하늘빛
    for n,at,t,sc in (("potted_plant_02",(-985,-735,0),20,1.25),("potted_plant_01",(-1003,-262,46),70,1.0),("ceramic_vase_01",(-770,-560,41),0,.75),("wooden_bowl_01",(-706,-528,38),0,.9)): w.model("식물 "+n,n,at,t,sc)
    w.expose(3.5); w.look_good(2); w.post(bloom_intensity=.35,vignette_intensity=.35,film_grain_intensity=.06,color_saturation=v4(.95,.95,.95),color_contrast=v4(1.03,1.03,1.03))
    f=Film(w,"거실 영상",24); mv=mover(w,f)
    mv("넓게",32,8,(-575,-150,92),(-600,-178,92),(-800,-610,78),(-802,-610,78)); mv("탁자",60,2.8,(-640,-398,88),(-655,-392,82),(-786,-568,48),(-790,-568,50),fo=(-770,-560,50))
    mv("의자",40,2.8,(-560,-250,104),(-585,-262,100),(-850,-700,90),(-850,-700,92),fo=(-770,-560,50)); mv("창가",58,2.8,(-700,-420,104),(-716,-432,102),(-930,-745,88),(-934,-745,88),fo=(-880,-690,80))
    return w,f
def villa():
    ST="marble_01 260 #D6CCBD rough"; WD="smoked_walnut_veneer 110 satin"; BZ="paint #1A1613 satin"
    L={T+"_1":ST,T+"_0":WD,T:"teak_veneer 90 satin",T+"_2":ST,T+"_6":BZ,T+"_9":"teak_veneer 60 satin",T+"_4":"leafy_grass 240 #4F6B2E",T+"_26":"marble_01 200 #CFC6B8 honed",T+"_25":"paint #D9D3C9 rough",T+"_27":"paint #D9D3C9 rough",T+"_28":WD,"Bronze_black_framing":BZ,"D__Burnished_espresso_bronze":BZ,"Low_iron_architectural_glazing":"glass","D__Clear_window_glazing":"glass","K__Garden_glazing":"glass",
     "2700_K_integrated_LED":"light 2700K 60","D__LED_2900_K":"light 2900K 40","K__Shelf_warm_LED":"light 2900K 30","K__Pendant_opal_diffuser":"light 2900K 12","D__Warm_chandelier_filament":"light 2700K 60","Villa_garden__Warm_concealed_channels":"light 2700K 30","Pool__warm_shielded_linear_lens":"light 2900K 25","Courtyard__Pool__circulating_water":"water #1F5058 calm 160","Courtyard__Rill__circulating_water":"water #1F5058 calm 90","Courtyard__Catch__circulating_water":"water #1F5058 calm 90"}
    w=World("건축 빌라"); d=w.bring(SETS+"villa",L,name="집"); H="qwantani_dusk_1_puresky"
    k=w.hdri(H,1.9,turn=200); put(k.light_component,light_color=unreal.Color(r=165,g=192,b=240,a=255)); k.light_component.recapture_sky(); w.dome(H,power=.95,turn=200,tint="#A3BBEA")
    for i,x in enumerate((-1100,-650,-150,200,650,1100)):
        for j,(y,z) in enumerate(((-260,330),(-700,330),(-300,740),(-700,740))): c=w.bulb(f"방빛 {i}{j}",(x,y,z),lumen=1050,kelvin=3000,r=14); put(c,attenuation_radius=900.0,cast_shadows=(i+j)%2==0)
    r=unreal.AssetRegistryHelpers.get_asset_registry(); M={}
    for a in r.get_all_assets():
        n=str(a.package_name); c=str(a.asset_class_path.asset_name)
        if c in("StaticMesh","SkeletalMesh"):
            for q in ("Tree_Aleppo_Pine_01_","Tree_Ginkgo_01_","Plant_Lavender_01_","Shrub_Heather_01_","oxwood","ydrangea","ild_Grass"):
                if q in n and "/Instances/" not in n: M.setdefault(q,[]).append(unreal.load_asset(n))
    R_=random.Random(7); g=lambda x,y: w.ground(x,y,140,400)
    def plant(tag,q,P,s0,s1):
        for i,(x,y) in enumerate(P):
            z=g(x,y)
            if M.get(q) and z is not None and z<130: w.add(f"{tag} {i}",R_.choice(M[q]),(x,y,z-3),R_.uniform(0,360),R_.uniform(s0,s1),folder="정원")
    plant("소나무","Tree_Aleppo_Pine_01_",[(R_.uniform(-4200,4200),R_.uniform(-3600,-1750)) for _ in range(22)]+[(s*R_.uniform(1900,3600),R_.uniform(-1300,1500)) for s in(-1,1) for _ in range(6)],.8,1.25)
    plant("은행","Tree_Ginkgo_01_",[(-1500,900),(1650,1150),(-1750,-100)],.55,.8)
    plant("라벤더","Plant_Lavender_01_",[(s*R_.uniform(760,1500),R_.uniform(1000,2500)) for s in(-1,1) for _ in range(90)],.9,1.4); plant("히스","Shrub_Heather_01_",[(s*R_.uniform(800,1900),R_.uniform(700,2600)) for s in(-1,1) for _ in range(40)],.9,1.5); plant("회양목","oxwood",[(s*(700+(i%2)*60),950+i*70) for s in(-1,1) for i in range(22)],.8,1.2); plant("풀","ild_Grass",[(s*R_.uniform(750,2600),R_.uniform(500,2900)) for s in(-1,1) for _ in range(420)],.6,1.1)
    fog(w,.012,.12,"#6E7E9C",0,thick=.8,anis=.5,reach=9000); w.expose(1.25); w.look_good(2); w.post(bloom_intensity=.55,vignette_intensity=.3,film_grain_intensity=.06,color_contrast=v4(1.04,1.04,1.04))
    f=Film(w,"빌라 영상",24); mv=mover(w,f)
    mv("정면",26,8,(-60,2180,176),(60,2110,176),(0,0,330),(0,0,330)); mv("비스듬히",28,8,(-1620,2050,170),(-1540,1970,166),(60,-100,320),(60,-100,320)); mv("수영장",24,8,(900,1750,150),(860,1660,146),(-350,-150,350),(-350,-150,350)); mv("라벤더 너머",45,4,(-1330,1560,118),(-1290,1500,116),(-150,-200,300),(-150,-200,300))
    return w,f
def mover(w,f):
    """느리고 고르게 미끄러지는 카메라: 자리 둘, 볼 곳 둘"""
    def mv(name,mm,ap,a0,a1,b0,b1,sec=3,fo=None): e=lambda t: ease(min(1,t/sec))*.5+t/sec*.5; m=lambda u,v:(lambda t:[p+(q-p)*e(t) for p,q in zip(u,v)]); f.take(w.camera(name,lens=mm,f=ap),sec,m(a0,a1),m(b0,b1),hand=.05,focus=fo and (lambda t:fo))
    return mv
if STAGE=="get": fab.Get(GET); print(fab.progress())
else:
    out=OUT+f"/residence_{SET}"+("" if STAGE=="film" else "_look"); shutil.rmtree(out,ignore_errors=True); World("빈 레벨"); w,f={"living":living,"villa":villa}[SET](); f.seq.set_playback_end(round(f.t*24)); breathe(); w.save(); todo=[None] if STAGE=="film" else [36,108,180,252]; now=[None]
    def tick(dt):
        if now[0] is None:
            if not todo: return {"pictures":len(os.listdir(out))}
            m=todo.pop(0); now[0]=Render(f,out,(1920,1080),samples=(1,32),warm=48,**({} if m is None else {"start":m,"end":m+1}))
        r=now[0].tick(dt)
        if r: now[0]=None; r["errors"] and print(r)
