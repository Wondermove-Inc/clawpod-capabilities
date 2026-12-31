"""푸른 저녁의 테슬라 광고 9.9초, 다섯 컷: 뒤를 쫓다 휙 돌아, 시간이 늘어지는 낮은 앞모습, 전조등, 가로등 길, 마지막 앞모습. FLYBY=True면 뒤차와 함께 스쳐 지나가는 컷이 더 붙는다(11.4초).
실제 제네시스, 테슬라, BMW 광고와 섞은 숨김 심사: 다섯 컷 6.2~7.2, 평균 6.7, 같은 심사의 실제 광고 6.6(다른 심사까지 6.5~7.1). 컷마다 멈춘 그림 한 장을 본 점수다. 까닭은 references/cars.md와 motion.md. 어떤 차 파일이든 주인공이 된다.
준비(모두 연결된 컴퓨터에서, Blender 4 이상) 1. 차: python3 scripts/free_model.py get 34a968d5 roadster.blend "tesla" (BlenderKit, 무료). 사용자에게 제조사 파일이나 산 모델이 있으면 그것이 낫다. 실제 상표이니 광고에 쓸 때는 사용자에게 알린다.
준비 2. 나누기: blender -b -Y roadster.blend --python scripts/split_car.py -- roadster.blend ~/unreal/cars/roadster --front=-y --length 442   (나온 그림 네 장으로 앞뒤를 확인한다)
준비 3. Fab(에픽, 무료): Automotive Substrate Materials, Automotive Bridge Scene. STAGE="get"이 받는다.
STAGE: get(받기) / look(컷마다 한가운데 한 장, 완성본 화질, 2분) / film(전편, M4 Max에서 15~20분). 끝나면 scripts/finish.py --cuts 1.58,4.0,5.29,7.29 --hits 4.0 --mood drive
다른 차: looks()에 재질 이름표를 하나 더 쓰고 HERO를 바꾼다. Own(…).slots()가 이름을 알려 준다. 뒤차(FLYBY)는 174f4548 "sport sedan", --front=-y --length 490 --tyre SideWall."""
from kit.cars import *; from kit.world import *; from kit.land import *; from kit.drive import *; from kit.moves import *
from kit import fab, shapes
import shutil
STAGE=globals().get("STAGE","look"); CARS=os.path.expanduser(globals().get("CARS","~/unreal/cars/")); HERO=globals().get("HERO","roadster"); SECOND=globals().get("SECOND","sedan"); FLYBY=globals().get("FLYBY",False); v4=lambda *x:unreal.Vector4(*x,1)
if STAGE=="get":
    U=lambda v:{"assetFormat":"unreal-engine","engineVersion":v,"distributionMethod":"asset_pack"}; fab.Get([("1272587c-1431-4878-9d78-2a6b84ebe839","Automotive Substrate Materials",U("UE_5.7")),("a472df9d-9179-4743-8d41-335f9ef55546","Automotive Bridge Scene",U("UE_5.3"))]); print(fab.progress())
