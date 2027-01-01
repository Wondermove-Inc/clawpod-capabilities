"""고급 거실. 기준: 분양 홍보용 실내 그림. 창 쪽 자연광 + 천장·책장 간접 조명, 돌·나무·천·가죽·금속이 모두 나온다.
받을 것(모두 무료, 기업용 가능): Modern Luxury Sofa 1, Modern Luxury Armchair 2, Modern Luxury Table 1 (Anthony Vargas), Coffee Table Round (Marcus Medeiros);
Megascans 재질: Bardiglio Marble, Oak Veneer, Walnut Veneer, Plain Wool Fabric, Furniture Fabric, Fabric Generic Leather Top Grain Brown, Wall Paint.
보내기: ue.py do <프로젝트> 60 < samples/living.py      마지막 줄에서 시안 / 최종본을 고른다."""
import random, time
FINAL = False      # True: 2560x1600 광선 추적, 약 5분
SOFA, CHAIR, SKY, SUN, WINDOW, EV_, FILL = 90, -242, 3.0, 9000, 62000, 8.2, 20000
r=random.Random(11); SF="MODERN_LUXURY_SOFA_1/"; AR="MODERN_LUXURY_ARMCHAIR_2/"; TB="MODERN_LUXURY_TABLE_1/"
w=World("거실"); L,RR,B,F=-430,430,620,-330; H=286; steps=[]
OAK="ms:Oak_Veneer #A98660 100 satin"; WAL="ms:Walnut 100 satin"; WALL="ms:Wall_Paint #C9C4BA 200 matt"; DARK="paint #1B1A19 satin"; BRZ="bronze satin #4A3A2C"
def step(f): steps.append(f)
@step
def floor():
    w.form("바닥",shapes.tiled(9,9,(120,120),.22),(150,0,-2),mat="ms:Bardiglio #77777A 240 satin clean",uv="own"); w.box("줄눈",(1100,1100,2),(150,0,-2.4),mat="paint #2A2A2B matt",edge=0)
@step
def ceiling():
    w.box("천장안",(960,780,4),(145,60,H+16),mat="paint #E9E6E0 matt",edge=0); X0,X1,Y0,Y1=-60,470,-250,330        # tray opening
    for n,(sx,sy,x,y) in {"앞":(X0-F,860,(X0+F)/2,0),"뒤":(B-X1,860,(X1+B)/2,0),"왼":(X1-X0,Y0-L,(X0+X1)/2,(Y0+L)/2),"오":(X1-X0,RR-Y1,(X0+X1)/2,(RR+Y1)/2)}.items(): w.box("단천장"+n,(sy,sx,12) if n=="왼" else (sx,sy,12),(x,y,H-6),90 if n=="왼" else 0,mat="ms:Oak_Veneer #B08E66 100 matt" if n=="왼" else "paint #E9E6E0 matt",edge=.2)
    for n,(sx,sy,x,y) in {"a":(X1-X0+16,1.6,(X0+X1)/2,Y0-8),"b":(X1-X0+16,1.6,(X0+X1)/2,Y1+8),"c":(1.6,Y1-Y0+16,X0-8,(Y0+Y1)/2),"d":(1.6,Y1-Y0+16,X1+8,(Y0+Y1)/2)}.items(): pass
    for n,(size,at,rot) in {"a":((X1-X0,4),((X0+X1)/2,Y0-7,H+8),R(8,90)),"b":((X1-X0,4),((X0+X1)/2,Y1+7,H+8),R(8,-90)),"d":((Y1-Y0,4),(X1+7,(Y0+Y1)/2,H+8),R(8,180)),"c":((Y1-Y0,4),(X0-7,(Y0+Y1)/2,H+8),R(8,0))}.items(): w.panel("간접"+n,size,at,rot,lumen=1700,kelvin=3000)
    for i,y in enumerate((-120,40,200)):
        w.box(f"매입{i}",(9,34,1.2),(250,y,H+15),mat=DARK,edge=.2)
        for k in (-10,0,10): w.spot(f"매입빛{i}{k}",(250,y+k,H+13),(250+(k*.6),y+k*1.2,0),330,3000,24,1.2)
    w.box("디퓨저",(X1-X0-40,7,2),((X0+X1)/2,Y0-40,H-7),mat=DARK,edge=.2)
