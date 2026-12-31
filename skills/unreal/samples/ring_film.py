"""금반지 광고 10초, 네 컷: 물결이 번지는 금빛 액체 위의 반지, 위에서 떨어져 방울이 튀는 순간 시간이 멈추고, 보석 접사, 마지막 모습. 속도 조절(Ramp), 튀는 방울(Burst), 흐르는 액체와 배경의 빛무리를 재질로 만드는 법을 보여 주는 견본이다.
**심사에서는 졌다**: 여러 번 고쳐 마지막 두 심사 평균 5.6(컷마다 5.3~6.3). 함께 섞은 디올, 에스티 로더는 8~9, 컴퓨터 그래픽으로 만든 롤렉스 광고는 4.7~5.1. 보석의 빛남과 액체가 닿는 자리가 모자랐다. 팔 물건의 광고라면 제조사의 정밀한 모델을 받고, 정지 컷은 광선 추적(path_traced=True)으로 뽑아 비교한다.
받을 것(Fab, 에픽, 무료): Automotive Substrate Materials(보석의 금속 면). car_film.py의 STAGE="get"이 받는다. STAGE: look / film(M4 Max에서 10분쯤). 끝나면 scripts/finish.py --cuts 2.42,5.63,7.42 --hits 2.72 --mood calm
다른 물건: stage()의 반지와 보석을 w.bring()이나 w.place()로 바꾸고, 떨어지는 것이 어색하면 film()의 z 열쇠를 지운다."""
STAGE=globals().get("STAGE","look")
from kit.land import *; from kit.moves import *; from kit.cars import mi, variant; from kit import shapes; from kit.materials import Graph, instance
import random
v4=lambda *x:unreal.Vector4(*x,1); mi("MI_Aluminum")
def liquid(name,colour,amp=1.5,wave=9.0,speed=7.0,reach=42.0):
    """액체 금속: 가운데에서 번지는 둥근 물결. 높이와 기울기를 재질이 셈하므로 멈추지 않고 흐른다"""
    m=asset(MAT+"/M_Liquid")
    if not m:
        g=Graph("M_Liquid",tangent_space_normal=False); k=lambda v:g.node("Constant",r=float(v)); mul=lambda a,b:g.op("Multiply",a,b); add=lambda a,b:g.op("Add",a,b); div=lambda a,b:g.op("Divide",a,b); xy=g.link(g.node("WorldPosition"),g.node("ComponentMask",r=True,g=True,b=False,a=False))
        r=g.op("SquareRoot",add(g.op("DotProduct",xy,xy),k(.5))); K=div(k(6.2832),g.num("Wave",9)); ph=g.op("Subtract",mul(r,K),mul(g.node("Time"),g.num("Speed",7))); q=div(r,g.num("Reach",42)); env=div(g.num("Amp",1.5),add(k(1),mul(q,q))); s=lambda x:g.op("Sine",x)
        two=add(mul(ph,k(.53)),k(1.7)); h=mul(env,add(g.op("Cosine",ph),mul(g.op("Cosine",two),k(.6)))); sl=mul(mul(env,K),add(s(ph),mul(s(two),k(.32)))); n2=mul(div(xy,r),sl); n3=g.node("AppendVector"); g.link(n2,n3,"A"); g.link(k(1),n3,"B"); g.out(g.op("Normalize",n3),"NORMAL")
        z=g.node("AppendVector"); zz=g.node("Constant2Vector"); g.link(zz,z,"A"); g.link(h,z,"B"); g.out(z,"WORLD_POSITION_OFFSET"); g.out(g.col("Tint",unreal.LinearColor(1,.7,.3,1)),"BASE_COLOR"); g.out(k(1),"METALLIC"); g.out(g.num("Rough",.035),"ROUGHNESS"); g.done()
    return instance("Liquid","liq_"+name+key(colour,amp,wave,speed,reach),num={"Amp":amp,"Wave":wave,"Speed":speed,"Reach":reach},col={"Tint":linear(colour)})