else:
    mi("MI_Aluminum"); DRL,TAIL="light 7000K 60","light #FF0A05 14"; PAINT=variant("MI_Paint_Metallic_Silver","graphite",col={"Tint":(.20,.215,.24,1)}); DARK="MI_Paint_Solid_Black"; RED=variant("MI_Windshield_VLT_70_Lumen","redlens",col={"Transmittance Tint":(.5,.02,.02,1)})
    GL,GF,LENS=glass(.10),glass(.35),glass(.92); BLK,SAT,TYRE="MI_Plastic_Black_Gloss_OPBR","MI_Plastic_Black_Satin_OPBR","MI_Plastic_Black_Rough_OPBR"
    def looks(name,paint):      # 파일의 재질 이름 -> 자동차 전용 재질. 안쪽 등은 켜고, 렌즈는 맑게, 창은 짙게
        return {"roadster":{"CarPaintjob":paint,"CarbonFiber*":"MI_CarbonFiber_Twill","Logo":"MI_Chromium","BlackPlastic":BLK,"BlackAluminium":SAT,"Rim":"MI_Chromium","RimLogo":"MI_Chromium","Tyres":TYRE,"BrakeDisk":"MI_Cast_Iron","MetalicRed":"MI_Paint_Caliper_Gloss_Red","Reflectors":"light #FF0A05 5","RedLights":"light #FF0A05 14","WhiteLights":DRL,"WhiteLeather":"MI_Leather_White_Matte_OPBR","WhiteInterior":"MI_Leather_White_Matte_OPBR","BlackLeather":"MI_Leather_Black_OPBR","BlackInterior":SAT,"GreyInteriorMaterial":"MI_Plastic_Gray_Matte_OPBR","ScreenFrame":BLK,"SteeringWheel*":SAT,"mirror":"MI_Mirror_40_Daytime","WallpaperScreen":"light #3A5A7A .6","Glass":glass(.35)},
            "sedan":{"Car_Paint*":paint,"Grey_paint":paint,"Black_plastic*":SAT,"black_rubber":SAT,"Metal05*":"MI_Chromium_Black","Metal":"MI_Aluminum","chrome":"MI_Chromium","Chrome_Smooth":"MI_Chromium","wavy_chrome":"MI_Chromium","blue_chrome":"MI_Chromium","steel":"MI_Aluminum","Steel":"MI_Aluminum","nickel*":"MI_Chromium","Nickel":"MI_Cast_Iron","Burlington_Leather":"MI_Leather_Brown_OPBR","Top_Seat_Material":"MI_Leather_Beige_OPBR","Vinyl_Piping":"MI_Leather_Black_OPBR","Material_001":SAT,"inside_mesh":SAT,"Mesh":BLK,"Wavy_plastic":BLK,"glossy_plastic":BLK,"Mirror":"MI_Mirror_40_Daytime","Carlight_triangle_chrome_white":"MI_Aluminum_ReflectorBack_0_Tight","Carlight_triangle_chrome_white_001":LENS,"DRL*":DRL,"Rim_paint":"MI_Chromium_Black","Rim_accent":BLK,"1_car_paint*":"MI_Cast_Iron","Calipers":"MI_Paint_Caliper_Matte_Black","Bronze":"MI_Cast_Iron","Metal_00*":"MI_Cast_Iron","Aluminium_rope":"MI_Aluminum","License_plate":SAT,"Licence_plate_metal":SAT,"Glass":GF,"Sunroof":GL,"Windshield_Glass":glass(.45),"Dark_glass*":GL,"Clear_Green_glass":LENS,"Clear_Glass":LENS,"Red_Glass":"light #FF0A05 7","Orange_Glass*":"glass #B4641C"}}[name]
    def grade(w,ev,**k): w.expose(ev); w.look_good(2); w.post(**{**dict(film_grain_intensity=.12,color_saturation=v4(.94,.94,.94)),**k})
    def wet(w):
        """비 온 뒤의 아스팔트: 하늘과 등불이 비친다. 세트의 도로 위에 한 겹 깐다"""
        w.box("노면",(46000,1240,2),(0,330,1.6),mat="asphalt_02 420 #55565A drying",edge=0); w.box("중앙선 1",(46000,11,.4),(0,322,3.4),mat="paint #C9A24A rough damp",edge=0); w.box("중앙선 2",(46000,11,.4),(0,346,3.4),mat="paint #C9A24A rough damp",edge=0)
        for i in range(76): w.box(f"차선 {i}",(300,12,.4),(-22800+i*600,640,3.4),mat="paint #D8D8D4 rough damp",edge=0); w.box(f"차선 b{i}",(300,12,.4),(-22800+i*600,20,3.4),mat="paint #D8D8D4 rough damp",edge=0)
    def stage(w,turn,ev,sky=.5,dome=.42,much=1.6):
        """푸른 저녁: 어둑한 하늘빛, 다리를 따라 켜진 노란 가로등, 젖은 도로. 가장 밝은 것은 등불이다"""
        H="qwantani_dusk_1_puresky"; w.unlit(); wet(w); k=w.hdri(H,sky,turn=turn); put(k.light_component,light_color=unreal.Color(r=150,g=182,b=235,a=255)); k.light_component.recapture_sky(); w.dome(H,power=dome,turn=turn,tint="#9DB7E6")
        lamp=next(unreal.load_asset(p) for p in EAL.list_assets("/Game/AutomotiveBridgeScene",recursive=True) if p.endswith(".SM_Lamp"))
        for i in range(-14,9):
            for y in (935,-972):      # 세트의 가로등과 같은 것을 고르게 세우고 머리에 불을 켠다
                x=i*1050+(500 if y>0 else 0); w.add(f"등주 {i}{y}",lamp,(x,y,187)); w.box(f"받침 {i}{y}",(74,74,150),(x,y,0),mat="concrete_wall_008 300 #B5A78E rough",edge=2); w.box(f"받침돌 {i}{y}",(92,92,38),(x,y,149),mat="concrete_wall_008 300 #B5A78E rough",edge=3); w.add(f"등 {i}{y}",w._same("ball",lambda: __import__("kit.shapes",fromlist=["ball"]).ball(23),23),(x,y,378),mat="light 2700K 50"); 
        for i in range(-10,7):      # 차체를 훑는 빛은 보이는 등보다 가까이에 둔다: 옆면에 금빛이 흐른다
            for y in (-262,922): c=w.bulb(f"등빛 {i}{y}",(i*1500+(400 if y>0 else 0),y,470),lumen=5200,kelvin=2600,r=16); put(c,attenuation_radius=1900.0,volumetric_scattering_intensity=1.6)
        fog(w,.020,.10,"#5E6E8C",0,thick=1.0,anis=.55,reach=9000); grade(w,ev,motion_blur_amount=.5,motion_blur_max=26.0,vignette_intensity=.5,color_contrast=v4(1.05,1.05,1.05),color_gamma_shadows=v4(1.06,1.08,1.14),bloom_intensity=.9)
        cars=[]
        for n,y,paint in ((HERO,490,PAINT),(SECOND,175,DARK))[:2 if FLYBY else 1]: c=Own(w,"주인공" if y==490 else "뒤차",CARS+n,(0,y,2.3),0,looks(n,paint)); b=c.meshes["body"].get_bounding_box(); c.lights(38,9,kelvin=6200,lamps=((b.max.x+4,66,60),(b.min.x-4,64,74))); spray(c,much=much); cars.append(c)
        return cars
    def line(y): return Path([(-18000,y,2.3),(-6000,y,2.3),(0,y,2.3),(12000,y,2.3)])      # 바퀴가 젖은 길을 살짝 누르게: 1cm만 떠도 물에 비쳐 두 배로 보인다
    def ad(w):
        g,*t=stage(w,200,.6); f=Film(w,"광고",24); a=Drive(f,g,line(490)); b=Drive(f,t[0],line(175),7) if t else None; AWAY=lambda s:2000; H=0 if HERO=="roadster" else 13      # H: 높은 차면 카메라도 그만큼
        def cut(name,sec,mm,ap,start,at,to,v=1900,ramp=None,rival=None,tv=0,hand=1.2):
            up=lambda q:(lambda s:(lambda p:p if p[0]=="world" else (p[0],p[1],p[2]+H))(q(s))); at,to=up(at),up(to); t0=f.t; q=ramp or (lambda s:s); cam=w.camera(name,lens=mm,f=ap); f.shot(cam,sec); t1=f.t; d=lambda s:start+v*q(s-t0); a.run(t0,t1,d); b and b.run(t0,t1,(lambda s:start+rival+(v+tv)*q(s-t0)) if rival is not None else AWAY)
            a.camera(cam,t0,t1,at,to,d,0,hand); return cam
        at=lambda s:(-700+s*26,-300-s*30,34); cut("뒤",1.6,42,2.8,6000,at,whip(at,lambda s:(30,-22,68),1.6,out=-62),hand=1.6)
        slow=Ramp([(0,1.3),(.55,1.3),(.85,.13),(1.75,.13),(2.05,1.5)]); at=lambda s:(500-s*34,-300-s*8,26); cut("낮은 앞",2.4,35,2.8,9640,at,whip(at,lambda s:(70,-30,54),2.4,into=-62),ramp=slow,hand=.7)
        cut("눈",1.3,85,2,12500,lambda s:(450-s*26,-230+s*20,56),lambda s:(196,-56+s*10,56),hand=.6)
        cut("도로",2.0,85,2,14500,lambda s:(1240-s*40,-300+s*26,30),lambda s:(-10,-26+s*8,62),v=2100,hand=1.5)
        if FLYBY:      # 길가의 카메라를 뒤차와 함께 스쳐 지나간다
            st=19500; ring=lambda s,k: math.exp(-5*max(0,s-1.02))*math.sin(k*max(0,s-1.02))*(s>1.02); cx=st-18000+1500*1.02+60      # 스치는 순간 카메라가 흔들린다
            cut("스침",1.5,32,4,st,lambda s:("world",(cx+120,700+3*ring(s,80),52+5*ring(s,95))),lambda s:("world",(st-18000+1500*min(s,1.12)+120,480,58)),v=1500,rival=-620,tv=60,hand=.6)
        cut("앞",2.6,75,2,21500,lambda s:(1020-s*34,-420+s*18,34),lambda s:(20,-14,68),v=1500,hand=1.0); f.seq.set_playback_end(round(f.t*24)); print("seconds",f.t,[round(x,2) for x in f.starts]); return f
    out=OUT+("/car_film" if STAGE=="film" else "/car_film_look"); shutil.rmtree(out,ignore_errors=True)
    World("빈 레벨"); path="/Game/저녁_광고/저녁_광고"; EAL.does_asset_exist(path) and EAL.delete_asset(path); w=World.on("저녁 광고",maps_in("AutomotiveBridgeScene")["Bridge_P"]); f=ad(w); look(w,1.35,.2,.8,0); breathe(); w.save()
    todo=[None] if STAGE=="film" else [round((a+b)/2*24) for a,b in zip(f.starts,f.starts[1:]+[f.t])]; now=[None]
    def tick(dt):
        if now[0] is None:
            if not todo: return {"pictures":len(os.listdir(out)),"cuts":[round(x,2) for x in f.starts]}
            m=todo.pop(0); now[0]=Render(f,out,(1920,804),samples=(1,48),warm=40 if m is None else 24,**({} if m is None else {"start":m,"end":m+1}))
        r=now[0].tick(dt)
        if r: now[0]=None; r["errors"] and print(r)
