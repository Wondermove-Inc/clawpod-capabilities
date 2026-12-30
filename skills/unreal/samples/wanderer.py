"""넓은 장면 8초, 두 컷: 안개 낀 옛 거리의 다리를 건너는 검객, 비 갠 궁궐 마당에서 그를 기다리는 자들. 게임과 영화의 예고편, 역사물, 관광의 큰 그림.
넓은 컷이 숨김 심사에서 이긴 견본이다(다리 7.8, 궁궐 7.2, 섞어 놓은 실제 게임 화면 7.0). 받은 완성 세트를 골라 빛과 안개를 새로 짠다. 까닭은 references/trailers.md의 넓은 컷.
네 번에 나눠 보낸다. 첫 줄에 STAGE를 붙인다: (echo 'STAGE="get"'; cat samples/wanderer.py) | python3 kit/ue.py do 프로젝트 60
  get    자료를 뒤에서 받는다(8GB쯤, 20~40분). fab.progress()가 비면 fab.mend()를 한 번
  build  세트 둘을 복사해 빛을 걷어 내고 다시 짠다(2~4분. ue.py wait로 기다린다)
  look   컷마다 한가운데 한 장씩을 완성본 화질로(2분)
  film   전편 1920x1080(M4 Max에서 15~20분). 끝나면 scripts/finish.py --cuts 3.5 --hits 7.9 --mood dark
다른 이야기: maps_in(폴더)로 세트의 레벨을 찾고 scout(World.on(이름, 레벨))로 자리를 훑은 다음 SCENE의 자리와 해의 방향을 바꾼다. 먼 산 그림은 kit/data/dusk_hills.jpg(생성 이미지)를 바꾸면 된다."""
from kit.land import *; from kit.people import *
from kit import library, materials, shapes
import random, shutil
STAGE=globals().get("STAGE","look"); G={"assetFormat":"gltf"}; U=lambda v:{"assetFormat":"unreal-engine","engineVersion":v,"distributionMethod":"asset_pack"}
GET=[      # Fab, 기업용 무료
    ("2238bb32-b440-48fe-85c1-9ee02f5ccdcd","Asian Canal Environment",U("UE_5.9")), ("d65ea122-f3db-4b9a-923a-a54389247bde","KHS - Gyeongbokgung Palace Vol.1",U("UE_5.7")), ("11d20d01-b764-4936-8163-cb20d05c369e","Survival Character",U("UE_5.9")), ("4bef3f38-bfdc-4623-b081-5e6fd9eb41ee","Medieval Hooded Cloak",{"assetFormat":"fbx"}),
    ("2dd7964c-a601-4264-a53d-465dcae1644c","ANIMAL VARIETY PACK",U("UE_5.5")), ("9b1a35f6-3e81-4548-a322-28b942f46214","Wild Grass",G), ("d8fbec55-5d03-41ba-bce3-1c7ee42512a4","Dead Shrubs",G)]
DATA=os.path.join(os.path.dirname(materials.__file__),"data"); BODY="/Game/Survival_Character/Meshes/SK_Survival_Character"; SKY="evening_road_01_puresky"; v4=lambda *x:unreal.Vector4(*x,1)
def moves(*n): return borrow(BODY,"/MetaHumanCharacter/Body/IdentityTemplate/SKM_Body",[human_moves()[x] for x in n])
def hemp():
    n=next(unreal.load_asset(p) for p in EAL.list_assets("/Game/Fab/Medieval_Hooded_Cloak",recursive=True) if "_norm" in p); return materials.cloth(DATA+"/hemp.jpg","#3A332B",.55,n)
