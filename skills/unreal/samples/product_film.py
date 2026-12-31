"""광선 추적으로 찍은 제품 광고 12초, 네 컷. PRODUCT="perfume": 숲속 통나무 위의 호박색 향수병. PRODUCT="ring": 젖은 조약돌 사이의 다이아몬드 반지.
실제 디올, 에스티 로더, 샤넬, 롤렉스 광고와 섞은 숨김 심사: 향수 컷마다 6.3~7.3, 반지 6.2~7.2, 둘 다 평균 6.75, 같은 심사의 실제 광고 6.6. 컷마다 멈춘 그림 한 장을 본 점수다.
까닭과 요령은 references/products.md. 상표와 이름(SOUS-BOIS)은 지어낸 것이다.
받을 것(Fab, 에픽 메가스캔, 무료): STAGE="get". Poly Haven의 하늘과 나무결은 저절로 받는다.
STAGE: get(받기) / look(컷마다 한가운데 한 장, 완성본 화질, 1분 남짓) / film(전편 288장, M4 Max에서 한 시간 안팎). film이 끊기면 START=다음 장 번호로 이어 찍는다. 끝나면 scripts/finish.py --cuts 3,6,8.5 --mood calm
다른 제품: bottle()이나 ring() 자리에 w.add()로 제조사 모델을 놓는다. 치수는 cm로 적고 K배로 키운다. 글씨는 흰 바탕에 검은 그림(LABEL)."""
from kit.land import *; from kit import fab, library, materials, shapes
from kit.materials import solid
import random, shutil
STAGE=globals().get("STAGE","look"); PRODUCT=globals().get("PRODUCT","perfume"); START=globals().get("START",0); LABEL=globals().get("LABEL",os.path.dirname(library.__file__)+"/data/label.png")
K=10.0      # 열 배로 짓는다: 액체가 빛을 빨아들이는 정도에 한계가 있어 진짜 크기로는 색이 들지 않는다
v4=lambda *x:unreal.Vector4(*x,1); keep=lambda w,d,n,uv="box",**k: shapes.keep(d,w.dir+"/Forms",n,uv,nanite=False,collide=False,**k); rgb=lambda r,g,b: unreal.Color(r=r,g=g,b=b,a=255); found={}
def scan(name,i=0):
    if name not in found: found[name]=library.scans(name)
    if not found[name]: raise RuntimeError(f'{name}: not in this project yet. Run this sample once with STAGE="get"')
    return found[name][i%len(found[name])]
def lay(w,name,i,at,turn,size): return w.add(f"자연 {len(w.things)}",scan(name,i),tuple(c*K for c in at),turn,size*K,folder="자연")
def top(w,x,y,hi=60): h=w.ground(x*K,y*K,hi*K,3000); return None if h is None else h/K

def bottle(w,at,turn,liquid="#D98A2B",cap="smoked_walnut_veneer 130 #6B4429 satin"):
    """유리 덩어리, 그 안의 액체(굴절은 둘의 차이만), 목, 마개, 글씨, 그리고 병 바로 뒤에서 액체를 밝히는 빛 카드"""
    x,y,z=at; q=math.radians(turn)
    def part(n,mesh,dz,mat,dy=0,dx=0,face=0): a=w.add("병 "+n,mesh,((x+math.cos(q)*dx-math.sin(q)*dy)*K,(y+math.cos(q)*dy+math.sin(q)*dx)*K,(z+dz)*K),turn+face,1,mat=mat); return a
    block=lambda a,b,h,e: shapes.cube((a*K,b*K,h*K),e*K); lathe=lambda P: shapes.turned([(a*K,b*K) for a,b in P],160); flat=lambda a,b: w._same("card",lambda: shapes.card(a*K,b*K,.02*K),a*K,b*K,.02*K,uv="own")
    part("유리",keep(w,block(7.2,3.6,9.4,.5),"glass"),0,solid("#F4FBF6",60)); part("향수",keep(w,block(6.3,2.7,7.0,.75),"juice"),.95,solid(liquid,23,1.09))
    part("목",keep(w,lathe([(0,0),(1.35,0),(1.35,.25),(1.15,.35),(1.15,1.25),(0,1.25)]),"neck"),9.35,"brass satin"); part("마개",keep(w,lathe([(0,0),(1.62,0),(1.7,.08),(1.7,2.75),(1.6,2.9),(0,2.9)]),"cap","own"),10.3,cap)
    part("글씨",flat(4.6,3.45),3.0,materials.print_(LABEL,"#F6E7C6",0,.45),-1.815,face=-90); part("속빛",flat(7.2,11),-3.0,materials.halo("#FFC98A",2.8),2.6,1.0,face=-90)
