"""공포 게임 티저 10초: 버려진 저택, 벽의 초상, 등 뒤의 기척, 두건 속 얼굴, 눈. 네 컷이 모두 근접이다. 기준: 2027~28년에 나올 게임들의 예고편.
이 스킬에서 숨김 심사 점수가 가장 높은 견본이다(마지막 심사 평균 8.2, 섞어 놓은 실제 게임 화면 7.0). 어떻게 골랐는지는 references/trailers.md.
네 번에 나눠 보낸다. 첫 줄에 STAGE를 붙인다: (echo 'STAGE="get"'; cat samples/teaser.py) | python3 kit/ue.py do 프로젝트 60
  get    자료를 뒤에서 받는다(4GB쯤, 10~20분). fab.progress()의 coming과 waiting이 비면 fab.mend()를 한 번 부르고, 다시 받는 것이 있으면 또 비기를 기다렸다가 다음으로
  build  주인공의 얼굴(처음 한 번 5분, MetaHuman Creator Core Data와 에픽 로그인 필요), 복도와 방, 낙엽(1분)
  look   컷마다 한가운데 한 장씩을 완성본 화질로(1분). 가편집 화질로는 머리카락에 잡티가 끼어 좋고 나쁨을 가릴 수 없다
  film   전편 1920x1080(M4 Max에서 20분). 끝나면 scripts/finish.py --cuts 3.0,5.79,7.79 --hits 9.7 --mood dark
다른 이야기: 주인공의 몸과 얼굴, 괴물, 초상을 바꾼다. 컷의 거리와 빛은 그대로 두어도 된다."""
from kit.land import *; from kit.people import *
from kit import library, shapes, materials
import random, shutil
STAGE=globals().get("STAGE","look"); G={"assetFormat":"gltf"}; U=lambda v:{"assetFormat":"unreal-engine","engineVersion":v,"distributionMethod":"asset_pack"}
GET=[      # Fab, 기업용 무료. 받은 이름이 폴더 이름이 된다
    ("11d20d01-b764-4936-8163-cb20d05c369e","Survival Character",U("UE_5.9")), ("bdddda7a-e1c0-41ff-b9ac-329648e68a69","Whisper",U("UE_5.9")), ("4bef3f38-bfdc-4623-b081-5e6fd9eb41ee","Medieval Hooded Cloak",{"assetFormat":"fbx"}),
    ("956e21df-b9de-44ec-b005-4d2692956028","Paintings: Portraits No.01",U("UE_5.6")), ("2bc08180-9f3c-45c9-8a4c-0fcfddd51ff4","Free Storm Lantern",G),
    ("1c6ea2fc-c69b-41b2-b745-9d5da8e67566","Wooden Interior Wall A",G), ("db880a23-378a-4276-b56a-55e941ba6825","Wooden Interior Wall B",G), ("02885158-67dd-401f-b0e9-926753a3a6a7","Modular Interior Window Wall",G), ("fb676af2-f588-46b1-a74a-ef676b6f0a7a","Modular Wooden Door 2",G),
    ("7c66323e-08a1-443f-b798-c44a5819d5f5","Old Wooden Floor",G), ("c3a5b475-d846-47f2-a9ba-e63a9c9941fe","Damaged Plaster Wall",G), ("ae1f55ee-0396-4f69-8f9f-e1751b4fb561","Damaged Ceiling",G), ("ce06bce8-1d6f-4642-aff0-3972e12fd493","Historic Bazaar Rug Fabric Old 03",G), ("1b8a6ba2-0883-468c-8bdf-b46b93babe59","Dead Leaves",G)]
H,HW,LX=285,135,1400; RX,RY,RH=2250,430,350      # 복도의 높이, 반폭, 길이; 방의 끝, 반폭, 높이
GREEN,RED="old #7C8576","old #6E4A42"      # 벽을 사람보다 어둡게: 밝은 벽지는 얼굴을 이긴다
S=lambda n:library.scans(n)[0]
def wear(a,words):
    for i in range(a.static_mesh_component.get_num_materials()): a.static_mesh_component.set_material(i,materials.aged(a.static_mesh_component.get_material(i),words))
    return a