def cloaked(name,**k): return clothe(headless(BODY,"Backpack1",0,300),library.meshes_in("/Game/Fab/Medieval_Hooded_Cloak")[0],name,keep=(1,),**k)
def wanderer(w,at,turn,walk,phase,back,**k):
    """삿갓, 바람에 날리는 망토, 긴 칼: 멀리서 윤곽만 보아도 누구인지 읽히는 사람. back: 칼을 등에 멘다"""
    p=Person(w,"검객",cloaked("나그네",scale=(1.12,1.32,1.0),push=(-3,0,-2),torn=34,mat=hemp(),**k),at,turn); p.mats({i:"fabric #26241F rough" for i in (4,5,6,7,8,9)}); p.pose(walk,phase)
    hat=shapes.keep(shapes.turned([(0,17),(3,15.6),(14,9.5),(26,3.6),(37,0),(36.4,-.9),(25.5,2.6),(13.5,8.4),(0,14.6)],48),w.dir+"/Forms","satgat"); sword=shapes.keep(shapes.join(shapes.join(shapes.cube((3.2,1.4,78),.5),shapes.cube((3,2,24),.6),(0,0,80)),shapes.drum(4.2,1.2,.3),(0,0,78.6)),w.dir+"/Forms","sword")
    X,S_,K_=unreal.AnimPoseExtensions,unreal.AnimPoseSpaces.WORLD,unreal.AttachmentRule.KEEP_WORLD; o=unreal.AnimPoseEvaluationOptions(); put(o,optional_skeletal_mesh=p.c.get_skeletal_mesh_asset()); q=X.get_anim_pose_at_time(unreal.load_asset(walk),phase,o); t=math.radians(turn)
    for n,m,mat,bone,(x,y,z),(pitch,roll) in (("삿갓",hat,"fabric_pattern_07 22 #9A8058 rough chunky","head",(1.5,0,17.5),(6,0)),("칼",sword,"paint #14110F satin","pelvis",(-7,-52,-14) if back else (6,-19,-46),(0,58) if back else (-34,8))):      # 이 자세에서 제자리에 놓고 뼈에 붙인다
        a=w.add("검객 "+n,m,(0,0,0),0,1,mat=mat); a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE); b=p.a.get_actor_transform().transform_location(X.get_bone_pose(q,bone,S_).translation); a.set_actor_location_and_rotation(V(b.x+x*math.cos(t)-y*math.sin(t),b.y+x*math.sin(t)+y*math.cos(t),b.z+z),R(pitch,turn,roll),False,False); a.attach_to_component(p.c,bone,K_,K_,K_,False)
    return p
def air(w,sun,lumen,sky,tint,level,density,reach,turn,ev):
    """세트의 빛을 걷어 낸 자리에: 뒤에서 드는 낮은 해 하나, 하늘빛, 옅은 안개, 구름"""
    s=w.add("해",unreal.DirectionalLight,(0,0,3000),R(*sun)).light_component; put(s,intensity=20.0,specular_scale=.25,use_temperature=True,temperature=4300.0,light_source_angle=1.2,atmosphere_sun_light=False,volumetric_scattering_intensity=lumen,cast_volumetric_shadow=True)
    k=w.add("Sky",unreal.SkyLight,(0,0,500)).light_component; put(k,real_time_capture=False,source_type=unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP,cubemap=library.sky(SKY,"4k"),source_cubemap_angle=turn,intensity=sky,lower_hemisphere_is_black=False,light_color=unreal.Color(r=tint[0],g=tint[1],b=tint[2],a=255)); k.recapture_sky()
    fog(w,*density,"#C4CDD4",level,thick=1.0,anis=.7,reach=reach); w.dome(SKY,power=1.65,turn=turn,tint="#EAD6BC"); w.expose(ev); w.look_good(2); w.post(bloom_intensity=.4,vignette_intensity=.3,film_grain_intensity=.12,color_saturation=v4(.92,.92,.92),color_contrast=v4(1.07,1.07,1.07),color_gamma_shadows=v4(.97,1.02,.99),motion_blur_amount=.35)
def bridge_set(w):
    w.unlit(.5); air(w,(-13,-94),1.9,8.5,(205,214,216),300,(.03,.1),6000,180,2.15)
    for n,a in list(w.things.items()):      # 다리 바로 뒤의 누각과 거리를 26m 물린다: 주인공 뒤에 빈 하늘이 생기고, 멀수록 옅은 층이 생긴다
        o,e=a.get_actor_bounds(False)
        if isinstance(a,(unreal.PointLight,unreal.SpotLight)) and a.get_actor_location().y>400 and abs(a.get_actor_location().x+190)<500: put(a.light_component,intensity=0.0)
        if n in("해","Sky","안개","하늘돔","Post") or a.get_attach_parent_actor() or not (o.y-e.y>330 and -900<o.x<560 and max(e.x,e.y)<1500): continue
        if not isinstance(a,unreal.StaticMeshActor): a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        p=a.get_actor_location(); a.set_actor_location(V(p.x-150,p.y+2600,p.z-90),False,False)
    for n,a in w.things.items():
        if n.startswith("Bridge"): [a.static_mesh_component.set_material(i,materials.aged(a.static_mesh_component.get_material(i),"damp")) for i in range(a.static_mesh_component.get_num_materials())]
    w.box("물",(3000,6000,2),(-200,-1200,440),mat="water #23302C calm 700",edge=0); m=mist(w,"먼 안개",(-190,1700,760),900,.3,colour="#E0D2B8",glow="#C8A880"); put(m.get_component_by_class(unreal.LocalFogVolumeComponent),height_fog_extinction=0.0); m.set_actor_scale3d(V(4,2.4,1.5)); mist(w,"물안개",(-200,-600,450),900,.25,height=.12)