def droplets(w,at,turn,n=220,seed=2):
    """유리에 맺힌 물방울: 잔 이슬이 무리 지고, 몇은 붙고, 몇은 흘러내린 자국을 남긴다. 고르게 뿌리면 기포로 보인다. 글씨 위는 비운다"""
    r=random.Random(seed); g=unreal.DynamicMesh(); P=[]; runs=[]; far=lambda a,b,s,m: all(math.hypot(a-p,b-q)>(s+t)*m for p,q,t,_ in P); word=lambda a,b: abs(a)<2.3 and 3.2<b<6.1
    for _ in range(4):
        a,b,s=r.choice((-1,1))*r.uniform(2.6,3.2),r.uniform(1.0,4.2),r.uniform(.17,.24); runs.append(a); P.append((a,b,s,1.5)); y=b+s*2
        while y<b+r.uniform(2.2,4.6) and y<9: t=r.uniform(.03,.07); P.append((a+r.uniform(-.05,.05),y,t,r.uniform(1.2,2.4))); y+=t*r.uniform(2.2,6)
    spots=[(r.uniform(-3.3,3.3),r.uniform(.5,7.6),r.uniform(.5,1.5)) for _ in range(9)]
    for _ in range(n*40):
        if len(P)>=n: break
        a,b,q=r.choice(spots); a,b=a+r.gauss(0,q*.6),b+r.gauss(0,q*.8); s=min(.2,.018+r.expovariate(26))
        if abs(a)<3.42 and .3<b<7.7 and not word(a,b) and all(abs(a-c)>.12 for c in runs) and far(a,b,s,r.choice((.8,1.05,1.05,1.05))): P.append((a,b,s,r.uniform(.95,1.4)))
    d=shapes.ball(1,1,12)
    for a,b,s,h in P: shapes.join(g,d,(a*K,-1.8*K,(b-s*h)*K),r.uniform(0,90),(s*K*r.uniform(.9,1.1),s*.5*K,s*h*K))
    w.add("물방울",keep(w,g,"drops"),tuple(c*K for c in at),turn,mat=solid("#FFFFFF",300,1.33))
def ring(w,at,turn,lean,gem=.8,metal="gold mirror #F6CFA0"):
    """세운 반지(안지름 1.7cm): 구멍이 앞을 보고 보석이 위. lean: 보석이 카메라를 보도록 앞으로 숙이는 각"""
    band,gems,one=unreal.DynamicMesh(),unreal.DynamicMesh(),shapes.brilliant(1); g=gem/2; zc=1+g*.93; sg=lambda v,p: math.copysign(abs(v)**p,v); ball=lambda p,s: shapes.join(band,shapes.ball(s*K,1,12),tuple(c*K for c in p))
    shapes.join(band,shapes.hoop([((.95+.105*sg(math.cos(t),.75))*K,.17*sg(math.sin(t),.6)*K) for t in (2*math.pi*(i+.5)/40 for i in range(40))],256),(0,0,0),R(0,0,90)); shapes.join(gems,one,(0,0,zc*K),R(0,11,0),g*K)
    shapes.join(band,shapes.hoop([((g*.675+.024*math.cos(t*math.pi/6))*K*.8,(zc-g*.5+.03*math.sin(t*math.pi/6))*K) for t in range(12)],96))      # 발을 묶는 고리
    for i in range(6):      # 여섯 발
        a=math.radians(30+60*i); c,s,G=math.cos(a),math.sin(a),g*1.03; shapes.join(band,shapes.pipe([tuple(v*K for v in p) for p in ((c*.1,s*.1,1),(c*G*.62,s*G*.62,zc-g*.5),(c*G,s*G,zc-.02),(c*G,s*G,zc+.05),(c*G*.93,s*G*.93,zc+.1))],.032*K,14)); ball((c*G*.93,s*G*.93,zc+.065),.042)
    for i in range(18):      # 어깨에 박은 작은 보석과 알갱이
        a=(1 if i<9 else -1)*math.radians(24+i%9*8.2); shapes.join(gems,one,(math.sin(a)*1.062*K,0,math.cos(a)*1.062*K),R(-math.degrees(a),0,0),(.062-.0022*(i%9))*K)
        for e in (-1,1): ball((math.sin(a+.07)*1.075,e*.066,math.cos(a+.07)*1.06),.017)
    p=tuple(c*K for c in at); w.add("반지",keep(w,band,"band"),p,R(0,turn,lean),mat=metal); w.add("다이아몬드",keep(w,gems,"stones","own",smooth=True),p,R(0,turn,lean),mat=solid("#FFFFFF",300,2.4))