def house(w):
    A,B,G_,D=S("Wooden_Interior_Wall_A"),S("Wooden_Interior_Wall_B"),S("Modular_Interior_Window_Wall"),S("Modular_Wooden_Door_2"); P,C,F="ms:Damaged_Plaster_Wall 240 #6F6A5C matt","ms:Damaged_Ceiling 300 matt","ms:Old_Wooden_Floor 200 satin dirty"; z,zr=H/225*.86,RH/225*.86
    for n,x0,x1,y,h in (("복도",0,LX,HW,H),("방",LX,RX,RY,RH)): c=(x0+x1)/2; w.box(f"바닥 {n}",(x1-x0+20,2*y+30,10),(c,0,-10),mat=F); w.box(f"천장 {n}",(x1-x0+20,2*y+30,14),(c,0,h),mat=C); w.box(f"윗벽 {n}",(x1-x0,10,h*.14),(c,y+6,h*.86),mat=P); w.box(f"몰딩 {n}",(x1-x0,9,10),(c,y-12,h-9),mat="paint #3A2A1E satin",edge=1.2)
    for i in range(7): wear(w.add(f"벽판 좌{i}",A,(i*200+200,HW,0),180,(1,1,z)),GREEN)      # 스캔한 벽판의 앞은 +y 쪽이다. 뒤집으면 검게 비어 보인다
    for i in range(4): wear(w.add(f"벽판 방좌{i}",B,(LX+i*200+200,RY,0),180,(1,1,zr)),RED); wear(w.add(f"벽판 방끝{i}",B,(RX,-RY+i*200,0),90,(1,1,zr)),RED)
    x=0
    for i in range(4):      # 창 쪽: 벽판과 창이 번갈아. 뒤에 겉벽을 대야 빛이 새지 않는다
        wear(w.add(f"벽판 우{i}",A,(x,-HW,0),0,(1.225,1,z)),GREEN); w.box(f"겉벽 우{i}",(247,14,H+10),(x+122,-HW-24,-5),mat="paint #2A2622 matt"); w.box(f"윗벽 우{i}",(245,10,H*.14),(x+122,-HW-6,H*.86),mat=P); x+=245
        if i<3: w.add(f"창 {i}",G_,(x,-HW-6,0),0,(.7,.7,H/400)); x+=140
    x=LX
    for i in range(3):
        wear(w.add(f"벽판 방우{i}",B,(x,-RY,0),0,(.615,1,zr)),RED); w.box(f"겉벽 방우{i}",(125,14,RH+10),(x+61,-RY-24,-5),mat="paint #2A2622 matt"); w.box(f"윗벽 방우{i}",(123,10,RH*.14),(x+61,-RY-6,RH*.86),mat=P); x+=123
        if i<2: w.add(f"큰창 {i}",D,(x,-RY,0),0,(.8,.8,.82)); w.box(f"큰창위 {i}",(243,14,RH-326),(x+121,-RY-6,326),mat="paint #3A2A1E satin"); x+=241
    for i,(a,b,y1) in enumerate(((-RY,-HW,-HW),(HW,RY,RY))): w.box(f"방앞벽 {i}",(12,b-a,RH),(LX+6,(a+b)/2,0),mat=P); wear(w.add(f"벽판 방앞{i}",B,(LX+12,y1,0),-90,(1.475,1,zr)),RED); w.box(f"문설주 {i}",(26,14,H+4),(LX+9,(-1,1)[i]*(HW+5),0),mat="paint #2E2018 satin",edge=1.2)
    w.box("문상인방",(28,2*HW+34,16),(LX+9,0,H-8),mat="paint #2E2018 satin",edge=1.2); w.box("방앞위",(12,2*HW,RH-H+10),(LX+6,0,H-10),mat=P); w.box("현관벽",(16,2*HW,H),(-8,0,0),mat="paint #1E1712 satin"); w.place("러그",S("Historic_Bazaar_Rug_Fabric_Old_03"),(760,0,1),0,1.7)
    fr=unreal.load_asset("/Game/Painting_Portraits_1/Geometry/SM_PictureFrame_3X4-2")
    for i,(at,t,q,sex,k) in enumerate((((560,HW-13,168),-90,1,"Female",12),((700,HW-13,175),-90,1.2,"Male",8),((1190,HW-13,172),-90,1,"Female",30),((LX+26,-215,182),0,1,"Female",30),((LX+26,205,184),0,1.15,"Male",8))):
        a=w.add(f"초상 {i}",fr,at,t,q); [a.static_mesh_component.set_material(j,unreal.load_asset(f"/Game/Painting_Portraits_1/Material/Paintings/Canvas1/{sex}/MI_Painting_Can1_{sex}_{k:03d}")) for j,m in enumerate(fr.static_materials) if str(m.material_slot_name)=="Picture"]
    r=random.Random(7); L=library.scans("Dead_Leaves")
    for i in range(120): x,y=(245+r.randrange(3)*385+r.uniform(-60,200),-HW+r.uniform(8,130)) if i%2 else (LX+123+r.randrange(2)*364+r.uniform(-40,280),-RY+abs(r.gauss(0,150))+10); w.add(f"낙엽 {i}",r.choice(L),(x,y,.6),R(r.uniform(-8,8),r.uniform(0,360),r.uniform(-8,8)),r.uniform(.7,1.3),folder="바닥")
