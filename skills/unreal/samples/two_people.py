"""두 사람의 짧은 장면(27초, 여덟 컷): 여자가 식당에 들어와 잔을 집어 들고, 마중 나온 남자에게 건네며 말을 나누고, 남자가 마신다. 걸음, 손, 시선, 표정이 모두 kit.perform의 Actor로 이어진다.
연기 심사(실제 배우 7.5~9.3, 전문 애니메이션 영화 6.5~7.3과 섞은 AI 심사)에서 컷마다 3.9~6.1, 전의 방식은 잡기 1.5, 얼굴 4.1. 왜 그런지와 남은 흠은 references/people.md.
STAGE="get": 무료 자료와 옷을 받는다(Fab). 사람 둘은 처음 한 번 에픽 서버에서 만들어 온다(로그인 창, 한 명에 3~5분).
STAGE="look"(0.25초마다 한 장, 3분) / "film"(완성본, 40분쯤). LINES: 대사 셋의 wav(여자, 남자, 여자). 대사의 길이에 맞춰 장면이 늘고 준다. 찍힌 숫자를 scripts/finish.py --cuts … --voice 에 넣는다.
다른 이야기: 자리는 spot_for()와 arrive()가 맞춘다. 물건(Thing), 받는 사람, 대사, 기분(feel)만 바꾸고 a.check()의 말을 듣는다."""
from kit.land import *; from kit.cine import *; from kit.people import *; from kit.perform import *; from kit.genres import grade; from kit import fab
import shutil
STAGE=globals().get("STAGE","look"); LINES=globals().get("LINES",["~/unreal/voice/1.wav","~/unreal/voice/2.wav","~/unreal/voice/3.wav"]); WEAR="/Game/Fab/MetaHuman/"; U=lambda v:{"assetFormat":"unreal-engine","engineVersion":v,"distributionMethod":"asset_pack"}; H_=lambda v:{"assetFormat":"metahuman","engineVersion":v}
GET=[("a0c7819e-a61d-4a19-8d3b-f0f5e584e6e0","Coffee Shop Environment",U("UE_5.9")),("aab373d1-6b57-46a8-930c-6d5db72d044e","Free Animation Pack Fantasy Professions",U("UE_5.8")),("bea29cd8-b9ca-47d3-87d5-acc571c39735","Motifect Daily Life Motion Pack",{"assetFormat":"fbx"}),("64c53af0-dcb7-4483-9d65-5cbc84bd9a93","MoCap Online Free Animation Pack",U("UE_5.6")),("5691adb6-a02c-4fe9-b67b-b4b468baf36b","Streetwear Parametric Outfit 01",H_("UE_5.6")),("230a9d3e-f502-4ad2-924d-ee7995693710","Survivor Outfit for MetaHuman",H_("UE_5.7"))]
def scene():
    path="/Game/식당/식당"; World("빈 레벨"); EAL.does_asset_exist(path) and EAL.delete_asset(path); w=World.on("식당",maps_in("RestaurantScene")["Showcase"])      # 이 세트의 빛은 이미 좋다: 블라인드 사이로 드는 해
    Z=20
    for n in ("SeatsAndTables_SM_Chair11","SeatsAndTables_SM_Chair3","Props_SM_CoffeMug"):
        for a_ in w.eas.get_all_level_actors():
            if a_.get_actor_label()==n: a_.set_actor_hidden_in_game(True); a_.set_is_temporarily_hidden_in_editor(True); a_.set_actor_enable_collision(False); n.endswith("Mug") and globals().__setitem__("MUG",a_.static_mesh_component.static_mesh)
    cup=w.add("잔",MUG,(-62,-94,Z+79),112); bb=MUG.get_bounding_box(); cup.set_actor_location(V(-62,-94,Z+79.3-bb.min.z),False,False)
    grade(w,"로맨스")
    H=Human(w,"여자",human("Aera",outfit=WEAR+"WI_Street_Wear_01"),(0,0,Z),0,strands=True); M=Human(w,"남자",human("Bo",outfit=WEAR+"WI_OA_SurvivorOutfit"),(430,-190,Z),0,strands=True)
    a=Actor(H,at=(0,0,Z),seed=2); b=Actor(M,at=(430,-190,Z),turn=-70,seed=5); c=Thing(cup,"handle"); CL="pick_up_object_table_Anim"; a.clip(CL); b.clip(CL); sp=a.spot_for(c,90,CL); 
    a.look((250,-150,150),0); a.arrive(sp,0,loops=0,rate=1.3); a.look(c,a.t-1.9); a.face(90,1.7); t1=a.take(c,rest=2.1); a.rest((-22,-97,Z+79),t1-1.3,t1+.7); a.look(b,t1+.9); a.feel("tender",t1+1.0); a.face(0,1.7); td=a.t
    b.look((410,-400,170),0); b.until(t1+.9); b.look(a,t1+.9); b.face(180,1.6); b.feel("calm",0); b.feel("tender",b.t-.5,.8)
    b.until(td+.2); b.look(c,td+1.2); b.look(a,td+2.0); b.arrive((251,-152),rate=1.25); a.look((150,-150,60),td-.1); a.look(b,td+.8); a.arrive((149,-152),0,rate=1.3)
    e1=a.say(LINES[0],a.t-.5); m=a.give(b,grip="side"); b.feel("joy",m+.4,.55); b.look(a,m-1.2); b.look(c,m-.5); e2=b.talk(LINES[1],m+.5,start=6.0); a.listen(m+.6,e2,.8); a.until(e2+.1,"Convo_11_Listening_Loop"); e3=a.talk(LINES[2],e2+.15,clip="Convo_01_Low_Key_Loop"); b.listen(e2+.3,e3); b.until(e3+.1,"Convo_11_Listening_Loop"); b.look(c,e3+.1); t3=b.drink(over=a);  b.feel("joy",t3+2.0,.7); a.feel("joy",t3+1.6,.6); a.listen(t3-1.5,b.t,.7); a.until(b.t,"A_Idle_Break_05")
    a.bake("카페여자"); b.bake("카페남자"); a.check(); b.check()
    f=Film(w,"카페 영상",24); f.ratio=2.39; E=a.t; S0=1.3      # 이야기의 1.3초에서 영상이 시작한다: 빈 방을 보이지 않는다
    def cut(name,end,lens,at,to,**k): t0=f.t+S0; f.take(w.camera("컷 "+name,lens=lens,f=k.pop("f",3.2)),end-t0,at=lambda t:at(t0+t),to=lambda t:to(t0+t),hand=.15,**k)
    ea,eb=a.eyes_at,b.eyes_at; mx=lambda t:(a.at_way(t)[0]+b.at_way(t)[0])/2; u=lambda t,a0,b0:smooth((t-a0)/(b0-a0))
    cut("1",t1-1.0,28,lambda t:(60-10*t,205,148),lambda t:(20,-190,118),f=4)
    cut("2",t1+1.9,45,lambda t:(-140,-20,132),lambda t:add(lerp(c.centre(),(-62,-120,128),u(t,t1,t1+1.2)),(0,0,2)),f=3.2)
    cut("3",td+1.4,60,lambda t:(300,-150,Z+150),eb,f=2.8)
    cut("4",m-1.1,29,lambda t:(110+(t-td)*12,130,148),lambda t:(mx(t),-150,Z+118),f=4)
    cut("5",m+.9,60,lambda t:(190,35,135),lambda t:(199,-152,Z+112),f=3.5)
    cut("6",e2+.05,70,lambda t:(124,-194-t*.3,Z+156),lambda t:add(eb(t),(0,0,-5)),f=2.4)
    cut("7",e3+.3,70,lambda t:(276,-96,Z+161),lambda t:add(ea(t),(0,0,-4)),f=2.4)
    cut("8",E,42,lambda t:(190+(t-e3)*3,95,152),lambda t:(200,-152,Z+139),f=3.2)
    for h_,tg in ((H,"ㄱ"),(M,"ㄴ")): h_.lit(tag=tg,lumen=9,kelvin=4400,rim_lumen=14,rim_kelvin=5600)
    a.play(f,0,start=S0); b.play(f,0,start=S0); print("컷",[round(x,2) for x in f.starts[1:]],"대사",[round(t-S0,2) for t in sorted(t for who in (a,b) for t,_,_ in who.says)],"길이",round(f.t,1)); return w,f
if STAGE=="get": fab.Get(GET); print(fab.progress())
else:
    out=OUT+"/two"+("" if STAGE=="film" else "_look"); shutil.rmtree(out,ignore_errors=True); w,f=scene(); breathe(); w.save()
    tick=Render(f,out,(1920,804) if STAGE=="film" else (960,402),samples=(1,24) if STAGE=="film" else (1,8),warm=48,step=1 if STAGE=="film" else 6,how="best").tick
