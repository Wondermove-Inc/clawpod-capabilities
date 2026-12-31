"""장르 이름 하나로 찍는 영상: 같은 배우와 무대를 GENRE의 컷 묶음(kit/genres.py)대로 찍는다. 대작 액션 공포 스릴러 드라마 로맨스 무협 브랜드 패션 여행 …
컷 묶음을 실제 영화 컷과 섞은 심사(카메라, 10점): 대작 6.4, 가장 좋은 컷 8.0, 실제 영화 6.9~7.6. 장르마다의 점수와 까닭은 references/camera.md.
받을 것(Fab, 무료): STAGE="get" 4GB쯤. 배우는 메타휴먼(처음 한 번 사람마다 5분, 에픽 로그인 창이 뜬다. 부르기 전에 사용자에게 알린다).
STAGE: get / build(배우 둘과 세 무대, 처음 한 번 15분) / look(컷마다 한가운데 한 장, 1~2분) / strip(여섯 프레임에 한 장: 움직임을 본다, 2분) / film(전편 1920x804, M4 Max에서 10~20분). 끝나면 scripts/finish.py --cuts (찍힌 숫자) --mood dark
PLACE: dusk(역광의 옛 거리) night(같은 거리의 밤) cafe(햇살 드는 식당, 마주 선 두 사람). 비워 두면 장르가 고른다.
다른 무대: SPOTS에 한 줄. 자리(x, y, 방향), 걸을 수 있는 길이, 상대까지의 거리, 노출, 인물의 빛. 방과 건물은 residence.py, 상품은 product_film.py, 차는 car_film.py의 무대에 genre()를 부른다(references/camera.md)."""
from kit.land import *; from kit.people import *; from kit.cine import *; from kit.genres import *
from kit import library, materials
import shutil
STAGE=globals().get("STAGE","look"); GENRE=globals().get("GENRE","대작"); U=lambda v:{"assetFormat":"unreal-engine","engineVersion":v,"distributionMethod":"asset_pack"}; v4=lambda *x:unreal.Vector4(*x,1)
GET=[("2238bb32-b440-48fe-85c1-9ee02f5ccdcd","Asian Canal Environment",U("UE_5.9")),("a0c7819e-a61d-4a19-8d3b-f0f5e584e6e0","Coffee Shop Environment",U("UE_5.9")),("230a9d3e-f502-4ad2-924d-ee7995693710","Survivor Outfit for MetaHuman",{"assetFormat":"metahuman"})]
CLOTHES="/Game/Fab/MetaHuman/WI_OA_SurvivorOutfit"; SKY="evening_road_01_puresky"; HERO=globals().get("HERO","Vivian"); OTHER=globals().get("OTHER","Lorenzo")
SPOTS={      # 무대: 자리, 길이(0이면 서 있는다), 상대까지, 노출, 인물의 빛(lumen, kelvin, 뒤에서 lumen, kelvin)
    "dusk":("장르 저녁",(230,-1750,90),2500,330,1.3,(9,5200,300,4200)), "night":("장르 밤",(230,-1750,90),2500,330,-1.6,(3,3600,26,8000)), "cafe":("장르 식당",(-120,-215,0),0,120,None,(2,4600,3,4600))}
G=NAMES.get(GENRE.lower(),GENRE.lower()); PLACE=globals().get("PLACE") or ("cafe" if G in("drama","romance","interview","comedy") else "night" if G in("horror","thriller","noir","found") else "dusk")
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
        for i,(at,to,lm,kv) in enumerate((((420,1500,1500),(180,200,640),4500,8200),((-900,300,1500),(230,-500,640),3000,8600),((620,-2300,1300),(160,-1500,640),2300,7800))): put(w.spot(f"달빛등 {i}",at,to,lumen=lm,kelvin=kv,cone=34,soft=30,reach=4200),volumetric_scattering_intensity=3.0)
        for i,(x,y) in enumerate(((330,-1300),(120,-350),(340,500))): put(w.bulb(f"등롱 {i}",(x,y,860),lumen=21,kelvin=2300,r=9,reach=900),volumetric_scattering_intensity=2.0)
        mist(w,"밤안개",(230,200,640),1500,.35,height=.25)
    return w
