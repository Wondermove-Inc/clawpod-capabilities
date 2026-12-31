"""장르 이름 하나로 찍는 영상: 같은 배우와 무대를 GENRE의 컷 묶음(kit/genres.py)대로 찍는다. 대작 액션 공포 스릴러 드라마 로맨스 무협 브랜드 패션 여행 …
배우는 컷마다 무언가 한다(멈추고, 돌아보고, 표정이 바뀐다: kit/acting.py). 카메라 자리는 컷마다 수백 곳을 재어 고른다(survey). 컷마다 끝에서 드러나는 것이 있다: 무리, 상대, 하늘.
받을 것(Fab, 무료): STAGE="get" 4GB쯤. 배우는 메타휴먼(처음 한 번 사람마다 5분, 에픽 로그인 창이 뜬다. 부르기 전에 사용자에게 알린다).
STAGE: get / build(배우 둘과 세 무대, 처음 한 번 15분) / look(컷마다 한가운데 한 장, 1~2분) / strip(컷마다 여덟 장 넘게: 움직임을 본다, 2~4분) / film(전편 1920x804, M4 Max에서 10~20분). 끝나면 scripts/finish.py --cuts (찍힌 숫자) --mood dark
가장 좋은 것을 고르려면 STAGE="takes"(컷마다 자리 넷) -> scripts/takes.py로 표를 만들어 보고 -> PICKS=(0, 5, 11, 14, 18)과 strip, film.
PLACE: dusk(역광의 옛 거리) night(같은 거리의 밤) cafe(햇살 드는 식당, 마주 선 두 사람). 비워 두면 장르가 고른다. RUN: 고쳐 쓴 컷 묶음.
다른 무대: SPOTS에 한 줄. 자리(x, y, 방향), 걸을 수 있는 길이, 상대까지의 거리, 노출, 인물의 빛. 방과 건물은 residence.py, 상품은 product_film.py, 차는 car_film.py의 무대에 genre()를 부른다(references/camera.md)."""
from kit.land import *; from kit.people import *; from kit.cine import *; from kit.genres import *; from kit.acting import Act, survey, sun
from kit import library, materials
import shutil
STAGE=globals().get("STAGE","look"); GENRE=globals().get("GENRE","대작"); RUN=globals().get("RUN"); PICKS=globals().get("PICKS"); TRIES=globals().get("TRIES",500); SEED=globals().get("SEED",1); U=lambda v:{"assetFormat":"unreal-engine","engineVersion":v,"distributionMethod":"asset_pack"}; v4=lambda *x:unreal.Vector4(*x,1)
GET=[("2238bb32-b440-48fe-85c1-9ee02f5ccdcd","Asian Canal Environment",U("UE_5.9")),("a0c7819e-a61d-4a19-8d3b-f0f5e584e6e0","Coffee Shop Environment",U("UE_5.9")),("230a9d3e-f502-4ad2-924d-ee7995693710","Survivor Outfit for MetaHuman",{"assetFormat":"metahuman"})]
CLOTHES="/Game/Fab/MetaHuman/WI_OA_SurvivorOutfit"; SKY="evening_road_01_puresky"; HERO=globals().get("HERO","Vivian"); OTHER=globals().get("OTHER","Lorenzo")
SPOTS={      # 무대: 자리, 길이(0이면 서 있는다), 상대까지, 노출, 인물의 빛(lumen, kelvin, 뒤에서 lumen, kelvin)
    "dusk":("장르 저녁",(230,-1750,90),2500,330,1.3,(9,5200,300,4200)), "night":("장르 밤",(230,-1750,90),2500,330,-1.6,(3,3600,26,8000)), "cafe":("장르 식당",(-120,-215,0),0,120,None,(9,4400,14,5600))}