def palace_set(w):
    w.unlit(1.0); air(w,(-20,72),.45,4.5,(235,215,190),94,(.022,.05),16000,0,1.95); w.backdrop("먼 산",DATA+"/dusk_hills.jpg",(260,11800,120),(-100,4200,120),horizon=.8,lens=38,power=1.75)
    for i,(at,r,d,h) in enumerate((((110,8900,72),2400,.10,.07),((-3600,3500,60),3000,.12,.4),((100,7700,150),2300,.22,.22))): mist(w,f"층안개 {i}",at,r,d,colour="#E0D2B8",height=h)      # 마당, 담장, 전각 사이를 안개가 갈라 준다
    stone="mixed_rock_tiles 420 #5E574D rough drying"; w.box("박석",(9000,5200,2),(100,11000,72.2),mat=stone,edge=0); seen=set()      # 세트의 바닥 위에 돌을 한 겹 깔고 비 갠 물을 고이게 한다
    for a in list(w.things.values()):
        if isinstance(a,unreal.StaticMeshActor) and a.static_mesh_component.static_mesh and a.static_mesh_component.static_mesh.get_name() in("SM_RR_FloorB","SM_RR_SteppingStone01B"):
            o,e=a.get_actor_bounds(False); k=(round(o.x),round(e.x))
            if k not in seen and 8700<o.y<13500: seen.add(k); w.box(f"어도 {len(seen)}",(e.x*2-1,5200,1.2),(o.x,11000,o.z+e.z-.4),mat=stone,edge=0)
    r=random.Random(5); L=library.scans("Wild_Grass","Dead_Shrubs")
    for i in range(90): x,y=-40+r.gauss(0,900),10900+r.uniform(-1800,1400); w.add(f"풀 {i}",r.choice(L),(x,y,w.ground(x,y,600)-1),r.uniform(0,360),r.uniform(.25,.7),folder="바닥")
    for i,(at,to,lm) in enumerate((((-3300,7200,1100),(-1100,5300,1350),24000),((-1500,9200,500),(200,5300,1700),5000))): put(w.spot(f"처마빛 {i}",at,to,lumen=lm,kelvin=3300,cone=38,soft=40,reach=6500),volumetric_scattering_intensity=0.0)      # 한쪽에서만: 고르게 비춘 건물은 그림판처럼 보인다
def bridge_film(w,walk,idle):
    f=Film(w,"건너는 자",24); K=Keys(f); T=3.5; v=stride(walk)*.8; x=lambda t:-150-v*(t-T/2); p=wanderer(w,(-150,-160,w.ground(-150,-160,900)),180,walk,.6,False,hem=22,wind=30); f.take(w.camera("다리",lens=35,f=4),T,lambda t:(-240+(t-T/2)*9,-700+(t-T/2)*7,690),lambda t:(-140-(t-T/2)*14,300,960),hand=.35,focus=lambda t:(x(t),-160,790))
    p.go(f,K,[(x(-1),-160),(x(T+1),-160)],0,T,v,v,lambda a,b:w.ground(a,b,900)); p.play(f,[(walk,0,T,{"start":(.6-T*.4)%4,"rate":.8})]); p.lit(key=(150,120,190),rim=(-20,-230,215),at=150,lumen=9,kelvin=5200,rim_lumen=2600,rim_kelvin=4200,soft=12); return f      # 얼굴에는 어렴풋한 빛만: 밝히면 단순한 옷이 드러난다