@step
def back():
    x=B; z1=H-6
    for i in range(3): w.box(f"문짝{i}",(4,61.6,z1),(x-2,L+31+i*62,0),mat="lacquer #BDB6AA matt",edge=.15)
    w.box("문틈",(2,190,z1),(x+1,L+93,0),mat=DARK,edge=0)
    n0,n1=L+186,L+246                                                                                     # lit niche
    for n,(sx,sy,sz,px,py,pz) in {"뒤":(1.5,60,z1,x+34,(n0+n1)/2,0),"옆1":(36,1.6,z1,x+16,n0+.8,0),"옆2":(36,1.6,z1,x+16,n1-.8,0)}.items(): w.box("벽감"+n,(sx,sy,sz),(px,py,pz),mat=DARK,edge=0)
    for i in range(7):
        z=2+i*39.6; w.box(f"벽감단{i}",(34,57,2.2),(x+16,(n0+n1)/2,z),mat=WAL,edge=.15)
        if i: w.panel(f"벽감빛{i}",(54,1.2),(x+30,(n0+n1)/2,z-.8),R(-78,180),lumen=95,kelvin=2900)
    m0,m1=n1,190; w.box("세로살바탕",(2,m1-m0,z1),(x+1,(m0+m1)/2,0),mat=DARK,edge=0)
    a,b=m0+58,m1-58; mid=(a+b)/2
    for i,(p,q) in enumerate(((a,mid-.2),(mid+.2,b))): w.form(f"대리석판{i}",shapes.slab((3,q-p,z1),(i*1.37,i*.83)),(x-1.5,(p+q)/2,0),mat="ms:Bardiglio #C9C6C0 340 honed clean",uv="own")
    items=[((0,yy,0),(3.4,2.6,z1)) for s0 in (m0+1.8,b+1.8) for yy in [s0+k*4.35 for k in range(13)]]; w.form("세로살",shapes.many(items),(x-1.7,0,0),mat=OAK)
    s0,s1=m1,400                                                                                          # open shelves
    w.box("책장뒤",(1.5,s1-s0,z1),(x+34,(s0+s1)/2,0),mat="ms:Walnut 100 satin",edge=0)
    for y in (s0+1,s0+(s1-s0)/3,s0+2*(s1-s0)/3,s1-1): w.box(f"책장선{y:.0f}",(36,1.8,z1),(x+16,y,0),mat=DARK,edge=.1)
    for i in range(7): w.box(f"책장단{i}",(35,s1-s0,2.4),(x+16,(s0+s1)/2,1+i*45.5),mat=DARK,edge=.1); (w.panel(f"책장빛{i}",(s1-s0-6,1.2),(x+31,(s0+s1)/2,i*45.5-.4),R(-80,180),lumen=150,kelvin=2900) if i else None)
    w.box("서랍",(35,s1-s0-4,40),(x+15,(s0+s1)/2,4),mat=WAL,edge=.2); w.box("책장옆",(40,30,z1),(x+18,s1+15,0),mat=WALL,edge=0)
@step
def right():
    w.box("오른벽",(1000,20,H+20),(150,RR+10,0),mat=WALL,edge=0); w.box("뒤막음",(20,900,H+20),(F-10,0,0),mat=WALL,edge=0); w.box("걸레받이",(960,1.2,7),(150,RR-.6,0),mat=DARK,edge=.1)
    w.box("액자",(150,3.4,112),(360,RR-2,88),mat=DARK,edge=.15); w.box("그림",(146,3.9,108),(360,RR-2,90),mat="aerial_beach_01 #B9B4A8 190 matt",edge=.05); w.spot("그림빛",(340,RR-95,H-8),(360,RR,150),620,3000,30,1.5)
