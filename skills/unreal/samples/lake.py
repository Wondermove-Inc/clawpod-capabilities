"""새벽 호수 16초, 네 컷: 물안개, 숲을 뚫는 빛, 물가의 사슴 두 마리. 자연 다큐, 관광, 명상 영상의 바탕.
STAGE: get(받기) → build(20초) → look(1초에 한 장) → film(1920x804, M4 Max에서 13분). 보내는 법은 trailer.py와 같다. 소리는 finish.py --mood calm.
다른 곳: shape()의 숫자로 물의 자리와 크기를, Sun의 R(-11, 158)로 시간을, forest의 나무를 다른 Megaplants로 바꾼다."""
from kit.land import *; from kit.people import *
import random, time
STAGE=globals().get("STAGE","look"); CLEAR=[(-900,-300,420),(600,700,260),(-1500,1500,300)]      # 카메라 앞은 풀을 심지 않는다: (x, y, 반지름)
GET = [      # Fab, 기업용 무료. 받은 이름이 폴더 이름이 된다
    ('f87364c9-10a2-4834-8566-a0291c717758', 'Megaplants: Norway Spruce', {"assetFormat": "unreal-engine", "engineVersion": "UE_5.8", "distributionMethod": "asset_pack"}),
    ('2dd7964c-a601-4264-a53d-465dcae1644c', 'ANIMAL VARIETY PACK', {"assetFormat": "unreal-engine", "engineVersion": "UE_5.5", "distributionMethod": "asset_pack"}),
    ('73c4ac19-dc59-4e30-8700-09b44c5a6f4a', 'Mossy Forest Floor', {"assetFormat": "gltf"}),
    ('c0c4ec3a-8773-4175-9136-4e505acc5140', 'Dead Tree', {"assetFormat": "gltf"}),
    ('9b1a35f6-3e81-4548-a322-28b942f46214', 'Wild Grass', {"assetFormat": "gltf"}),
    ('d8fbec55-5d03-41ba-bce3-1c7ee42512a4', 'Dead Shrubs', {"assetFormat": "gltf"}),
    ('2f740716-ee28-4128-bd8c-4a691886e164', 'Nordic Forest Cluster Rock Medium', {"assetFormat": "gltf"}),
    ('f186c225-178a-482b-a122-5508a318a4f0', 'Nordic Forest Cluster Rock Small', {"assetFormat": "gltf"}),
    ('ba2e0cb1-0da6-4693-a652-e627193af4c2', 'Nordic Forest Ledge Rock Large', {"assetFormat": "gltf"}),
    ('37fe30a2-d452-485e-b13a-109c12781f82', 'Nordic Forest Cluster Rock Large', {"assetFormat": "gltf"}),
    ('a47ef518-74a8-46e2-bc54-f4d8316bd5a3', 'Tundra Nordic Ground Mossy Mixed Large 01', {"assetFormat": "gltf"}),
    ('70629eff-fd7a-4658-a50c-6810406a4e40', 'Tundra Nordic Ground Mossy Mixed Large 02', {"assetFormat": "gltf"}),
    ('78e7ec1a-e23c-4ad7-974b-a1c2bca93735', 'Nordic Forest Tree Fallen Medium', {"assetFormat": "gltf"}),
]
r=random.Random(7)
# a lake in the middle distance: the ground sinks under z=0 for x between 1500 and 11000, a headland on the right
def shape(x,y,h):
    d=math.hypot((x-7000)/6200,(y+400)/4200); q=max(0,min(1,(1.12-d)/.42)); q=q*q*(3-2*q); return (h*.55+70+max(0,d-1.3)*900)*(1-q)-260*q
