"""게임 예고편 22초: 안개 낀 폐허에서 기사(메타휴먼 얼굴)가 사신과 맞선다. 아홉 컷. 기준: 2027~28년에 나올 게임들의 예고편.
네 번에 나눠 보낸다. 첫 줄에 STAGE를 붙인다: (echo 'STAGE="get"'; cat samples/trailer.py) | python3 kit/ue.py do 프로젝트 60
  get    자료를 뒤에서 받는다(15GB쯤, 10~40분). fab.progress()의 coming과 waiting이 비면 다음으로
  build  주인공의 얼굴(처음 한 번 5분, MetaHuman Creator Core Data 필요), 땅, 폐허, 묘지, 숲, 불(20초. 가문비나무를 처음 쓰면 한 번 4분)
  look   빛과 컷을 짜고 1초에 한 장(1분 30초). 그림을 보고 고친다
  film   전편 1920x804(M4 Max에서 20분). 끝나면 scripts/finish.py --cuts 4.0,5.75,8.54,11.04,14.25,16.25,19.25,20.75 --hits 21.47 --mood dark
다른 이야기: HERO와 사신의 메시, PATH와 묘비, 컷마다의 자리와 동작을 바꾼다. 낮이면 fog를 옅게, expose를 올린다."""
from kit.land import *; from kit.people import *
import random, time
STAGE=globals().get("STAGE","look")
GET = [      # Fab, 기업용 무료. 받은 이름이 폴더 이름이 된다
    ('122fd7bf-6f12-4304-a930-cccbbacdaebc', 'Paragon: Greystone', {"assetFormat": "unreal-engine", "engineVersion": "UE_5.9", "distributionMethod": "asset_pack"}),
    ('a4882b5e-cfad-4830-a3dd-46a6c31a79b2', 'Paragon: Sevarog', {"assetFormat": "unreal-engine", "engineVersion": "UE_5.9", "distributionMethod": "asset_pack"}),
    ('2dd7964c-a601-4264-a53d-465dcae1644c', 'ANIMAL VARIETY PACK', {"assetFormat": "unreal-engine", "engineVersion": "UE_5.5", "distributionMethod": "asset_pack"}),
    ('2adf4e4e-5f1d-4543-9e8c-192fe3c9a8ed', 'Realistic Fire & Explosion VFX Vol.1 - FREE Starter Pack', {"assetFormat": "unreal-engine", "engineVersion": "UE_5.7", "distributionMethod": "asset_pack"}),
    ('0e188eca-4e54-4fb2-a9ed-d8b8a565e600', 'Niagara Examples Pack', {"assetFormat": "unreal-engine", "engineVersion": "UE_5.7", "distributionMethod": "asset_pack"}),
    ('338af1ae-80da-4d94-b3ef-38368e287678', 'Free Sample Dark Fantasy Gothic Environment Kitbash', {"assetFormat": "unreal-engine", "engineVersion": "UE_5.7", "distributionMethod": "asset_pack"}),
    ('f87364c9-10a2-4834-8566-a0291c717758', 'Megaplants: Norway Spruce', {"assetFormat": "unreal-engine", "engineVersion": "UE_5.8", "distributionMethod": "asset_pack"}),
    ('3c745884-a79b-41a0-9fac-60c6c15740d5', 'Historic Medieval Church Ruin Arch Stone Modular 02', {"assetFormat": "gltf"}),
    ('9c027c98-bed3-4f3a-b8ea-f7264b7f1330', 'Historic Medieval Church Ruin Pile Debris Corner 01', {"assetFormat": "gltf"}),
    ('e3487d59-29f5-4b8e-a664-00dfa191c3c9', 'Mossy Gravestone', {"assetFormat": "gltf"}),
    ('b7060731-49cf-4662-b792-a0bd2ca5f1a1', 'Mossy Gravestone 2', {"assetFormat": "gltf"}),
    ('84d4bf01-dcd0-45fe-8e2e-2dc66f117cfe', 'Old Gravestone', {"assetFormat": "gltf"}),
    ('656f0685-5a1e-4605-bead-7da3e37c605c', 'Old Gravestone 2', {"assetFormat": "gltf"}),
    ('2f61a031-1ac4-402b-b792-e313c1bf0a07', 'Old Gravestone 3', {"assetFormat": "gltf"}),
    ('ebe20a24-560f-4151-99c2-800d54f8d32d', 'Old Gravestone 4', {"assetFormat": "gltf"}),
    ('c0c4ec3a-8773-4175-9136-4e505acc5140', 'Dead Tree', {"assetFormat": "gltf"}),
    ('1b9a3d2c-9b2c-4641-bd76-993a9f5b5feb', 'Dead Tree 2', {"assetFormat": "gltf"}),
    ('9b1a35f6-3e81-4548-a322-28b942f46214', 'Wild Grass', {"assetFormat": "gltf"}),
    ('d8fbec55-5d03-41ba-bce3-1c7ee42512a4', 'Dead Shrubs', {"assetFormat": "gltf"}),
    ('80b01ee6-81a3-48c8-92eb-979f9aebcdb8', 'Moist Chunky Mud', {"assetFormat": "gltf"}),
    ('b8cfda6a-6514-4242-820d-fdeced558ce3', 'Castle Wall', {"assetFormat": "gltf"}),
    ('cf0a6982-f96f-4aef-97e6-7dc24b3a639c', 'Castle Wall 2', {"assetFormat": "gltf"}),
    ('3e0eeaad-e701-4e9b-9903-bfaa554fcfc0', 'Castle Wall 3', {"assetFormat": "gltf"}),
    ('2f740716-ee28-4128-bd8c-4a691886e164', 'Nordic Forest Cluster Rock Medium', {"assetFormat": "gltf"}),
    ('f186c225-178a-482b-a122-5508a318a4f0', 'Nordic Forest Cluster Rock Small', {"assetFormat": "gltf"}),
    ('ba2e0cb1-0da6-4693-a652-e627193af4c2', 'Nordic Forest Ledge Rock Large', {"assetFormat": "gltf"}),
    ('37fe30a2-d452-485e-b13a-109c12781f82', 'Nordic Forest Cluster Rock Large', {"assetFormat": "gltf"}),
    ('a47ef518-74a8-46e2-bc54-f4d8316bd5a3', 'Tundra Nordic Ground Mossy Mixed Large 01', {"assetFormat": "gltf"}),
    ('70629eff-fd7a-4658-a50c-6810406a4e40', 'Tundra Nordic Ground Mossy Mixed Large 02', {"assetFormat": "gltf"}),
    ('78e7ec1a-e23c-4ad7-974b-a1c2bca93735', 'Nordic Forest Tree Fallen Medium', {"assetFormat": "gltf"}),
]
r=random.Random(4)
PATH=[(-6000,-300),(-3200,150),(-1200,-120),(600,0),(5200,0)]
def shape(x,y,h):
    side=max(0,abs(y)-900)/2600; h+=side*side*520
    k=max(0,min(1,(x-300)/500))*max(0,min(1,(1300-abs(y))/300)); k=k*k*(3-2*k); return h*(1-k)+(12+noise2(x/140,y/140,3)*10)*k