G=NAMES.get(GENRE.lower(),GENRE.lower()); PLACE=globals().get("PLACE") or ("cafe" if G in("interview","comedy") else "night" if G in("horror","thriller","noir","found") else "dusk")
def street(name,night):
    """받은 거리의 빛을 걷어 내고: 저녁은 낮은 해를 마주 보고, 밤은 푸른 달빛과 세트의 등불, 안개를 가르는 빛기둥"""
    path=f"/Game/{safe(name)}/{safe(name)}"; World("빈 레벨"); EAL.does_asset_exist(path) and EAL.delete_asset(path); w=World.on(name,maps_in("Singapore_Canal")["Singapore_Canal"]); w.unlit(1.0 if night else .5)
    s=w.add("해",unreal.DirectionalLight,(0,0,3000),R(-24,-116) if night else R(-13,-94)).light_component; put(s,intensity=2.2 if night else 20.0,specular_scale=.5,use_temperature=True,temperature=9500.0 if night else 4300.0,light_source_angle=1.3,atmosphere_sun_light=False,volumetric_scattering_intensity=1.4 if night else 1.9,cast_volumetric_shadow=True)
    k=w.add("Sky",unreal.SkyLight,(0,0,500)).light_component; put(k,real_time_capture=False,source_type=unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP,cubemap=library.sky(SKY,"4k"),intensity=1.1 if night else 8.5,lower_hemisphere_is_black=False,light_color=unreal.Color(r=130,g=165,b=215,a=255) if night else unreal.Color(r=205,g=214,b=216,a=255)); k.recapture_sky()
    fog(w,.035 if night else .03,.11,"#8FA6BC" if night else "#C4CDD4",300,thick=1.0,anis=.65,reach=6000); w.dome(SKY,power=.16 if night else 1.65,turn=190,tint="#7F9CC8" if night else "#EAD6BC"); w.expose(1); w.look_good(2); w.post(bloom_intensity=.5,motion_blur_amount=.35)
    w.box("물",(3000,6000,2),(-200,-1200,440),mat="water #0E151C calm 700" if night else "water #23302C calm 700",edge=0)
    for a in list(w.things.values()):      # 걷는 길의 돌을 적신다: 빛이 두 배가 된다
        if isinstance(a,unreal.StaticMeshActor) and a.static_mesh_component.static_mesh:
            o,e=a.get_actor_bounds(False); c=a.static_mesh_component
            if 560<o.z<700 and -2000<o.y<900 and 60<o.x<700 and e.z<40: [c.set_material(i,materials.aged(c.get_material(i),"wet")) for i in range(c.get_num_materials())]
    if night:
        for i,(at,to,lm,kv) in enumerate((((420,1500,1500),(180,200,640),1500,8200),((-900,300,1500),(230,-500,640),1100,8600),((620,-2300,1300),(160,-1500,640),900,7800))): put(w.spot(f"달빛등 {i}",at,to,lumen=lm,kelvin=kv,cone=34,soft=30,reach=4200),volumetric_scattering_intensity=.8)
        for i,(x,y) in enumerate(((330,-1300),(120,-350),(340,500))): put(w.bulb(f"등롱 {i}",(x,y,860),lumen=21,kelvin=2300,r=9,reach=900),volumetric_scattering_intensity=2.0)
        [put(a.component,fog_density=.018) for a in w.eas.get_all_level_actors() if isinstance(a,unreal.ExponentialHeightFog)]      # 받은 세트의 안개까지 셋이 겹치면 하얗게 덮인다
    return w
def cafe(name):
    path=f"/Game/{safe(name)}/{safe(name)}"; World("빈 레벨"); EAL.does_asset_exist(path) and EAL.delete_asset(path); return World.on(name,maps_in("RestaurantScene")["Showcase"])      # 이 세트의 빛은 이미 좋다: 블라인드 사이로 드는 해