def palace_film(w,walk,idle):
    f=Film(w,"기다리는 자들",24); K=Keys(f); T=4.5; v=stride(walk)*.8; y=lambda t:10900-v*(t-T/2); g=lambda a,b:w.ground(a,b,600); p=wanderer(w,(-40,10900,g(-40,10900)),-88,walk,1.62,True,hem=30,wind=46); z=p.at[2]; f.take(w.camera("궁궐",lens=36,f=5.6),T,lambda t:(210,11520-(t-T/2)*v*.8,z+30),lambda t:(-150,4200,z+980),hand=.4,focus=lambda t:(-40,y(t),z+110))
    p.go(f,K,[(-40,y(-1)),(-40,y(T+1))],0,T,v,v,g); p.play(f,[(walk,0,T,{"start":(1.62-T*.4)%4,"rate":.8})]); p.lit(key=(-230,-150,190),rim=(210,-120,250),at=130,lumen=40,kelvin=5200,rim_lumen=9000,rim_kelvin=3400,soft=40); foe=cloaked("기다리는 자",scale=(1.15,1.5,1.02),push=(-2,0,0),torn=50,hem=16,mat="rough_linen 70 #1A1816 rough fabric")
    for i,(a,b,t,s,at) in enumerate(((-520,8780,90,1,1.2),(-60,8380,62,.95,4.4),(90,8420,104,1.06,6.1),(560,8560,81,.98,3.4),(980,8900,123,1.03,2.2))): q=Person(w,f"적 {i}",foe,(a,b,g(a,b)),t,s); q.mats({j:"fabric #141311 rough" for j in (6,7,8,9)}); q.play(f,[(idle,0,T,{"start":at})])      # 간격, 방향, 키를 모두 다르게
    fly=motions("AnimalVarietyPack/Crow")["ANIM_Crow_Fly"][0]; crow=list(cast("AnimalVarietyPack/Crow").values())[0][0]
    for i in range(26): r=random.Random(i*7+1); a=(-1200+r.uniform(-1500,1500),6500+r.uniform(-900,900),1750+r.uniform(-380,420)); h=math.radians(r.uniform(-40,20)); c=Person(w,f"새 {i}",crow,a,0,2.0); d=r.uniform(330,520); c.go(f,K,[(a[0]+math.cos(h)*d*s,a[1]+math.sin(h)*d*s,a[2]+30*s) for s in (-T/2-1,T/2+1)],0,T,d,d); c.play(f,[(fly,0,T,{"start":r.uniform(0,.6)})])
    return f
SCENE=(("다리장면","Singapore_Canal","Singapore_Canal",bridge_set,bridge_film),("궁궐장면","GeunjeongjeonComplex","Demo_Geunjeongjeon",palace_set,palace_film))
OWN=("검객","적 ","새 ","다리","궁궐")
if STAGE=="get": fab.Get(GET); print(fab.progress())
elif STAGE=="build":
    todo=list(SCENE)
    def tick(dt):
        if not todo: return "built"
        n,folder,level,dress,_=todo.pop(0); path=f"/Game/{safe(n)}/{safe(n)}"; World("빈 레벨"); EAL.does_asset_exist(path) and EAL.delete_asset(path); w=World.on(n,maps_in(folder)[level]); dress(w); breathe(); w.save(); print(n,"ready")
else:
    walk,idle=moves("AS_MH_Neutral_Walk_Loop_F","AS_MH_Neutral_Stand_Idle_Loop"); todo=list(enumerate(SCENE)); now=[None]; out=OUT+("/wanderer" if STAGE=="film" else "/wanderer_look"); shutil.rmtree(out,ignore_errors=True)
    def tick(dt):
        if now[0] is None:
            if not todo: return {"pictures":len(os.listdir(out))}
            i,(n,_,_,_,shoot)=todo.pop(0); w=World(n,fresh=False); w.remove(*OWN); f=shoot(w,walk,idle); breathe(); [unreal.SystemLibrary.execute_console_command(None,c) for c in ("r.Streaming.PoolSize 1800","r.Shadow.Virtual.MaxPhysicalPages 2048")]; w.save(); m=round(f.t*12); now[0]=Render(f,out,(1920,1080),samples=(1,48),warm=40,name=f"{i}_{{frame_number}}",**({} if STAGE=="film" else {"start":m,"end":m+1})); print(n,round(f.t,2))
        r=now[0].tick(dt)
        if r: print(r); now[0]=None