def halo(colour,power,at=(0,430),wide=(1500,430)):
    """배경의 빛무리: 수평선(z=0)에서는 캄캄하고 위에서 은은하게 번진다. 물과 배경이 만나는 줄이 보이지 않는다"""
    m=asset(MAT+"/M_Halo")
    if not m:
        g=Graph("M_Halo",unreal.MaterialShadingModel.MSM_UNLIT); k=lambda v:g.node("Constant",r=float(v)); mul=lambda a,b:g.op("Multiply",a,b); add=lambda a,b:g.op("Add",a,b); one=lambda **c:g.link(g.node("WorldPosition"),g.node("ComponentMask",**{**dict(r=False,g=False,b=False,a=False),**c}))
        x=g.op("Divide",g.op("Subtract",one(r=True),g.num("X",0)),g.num("W",2600)); z=g.op("Divide",g.op("Subtract",one(b=True),g.num("Z",900)),g.num("H",900)); d=add(mul(x,x),mul(z,z)); e=g.op("Saturate",g.op("OneMinus",d)); g.out(mul(g.col("Tint",unreal.LinearColor(1,1,1,1)),mul(mul(e,e),g.num("Power",1))),"EMISSIVE_COLOR"); g.done()
    return instance("Halo","halo_"+key(colour,power,at,wide),num={"X":at[0],"Z":at[1],"W":wide[0],"H":wide[1],"Power":power},col={"Tint":linear(colour)})
GOLD="#F0D3A0"
def stage(w):
    F=w.dir+"/Forms"; d=unreal.DynamicMesh(); b=unreal.GeometryScriptSimpleMeshBuffers(); S_=288; Rr=[.6+i*.75 for i in range(230)]      # 물결과 같은 둥근 그물: 네모난 그물에서는 물마루가 톱니가 된다
    while Rr[-1]<2200: Rr.append(Rr[-1]*1.05)
    P_=[V(0,0,0)]+[V(q*math.cos(t*2*math.pi/S_),q*math.sin(t*2*math.pi/S_),0) for q in Rr for t in range(S_)]; TR=[unreal.IntVector(0,1+(t+1)%S_,1+t) for t in range(S_)]
    for k_ in range(len(Rr)-1):
        for t in range(S_): a_,b_=1+k_*S_+t,1+k_*S_+(t+1)%S_; TR+=[unreal.IntVector(a_,b_,a_+S_),unreal.IntVector(b_,b_+S_,a_+S_)]
    put(b,vertices=P_,triangles=TR,uv0=[unreal.Vector2D(p.x/100,p.y/100) for p in P_]); unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(d,b,0); a=w.add("액체",shapes.keep(d,F,"liquid_round","own",nanite=False,collide=False),(0,0,0)); a.static_mesh_component.set_material(0,liquid("honey","#A8743C",1.9,34,5,52)); put(a.static_mesh_component,visible_in_ray_tracing=False); m2=w.box("액체 반사",(2400,2400,2),(0,0,-9),mat="gold satin #4A2E12",edge=0); put(m2.static_mesh_component,cast_shadow=False)      # 출렁이는 면은 반사에서 평평한 채로 남아 제 몸을 비춘다: 반사에는 조금 아래의 평평한 면이 대신 보인다
    prof=[(18.6,-4.6),(19.2,-5),(20.6,-5),(21.5,-4.4),(21.95,-2.4),(22.1,0),(21.95,2.4),(21.5,4.4),(20.6,5),(19.2,5),(18.6,4.6),(18.45,2.4),(18.4,0),(18.45,-2.4),(18.6,-4.6)]
    ring=w.add("반지",shapes.keep(shapes.hoop(prof[:-1]),F,"hoop",nanite=False,smooth=True),(0,0,0),mat=f"gold mirror {GOLD}"); ring.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    G_=unreal.DynamicMesh(); one=shapes.turned([(0,-.9),(.98,-.05),(.98,.06),(.6,.42),(0,.42)],8)      # 촘촘히 박은 보석: 여덟 모로 깎은 작은 돌이 저마다 다른 곳을 비춘다
    for i in range(66): th=i*2*math.pi/66; [shapes.join(G_,one,(math.cos(th)*22.05,math.sin(th)*22.05,z_),R(-90,math.degrees(th),i*23%45)) for z_ in (-1.05,1.05)]
    gems=w.add("보석",shapes.keep(G_,F,"gems",nanite=False),(0,0,0),mat=mi("MI_Chromium")); gems.root_component.set_mobility(unreal.ComponentMobility.MOVABLE); kr=unreal.AttachmentRule.KEEP_WORLD; gems.attach_to_actor(ring,"",kr,kr,kr,False); [put(w.bulb(f"반짝 {i}",(x_,y_,z_),lumen=lm_,kelvin=6500,r=.25),attenuation_radius=260.0,volumetric_scattering_intensity=0.0,specular_scale=.5) for i,(x_,y_,z_,lm_) in enumerate(((-90,-70,60,14),(-60,-110,24,10),(-100,-30,30,12),(-20,-120,80,10),(-120,-60,90,14),(-70,-90,110,12)))]
    b_=w.box("뒤",(9000,2,5000),(0,2600,-600),mat="paint #000000 matt",edge=0); b_.static_mesh_component.set_material(0,halo("#F0A050",9))
    k=w.hdri("studio_small_09",1.5,turn=90); put(k.light_component,light_color=unreal.Color(r=255,g=240,b=220,a=255)); k.light_component.recapture_sky()
    w.panel("왼빛",(110,260),(-250,-150,150),R(-20,30,0),1500,4300,900); w.panel("오른빛",(60,260),(250,60,130),R(-14,194,0),420,5200,900); w.panel("윗빛",(420,120),(0,40,300),R(-78,-90,0),1700,4000,900); w.panel("앞빛",(420,60),(0,-330,40),R(-4,90,0),520,4200,800)
    fog(w,.05,.6,"#C89A62",-6,thick=1.0,anis=.35,reach=5200,second=(.02,.04,0)); w.expose(2.95); w.look_good(2); w.post(bloom_intensity=.28,vignette_intensity=.45,film_grain_intensity=.08,color_contrast=v4(1.06,1.06,1.06),motion_blur_amount=.4); return ring