LAND=dict(name="땅",size=(16000,12000),hills=((3600,300),(800,55),(190,16),(55,5)),path=PATH,wide=240,shape=shape,step=55)
HERO="/Game/ParagonGreystone/Characters/Heroes/Greystone/Skins/Tough/Meshes/Greystone_Tough"
if STAGE=="get": fab.Get(GET); print(fab.progress())
elif STAGE=="build":
    w=World("폐허"); S=1.9; bay=350*S; st={}
    def land():
        human("Bruce")      # 처음이면 에픽 로그인 창이 뜬다. 부르기 전에 사용자에게 알린다
        H=next(x for x in EAL.list_assets("/Game/Fab/Megascans/Surfaces",recursive=True) if "Moist_Chunky_Mud" in x and x.endswith("_H")); st["L"]=Land(w,mat="ms:Moist_Chunky_Mud 230 wet puddles",relief=(H,230,9,3),**LAND)
    def church():
        L=st["L"]; A=library.scans("Historic_Medieval_Church_Ruin_Arch"); D=library.scans("Historic_Medieval_Church_Ruin_Pile")
        for side,y in ((-1,-560),(1,560)):
            for i in range(6):
                x=700+i*bay
                if (side,i) in ((-1,2),(-1,3),(1,1),(1,2)): continue
                w.add(f"아치 {side} {i}",A[i%2],(x,y,L.h(x,y)+200*S-30),0,S)
            for i in range(7): x=700+i*bay; w.add(f"기둥 {side} {i}",A[2+i%2],(x,y,L.h(x,y)-30),r.uniform(-4,4),(S,S,S*(1 if (side,i) not in ((-1,3),(1,2)) else .62)))
        g=library.meshes_in("/Game/Gothic_Environment")[0]; w.place("성당",g,(6100,0,L.h(6100,0)-60),90,1.25)
        W_=library.scans("Castle_Wall")
        for i,(x,y,t,q) in enumerate(((-300,-1250,20,1.6),(100,1350,-15,1.7),(-2000,1300,8,1.4),(5000,-1250,90,2),(5000,1250,90,2),(4500,-1100,0,1.6))): w.place(f"성벽 {i}",W_[i%len(W_)],(x,y,L.h(x,y)-35),t,q)
        if D: L.scatter("돌무더기",D,60,(500,-900,5200,900),(6,16),.25,8,clear=180)
    def graves():
        L=st["L"]; G=library.scans("Old_Gravestone","Mossy_Gravestone"); n=0
        while n<64:
            s=r.choice((-1,1)); x=r.uniform(-3900,450); y=s*r.uniform(200,1250)
            if L.off_path(x,y)<190: continue
            m=r.choice(G); q=r.uniform(.8,1.05)*(1.45 if m.get_bounding_box().max.z<90 else 1); w.place(f"묘비 {n}",m,(x,y,L.h(x,y)-r.uniform(6,20)),R(r.uniform(-9,9),90+r.uniform(-16,16),r.uniform(-7,7)),q); n+=1
    def nature():
        L=st["L"]; K=library.scans("Nordic_Forest_Cluster","Nordic_Forest_Ledge","Tundra_Nordic"); print("rocks",len(K)); L.scatter("바위",K,150,scale=(.7,2.1),sink=.3,tilt=9,clear=420,avoid=[(3000,0,1500)],clump=.4)
        B=library.scans("Forest_Nordic","Nordic_Forest_Cluster_Rock_Small","Nordic_Forest_Ledge"); L.scatter("잔돌",B,420,(-4500,-1600,5200,1600),(.08,.3),.3,20,clear=60)
        D=library.scans("Dead_Tree"); L.scatter("죽은 나무",D,38,(-4600,-2600,6000,2600),(.9,1.7),.02,6,clear=420,avoid=[(3000,0,1100)],slope=False)
        g=library.scans("Wild_Grass","Dead_Shrubs"); print("grass",len(g)); 
        if g: L.scatter("마른풀",g,5200,(-4800,-2400,1500,2400),(.8,1.7),.04,8,clear=120,clump=.45,avoid=[(1000,-560,520),(1240,-470,420),(1600,-300,420),(-2560,-300,420),(-2150,-250,330),(-1750,-200,200),(-400,-150,190),(-250,-470,150),(-700,330,260),(-1000,330,260),(-450,330,220)]); L.scatter("틈새풀",g,700,(500,-800,5000,800),(.5,1.0),.04,8,clear=170,clump=.5)
        T_=[unreal.load_asset(f"/Game/Megaplant_Library/Tree_Norway_Spruce/Tree_Norway_Spruce_01/Tree_Norway_Spruce_01_{k}") for k in "ABCD"]; print(L.forest("가문비",T_,60,(-5500,-5200,7600,5200),clear=1700,avoid=[(6100,0,1900)],clump=.3,gap=330))
    def fire():
        L=st["L"]; X={**effects_in("Fire_EXP_Vol01_Free"),**effects_in("M5VFXVOL2")}; w.expose(.6)
        for i,(x,y,e,q,lm) in enumerate(((-250,-470,"NS_Sub_FireMid_Loop_001",.55,520),(1500,-400,"NS_Sub_FireMid_Loop_001",1.0,1500),(2750,400,"NS_Sub_FireLarge_Loop_004",1.0,1000),(3600,-430,"NS_Sub_FireMid_Loop_001",.8,1200),(640,470,"NS_Sub_FireLarge_Loop_004",.55,900))):
            effect(w,f"불 {i}",X[e],(x,y,L.h(x,y)),0,q); c=w.bulb(f"불빛 {i}",(x,y,L.h(x,y)+190),lumen=lm*.2,kelvin=2350,r=60); put(c,attenuation_radius=2600.0,volumetric_scattering_intensity=.35)
        A_=library.scans("Historic_Medieval_Church_Ruin_Arch")      # 가까운 컷의 뒤를 채우는 것: 무너진 아치와 그 앞의 불. 얼굴에 닿는 따뜻한 빛의 출처가 화면에 보인다
        for i,(x,y,t,q) in enumerate(((-1750,250,74,1.7),(-2300,760,40,1.9),(-150,900,75,1.8))): w.add(f"뒤아치 {i}",A_[i%2],(x,y,L.h(x,y)+200*q-40),t,q); [w.add(f"뒤기둥 {i}{k}",A_[2+k],(x+math.cos(math.radians(t))*350*q*k,y+math.sin(math.radians(t))*350*q*k,L.h(x,y)-40),0,q) for k in (0,1)]
        for i,(x,y,q) in enumerate(((-1290,215,.8),(560,330,.8))): effect(w,f"뒤불 {i}",X["NS_Sub_FireMid_Loop_001"],(x,y,L.h(x,y)),0,q); c=w.bulb(f"뒤불빛 {i}",(x,y,L.h(x,y)+130),lumen=170,kelvin=2300,r=45); put(c,attenuation_radius=1500.0,volumetric_scattering_intensity=.5)
        for n,k,a,q,c in (("불씨 길","ember",(-200,-250,0),(1500,900,420),90),("불씨 본당","ember",(2300,0,20),(3200,1100,620),300),("재","ash",(600,0,0),(6500,2200,800),4200)): drift(w,n,k,a,q,c,power=.35)
        for i,(x,y,q) in enumerate(((5400,-1500,5.0),(6300,1700,6.0))): effect(w,f"연기 {i}",effects_in("NiagaraExamples")["NS_Smoke_Plume"],(x,y,L.h(x,y)),0,q)
        w.save()
    steps=[land,church,graves,nature,fire]
    def tick(dt):
        if not steps: return "built"
        s=steps.pop(0); t=time.time(); s(); print(s.__name__,round(time.time()-t,1))