@step
def window():
    y=L-8
    w.box("창위",(960,24,40),(150,y-4,H-22),mat=WALL,edge=0); w.box("창턱",(960,26,3),(150,y-2,-.5),mat="ms:Bardiglio #5A5B5E 260 gloss",edge=.2)
    for i,x in enumerate((-320,-90,140,370,606)): w.box(f"창선{i}",(6.5 if i not in (0,4) else 12,9,H-20),(x,y-8,0),mat="paint #26272A satin",edge=.25)
    for z in (0,H-28): w.box(f"창가로{z}",(940,9,7),(145,y-8,z),mat="paint #26272A satin",edge=.25)
    w.box("유리",(936,1,H-34),(145,y-9,5),mat="glass #F4FAF8",edge=0)
    w.box("커튼레일",(940,14,5),(150,L+13,H-11),mat=DARK,edge=.2)
    for i,(x,ww,f) in enumerate(((520,130,12),(-215,190,16))): w.form(f"속커튼{i}",shapes.drape(ww,H-12,f,4.6,i+3),(x,L+15,.6),90,mat="sheer #EDE8DE 0.8")
    for i,(x,ww,f) in enumerate(((588,46,6),(-306,44,6))): w.form(f"겉커튼{i}",shapes.drape(ww,H-12,f,6.5,i+9,.5),(x,L+27,.6),90,mat="ms:Plain_Wool #8D8578 100 rough fabric")
@step
def things():
    w.rug("러그",(300,450),(300,34,0),mat="ms:Plain_Wool #FFF9EE 70 rough fabric",height=1.5,edge="ms:Plain_Wool #8F857A 60 rough")
    w.soft("소파",SF+"SM_SOFA_1",(452,0,0),SOFA,1.18,{1:"ms:Plain_Wool #CDC4B5 52 rough chunky fabric"},.95,[(-62,8,42,46,5.2),(58,6,42,44,4.6),(4,10,42,50,3.4)],22,.42)
    for i,(m,x,y,z,t,c) in enumerate((("SM_CUSHION_1",470,-92,44,66,"ms:Plain_Wool #9A5B38 34 rough chunky fabric"),("SM_CUSHION_2",456,-58,44,104,"ms:Furniture #D9D1C3 40 rough chunky fabric"),("SM_CUSHION_1",476,72,44,118,"ms:Plain_Wool #55524A 34 rough chunky fabric"))): w.soft(f"쿠션{i}",SF+m,(x,y,z),t,1.05,c,.5,(),12,.12)
    w.soft("안락의자",AR+"SM_ARMCHAIR_2",(258,196,2.2),CHAIR,1.08,{1:"ms:Fabric_Generic #8E5230 60 satin",0:WAL},.35,[(0,-4,42,30,2.2)],26,.08); w.place("담요",AR+"SM_ARMCHAIR_2_BLANKET",(264,220,41.6),CHAIR,1.0,"ms:Plain_Wool #CFC7B8 24 rough fabric")
    w.place("원탁","Coffee_Table_Round_Concrete/SM_Coffee_Table_Round_Concrete",(308,-8,1.6),20,.98,{1:"ms:Bardiglio #DDDBD6 220 gloss",0:BRZ}); w.place("곁탁자",SF+"SM_SIDE_TABLE_1",(420,-164,2.0),80,1,{0:BRZ})
    w.place("스탠드",AR+"SM_FLOOR_LAMP_4",(520,165,0),200); w.bulb("스탠드빛",(500,158,136),900,2800,9)
    w.place("가지",TB+"SM_DECO_JAR_1",(296,18,31),30,.72,{0:"glass #7F9088"}); w.place("책1",SF+"SM_DECO_BOOK_1",(330,-40,31),25,1.1); w.place("책2",SF+"SM_DECO_BOOK_2",(332,-38,34.4),52,1); w.place("조각4",SF+"SM_DECO_SCULPTURE_4",(332,-38,37.6),20,.9); w.place("접시",TB+"SM_PLATE_1",(276,-34,31),0,1.1)
    w.place("나무",SF+"SM_LYRATA_6",(540,-352,22),0,1.75); w.place("화분",SF+"SM_LYRATA_MACETA_4",(540,-352,0),0,1.75)
    w.place("바닥책",SF+"SM_DECO_BOOK_1",(226,-96,1.9),35,1); w.place("바닥책2",SF+"SM_DECO_BOOK_2",(228,-94,5.2),62,.95)
    w.place("곁탁자2",AR+"SM_SIDE_TABLE_7",(196,300,0),0,1.05); w.place("받침",AR+"SM_DECO_3",(196,300,58),0,.8); w.model("세라믹2","ceramic_vase_02",(196,303,60.5),0,.62,mat="ms:Wall_Paint #2E2B28 60 matt")
    w.model("세라믹1","ceramic_vase_04",(420,-164,62),0,.8,mat="ms:Wall_Paint #6E655A 60 matt")
    w.rest("원탁","곁탁자","곁탁자2","가지","책1","책2","조각4","접시","바닥책","바닥책2","받침","세라믹2","세라믹1")      # 아래 것부터: 눈대중 높이는 뜬다