def light(w):
    c=w.add("새벽",unreal.DirectionalLight,(0,0,900),R(-30,66)).light_component; put(c,intensity=16.0,use_temperature=True,temperature=6600.0,light_source_angle=2.0,atmosphere_sun_light=False,volumetric_scattering_intensity=7.0,cast_volumetric_shadow=True)
    k=w.add("Sky",unreal.SkyLight,(0,0,500)).light_component; put(k,real_time_capture=False,source_type=unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP,cubemap=library.sky("kloofendal_overcast_puresky","4k"),intensity=6.0,lower_hemisphere_is_black=False,light_color=unreal.Color(r=205,g=218,b=235,a=255)); k.recapture_sky()
    fog(w,.026,.01,"#BFC8CC",0,thick=1.0,anis=.3,reach=3000)      # 안개는 옅게, 빛줄기는 창밖의 조명이 만든다. 고른 회색 안개는 빈 벽을 가린 티가 난다
    for n,sz,at,lm in (("채움 복도",(1300,220),(700,0,H-12),260),("채움 방",(800,800),(1825,0,RH-12),420)): c=w.panel(n,sz,at,R(-90,0),lumen=lm,kelvin=7000,reach=900); put(c,cast_shadows=False,specular_scale=0.0,volumetric_scattering_intensity=0.0)
    for i in range(3): x=315+i*385; put(w.spot(f"빛 복도{i}",(x-170,-HW-430,470),(x+70,70,0),lumen=21000,kelvin=5800,cone=16,soft=12,reach=1700),volumetric_scattering_intensity=3.0)
    for i in range(2): x=LX+243+i*364; put(w.spot(f"빛 방{i}",(x-230,-RY-520,560),(x+110,-60,10),lumen=30000,kelvin=5600,cone=19,soft=14,reach=2600),volumetric_scattering_intensity=1.5)
    for n,sz,at in (("하늘판 1",(4200,6,1800),(700,-1500,-300)),("하늘판 2",(3000,6,1800),(2400,-1500,-300))): put(w.box(n,sz,at,mat="light #B9C4CB 5").static_mesh_component,cast_shadow=False,affect_distance_field_lighting=False,visible_in_ray_tracing=False)
    drift(w,"먼지 복도","dust",(700,0,20),(1500,250,250),900,.4); drift(w,"먼지 방","dust",(1830,0,20),(820,820,320),700,.4)
    v=lambda *x:unreal.Vector4(*x,1); w.expose(4.05); w.look_good(2); w.post(bloom_intensity=.35,vignette_intensity=.35,film_grain_intensity=.18,color_saturation=v(.7,.7,.7),color_contrast=v(1.12,1.12,1.12),motion_blur_amount=.35,color_gain=v(.95,1,.99),color_gamma_shadows=v(.96,1,1.03))
def lantern(w):
    m=next(unreal.load_asset(p) for p in EAL.list_assets("/Game/Fab/Free_Storm_Lantern",recursive=True) if p.endswith(".Lantern_Storm")); a=w.add("등",m,(0,0,100)); fl=w.add("불꽃",shapes.keep(shapes.turned([(0,0),(.55,.5),(.8,1.4),(.55,2.8),(.2,4.0),(0,4.8)],20),w.dir+"/Forms","flame"),(0,0,0),0,1,mat="light #FFB45A 26"); put(w.bulb("등빛",(0,0,0),lumen=360,kelvin=2800,r=3.5,reach=1100),volumetric_scattering_intensity=.6); K_=unreal.AttachmentRule.KEEP_RELATIVE
    for x in (a,fl): put(x.static_mesh_component,cast_shadow=False)
    for x in (a,fl,w.things["등빛"]): x.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    for x,z in ((fl,-26),(w.things["등빛"],-22)): x.attach_to_actor(a,"",K_,K_,K_,False); x.set_actor_relative_location(V(0,0,z),False,False)
    return a