def drops(w,n=26,seed=3):
    r=random.Random(seed); L=[]
    for i in range(n):
        s=r.choice((.35,.45,.6,.8,1.1,1.6,2.4))*r.uniform(.8,1.2); a=r.uniform(0,6.283); q=r.uniform(15,27); m=w._same("drop",lambda: shapes.ball(1,1,28),1); x=w.add(f"방울 {i}",m,(math.cos(a)*q,math.sin(a)*q*1.6,r.uniform(0,3)),0,s,mat=f"gold mirror {GOLD}"); L.append(x)
    return L
def film(w,ring):
    f=Film(w,"반지 광고",24); K=Keys(f); f.keys=K; c=(0,0,24); E=lambda t,s: ease(max(0,min(1,t/s)))
    f.take(w.camera("가",lens=60,f=4),2.4,*orbit((3,0,27),205,26,-118,26,2.4,closer=24),hand=.05,focus=lambda t:(0,-14,30))      # 반지 전체와 물에 닿은 자리
    t1=f.t; f.take(w.camera("나",lens=55,f=4),3.2,jolt(lambda t:(-40+t*9,-218+22*E(t,3.2),44),.3,size=1.6,fade=6),lambda t:(2,0,27),hand=.08,focus=lambda t:(0,-10,28))
    f.take(w.camera("다",lens=135,f=2.8),1.8,lambda t:(-44+t*8,-146,60),lambda t:(-14+t*3,-5,37),hand=.05,focus=lambda t:(-15+t*1.6,-14,32))      # 보석이 박힌 쪽을 따라간다
    f.take(w.camera("라",lens=50,f=5.6),2.8,lambda t:(30-t*3,-196+16*E(t,2.8),34),lambda t:(-3,0,27),hand=.05,focus=lambda t:(0,-10,30))
    ch=K.channels(ring); N=round(f.t*24); q=Ramp([(0,1),(.42,1),(.62,.06),(2.5,.06),(2.9,1)])
    for i in range(N+1):
        t=i/24; z=24 if t<t1 else (95-(q(t-t1)/.3)**2*76 if q(t-t1)<.3 else 19+6*E(t-t1-.7,2.4)) if t<f.starts[2] else 24; K.key(ch,i,(0,0,z,84,0,-34+t*1.2 if t<f.starts[2] else -40+t*1.2 if t<f.starts[3] else -30+(t-f.starts[3])*3),i==N)
    A=drops(w); B_=Burst(f,A,(0,0,-22),t1+.3,2.9,power=70,up=135,spin=60,ramp=lambda t:q(t+.3)-q(.3),floor=-6,gravity=520,spread=(.25,1.2),keys=K); [f.show(a,t1+.3,f.starts[2]) for a in A]
    f.seq.set_playback_end(round(f.t*24)); print(f.t,f.starts); return f
import shutil
out=OUT+("/ring_film" if STAGE=="film" else "/ring_film_look"); shutil.rmtree(out,ignore_errors=True); World("빈 레벨"); w=World("반지"); ring=stage(w); f=film(w,ring); look(w,1.3,.15,.28,0); breathe(); w.save(); todo=[None] if STAGE=="film" else [28,76,96,156,212]; now=[None]
def tick(dt):
    if now[0] is None:
        if not todo: return {"pictures":len(os.listdir(out))}
        m=todo.pop(0); now[0]=Render(f,out,(1920,804),samples=(1,48),warm=48,**({} if m is None else {"start":m,"end":m+1}))
    q=now[0].tick(dt)
    if q: now[0]=None; q["errors"] and print(q)