def light(w,sky,tint,sun,shafts,fill,side):
    k=w.hdri("mossy_forest",sky,turn=120); put(k.light_component,light_color=tint); s=w.add("해",unreal.DirectionalLight,(0,0,500),R(-27,-62)).light_component; put(s,intensity=sun,use_temperature=True,temperature=4300.0,light_source_angle=1.4,atmosphere_sun_light=False)
    w.panel("앞빛",(500,500),(-520,-640,420),R(-24,52,0),fill,5600,2200); w.panel("옆빛",(120,900),(620,120,300),R(-14,190,0),side,4300,2200)
    for i,(x,y,wide,roll,p) in enumerate(((-34,46,20,28,.2),(-8,64,32,26,.16),(24,52,14,30,.15),(56,80,38,27,.18),(4,90,60,25,.09))): glow(w,f"햇살 {i}",(x,y,-30),(wide,150),"#FFE3AE",p*shafts,roll)      # 나무 사이로 비스듬히 드는 햇살: 뒤에 세운 빛 카드
def glow(w,name,at,size,colour,power,roll=0): a=w.add(name,w._same("card",lambda: shapes.card(100,100,.2),100,100,.2,uv="own"),tuple(c*K for c in at),0,V(size[0]*K/100,1,size[1]*K/100),mat=materials.halo(colour,power)); a.set_actor_rotation(R(roll,-90,0),False)
def forest(w):
    r=random.Random(3); lay(w,"Mossy_Log",0,(0,1,-13),8,1.25); u=min(h for h in (top(w,x,y) for x in (-3,0,3) for y in (-1.2,1.2)) if h is not None)      # u: 병이 앉을 높이
    lay(w,"Mossy_Rocks",0,(10,40,-34),20,.5); lay(w,"Mossy_Forest_Boulder",0,(-75,120,-70),40,.55); lay(w,"Mossy_Birch_Log",0,(30,70,-30),150,.8)
    for i,(x,y,t,s) in enumerate(((-16,5,20,.42),(15,7,200,.4),(-24,0,10,.5))): lay(w,"Icelandic_Rock_Moss",i,(x,y,(top(w,x,y) or 0)-.5),t,s)
    for n,i,x,y,z,t,s in (("Lady_Fern",3,-37,24,-19,30,.36),("Silver_Lady_Fern",2,52,40,-19,200,.3),("Lady_Fern",0,-50,62,-36,120,.45),("Lady_Fern",1,-15,-27,-11,300,.15),("Lady_Fern",2,19,-24,-13,80,.16),("Lady_Fern",2,17,12,-7,150,.2),("Silver_Lady_Fern",1,34,48,-20,60,.26),("Lady_Fern",1,120,130,-52,200,1)): lay(w,n,i,(x,y,z),t,s)
    for i,(x,y,t,s) in enumerate(((-5.4,.8,90,.15),(5.5,1.6,10,.14),(-2.6,-2.9,40,.05),(1.4,-3.1,160,.045),(3.9,-2.3,250,.06),(-4.4,-1.9,310,.055))): lay(w,"Icelandic_Rock_Moss",i+4,(x,y,u-1),t,s)      # 병 밑을 감싸는 이끼: 놓인 것이 아니라 자리 잡은 것으로 보인다
    for _ in range(16):
        x,y,t,s=r.uniform(-18,18),r.uniform(-6,4),r.uniform(0,360),r.uniform(.06,.14); h=top(w,x,y)
        if h is not None and abs(x)>4.6: lay(w,"Stones_and_Pebbles",r.randrange(7),(x,y,h-.05),t,s)
    return u-.45
