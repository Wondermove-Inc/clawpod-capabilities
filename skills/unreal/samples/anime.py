"""손으로 칠한 애니메이션 영화처럼: 벚꽃 핀 호숫가를 걷는 소녀 14초, 네 컷. 배경은 붓으로 칠한 그림, 인물은 외곽선이 있는 셀화.
STAGE: get(받기) → build(20초. 벚나무를 처음 쓰면 한 번 1분) → look(1초에 한 장) → film(1920x1080). 보내는 법은 trailer.py와 같다. 소리는 finish.py --mood calm.
다른 그림: 계절은 풀과 땅의 색과 나무, 시간은 Sun과 dome, 붓의 굵기는 painted(size=…). 인물 묶음은 GIRL."""
from kit.land import *; from kit.people import *; from kit import toon
import time, random
STAGE=globals().get("STAGE","look"); GIRL="/Game/AnimeGirlForGASP/Yura/SK_Yura"
CLEAR=[(-1050,300,300),(-800,250,280),(-560,170,200),(-300,60,170),(0,20,140),(-380,-120,260),(-100,-250,200)]; DOME=12500.0; TURN=60      # 카메라 앞은 풀을 비운다
GET = [      # Fab, 기업용 무료. 받은 이름이 폴더 이름이 된다
    ('269c2bf5-faeb-49e0-b246-e824371939f4', '[FREE] Anime Girl For GASP', {"assetFormat": "unreal-engine", "engineVersion": "UE_5.8", "distributionMethod": "asset_pack"}),
    ('97f6cdb0-810d-470d-9e3a-3c9f059e6763', 'Megaplants: Yoshino Cherry', {"assetFormat": "unreal-engine", "engineVersion": "UE_5.8", "distributionMethod": "asset_pack"}),
    ('f87364c9-10a2-4834-8566-a0291c717758', 'Megaplants: Norway Spruce', {"assetFormat": "unreal-engine", "engineVersion": "UE_5.8", "distributionMethod": "asset_pack"}),
    ('64c53af0-dcb7-4483-9d65-5cbc84bd9a93', 'MoCap Online Free Animation Pack', {"assetFormat": "unreal-engine", "engineVersion": "UE_5.6", "distributionMethod": "asset_pack"}),
    ('73c4ac19-dc59-4e30-8700-09b44c5a6f4a', 'Mossy Forest Floor', {"assetFormat": "gltf"}),
    ('9b1a35f6-3e81-4548-a322-28b942f46214', 'Wild Grass', {"assetFormat": "gltf"}),
    ('2f740716-ee28-4128-bd8c-4a691886e164', 'Nordic Forest Cluster Rock Medium', {"assetFormat": "gltf"}),
    ('f186c225-178a-482b-a122-5508a318a4f0', 'Nordic Forest Cluster Rock Small', {"assetFormat": "gltf"}),
    ('ba2e0cb1-0da6-4693-a652-e627193af4c2', 'Nordic Forest Ledge Rock Large', {"assetFormat": "gltf"}),
    ('37fe30a2-d452-485e-b13a-109c12781f82', 'Nordic Forest Cluster Rock Large', {"assetFormat": "gltf"}),
]
def shape(x,y,h):      # a lake ahead, a grassy bank on this side
    d=math.hypot((x-7000)/6000,(y+200)/4600); q=max(0,min(1,(1.06-d)/.2)); q=q*q*(3-2*q); return (h*.5+150+max(0,d-1.35)*1500)*(1-q)-240*q