def cafe(name):
    path=f"/Game/{safe(name)}/{safe(name)}"; World("빈 레벨"); EAL.does_asset_exist(path) and EAL.delete_asset(path); return World.on(name,maps_in("RestaurantScene")["Showcase"])      # 이 세트의 빛은 이미 좋다: 블라인드 사이로 드는 해
def film(w):
    _,(x0,y0,a0),room,gap,ev,(lm,kk,rl,rk)=SPOTS[PLACE]; w.remove("주인공","상대","컷",GENRE); ev is not None and w.expose(ev); grade(w,GENRE); f=Film(w,"장르 "+GENRE,24); f.ratio=2.39; K=Keys(f); q=math.radians(a0); z=w.ground(x0,y0,900 if PLACE!="cafe" else 150) or 0
    who_=lambda n,p,t: Human(w,n,human(p,outfit=CLOTHES),(x0,y0,z),t,strands=True); h,o=who_("주인공",HERO,a0),who_("상대",OTHER,a0+180); idle=h.moves("AS_MH_Neutral_Stand_Idle_Loop"); run=G in("action","chase","war")
    walk=h.moves(next(n for n in human_moves() if ("Run_Loop_F" if run else "Walk_Loop_F") in n)); an,rate=(walk,1 if run else .62) if room else (idle,1); v=stride(an)*rate if room else 0; L=shots(GENRE); d,takes=march(L,v,room)
    on=lambda k,side=0:(x0+math.cos(q)*k-math.sin(q)*side,y0+math.sin(q)*k+math.cos(q)*side,z); at=lambda t:on(d(t)); stop=[on(s+v*(b-a)+gap,20) for a,b,s in takes]; there=lambda t: stop[next((i for i,k in enumerate(takes) if t<k[1]-1e-6),-1)]      # 상대는 컷마다 주인공이 갈 곳 앞에 선다
    genre(f,L,Who(at,a0,176,eyes=eyes_of(h,an,at,a0,rate=rate)),to=Who(there,a0+180,176)); T=f.t
    for (a,b,s),p in zip(takes,stop): room and h.go(f,K,[on(-300),on(room+900)],a,b,v,300+s,lambda x,y:z); K.key(K.channels(o.a),max(0,round(a*24)-.5),(*p,0,0,a0+180-o.face),True)
    h.play(f,[(an,0,T,{"rate":rate})]); o.play(f,[(idle,0,T,{"start":1})]); h.act(f,[("calm",0,T,{"start":1})]); o.act(f,[("calm",0,T,{"start":3})])
    for p in (h,o): p.lit(key=(150,95,185),rim=(-90,-150,220),at=160,lumen=lm,kelvin=kk,rim_lumen=rl,rim_kelvin=rk,soft=26,fill=.15)
    print("컷",[round(s,2) for s in f.starts[1:]],"길이",round(T,1)); return f
if STAGE=="get": fab.Get(GET); print(fab.progress())
elif STAGE=="build":
    todo=[lambda:human(HERO,outfit=CLOTHES),lambda:human(OTHER,outfit=CLOTHES),lambda:street(SPOTS["dusk"][0],False),lambda:street(SPOTS["night"][0],True),lambda:cafe(SPOTS["cafe"][0])]
    def tick(dt):
        if not todo: return "built"
        r=todo.pop(0)(); breathe(); isinstance(r,World) and r.save()
else:
    w=World(SPOTS[PLACE][0],fresh=False); f=film(w); breathe(); w.save(); out=f"{OUT}/genre_{G}_{STAGE}"; shutil.rmtree(out,ignore_errors=True); S=list(zip(f.starts,f.starts[1:]+[f.t])); now=[None]
    todo=[dict(start=round((a+b)*12),end=round((a+b)*12)+1) for a,b in S] if STAGE=="look" else [dict(step=6)] if STAGE=="strip" else [{}]
    def tick(dt):
        if now[0] is None:
            if not todo: return {"pictures":len(os.listdir(out)),"folder":out}
            now[0]=Render(f,out,(1280,536) if STAGE=="strip" else (1920,804),samples=(1,12 if STAGE=="strip" else 48),warm=32,**todo.pop(0))
        r=now[0].tick(dt)
        if r: now[0]=None; r["errors"] and print(r)