LAND=dict(name="땅",size=(26000,20000),at=(6000,0),hills=((4200,420),(1100,90),(260,22),(70,5)),shape=shape,step=75,seed=3)
if STAGE=="get": fab.Get(GET); print(fab.progress())
elif STAGE=="build":
    w=World("호수"); st={}
    def land():
        H=next(x for x in EAL.list_assets("/Game/Fab/Megascans/Surfaces",recursive=True) if "Mossy_Forest_Floor" in x and x.endswith("_H")); st["L"]=Land(w,mat="ms:Mossy_Forest_Floor 260 damp",relief=(H,260,8,2),**LAND); w.box("물",(24000,18000,4),(8000,0,-6),mat="water #2F4B46 calm 1400",edge=0)
    def stones():
        L=st["L"]; K=library.scans("Nordic_Forest_Cluster","Nordic_Forest_Ledge","Tundra_Nordic"); print("rocks",len(K)); near=lambda x,y:-60<L.h(x,y)<60
        L.scatter("물가바위",K,260,(-1500,-6000,9000,6000),(.5,1.8),.35,10,where=near); L.scatter("바위",K,120,(-2500,-7000,12000,7000),(.8,2.4),.35,9,where=lambda x,y:L.h(x,y)>60)
        B=library.scans("Nordic_Forest_Tree_Fallen","Dead_Tree"); L.scatter("쓰러진나무",library.scans("Nordic_Forest_Tree_Fallen"),16,(-1500,-3000,3000,3000),(.8,1.4),.15,6,where=lambda x,y:L.h(x,y)>0)
    def plants():
        L=st["L"]; A=next((-1500+.927*i*20,-600-.375*i*20) for i in range(400) if L.h(-1500+.927*i*20,-600-.375*i*20)<34); B=(A[0]-667,A[1]+705); CLEAR.extend([(B[0],B[1],330),((A[0]+B[0])/2,(A[1]+B[1])/2,240),(A[0]-430,A[1]+470,300),(A[0]-200,A[1]+220,200)])     # 카메라와 사슴 사이는 비운다
        g=library.scans("Wild_Grass"); s=library.scans("Dead_Shrubs"); on=lambda x,y:L.h(x,y)>8
        L.scatter("풀",g,9000,(-2600,-3200,3600,3200),(.7,1.5),.04,8,clump=.35,where=on,avoid=CLEAR); L.scatter("덤불",s,900,(-2600,-3200,3600,3200),(.7,1.3),.04,8,clump=.6,where=on,avoid=CLEAR); L.scatter("먼풀",g,5000,(-2500,-8000,15000,8000),(1.0,2.0),.04,8,clump=.4,where=on,avoid=CLEAR)
        T_=[unreal.load_asset(f"/Game/Megaplant_Library/Tree_Norway_Spruce/Tree_Norway_Spruce_01/Tree_Norway_Spruce_01_{k}") for k in "ABCD"]
        print(L.forest("가문비",T_[:3],190,(-2800,-8500,17500,8500),(.75,1.25),0,avoid=[(q[0],q[1],q[2]+250) for q in CLEAR],clump=.35,gap=230,where=lambda x,y:L.h(x,y)>45),L.forest("어린",T_[3:],60,(-2000,-3500,4000,3500),(.5,1.1),0,avoid=CLEAR,clump=.3,gap=200,where=lambda x,y:L.h(x,y)>25,seed=21))
    def light():
        s=w.add("Sun",unreal.DirectionalLight,(0,0,1500),R(-11,158)).light_component; put(s,intensity=26000.0,use_temperature=True,temperature=4300.0,light_source_angle=.6,atmosphere_sun_light=True,volumetric_scattering_intensity=1.0)
        w.add("Atmosphere",unreal.SkyAtmosphere); k=w.add("Sky",unreal.SkyLight,(0,0,500)).light_component; put(k,real_time_capture=True,intensity=1.0,lower_hemisphere_is_black=False); w.add("Clouds",unreal.VolumetricCloud)
        f=fog(w,.02,.16,"#C9CCD0",20,thick=1.0,anis=.75,reach=20000); 
        for i in range(9): x=2600+i*950; y=-3800+(i*2711)%7600; mist(w,f"물안개{i}",(x,y,20),1500,.12,height=.12)
        w.expose(11.2); w.look_good(1.5); w.post(bloom_intensity=.5,vignette_intensity=.25,film_grain_intensity=.08); w.save()
    steps=[land,stones,plants,light]
    def tick(dt):
        if not steps: return "built"
        s=steps.pop(0); t=time.time(); s(); print(s.__name__,round(time.time()-t,1))