def chest(x,y,z):      # 재킷 앞섶을 메타휴먼의 목과 쇄골 앞으로 내민다
    e=lambda a,b,v:(lambda u:u*u*(3-2*u))(max(0,min(1,(v-a)/(b-a)))); k=e(112,128,z)*(1-e(153,160,z)); return (x*.09*k,4.2*k*e(-6,4,y),3.0*k)
def film(w):
    w.remove("주인공","괴물","등","불꽃","컷"); f=Film(w,"빈집",24); K=Keys(f); f.keys=K; L=lantern(w); T0=[]
    he=Dressed(w,"주인공",loosen(headless("/Game/Survival_Character/Meshes/SK_Survival_Character","Body1",92,34),"생존자 앞섶",{7:{"move":chest},10:{"move":chest}}),human("Orlando"),(300,0,0),0,.97); dye_hair(he,.82,.3)
    it=Person(w,"괴물",clothe("/Game/Whisper/Base_Mesh/SK_Whisper",library.meshes_in("/Game/Fab/Medieval_Hooded_Cloak")[0],"망토 괴물",keep=(1,),scale=(1.24,1.62,1.15),push=(-3,0,0),torn=95,mat="rough_linen 70 #4A4238 rough fabric dirty"),(2000,0,0),180,1.12); it.mats({0:materials.aged(it.c.get_skeletal_mesh_asset().materials[0].material_interface,"wet flesh")}); lurk=motions("Whisper")["Anim_Whisper_Idle4"][0]
    stand0,walk0,dread0=he.moves("AS_MH_Neutral_Stand_Idle_Loop","AS_MH_Neutral_Walk_Loop_F","mhc_mh002_fmn_b_facialloop_fear_m_s001"); hold=lambda a,n,*p:he.reaching(a,n,{"r":[(0,*p)]},grip=("r",)); STAND,WALK,DREAD=hold(stand0,"등 들고 서기",30,24,112),hold(walk0,"등 들고 걷기",30,24,112),hold(dread0,"등 들고 두려움",32,24,112)
    pace=stride(walk0)*.62; acts,faces,its,lamps=[],[],[],[]; up=lambda p,z,x=0,y=0:(p[0]+x,p[1]+y,p[2]+z); cam=lambda n,lens,ap:w.camera(n,at=(0,0,100),to=(100,0,100),lens=lens,f=ap); hand=lambda a,s,at,t:up(ahead(at,t,he.spot(a,s,"middle_02_r")),-2); head=lambda a,s,at,t:ahead(at,t,he.spot(a,s,"head"))
    whole=lambda sec:round(sec*24)/24      # 동작도 컷처럼 프레임에 맞춰 끝낸다
    def walk(sec,x,y,a,start): sec=whole(sec); s0=f.t; he.go(f,K,[(x-400,y),(x+2500,y)],s0,s0+sec,pace,400); acts.append((a,s0,s0+sec,{"start":start,"rate":.62})); at=lambda t:(x+pace*t,y,0); carry(f,K,L,lambda t:hand(a,(start+t*.62)%4,at(t),0),s0,s0+sec); return at
    def stay(sec,at,turn,a,start): sec=whole(sec); s0=f.t; he.stand(f,K,at,turn,s0); acts.append((a,s0,s0+sec,{"start":start})); carry(f,K,L,lambda t:hand(a,start+t,at,turn),s0,s0+sec,1.5)
    def look(sec,e="calm",start=1): sec=whole(sec); faces.append((e,f.t,f.t+sec,{"start":start})); T0.append(f.t); return f.t
    def lamp(tag,s0,**k): he.lit(tag=tag,**k); lamps.append((tag,s0,f.t))
    # 1 벽의 노인: 어둠 속에서 지나가는 등불이 얼굴을 밝힌다
    look(3.0); walk(3.0,410,34,WALK,1.0); f.take(cam("컷1",62,2.8),3.0,lambda t:(792-t*8,-42,163),lambda t:(700-t*1.5,HW-14,184),hand=.35,focus=lambda t:(700,HW-14,184))
    # 2 등 뒤의 기척: 입은 다물고 눈과 눈썹 안쪽만 움직인다
    at=(1880,-40,0); s0=look(2.8,gaze("calm","등 뒤",[(0,0,0),(13,0,0),(13.14,-.55,.02),(20,-.55,.02)],{"eyewiden":[(0,.05),(12.8,.05),(13.1,.42),(20,.38)],"browraisein":[(0,.08),(12.9,.08),(13.5,.42),(20,.42)],"jawopen":[(0,0),(13.2,0),(13.9,.07),(20,.07)],"mouthstretch":[(0,0),(13.2,0),(14,.12),(20,.12)]}),12); back=s0
    stay(2.8,at,12,STAND,2.0); hd=lambda t:head(STAND,2+t,at,12); it.go(f,K,[(800,2),(2300,2)],s0,s0+whole(2.8),12,420); its.append((lurk,s0,s0+whole(2.8),{"start":2,"rate":.5})); f.take(cam("컷2",85,3.2),2.8,lambda t:up(hd(.8),9,104-t*4,16),lambda t:up(hd(.8),7,0,9),hand=.35,focus=lambda t:up(hd(t),9,10,2))
    lamp("2",s0,key=(60,62,158),rim=(-70,-95,215),at=166,lumen=60,kelvin=4300,rim_lumen=70,rim_kelvin=7000,soft=44,shine=.25,fill=.2); lamp("2눈",s0,key=(120,-22,176),at=170,lumen=5,kelvin=5200,rim_lumen=0,soft=7)      # 작은 등 하나가 눈에 빛을 넣는다
    # 3 두건 속 얼굴
    s0=look(2.0); p=(1300,18,0); it.stand(f,K,p,0,s0); its.append((lurk,s0,s0+whole(2.0),{"start":5.0,"rate":.5})); hi=lambda t:ahead(p,0,spot(lurk,5+t*.5,"head",scale=1.12)); f.take(cam("컷3",100,3.5),2.0,lambda t:up(hi(0),-6,74-t*2,-30),lambda t:up(hi(0),-8,16,3.5),hand=.2,focus=lambda t:up(hi(t),-6,19,2)); it.lit(tag="3",key=(95,-120,200),rim=(-20,120,235),at=180,lumen=430,kelvin=6800,rim_lumen=500,rim_kelvin=7000,soft=50); [f.show(w.things[f"괴물 {q}3"],s0,f.t) for q in ("키","림")]
    # 4 눈
    s0=look(2.0,gaze("fear","눈동자",[(0,0,0),(5.9,0,0),(6.05,-.55,.05),(10,-.55,.05)]),5.0); stay(2.0,at,12,DREAD,5.0); ey=lambda t:(lambda q:ahead(at,12,(q[0]+11.5,q[1]+3.3,q[2]+12.2)))(he.spot(DREAD,5+t,"head")); f.take(cam("컷4",100,3.2),2.0,lambda t:up(ey(.6),-1.5,33-t*.8,-13),lambda t:up(ey(.6),-.4,0,-2.6),hand=.12,focus=lambda t:up(ey(t),0,1.2,0)); lamp("4",s0,key=(70,50,158),rim=(30,-130,190),at=168,lumen=60,kelvin=3000,rim_lumen=70,rim_kelvin=7200,soft=18,shine=.6)
    for tag,a,b in lamps: [f.show(w.things[f"주인공 {q}{tag}"],a,b) for q in ("키","림","채움") if f"주인공 {q}{tag}" in w.things]
    f.show(it.a,back,f.t); f.show(w.things["빛 복도1"],back,f.t); f.flicker(w.things["등빛"],.28,seed=3); he.play(f,acts); he.act(f,faces); it.play(f,its); return f,T0