def film(w):
    _,(x0,y0,a0),room,gap,ev,(lm,kk,rl,rk)=SPOTS[PLACE]; w.remove("주인공","상대","무리","컷",GENRE); ev is not None and w.expose(ev); grade(w,GENRE); f=Film(w,"장르 "+GENRE,24); f.ratio=2.39; K=Keys(f); q=math.radians(a0); solid_walls(w); z=w.ground(x0,y0,900 if PLACE!="cafe" else 150) or 0
    who_=lambda n,p,t,hair=True: Human(w,n,human(p,outfit=CLOTHES),(x0,y0,z),t,strands=hair); h,o=who_("주인공",HERO,a0),who_("상대",OTHER,a0+180); run=G in("action","chase","war"); L=RUN or shots(GENRE); light=sun(w) if PLACE!="cafe" else None
    on=lambda k,side=0:(x0+math.cos(q)*k-math.sin(q)*side,y0+math.sin(q)*k+math.cos(q)*side,z); there=lambda k,end: Who(on(end+k.get("foe",(gap,20))[0],k.get("foe",(gap,20))[1]),a0+180,186); kept=f"{OUT}/takes_{G}.json"
    if PICKS: T=json.load(open(kept)); L=[tuple(T[i]) for i in PICKS]      # 테이크 표에서 고른 것
    elif TRIES: L=survey(f,L,Act(h,[(*s[:3],{**s[3],"look":None}) for s in L],on,a0,room,run),there,light,tries=TRIES,keep=4 if STAGE=="takes" else 1,seed=SEED,foe=(gap,20)); json.dump(L,open(kept,"w"))      # 자리를 찾는다: 컷마다 몇 초
    a=Act(h,L,on,a0,room,run); team=[who_(f"무리 {i}",OTHER if i%3 else HERO,a0+180,False) for i in range(max(s[3].get("crowd",0) for s in L))]
    genre(f,L,a.who,to=a.foe((gap,20))); T=f.t; a.lay(f,K); a.place(f,K,o,team,(gap,20),ground=lambda x,y:w.ground(x,y,z+150)); o.act(f,[("calm",0,T,{"start":3})])
    for p in (h,o): p.lit(key=(120,150,190) if PLACE=="dusk" else (150,95,185),rim=(-90,-150,220),at=160,lumen=lm,kelvin=kk,rim_lumen=rl,rim_kelvin=rk,soft=26,fill=.15)
    print("컷",[round(s,2) for s in f.starts[1:]],"길이",round(T,1)); print("STARTS",[round(x*24) for x in f.starts+[T]]); return f
if STAGE=="get": fab.Get(GET); print(fab.progress())
elif STAGE=="build":
    todo=[lambda:human(HERO,outfit=CLOTHES),lambda:human(OTHER,outfit=CLOTHES),lambda:street(SPOTS["dusk"][0],False),lambda:street(SPOTS["night"][0],True),lambda:cafe(SPOTS["cafe"][0])]
    def tick(dt):
        if not todo: return "built"
        r=todo.pop(0)(); breathe(); isinstance(r,World) and r.save()
else:
    w=World(SPOTS[PLACE][0],fresh=False); f=film(w); breathe(); w.save(); out=f"{OUT}/genre_{G}_{STAGE}"; shutil.rmtree(out,ignore_errors=True); S=list(zip(f.starts,f.starts[1:]+[f.t])); now=[None]
    todo=[dict(start=round((a+b)*12),end=round((a+b)*12)+1) for a,b in S] if STAGE=="look" else [dict(step=max(3,int(min(b-a for a,b in S)*3)))] if STAGE in("strip","takes") else [{}]
    def tick(dt):
        if now[0] is None:
            if not todo: return {"pictures":len(os.listdir(out)),"folder":out}
            now[0]=Render(f,out,{"strip":(1120,470),"takes":(860,360)}.get(STAGE,(1920,804)),samples=(1,{"strip":12,"takes":8}.get(STAGE,48)),warm=12 if STAGE in("strip","takes") else 32,**todo.pop(0))
        r=now[0].tick(dt)
        if r: now[0]=None; r["errors"] and print(r)