def pebbles(w):
    r=random.Random(3); w.box("흙",(900,900,4),(0,200,-14),mat="paint #14100C matt",edge=0)
    def stone(x,y,z,s):
        c=w.add(f"돌 {len(w.things)}",scan("Stones_and_Pebbles",r.randrange(7)),(x*K,y*K,z*K),R(r.uniform(-25,25),r.uniform(0,360),r.uniform(-25,25)),s*K,folder="돌").static_mesh_component
        for i in range(c.get_num_materials()): c.set_material(i,materials.aged(c.get_material(i),"wet dark #2B2B2D"))      # 젖어 어두운 돌: 밝은 돌은 상품과 다툰다
    y=-7.0
    while y<44:
        far=y>=17; x=(-26 if far else -15)+r.uniform(0,1.2)
        while x<(26 if far else 15): stone(x+r.uniform(-.25,.25),y+r.uniform(-.25,.25),r.uniform(-1.15,-.75)-.02*max(0,-y)-.35*(abs(x)<3.4 and -3.6<y<2.8),r.uniform(.2,.34)*(1.7 if far else 1)); x+=2.6 if far else 1.35
        y+=2.2 if far else 1.15
    for _ in range(26):
        x,y=r.uniform(-9,9),r.uniform(-4,10)
        if abs(x)>3.4 or y>3: stone(x,y,r.uniform(-.25,0),r.uniform(.12,.3))
    for _ in range(150): stone(r.gauss(0,2.1),r.uniform(-3.4,2.6),r.uniform(-.5,-.28),r.uniform(.07,.13))      # 상품 곁은 잔돌: 큰 돌은 상품을 가린다
    for i,(x,y,t,s) in enumerate(((-4.6,2.2,20,.07),(5.2,3.4,200,.08),(-8.5,5,10,.09),(2.6,6.5,70,.07),(8.8,.4,120,.06),(-3.4,-3.6,300,.045))): lay(w,"Icelandic_Rock_Moss",i,(x,y,-.45),t,s)
    lay(w,"Mossy_Log",0,(4,50,-9),12,.9); lay(w,"Mossy_Forest_Boulder",0,(-45,95,-50),40,.45); lay(w,"Mossy_Rocks",0,(26,46,-20),20,.4); g=unreal.DynamicMesh(); d=shapes.ball(1,.8,14)
    for _ in range(120):
        x,y,s=r.gauss(0,3.6),r.uniform(-4,5),min(.16,.02+r.expovariate(22)); h=top(w,x,y,3)
        if h is not None: shapes.join(g,d,(x*K,y*K,(h-s*.45)*K),0,s*K)
    w.add("이슬",keep(w,g,"dew"),(0,0,0),mat=solid("#FFFFFF",300,1.33))
def sparks(w,n=10):      # 작고 센 빛 여럿이 보석의 면마다 다른 색으로 튄다. 크면 면 하나가 통째로 하얗게 탄다
    r=random.Random(5)
    for i in range(n):
        a,e=r.uniform(-150,-30),r.uniform(12,75); f=math.cos(math.radians(e))*300; c=w.panel(f"반짝 {i}",(r.uniform(4,10),r.uniform(4,10)),(math.cos(math.radians(a))*f,math.sin(math.radians(a))*f,math.sin(math.radians(e))*300),R(-e,a+180,0),10,r.choice((3600,5200,7500)),900)
        if i%2: put(c,use_temperature=False,light_color=r.choice((rgb(255,70,30),rgb(50,120,255),rgb(255,190,40),rgb(120,90,255))))

def shot(f,name,lens,a0,a1,b0,b1,focus,sec,u):
    """a0→a1: 카메라, b0→b1: 볼 곳, focus: 초점. 모두 제품을 (0, 0, 0)에 둔 cm. 조리개는 언리얼이 여는 끝인 f/1.2: 열 배 장면에서는 진짜 f/12 접사만큼 흐려진다"""
    go=lambda p,q: lambda t: [(m+(n-m)*t/sec+(u if i==2 else 0))*K for i,(m,n) in enumerate(zip(p,q))]; f.take(f.w.camera("카메라 "+name,lens=lens,f=1.2),sec,go(a0,a1),go(b0,b1),hand=0,focus=(focus[0]*K,focus[1]*K,(focus[2]+u)*K))