if STAGE=="get": fab.Get(GET); print(fab.progress())
elif STAGE=="build": human("Orlando"); w=World("빈집"); house(w); light(w); breathe(); w.save(); print("built")      # human()이 처음이면 에픽 로그인 창이 뜬다. 부르기 전에 사용자에게 알린다
else:
    w=World("빈집",fresh=False); f,T0=film(w); breathe(); [unreal.SystemLibrary.execute_console_command(None,c) for c in ("r.Streaming.PoolSize 1800","r.Shadow.Virtual.MaxPhysicalPages 2048")]; w.save(); print("film",round(f.t,2),[round(t,2) for t in T0])
    if STAGE=="film": shutil.rmtree(OUT+"/teaser",ignore_errors=True); tick=Render(f,OUT+"/teaser",(1920,1080),samples=(1,48),warm=32).tick
    else:
        shutil.rmtree(OUT+"/teaser_look",ignore_errors=True); todo=[round((a+b)/2*24) for a,b in zip(T0,T0[1:]+[f.t])]; now=[None]
        def tick(dt):
            if not now[0]:
                if not todo: return "looked"
                n=todo.pop(0); now[0]=Render(f,OUT+"/teaser_look",(1920,1080),samples=(1,48),warm=32,start=n,end=n+1)
            if now[0].tick(dt): now[0]=None