else:
    w=World("폐허",fresh=False); L=Land(w,build=False,**LAND)
    s=w.add("Sun",unreal.DirectionalLight,(0,0,1500),R(-21,166)).light_component; put(s,intensity=3.6,use_temperature=True,temperature=9000.0,light_source_angle=1.0,atmosphere_sun_light=False,specular_scale=.35,volumetric_scattering_intensity=1.8,light_color=unreal.Color(r=222,g=233,b=255,a=255))
    k=w.add("Sky",unreal.SkyLight,(0,0,500)).light_component; put(k,real_time_capture=False,source_type=unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP,cubemap=library.sky("kloofendal_overcast_puresky","4k"),intensity=.62,lower_hemisphere_is_black=False,light_color=unreal.Color(r=205,g=222,b=255,a=255)); k.recapture_sky()
    fog(w,.055,.10,"#A6B4BE",0,thick=1.0,anis=.6,reach=12000); put(w.things["안개"].component,fog_inscattering_luminance=unreal.LinearColor(.0022,.0031,.0042,1))
    for i,(x,y,q) in enumerate(((-2300,500,800),(-600,-800,1000),(4300,200,1200),(900,-1500,1100),(900,1500,1100),(2000,-1300,900))): mist(w,f"안개둑 {i}",(x,y,L.h(x,y)-40),q,.35)
    w.expose(.6); w.look_good(1.5); w.post(bloom_intensity=.5,vignette_intensity=.35,film_grain_intensity=.15,color_saturation=unreal.Vector4(.8,.8,.8,1),color_contrast=unreal.Vector4(1.08,1.08,1.08,1),motion_blur_amount=.32)
    M=motions("ParagonGreystone"); B=motions("ParagonSevarog"); C_=motions("AnimalVarietyPack/Crow")
    G=lambda x,y,up=0:(x,y,L.h(x,y)+up)

    w.dome("table_mountain_2_puresky",power=1.0,turn=200,tint="#A9BCD8",grey=.55); w.post(color_saturation=unreal.Vector4(.86,.86,.86,1))
    f=Film(w,"기사",24); K=Keys(f); f.keys=K; GD=HERO; GM=M; HM=human_moves(); mv=borrow(GD,"/Game/People/Built/Bruce/Body/SKM_Bruce_BodyMesh",[HM["AS_MH_Neutral_Walk_Loop_F"],HM["AS_MH_Neutral_Stand_Idle_Loop"]]); WK,ID=mv
    for n in [x for x in w.things if x.startswith(("사냥꾼","기사 "))]+["눈 0","눈 1","기사","손불","손불씨","손불빛"]:
        if n in w.things: w.eas.destroy_actor(w.things.pop(n))
    hero=Person(w,"주인공",GD,G(-1500,-100),5,idle=ID); head=Head(hero,human("Bruce"),scale=.94,push=(-1,0,.5))
    boss=Person(w,"사신","/Game/ParagonSevarog/Characters/Heroes/Sevarog/Meshes/Sevarog",G(4200,0),180,1.5,idle=B["Idle"][0])
    lamps=[]      # (tag, from, to)
    def lamp(tag,a,b,**k): hero.lit(tag=tag,**k); lamps.append((tag,a,b))
    c=w.spot("두건",(3230,300,600),(2935,0,395),lumen=900,kelvin=8500,cone=26,soft=20,reach=800); put(c,volumetric_scattering_intensity=0.0)
    c=w.spot("사신빛줄기",(4100,-1700,1150),(3300,60,120),lumen=3600,kelvin=8500,cone=15,soft=20,reach=4200); put(c,volumetric_scattering_intensity=1.1)
    c=w.spot("서쪽빛",(-3000,1100,800),(-1150,-80,40),lumen=1500,kelvin=7200,cone=24,soft=30,reach=3600); put(c,volumetric_scattering_intensity=.8)
    c=w.spot("등뒤빛",(-250,-1300,950),(900,-60,60),lumen=1100,kelvin=7200,cone=24,soft=30,reach=3000); put(c,volumetric_scattering_intensity=.8)
    c=w.panel("사신테두리",(500,700),(3350,-520,560),R(-12,128),lumen=3000,kelvin=8500,reach=1300); put(c,volumetric_scattering_intensity=0.0)
    mist(w,"묘지안개",(-1500,100,10),900,.15); mist(w,"회랑안개",(500,-100,10),700,.3)
    mist(w,"본당안개",(4300,0,20),1000,.8); mist(w,"검안개",(1200,1100,20),900,.6)
    P=[(-6000,-300),(-3200,150),(-1200,-120),(600,0),(5200,0)]; pp=Path([(*q,0) for q in P]); at=lambda d:(lambda q:G(q[0],q[1]))(pp.pos(d))
    def d_of(x):
        a,b=0,pp.length
        for _ in range(40): m=(a+b)/2; a,b=(m,b) if pp.pos(m)[0]<x else (a,m)
        return a
    v=stride(WK)*.8; acts,bacts,looks,shotsT=[],[],[],[]
    def walk(sec,x,off=0): s0=f.t; d=d_of(x); hero.go(f,K,P,s0,s0+sec,v,d,L.h); acts.append((WK,s0,s0+sec,{"start":off,"rate":.8})); return lambda t: at(d+v*t)
    up=lambda p,z,x=0,y=0:(p[0]+x,p[1]+y,p[2]+z); cam=lambda n,lens,ap: w.camera(n,at=(0,0,100),to=(100,0,100),lens=lens,f=ap)
    def mark(sec,look="calm",start=1): shotsT.append((f.t,f.t+sec)); looks.append((look,f.t,f.t+sec,{"start":start})); return f.t
    # 1 far
    s0=mark(4.0); h=walk(4.0,-1900); a0=G(-2620,-310,160); f.take(cam("컷1",28,4),4.0,lambda t:(a0[0]+t*62,a0[1]+t*14,a0[2]+26*t),lambda t:(300,70,370-12*t),hand=.5,focus=lambda t:up(h(t),120))
    # 2 the hand on the sword through the grass
    s0=mark(1.75); h=walk(1.75,-880,.4); hn=lambda t: ahead(h(t),2,spot(WK,.4+t*.8,"hand_r")); lamp("2",s0,s0+1.75,key=(60,170,190),rim=(-120,-60,200),at=95,lumen=9,rim_lumen=40,kelvin=6800,rim_kelvin=9000); f.take(cam("컷2",50,2.4),1.75,lambda t:up(hn(t),22,120,170),lambda t:up(hn(t),2,10),hand=.9,focus=lambda t:hn(t))
    # 3 he comes towards us
    s0=mark(2.8,"calm",6); h=walk(2.8,-520,1.0); hd=lambda t: ahead(h(t),0,spot(WK,1.0+t*.8)); lamp("3",s0,s0+2.8,key=(-40,-190,230),rim=(-140,110,170),at=150,lumen=20,rim_lumen=42,kelvin=8200,rim_kelvin=2500,soft=26); f.take(cam("컷3",50,2.2),2.8,lambda t:(h(t)[0]+330-t*14,h(t)[1]+92,h(t)[2]+128),lambda t:up(h(t),168-t*2,0,40),hand=.8,focus=lambda t:up(hd(t),4,10))
    # 4 what he sees
    s0=mark(2.5,"anger",.6); H4=G(1240,-30); I2=GM["Idle"][0]; hero.stand(f,K,H4,0,s0); acts.append((I2,s0,s0+2.5,{"start":2})); hd4=lambda t: ahead(H4,0,spot(I2,2+t)); lamp("4",s0,s0+2.5,key=(95,150,178),rim=(-120,-100,225),at=172,lumen=14,rim_lumen=34,kelvin=2900,rim_kelvin=9000,soft=46,fill=.12); f.take(cam("컷4",75,2.0),2.5,lambda t:up(hd4(0),1,190-t*8,-62),lambda t:up(hd4(0),2,2,12),hand=.45,focus=lambda t:up(hd4(t),4,10))
    # 5 it comes out of the light
    s0=mark(3.2); hero.stand(f,K,H4,0,s0); acts.append((ID,s0,s0+3.2,{"start":4.4})); hero.stand(f,K,H4,-14,s0); lamp("5",s0,s0+3.2,key=(170,60,240),rim=(150,-190,250),at=150,lumen=9,rim_lumen=14,kelvin=8500,rim_kelvin=9000,soft=30); boss.go(f,K,[(3450,-40),(1500,-40)],s0,s0+3.2,260,0,lambda x,y:L.h(x,y)+25); bacts.append((B["Jog_Fwd"][0],s0,s0+3.2)); f.take(cam("컷5",35,2.8),3.2,lambda t:(H4[0]-340+t*24,H4[1]+120,H4[2]+128),lambda t:(2800,-150,330),hand=.6,focus=lambda t:(3420-260*t,-40,300))
    # 6 the hood
    s0=mark(2.0); X6=G(2950,0,25); boss.stand(f,K,X6,180,s0); hero.stand(f,K,H4,0,s0); acts.append((ID,s0,s0+2.0)); bacts.append((B["Idle"][0],s0,s0+2.0,{"start":2.0})); h6=ahead(X6,180,spot(B["Idle"][0],2.5,scale=1.5)); f.take(cam("컷6",42,2.8),2.0,lambda t:(h6[0]-430+t*46,h6[1]-150,h6[2]-170),lambda t:(h6[0],h6[1]-30,h6[2]-30),hand=.8,focus=lambda t:(h6[0]-35,h6[1],h6[2]))
    # 7 he looks up and rises
    CA=GM["LevelStart"][0]; C0,CR=.95,.42; s7=s0=mark(3.0,"anger",3.4); H7=G(1500,0); hero.stand(f,K,H7,0,s0); acts.append((CA,s0,s0+3.0,{"start":C0,"rate":CR})); hd7=lambda t: ahead(H7,0,spot(CA,C0+t*CR)); lamp("7",s0,s0+3.0,key=(-10,190,170),rim=(-125,-110,230),at=130,lumen=24,rim_lumen=40,kelvin=2600,rim_kelvin=9000,soft=44,fill=.1); f.take(cam("컷7",40,2.0),3.0,lambda t:(H7[0]+270-t*14,H7[1]+90-t*14,H7[2]+66+t*20),lambda t:up(hd7(t),-14,0,16),hand=.9,focus=lambda t:up(hd7(t),4,10))
    # 8 it strikes
    s0=mark(1.5); SW=B["Ultimate_Swing_120fps"][0]; boss.go(f,K,[(3300,0),(1300,0)],s0,s0+1.5,520,0,lambda x,y:L.h(x,y)+25); bacts.append((SW,s0,s0+1.5,{"start":.15,"rate":.55})); hero.stand(f,K,H7,0,s0); acts.append((ID,s0,s0+1.5)); f.take(cam("컷8",24,3.5),1.5,lambda t:(2080-t*60,-150,L.h(2080,-150)+72),lambda t:(3200-520*t,0,300-30*t),hand=3.2,focus=lambda t:(3230-520*t,0,300),roll=lambda t:-5+t*3)
    # 9 he lets go
    s9=s0=mark(1.5,"anger",5); CB=GM["Attack_PrimaryC"][0]; hero.stand(f,K,H7,0,s0); acts.append((CB,s0,s0+1.5,{"start":.05,"rate":.75})); X9=G(2020,0,25); boss.stand(f,K,X9,180,s0); bacts.append((B["Hitreact_Front"][0],s0,s0+1.5,{"start":0})); f.take(cam("컷9",24,4),1.5,lambda t:(1150+t*40,-330,L.h(1150,-330)+84),lambda t:(1840,10,265),hand=3.0,focus=lambda t:(1560,0,170))
    FX={**effects_in("M5VFXVOL2"),**effects_in("NiagaraExamples"),**effects_in("Fire_EXP_Vol01_Free")}
    def key_light(l,pts):
        c=l.light_component if hasattr(l,"light_component") else l; tr=f.bind(c).add_track(unreal.MovieSceneFloatTrack); tr.set_property_name_and_path("Intensity","Intensity"); s=tr.add_section(); s.set_range(0,round(f.t*24)); ch=s.get_all_channels()[0]
        for a,b in pts: ch.add_key(unreal.FrameNumber(max(0,round(a*24))),float(b),0.0,unreal.MovieSceneTimeUnit.DISPLAY_RATE,unreal.MovieSceneKeyInterpolation.LINEAR)
    import random as _r; rr=_r.Random(8)
    def ride(n,a,g,t0,t1):      # something carried through a shot
        a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE); ch=K.channels(a)
        for k in range(round(t0*24),round(t1*24)+1): K.key(ch,k,(*g(k/24-t0),0,0,0))
    hit=s9+.72; HX=(X9[0]-210,0,X9[2]+175)
    for n,e,q in (("터짐1",FX["NS_Spark_Impact_Looping"],2.0),("터짐2",FX["NS_Impact_Metal"],5.0)): x=effect(w,n,e,HX,180,q); f.burst(x,hit)
    b9=w.bulb("번쩍",HX,lumen=1.0,kelvin=2600,r=30,reach=2600); key_light(b9,[(0,0),(hit-.04,0),(hit,2600),(hit+.12,900),(hit+.4,60)])
    for i,sd in enumerate((-1,1)):
        e=w.add(f"눈 {i}",shapes.keep(shapes.ball(1.25),w.dir+"/Forms",f"eye{i}"),(0,0,0),0,1,mat="light #B6FF8A 60"); put(e.static_mesh_component,cast_shadow=False); e.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE); e.attach_to_component(boss.c,"head",unreal.AttachmentRule.KEEP_RELATIVE,unreal.AttachmentRule.KEEP_RELATIVE,unreal.AttachmentRule.KEEP_RELATIVE,False); e.set_actor_relative_location(V(5.5,9,sd*3.6),False,False)
    g6=w.bulb("눈빛",(h6[0]-46,h6[1],h6[2]-14),lumen=7,kelvin=6500,r=6,reach=260); put(g6,use_temperature=False,light_color=unreal.Color(r=150,g=255,b=110,a=255),volumetric_scattering_intensity=0.0); g7=w.panel("사신아래",(300,200),(2700,-160,60),R(38,10),lumen=60,kelvin=7500,reach=700); put(g7,volumetric_scattering_intensity=0.0)
    for n in ("눈빛","사신아래"): f.show(w.things[n],shotsT[5][0],shotsT[5][1])
    for i in range(2): f.flicker(w.things[f"뒤불빛 {i}"],.35,seed=i+9)
    for tag,a,b in lamps:
        for k in ("키","림","채움"): f"주인공 {k}{tag}" in w.things and f.show(w.things[f"주인공 {k}{tag}"],a,b)
    f.show(w.things["서쪽빛"],shotsT[1][0],shotsT[2][1]); f.show(w.things["사신테두리"],shotsT[5][0],shotsT[5][1]); f.show(w.things["두건"],shotsT[5][0],shotsT[5][1]); f.show(boss.a,shotsT[4][0],f.t); f.flicker(w.things["주인공 키4"],.45,seed=3)
    hero.play(f,acts); boss.play(f,bacts); head.play(f,looks)
    for i in range(7):
        c=Person(w,f"까마귀 {i}",list(cast("AnimalVarietyPack/Crow").values())[0][0],(0,0,900),0,1.6); y0=-900+i*230+(i%3)*90; x0=600+(i*337)%800; z0=520+(i*97)%260; c.go(f,K,[(x0,-2600-i*150,z0),(x0-500,y0+1800,z0+160)],0,4,820+i*25,900,None); c.play(f,[(C_["ANIM_Crow_Fly"][0],0,4,{"start":i*.13})])
    for i in range(5): f.flicker(w.things[f"불빛 {i}"],.35,seed=i+1)
    breathe(); [unreal.SystemLibrary.execute_console_command(None,c) for c in ('r.Streaming.PoolSize 1800','r.Shadow.Virtual.MaxPhysicalPages 2048')]; w.save(); print("film",round(f.t,2),[round(a,2) for a,_ in shotsT],"hit",round(hit,2))
    r_=Render(f,OUT+"/"+("trailer" if STAGE=="film" else "trailer_look"),(1920,804) if STAGE=="film" else (1280,536),samples=(1,20) if STAGE=="film" else (1,8),warm=32,step=1 if STAGE=="film" else 24); tick=r_.tick