else:
    w=World("호수",fresh=False); L=Land(w,build=False,**LAND); SX,SY=.927,-.375      # 해가 있는 쪽
    g=lambda x,y,u=0:(x,y,L.h(x,y)+u); put(w.things["Sun"].light_component,temperature=5200.0); w.post(color_saturation=unreal.Vector4(.94,.94,.94,1),color_gamma=unreal.Vector4(1.06,1.06,1.08,1),motion_blur_amount=.4); w.expose(10.9)
    def shore(x,y,dx,dy,level):      # 그 방향으로 가다가 땅이 이 높이로 내려가는 곳
        for i in range(400):
            if L.h(x+dx*i*20,y+dy*i*20)<level: return x+dx*i*20,y+dy*i*20
        return x,y
    D_=motions("AnimalVarietyPack/DeerStagAndDoe"); DC=cast("AnimalVarietyPack/DeerStagAndDoe"); C_=motions("AnimalVarietyPack/Crow"); print(DC,{k:v[1] for k,v in D_.items() if "Idle" in k or "Walk" in k or "Eat" in k or "Drink" in k})
    stag=next(v[0] for k,v in DC.items() if "Stag" in k and "Doe" not in k); doe=next(v[0] for k,v in DC.items() if "Doe" in k)
    A=shore(-1500,-600,SX,SY,34); print("shore",A,L.h(*A)); f=Film(w,"첫빛",24); K=Keys(f); f.keys=K
    pick=lambda pre,*ws: next((D_[k][0] for w_ in ws for k in D_ if pre in k and w_ in k and "RM" not in k),None)
    S1=Person(w,"수사슴",stag,g(*A),0); S2=Person(w,"암사슴",doe,g(A[0]-60,A[1]+260),40)
    def cam(n,l,ap): return w.camera(n,at=(0,0,200),to=(100,0,200),lens=l,f=ap)
    # 1 the lake wakes
    f.take(cam("컷1",28,5.6),4.2,lambda t:g(-1500+t*22,1500-t*40,150),lambda t:(900,1900-t*60,235),hand=.25,focus=lambda t:(2500,2000,100))
    # 2 light through the trees, two deer at the edge of the water
    B=(A[0]-SX*1000+260,A[1]-SY*1000+330); f.take(cam("컷2",50,2.8),4.4,lambda t:g(B[0]-t*9,B[1]-t*26,86),lambda t:(A[0],A[1]+95-t*8,L.h(*A)+128),hand=.35,focus=lambda t:g(A[0],A[1],110))
    # 3 close: his head comes up
    sm=pick("Stag","IdleLook","Idle") or list(D_.values())[0][0]; f.take(cam("컷3",85,2.8),3.0,lambda t:g(A[0]-400+t*8,A[1]+470,138),lambda t:g(A[0]+34,A[1]+4,128),hand=.4,focus=lambda t:g(A[0]+40,A[1]+10,135))
    c=w.panel("사슴빛",(220,220),(A[0]-560,A[1]+260,L.h(*A)+230),R(-12,-22),lumen=110000,kelvin=5000,reach=1500); put(c,volumetric_scattering_intensity=0.0,specular_scale=.4)
    # 4 up and away over the water
    f.take(cam("컷4",24,8),4.6,lambda t:(200+t*60,-1200,260+t*t*52),lambda t:(6500,600,260+t*20),hand=.15,focus=lambda t:(6000,0,200))
    f.show(w.things['사슴빛'],4.2,11.6); S1.play(f,[(sm,0,f.t,{"start":2.4})]); S2.play(f,[(pick("Doe","Eat","IdleLook","Idle") or sm,0,f.t,{"start":2.2})])
    for i in range(9): c=Person(w,f"새 {i}",cast("AnimalVarietyPack/Crow")["SK_Crow"][0],(0,0,900),0,1.5); c.go(f,K,[(3400+i*160,3600+(i%3)*200,760+(i*83)%240),(4200+i*120,-3800,1000+(i*59)%200)],0,f.t,720+i*18,300,None); c.play(f,[(C_["ANIM_Crow_Fly"][0],0,f.t,{"start":i*.11})])
    drift(w,"꽃가루","dust",(A[0]-300,A[1]+100,L.h(*A)),(1600,1400,420),1500,power=1,grain=1.2)
    w.save(); print("sec",f.t); r_=Render(f,OUT+"/"+("lake" if STAGE=="film" else "lake_look"),(1920,804) if STAGE=="film" else (1280,536),samples=(1,16) if STAGE=="film" else (1,8),warm=40,step=1 if STAGE=="film" else 24); tick=r_.tick
