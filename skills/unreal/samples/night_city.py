"""비 오는 네온 거리를 달리는 자동차 광고 11초, 네 컷. 거리만 쓰려면 아래 차와 컷을 지우고 카메라를 놓는다.
받을 것(에픽, 무료, 언리얼로 만든 결과물에만): City Sample Buildings(15GB), City Sample Vehicles(7GB), Automotive Substrate Materials, Niagara Examples Pack.
간판은 먼저 그려서 이 컴퓨터의 SIGNS 폴더로 보낸다. 한 글자 이름이 파일 이름이다. 예:
  uv run --with pillow scripts/neon.py "라멘" a.png --colour "#FF3B4E" --second "#FFD23F" --sub "ラーメン" --vertical --frame
  uv run --with pillow scripts/neon.py "약국" c.png --colour "#28E07A" --box --board "#F4FFF6"
가게 안 풍경: scripts/neon.py x s_store1.png --shop store --seed 1 (store, bar, boutique마다 1과 2)
STAGE="film"이면 전편 1920x804(24샘플, M4 Max에서 8분), 아니면 1초에 한 장."""
from kit.city import *; from kit.land import *; from kit.cars import *
STAGE = globals().get("STAGE", "look"); SIGNS = os.path.expanduser("~/unreal/signs/"); PAINT = "MI_Paint_Solid_Black"
TALL = {"a": "#FF3B4E", "e": "#FF43C7", "f": "#FFB23E", "h": "#FF2E2E", "j": "#7C5CFF", "k": "#39FFB0", "m": "#5CC4FF"}      # 세로 간판: 파일 → 거리에 비치는 색
FLAT = {"b": "#2FD6FF", "c": "#28E07A", "d": "#8FB4FF", "g": "#FFC857", "i": "#FF7A1A", "l": "#E83048", "n": "#FFC21A"}      # 벽에 붙는 간판
r = random.Random(5); w = World("네온거리"); st=Street(w,13000,1,230,-3000)
st.row(-1,["SFB_N1","SFB_N1"],x=-3600); st.row(1,["CHA_A01_N1","CHA_A01_N1","CHA_A01_N1"],x=-3300)
for i in range(20):
    s=(-1,1)[i%2]; x=-1900+i*520+r.uniform(-60,60); n=list(TALL)[(i*3)%len(TALL)]; st.neon(f"세로{i}",SIGNS+n+".png",x,s,r.choice((300,430,620,780)),r.uniform(230,420),TALL[n],r.uniform(7,13))
    n=list(FLAT)[(i*2+1)%len(FLAT)]; st.neon(f"가로{i}",SIGNS+n+".png",x+150,-s,r.uniform(290,330),r.uniform(80,115),FLAT[n],r.uniform(6,10),out=False)
for i in range(5): x=-1500+i*1500; s=(-1,1)[i%2]; w.spot(f"가로등빛 {i}",(x,s*150,640),(x,s*60,0),900,5200,58,16,reach=2200); w.box(f"가로등 {i}",(26,74,9),(x,s*150,648),mat="light 5200K 120"); w.cyl(f"가로등대 {i}",7,640,(x,s*215,12),mat="black steel satin wet")
w.hdri("shanghai_bund",lux=.55,turn=120); put(w.things["Sky"].light_component,light_color=unreal.Color(r=150,g=175,b=255,a=255)); w.things["Sky"].light_component.recapture_sky()
fog(w,.05,.08,"#9FB2CC",0,thick=1.0,anis=.45,reach=9000); put(w.things["안개"].component,fog_inscattering_luminance=unreal.LinearColor(.004,.006,.013,1))
drift(w,"비","rain",(300,0,0),(4600,900,1000),9000,power=1)
w.expose(1.5); w.look_good(1.5); w.post(bloom_intensity=.8,vignette_intensity=.35,film_grain_intensity=.14,color_contrast=unreal.Vector4(1.06,1.06,1.06,1))

w.box("바깥바닥",(16000,9000,6),(3500,0,-9),mat="asphalt_02 420 puddles",edge=0)
for s0 in (-1,1): w.box(f"보도{s0}",(13000,230,14),(3500,s0*(165+18+115),0),mat="concrete_pavers 300 puddles",edge=0)
V9=[SIGNS+f"s_{k}{i}.png" for k in ("store","bar","boutique") for i in (1,2)]; st.shops(-2600,7000,1,1,3.2,views=V9); st.shops(1500,7000,-1,2,3.2,views=V9)
E9=effects_in("NiagaraExamples")
for i,(x,y) in enumerate(((-200,-120),(1500,150),(3300,-140))): effect(w,f"김 {i}",E9["NS_Chimney_Smoke"],(x,y,-20),0,.35)
car=Car(w,"차","06",(0,0,0),180,PAINT,tint=.05,plate=None); car.lights(420,5,5200)
f=Film(w,"밤차",24); K=Keys(f); f.keys=K; P=Path([(6500,-10,0),(3000,-10,0),(0,-10,0),(-3000,-10,0)]); D=Drive(f,car,P)
def shot(n,sec,lens,ap,d0,v,at,to,hand=1.0):
    t0=f.t; cam=w.camera(n,at=(0,0,100),to=(100,0,100),lens=lens,f=ap); dist=lambda t:d0+(t-t0)*v; f.shot(cam,sec); D.run(t0,t0+sec,dist); D.camera(cam,t0,t0+sec,at,to,dist,0,hand)
shot("컷1",3.2,40,2.8,2000,620,lambda t:("world",(-900+t*30,75,34)),lambda t:("world",(2600,-10,150)),.4)
shot("컷2",2.4,32,2.8,3600,900,lambda t:(560-t*40,-270,52),lambda t:(30,0,70),1.2)
shot("컷3",2.4,45,2.8,4300,900,lambda t:(-640,150-t*60,60),lambda t:(0,0,80),1.2)
shot("컷4",2.6,24,4,5200,700,lambda t:(-900+t*40,40,470-t*60),lambda t:(420,0,70),.6)
w.save(); print("sec",f.t)
r_=Render(f,OUT+"/"+("night" if STAGE=="film" else "night_look"),(1920,804) if STAGE=="film" else (1280,536),samples=(1,24) if STAGE=="film" else (1,8),warm=32,step=1 if STAGE=="film" else 24); tick=r_.tick