LAND=dict(name="땅",size=(26000,20000),at=(6000,0),hills=((4200,240),(1100,60),(260,12)),shape=shape,step=75,seed=6)
if STAGE=="get": fab.Get(GET); print(fab.progress())
elif STAGE=="build":
    w=World("봄호수"); st={}
    def tint(mi,name,**k):
        p=f"{MAT}/Tint_{name}"; m=asset(p)
        if not m: m=make(p,unreal.MaterialInstanceConstant,unreal.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(m,mi); [MEL.set_material_instance_vector_parameter_value(m,a.replace("_"," "),unreal.LinearColor(*b,1)) for a,b in k.items()]; MEL.update_material_instance(m); EAL.save_loaded_asset(m)
        return m
    def people():      # 걷기는 다른 묶음에서 빌린다
        A_=motions("MCO_Mocap_Basics"); borrow(GIRL,cast("MCO_Mocap_Basics")["SK_Mannequin"][0],[A_[n][0] for n in ("MOB1_Walk_F_IPC","Walk_06_Look_Around_Loop_IP","MOB1_Stand_Relaxed_Idle_v2_IPC")])
    def land():
        st["L"]=L=Land(w,mat="ms:Mossy_Forest_Floor #8A9458 260",**LAND); w.box("물",(24000,18000,4),(8000,0,-6),mat="water #4F9FB8 calm 1400",edge=0)
    def plants():
        L=st["L"]; g=library.scans("Wild_Grass"); on=lambda x,y:L.h(x,y)>14; K=library.scans("Nordic_Forest_Cluster","Nordic_Forest_Ledge")
        L.scatter("풀",g,11000,(-2600,-3600,2200,3600),(.45,.95),.04,8,clump=.25,where=on,avoid=CLEAR); L.scatter("먼풀",g,4500,(-2500,-8000,15500,8000),(.9,1.6),.04,8,clump=.3,where=on)
        def green(mi,k,col):      # 마른 풀의 모양은 그대로, 색만 봄으로: 그림 재질의 물들이기
            m=toon.drawn_of(mi,"anime"); q=EAL.duplicate_asset(m.get_path_name().split(".")[0],f"{MAT}/Spring_{k}") if not asset(f"{MAT}/Spring_{k}") else asset(f"{MAT}/Spring_{k}"); MEL.set_material_instance_vector_parameter_value(q,"Tint",linear(col)); MEL.set_material_instance_scalar_parameter_value(q,"TintMix",1.0); MEL.set_material_instance_scalar_parameter_value(q,"TintGain",.95); MEL.update_material_instance(q); EAL.save_loaded_asset(q); return q
        for n,col in (("풀","#8B9A5E"),("먼풀","#889A74")):
            for c in w.things[n].get_components_by_class(unreal.InstancedStaticMeshComponent): [c.set_material(i,green(c.get_material(i),f"{n}{i}",col)) for i in range(c.get_num_materials())]
        L.scatter("바위",K,60,(-1000,-6000,9000,6000),(.4,1.3),.35,10,where=lambda x,y:-40<L.h(x,y)<70,avoid=CLEAR)
        T_=[unreal.load_asset(f"/Game/Megaplant_Library/Tree_Yoshino_Cherry/{p}Tree_Yoshino_Cherry_01_{k}") for p in ("Tree_Yoshino_Cherry_01/",) for k in "ABCD"]; print([t and round(t.get_bounds().box_extent.z*2) for t in T_]); T_=[t for t in T_ if t]; st["T"]=T_
        big=sorted(T_,key=lambda t:-t.get_bounds().box_extent.z)
        for i,(x,y,k,s) in enumerate(((620,-900,0,1.0),(300,1300,0,.9),(-900,-1500,1,1.0),(1300,2300,1,1.0),(900,-2300,0,1.05))): w.add(f"벚나무 {i}",big[k],(x,y,L.h(x,y)-12),R(0,i*77,0),s)
        S_=[unreal.load_asset(f"/Game/Megaplant_Library/Tree_Norway_Spruce/Tree_Norway_Spruce_01/Tree_Norway_Spruce_01_{k}") for k in "ABC"]
        print(L.forest("먼벚",big[:2],46,(9500,-8500,17500,8500),(.9,1.2),0,clump=.2,gap=520,where=lambda x,y:L.h(x,y)>40),L.forest("먼숲",S_,120,(11500,-9000,18000,9000),(.7,1.1),0,clump=.1,gap=260,where=lambda x,y:L.h(x,y)>90))
        for n,x in w.things.items():
            if n.startswith(("벚나무","먼벚")): c=x.skeletal_mesh_component; c.set_material(1,tint(c.get_material(1) if "Tint_" not in c.get_material(1).get_name() else c.get_material(1),"cherry",BaseColor_Tint=(1.0,.80,.88),BaseColor_Tint_Leaves=(1.0,.80,.88),Translucency_Tint=(1.0,.72,.82),Translucency_Tint_Leaves=(1.0,.72,.82)))
    def light():
        s=w.add("Sun",unreal.DirectionalLight,(0,0,1500),R(-21,52)).light_component; put(s,intensity=60000.0,use_temperature=True,temperature=4300.0,light_source_angle=1.2,atmosphere_sun_light=False)
        k=w.add("Sky",unreal.SkyLight,(0,0,500)).light_component; put(k,real_time_capture=False,source_type=unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP,cubemap=library.sky("kloofendal_48d_partly_cloudy_puresky","4k"),intensity=13000.0,lower_hemisphere_is_black=False); k.recapture_sky()
        fog(w,.022,.07,"#C9D8EA",0,thick=.8,anis=.5,reach=14000); w.dome("kloofendal_48d_partly_cloudy_puresky",power=DOME,turn=TURN,tint="#FFE3CC"); w.expose(13.6); w.look_good(1); w.post(bloom_intensity=.6); w.save()
    steps=[people,land,plants,light]
    def tick(dt):
        if not steps: return "built"
        s=steps.pop(0); t=time.time(); s(); print(s.__name__,round(time.time()-t,1))
else:
    w=World("봄호수",fresh=False); L=Land(w,build=False,**LAND); g=lambda x,y,u=0:(x,y,L.h(x,y)+u)
    A_=motions("MCO_Mocap_Basics"); WK,LK,_=borrow(GIRL,cast("MCO_Mocap_Basics")["SK_Mannequin"][0],[A_[n][0] for n in ("MOB1_Walk_F_IPC","Walk_06_Look_Around_Loop_IP","MOB1_Stand_Relaxed_Idle_v2_IPC")]); HD="J_Bip_C_Head"
    P0=(-420,60); p=Person(w,"유라",GIRL,g(*P0),-6); w.expose(12.7); f=Film(w,"봄날",24); K=Keys(f); f.keys=K; acts=[]; up=lambda q,z,x=0,y=0:(q[0]+x,q[1]+y,q[2]+z); cam=lambda n,l,a:w.camera(n,at=(0,0,300),to=(100,0,300),lens=l,f=a)
    # 1 물가로 걸어가는 소녀: 밝은 물이 머리 뒤에 오게
    s0=f.t; p.go(f,K,[(-300,60),(260,-10),(900,-40)],s0,s0+4.2,stride(WK),0,L.h); acts.append((WK,s0,s0+4.2)); f.take(cam("봄1",28,5.6),4.2,lambda t:(-1050+t*40,300-t*22,L.h(-1050,300)+265-t*8),lambda t:(900,-150+t*10,150),hand=.12,focus=lambda t:(-250+t*110,40,150))
    # 2 낮은 카메라: 머리가 하늘에 놓인다
    s0=f.t; p.go(f,K,[(-420,90),(300,30)],s0,s0+3.5,stride(WK),0,L.h); acts.append((WK,s0,s0+3.5)); f.take(cam("봄2",35,4),3.5,lambda t:(-800+t*96,250-t*10,L.h(-800,250)+52),lambda t:(600+t*60,-60,L.h(-300,60)+205),hand=.2,focus=lambda t:g(-420+t*110,85-t*8,120))
    # 3 얼굴: 눈이 보이는 쪽, 바람에 꽃잎
    s0=f.t; H=g(-300,40); p.stand(f,K,H,24,s0); acts.append((LK,s0,s0+3.2,{"start":4.0})); hd=lambda t: ahead(H,24,spot(LK,4.0+t,HD)); f.take(cam("봄3",70,2.8),3.2,lambda t:(hd(1.5)[0]+142-t*6,hd(1.5)[1]-62,hd(1.5)[2]-2),lambda t:up(hd(1.5),1,0,-17),hand=.25,focus=lambda t:up(hd(t),4,7,0))
    # 4 나무 아래 빈틈으로
    s0=f.t; p.go(f,K,[(20,-330),(420,-420)],s0,s0+3.6,stride(WK)*.95,0,L.h); acts.append((WK,s0,s0+3.6)); f.take(cam("봄4",32,5.6),3.6,lambda t:(-380+t*18,-120-t*6,L.h(-380,-120)+88+t*8),lambda t:(600,-560,L.h(560,-840)+230+t*12),hand=.2,focus=lambda t:g(120,-350,110))
    p.play(f,acts); drift(w,"꽃잎","petal",(200,-100,L.h(0,0)),(2600,3000,900),2600,grain=1.2); toon.painted(w,("유라",),size=1.5,vivid=1.02,wash="#F3D3BE")
    w.save(); print("sec",f.t); r_=Render(f,OUT+"/"+("spring" if STAGE=="film" else "spring_look"),(1920,1080) if STAGE=="film" else (1280,720),samples=(1,1) if STAGE=="film" else (1,8),warm=32,step=1 if STAGE=="film" else 24); tick=r_.tick
