"""건축 영상 두 편: 햇살이 드는 도심 거실(네 컷 23초), 불이 켜지는 저녁의 수영장 빌라(네 컷 20초). 전문가가 완성한 형태를 받아 빛과 재질과 정원을 새로 입힌다.
거실의 카메라는 후보를 작은 그림으로 견주어 잡았고, 빌라는 컷마다 천 곳쯤을 재어 고른다(survey, whole=): 마지막 그림에 집이 잘리지 않고 온전히 들어온다. 점수와 까닭은 references/buildings.md.
준비(모두 연결된 컴퓨터에서, Blender 4 이상): STAGE="get"으로 받는다. 집 두 채의 파일(fbx, glb)은 맥에서 $TMPDIR/FabLibrary/번호/에 놓인다. 편집기가 그것을 들여오느라 멈춰 있으면 파일을 복사해 두고 ue.py stop, start로 다시 연다.
  blender -b -Y --python scripts/split_set.py -- modern_living_room_interior_scene.fbx ~/unreal/sets/living
  blender -b -Y --python scripts/split_set.py -- olive_court_villa_garden_night_blender.glb ~/unreal/sets/villa --topiary --drop "sz__coastal*,villa_garden__pinnae*,*trunk_10,*trunk_11,*trunk_12,*trunk_5,*live_flame"
SET: living 또는 villa. STAGE: get / look(컷마다 마지막 그림 한 장, 완성본 화질, 2분. 나무를 처음 불러올 때는 10분) / film(전편, 빌라는 30분쯤). WAY: 그리는 방식(best / path 패스 트레이싱 사진, references/lighting.md). 끝나면 scripts/finish.py --cuts (찍힌 숫자) --mood calm
다른 집: living()의 L에서 이름을 set.json의 materials로 바꾸고, whole=에 온전히 보여야 할 것의 상자를 준다. 물건을 놓은 뒤에는 rest(놓기) hang(매달기) mount(벽) floats(일부러 띄우기)로 정하고 w.held()로 그대로인지 본다."""
from kit.land import *; from kit.cine import *; from kit.genres import *; from kit.acting import survey; from kit.lights import lamp; from kit import fab
import random, shutil
STAGE=globals().get("STAGE","look"); SET=globals().get("SET","living"); SETS=globals().get("SETS","~/unreal/sets/"); TRIES=globals().get("TRIES",900); WAY=globals().get("WAY","best"); v4=lambda *x:unreal.Vector4(*x,1); S=lambda move,size,sec,**k:(move,size,sec,{"hand":0,"lead":0,**k}); M="mint_5220"; T="Date_palm__continuous_trunk"
GET=[('7d91d59e-ec1f-4084-9e6b-5467d68809d9', 'Modern Living Room Interior Scene', {'assetFormat': 'fbx'}), ('64fe3d2c-d279-4181-8b28-175ee8800fb0', 'Olive Court Villa - Night Garden Blender Scene', {'assetFormat': 'converted-files'}), ('a441387b-c3e0-4982-82c4-5f661ccca6dd', 'Megaplants: Aleppo Pine', {'assetFormat': 'unreal-engine', 'engineVersion': 'UE_5.8', 'distributionMethod': 'asset_pack'}), ('53f033c3-00ec-425b-b44e-65c04fdbd2b0', 'Megaplants: Ginkgo', {'assetFormat': 'unreal-engine', 'engineVersion': 'UE_5.8', 'distributionMethod': 'asset_pack'}), ('52eee7ec-6597-4046-a708-b41c81dc1206', 'Megaplants: Lavender', {'assetFormat': 'unreal-engine', 'engineVersion': 'UE_5.8', 'distributionMethod': 'asset_pack'}), ('5d88b60a-524c-4774-a9d7-7e1cd4510be6', 'Megaplants: Common Heather', {'assetFormat': 'unreal-engine', 'engineVersion': 'UE_5.8', 'distributionMethod': 'asset_pack'}), ('9b1a35f6-3e81-4548-a322-28b942f46214', 'Wild Grass', {'assetFormat': 'gltf'})]
def living():
    L={M+"001":"paint #DAD8D4 rough",M+"004":"paint #1B1714 matt",M+"005":"herringbone_parquet 210 satin",M+"156":"rough_linen 120 #A9A7A2 fabric rough chunky",M+"157":"rough_linen 60 #4B4038 fabric rough",M+"163":"rough_linen 95 #DEDAD2 fabric rough chunky",M+"169":"rough_linen 95 #DEDAD2 fabric rough chunky",M+"162":"rough_linen 95 #8E8C86 fabric rough chunky",M+"158":"velour_velvet 60 #A8603C rough",
     M+"075":"smoked_walnut_veneer 62 satin",M+"074":"paint #2B2522 gloss",M+"168":"smoked_walnut_veneer 60 satin",M+"166":"rough_linen 30 #E8E2D6 fabric rough",M+"132":"leather_white 90 #6A5B4C",M+"135":"sheer #EDEDEC .8",M+"003":"glass clear",M+"133":"smoked_walnut_veneer 70 satin",M+"055":"paint #171412 satin",M+"056":"paint #171412 satin",M+"064":"paint #171412 satin",M+"002":"smoked_walnut_veneer 70 satin",M+"006":"paint #B8AC9C honed",M+"059":"smoked_walnut_veneer 90 satin",M+"070":"rough_linen 50 #8A7A68 fabric",M+"111":"brass satin",M+"112":"paint #3A322B matt",M+"164":"brass satin",M+"165":"paint #2B2522 gloss",M+"119":"book_pattern 30 #3C4A3E",M+"115":"rough_linen 20 #7A2E1E fabric",M+"124":"rough_linen 20 #1E2A38 fabric",M+"122":"paint #E9E4D8 matt",M+"142":"mirror steel",M+"146":"smoked_walnut_veneer 90 satin",M+"147":"marble_01 200 honed","Mat_tKhLvsSf_0107":"smoked_walnut_veneer 60 satin","Mat_qRzHbokI_0099":"paint #DAD8D4 rough"}
    w=World("건축 거실"); d=w.bring(SETS+"living",L)
    P={q["piece"]:q for q in d["pieces"]}; B=lambda m:[(q["low"],q["high"]) for q in P.values() if m in q["materials"] and len(q["materials"])==1]
    cl,ch=max(B(M+"158"),key=lambda q:q[1][2]-q[0][2])      # 앞을 막는 안락의자는 뺀다
    for q in d["pieces"]:
        if all(q["low"][i]>cl[i]-25 and q["high"][i]<ch[i]+25 for i in (0,1)): w.remove(f"세트 {q['piece']}")
    w.remove("세트 p145","세트 p146")      # 다리가 소파 뒤에 숨은 금색 곁탁자: 원판만 떠 보인다
    k=w.hdri("kloofendal_48d_partly_cloudy_puresky",3,turn=60); k.light_component.recapture_sky(); D=w.dome("immenstadter_horn",power=22,turn=60,tint="#FFF6EA",grey=.1); D.set_actor_scale3d(V(600,600,600)); D.set_actor_location(V(-700,-300,150),False,False)      # 창밖은 설산과 숲, 구름의 결이 남을 만큼만 밝게
    sun=w.add("해",unreal.DirectionalLight,(0,0,3000),R(-24,100)).light_component; put(sun,intensity=150.0,use_temperature=True,temperature=4300.0,light_source_angle=3.2,atmosphere_sun_light=False)
    for i,(at,size,yaw) in enumerate((((-760,-818,150),(230,310),90),((-1048,-520,150),(260,310),0),((-1048,-150,150),(200,310),0))): w.panel(f"창빛 {i}",size,at,yaw,450,6600,1300)      # 창으로 드는 하늘빛. 바닥까지 닿게: 판의 아랫변이 커튼에 걸리면 줄이 비친다
    for n,at,t,sc in (("potted_plant_02",(-985,-735,0),20,1.25),("potted_plant_01",(-1003,-262,20),70,1.0),("ceramic_vase_01",(-818,-562,50),0,.75)): w.model("식물 "+n,n,at,t,sc)
    w.rest("세트 p109","세트 p110","식물 potted_plant_02","식물 potted_plant_01","식물 ceramic_vase_01"); w.held()      # 책, 화분, 꽃병을 놓인 면까지 내려놓는다: 눈대중 높이는 뜬다
    put(w.things["세트 p053"].static_mesh_component,cast_shadow=False)      # 창틀의 가는 막대가 속커튼에 까만 줄로 비친다
    w.things["식물 ceramic_vase_01"].static_mesh_component.set_material(0,material("paint #8C9684 satin"))      # 흰 소파 앞의 흰 꽃병은 보이지 않는다
    o,e=w.things["세트 p110"].get_actor_bounds(False); [w.box(f"제목 {i}",(a,b,.04),(o.x+x,o.y+y,o.z+e.z+.01),mat="brass satin",edge=0) for i,(a,b,x,y) in enumerate(((1.1,11,-5,0),(.35,7,-2.6,0),(.35,3.5,8.5,0)))]      # 책 표지의 금박 제목: 아무것도 없는 책은 나무토막으로 읽힌다
    o,e=w.things["세트 p148"].get_actor_bounds(False); put(lamp(w.bulb("스탠드 빛",(o.x,o.y,o.z+e.z-16),1400,2700,4,500),"shade"),specular_scale=0.0)      # 갓 속의 등. 유리에 흰 점으로 비치지 않게
    w.expose(3.5); w.look_good(2); w.post(bloom_intensity=.35,vignette_intensity=.3,film_grain_intensity=.06,color_saturation=v4(1.02,1.02,1.02),color_contrast=v4(1.07,1.07,1.07))
    # 컷마다 처음에는 방을 감추고 끝에서 드러낸다: 소파 뒤에서 떠오르기 → 꽃병을 감아 돌며 물러나 산이 들어오기 → 책과 잔에서 벽 쪽으로 → 금박 제목에서 방 전체로
    f=Film(w,"거실 영상",24); f.ratio=2.39
    for i,(l,n,sec,P) in enumerate(((28,8,5.4,((0,(-800,-215,46),(-800,-700,58)),(5.4,(-790,-150,138),(-795,-700,78)))),(32,8,5.8,((0,(-870,-500,50),(-800,-556,46)),(3.0,(-760,-400,70),(-800,-600,56)),(5.8,(-640,-215,98),(-775,-690,72)))),(30,8,5.8,((0,(-775,-490,60),(-694,-552,42)),(3.0,(-850,-400,78),(-700,-585,52)),(5.8,(-945,-310,100),(-705,-650,64)))))):
        f.shot(w.camera(f"컷 {i+1}",at=P[0][1],to=P[0][2],lens=l,f=n),sec,path=list(P))
    q=Who((-788,-554,41),0,6); cine(f,plan("감아 빠지기",q,6.0,(6.6,1.9),30,70,18,much=6,ratio=2.39,to=(-835,-660,78),hand=0,lead=0,steep=.24),q,6.0,size=(6.6,1.9),lens=30,f=8,watch=False)
    return w,f