def perfume(w):
    u=forest(w); bottle(w,(0,0,u),-9); droplets(w,(0,0,u),-9); u+=.45; light(w,2.4,rgb(255,255,255),15,2,500,400)
    c=w.panel("번진 빛",(7*K,2.4*K),(0,-3.4*K,(u+1.6)*K),R(-90,0,0),9,2600,60*K); put(c,use_temperature=False,light_color=rgb(255,150,50))      # 액체를 지난 호박색 빛이 이끼에 번진다
    put(w.add("안개",unreal.ExponentialHeightFog,(0,0,-300)).component,fog_density=.005,fog_height_falloff=.02,enable_volumetric_fog=True,volumetric_fog_scattering_distribution=.75,volumetric_fog_distance=9000.0); f=Film(w,"향수 광고",24)
    shot(f,"잎 사이",80,(-24,-60,4.5),(-14,-60,6),(4.6,0,6),(3.6,0,6),(0,-1.8,5),3,u); shot(f,"이슬",150,(-21,-31,9.5),(-17,-34,8),(.5,-1,6.3),(.1,-1,5.3),(.3,-1.8,5.4),3,u)
    shot(f,"어깨",100,(22,-33,13.4),(18,-35,12.4),(.6,0,10.2),(.4,0,9.8),(.4,-1.2,9.3),2.5,u); shot(f,"전체",76,(-9,-60,8.5),(-4,-56,7.5),(2.7,0,5.6),(2.3,0,5.5),(0,-1.8,5),3.5,u); return f,14
def jewel(w):
    pebbles(w); u=.55; ring(w,(0,0,u),-14,-22); light(w,1.7,rgb(255,240,222),6,.8,200,50); glow(w,"노을",(6,75,-15),(90,36),"#FFB56A",.3); sparks(w); f=Film(w,"반지 광고",24)
    shot(f,"다가감",110,(-8,-15.5,3.6),(-6,-14,3.3),(.75,0,.42),(.5,0,.42),(0,-.5,1.2),3,u); shot(f,"보석",105,(-4,-9.5,5.6),(-2.2,-9.5,5),(0,0,1),(.05,0,1),(0,-.55,1.35),3,u)
    shot(f,"어깨",120,(8,-9,2.6),(6.8,-10,2.4),(.25,0,1),(.15,0,1),(.25,-.6,1.35),2.5,u); shot(f,"전체",128,(-10.5,-15,6.4),(-9,-15.5,5.6),(1.1,0,.45),(.8,0,.4),(-.2,-.5,1),3.5,u); return f,24
if STAGE=="get":
    fab.Get([(i,n,{"assetFormat":"gltf"}) for i,n in (("3c04459d-c231-4095-be6a-f5ad4e8e922d","Mossy Log"),("2a94dc89-d1fd-4941-b90a-399f1539a830","Mossy Birch Log"),("8cf6b5fa-fc74-4e00-aa37-8cb239bf9782","Mossy Forest Boulder"),("bc7eac50-24f4-4fe9-b52f-a9350a0d2216","Mossy Rocks"),("3eead001-af7f-4b65-afcc-89c368f089bc","Lady Fern"),("6a980692-8eb3-4178-a683-5ce86d8620ff","Silver Lady Fern"),("a47d5ce5-dd6f-42c1-b253-d75cc94301a0","Icelandic Rock Moss Scatter"),("9be30f80-f513-4fac-8d67-99e338c585ba","Stones and Pebbles Pack"))],prefer=("high","2k","medium","4k"),at_once=3); print(fab.progress())
else:
    World("빈 레벨"); w=World("제품 "+PRODUCT); f,bounces=(jewel if PRODUCT=="ring" else perfume)(w); w.expose(.95); w.look_good(2)
    w.post(bloom_intensity=.35,vignette_intensity=.35,film_grain_intensity=.06,color_contrast=v4(1.04,1.04,1.04),color_saturation=v4(.97,.97,.97),path_tracing_max_bounces=bounces,path_tracing_enable_denoiser=True)
    end=round(f.t*24); f.seq.set_playback_end(end); breathe(); w.save(); print(f.t,f.starts); out=f"{OUT}/{PRODUCT}_{STAGE}"; START or shutil.rmtree(out,ignore_errors=True); now=[None]
    todo=[(START,end)] if STAGE=="film" else [(m,m+1) for m in (round((a+b)/2*24) for a,b in zip(f.starts,f.starts[1:]+[f.t]))]
    def tick(dt):
        if now[0] is None:
            if not todo: return {"pictures":len(os.listdir(out)),"folder":out}
            a,b=todo.pop(0); now[0]=Render(f,out,(1920,1080),samples=(1,1),warm=8,path_traced=True,spp=48 if STAGE=="film" else 64,start=a,end=b)
        q=now[0].tick(dt)
        if q: now[0]=None; q["errors"] and print(q)