@step
def shelves():
    cols=("#D8D0C2","#8C8479","#3B3A38","#B7A58C","#6B2F22","#C9C5BD","#4D5A55")
    def books(tag,x,y0,z,n):
        y=y0; fam=r.choice(((21,14),(24,17),(28,21),(19,12.5)))
        for i in range(n):
            t=r.choice((1.3,1.8,2.2,2.8,3.6)); h=fam[0]*r.uniform(.9,1.12); d=fam[1]*r.uniform(.92,1.08); c=r.choice(cols); tilt=r.uniform(8,13) if i==n-1 and n>4 else r.uniform(-.8,.8); X=x-r.uniform(0,2.2)
            w.box(f"{tag}겉{i}",(d,t,h),(X-d/2,y+t/2,z),R(roll=tilt),mat=f"{r.choice(('ms:Furniture','ms:Plain_Wool'))} {c} {r.choice((8,14,30))} matt",edge=.12); w.box(f"{tag}속{i}",(d-.7,t-.6,.5),(X-d/2-.1,y+t/2-math.sin(math.radians(tilt))*h,z+h*math.cos(math.radians(tilt))-.1),R(roll=tilt),mat="paint #E6DCC6 matt",edge=0); y+=t+.1+(3.5 if tilt>5 else 0)
        if r.random()<.4 and n<8:
            for q in range(r.randint(1,3)): w.box(f"{tag}눕{q}",(15,22,2.2),(x-9,y+15,z+q*2.3),r.uniform(-8,8),mat=f"ms:Furniture {r.choice(cols)} 14 matt",edge=.12)
        return y
    deco=[("antique_ceramic_vase_01",.62),("wooden_bowl_01",1.0),None,("brass_candleholders",.9),("ceramic_vase_04",.72),("tea_set_01",1.0),None,("carved_wooden_plate",.8),("brass_vase_03",.6),("ceramic_vase_02",.62),None,("wooden_bowl_02",1.0),("brass_vase_01",.55)]
    def piece(n,x,y,z):      # 칸마다 다른 물건, 가끔은 비워 둔다
        d=deco.pop(0) if deco else None
        if d: w.model(n+"물건",d[0],(x,y,z),r.uniform(-30,30),d[1])
    x=B+22; yn=(L+186+L+246)/2
    for i in range(1,6):
        z=4.4+i*39.6
        if i%2: books(f"감{i}",x,yn-24,z,r.randint(5,8))
        else: piece(f"감{i}",B+12,yn,z)
    for i in range(1,6):
        for k in range(3):
            y0=194+k*70; z=3.4+i*45.5; q=r.random()
            if q<.5: books(f"장{i}{k}",x,y0+r.uniform(0,10),z,r.randint(6,12))
            else: piece(f"장{i}{k}",B+12,y0+30,z)
@step
def light():
    w.hdri("canary_wharf",lux=SKY,turn=150); s=w.add("Sun",unreal.DirectionalLight,(0,0,900),R(-24,68)).light_component; put(s,intensity=SUN,light_source_angle=2.4,use_temperature=True,temperature=5000.0)
    w.panel("하늘창",(930,250),(145,L-60,135),R(0,90),lumen=WINDOW,kelvin=6900); w.panel("뒤창",(700,220),(F+4,0,150),R(-4,0),lumen=FILL,kelvin=5600); w.expose(EV_); w.look_good(3); w.panel("오른채움",(420,200),(120,RR-6,150),R(0,-90),lumen=FILL*.5,kelvin=4800); w.post(bloom_intensity=.18,vignette_intensity=.12)
    w.camera(at=(-138,14,84),to=(430,10,96),lens=27,f=8,focus=580)
_t = None
def tick(dt):
    global _t
    if steps:
        f = steps.pop(0); f(); print("다 됨:", f.__name__); return
    if not _t:
        w.save(); f = Film(w, "본"); f.shot(w.cam, 1 / 30)
        _t = Render(f, OUT + "/living", (2560, 1600), path_traced=True, samples=(1, 1), spp=512, warm=8) if FINAL else Render(f, OUT + "/living_look", (1600, 1000), samples=(1, 16), warm=48); return
    return _t.tick(dt)