def villa():
    ST="concrete_wall_008 340 #A79B88 rough"; WD="smoked_walnut_veneer 110 satin"; BZ="paint #1A1613 satin"
    L={T+"_1":ST,T+"_0":WD,T:"teak_veneer 90 satin",T+"_2":ST,T+"_6":BZ,T+"_9":"teak_veneer 60 satin",T+"_4":"leafy_grass 240 #4F6B2E",T+"_26":"marble_01 200 #CFC6B8 honed",T+"_25":"paint #D9D3C9 rough",T+"_27":"paint #D9D3C9 rough",T+"_28":WD,"Bronze_black_framing":BZ,"D__Burnished_espresso_bronze":BZ,"Low_iron_architectural_glazing":"glass","D__Clear_window_glazing":"glass","K__Garden_glazing":"glass",
     "2700_K_integrated_LED":"light 2700K 60","D__LED_2900_K":"light 2900K 40","K__Shelf_warm_LED":"light 2900K 30","K__Pendant_opal_diffuser":"light 2900K 12","D__Warm_chandelier_filament":"light 2700K 60","Villa_garden__Warm_concealed_channels":"light 2700K 30","Pool__warm_shielded_linear_lens":"light 2900K 25","Courtyard__Pool__circulating_water":"water #1F5058 calm 160","Courtyard__Rill__circulating_water":"water #1F5058 calm 90","Courtyard__Catch__circulating_water":"water #1F5058 calm 90"}
    w=World("건축 빌라"); d=w.bring(SETS+"villa",L,name="집"); H="qwantani_dusk_1_puresky"
    k=w.hdri(H,3.4,turn=200); put(k.light_component,light_color=unreal.Color(r=176,g=200,b=240,a=255)); k.light_component.recapture_sky(); w.dome(H,power=1.7,turn=200,tint="#B4C6EC")
    for i,x in enumerate((-1100,-650,-150,200,650,1100)):
        for j,(y,z) in enumerate(((-260,330),(-700,330),(-300,740),(-700,740))): c=w.bulb(f"방빛 {i}{j}",(x,y,z),lumen=420,kelvin=3200,r=14); put(c,specular_scale=0.0,attenuation_radius=900.0,cast_shadows=(i+j)%2==0)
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
    # 집 뒤와 옆을 가까운 숲으로 막는다: 빈 지평선이 보이면 땅 한 조각 위의 모형이 된다
    R2=random.Random(11); plant("숲","Tree_Aleppo_Pine_01_",[(R2.uniform(-5200,5200),R2.uniform(-2900,-1350)) for _ in range(46)]+[(q*R2.uniform(1750,3400),R2.uniform(-1500,900)) for q in(-1,1) for _ in range(14)],.75,1.3); plant("앞 나무","Tree_Aleppo_Pine_01_",[(-1500,2050),(1720,1900),(2300,2500),(-2350,2700)],.8,1.0)
    for i in range(60): a=math.radians(R2.uniform(200,340)); d=R2.uniform(4200,8200); w.add(f"먼 숲 {i}",R2.choice(M["Tree_Aleppo_Pine_01_"]),(math.cos(a)*d,math.sin(a)*d,-20),R2.uniform(0,360),R2.uniform(1.0,1.7),folder="먼 숲")
    H_=lambda x,y:(lambda z:-999 if z is None else z)(g(x,y)); lawn=lambda x,y: abs(H_(x,y)-2)<2.5; L_=Land.__new__(Land); L_.w,L_.path,L_.size,L_.at,L_.hills,L_.wide,L_.h=w,[],(8000,8000),(0,0),(),0,H_
    L_.scatter("잔디",[m for m in M["ild_Grass"] if isinstance(m,unreal.StaticMesh)],9000,(-3300,250,3300,3900),(.16,.30),.10,8,slope=False,where=lawn)
    plant("밑풀","Shrub_Heather_01_",[(x,y) for x,y in((R2.choice((-1,1))*R2.uniform(1300,3300),R2.uniform(-1300,2300)) for _ in range(90)) if lawn(x,y)],1.2,2.2)
    for n in {n for n,_ in w.held(3) if n.split(" ")[0] in("풀","히스","라벤더","밑풀")}: w.eas.destroy_actor(w.things.pop(n))      # 다른 풀 위에 심겨 뜬 것
    k=0
    for n in [n for n in w.things if n.split(" ")[0] in("숲","소나무","앞","은행")]:      # 나무 밑동에서 올려 비추는 등: 검은 벽이던 숲이 정원이 된다
        q=w.things[n].get_actor_location()
        if q.y>-1700 and abs(q.x)<3400 and k<26: put(w.spot(f"정원등 {k}",(q.x+(60 if q.x<0 else -60),q.y+110,12),(q.x,q.y-20,620),lumen=900,kelvin=2900,cone=34,soft=22,reach=1500),cast_shadows=k%2==0,volumetric_scattering_intensity=.6); k+=1
    fog(w,.016,.12,"#6E7E9C",0,thick=.8,anis=.5,reach=9000); w.expose(1.15); w.look_good(2); w.post(bloom_intensity=.4,vignette_intensity=.32,film_grain_intensity=.06,color_contrast=v4(1.03,1.03,1.03),color_saturation=v4(.92,.92,.92))
    f=Film(w,"빌라 영상",24); f.ratio=2.39; who=Who((0,0,0),90,970); house=((-1270,-1300,0),(1270,130,985))      # 집 전체의 상자
    # 방마다 불이 켜지는 집으로 다가가기, 나무 사이로 돌아 정면, 반대쪽에서 돌아 정면, 물길을 따라 솟으며 물러나기
    RUN=[S("crane",(1.5,.5),5.0,lens=26,side=8,h=.17,much=1.8,way=-1),S("arc",(1.45,.5),5.0,lens=28,side=26,h=.17,much=42),S("arc",(1.45,.5),5.0,lens=28,side=-24,h=.16,much=42,way=-1),S("drone",(1.5,.5),5.2,lens=24,side=2,h=.35,much=1.9)]
    genre(f,survey(f,RUN,who,tries=TRIES,whole=[house]),who)
    for i,n in enumerate(sorted(n for n in w.things if n.startswith("방빛"))): f.flicker(w.things[n],0,level=lambda t,a=.9+(i*7%24)*.085: .02 if t<a else min(1.0,.02+(t-a)/.12))
    return w,f
if STAGE=="get": fab.Get(GET); print(fab.progress())
else:
    out=OUT+f"/residence_{SET}"+("" if STAGE=="film" else "_look"); shutil.rmtree(out,ignore_errors=True); World("빈 레벨"); w,f={"living":living,"villa":villa}[SET](); f.seq.set_playback_end(round(f.t*24)); breathe(); w.save(); print("컷",[round(x,2) for x in f.starts[1:]],"길이",round(f.t,1)); todo=[None] if STAGE=="film" else [round(x*24)-2 for x in f.starts[1:]+[f.t]]; now=[None]
    def tick(dt):
        if now[0] is None:
            if not todo: return {"pictures":len(os.listdir(out))}
            m=todo.pop(0); now[0]=Render(f,out,(1920,804),how=WAY,**({"samples":(1,1),"spp":256,"warm":8} if WAY=="path" else {"samples":(1,32),"warm":48}),**({} if m is None else {"start":m,"end":m+1}))
        r=now[0].tick(dt)
        if r: now[0]=None; r["errors"] and print(r)
