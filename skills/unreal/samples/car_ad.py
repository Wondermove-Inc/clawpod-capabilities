"""자동차 광고 12초: 해안 다리, 노을, 다섯 컷. 기준: 언리얼로 만든 애스턴마틴 광고.
받을 것(에픽, 무료, 언리얼로 만든 결과물에만): City Sample Vehicles (7GB), Automotive Substrate Materials, Automotive Bridge Scene.
다른 차: Car(…, kind="05"). 다른 길: Path의 점을 바꾼다. 다른 장소: World.on("이름", "/Game/묶음/Maps/레벨")."""
import os
FINAL = False      # True: 전편 1920x804, 48샘플, 35분쯤
PAINT = "MI_Paint_Metallic_Silver"; SUNY, HEAD, TAIL = -152, 0, 0      # 낮에는 전조등을 끈다. 밤: HEAD 60000, TAIL 400
from kit.cars import *
w=World.on("다리","/Game/AutomotiveBridgeScene/Maps/Bridge_P")
for n in ("DirectionalLight","PostProcessVolume"):
    if n in w.things and unreal.SystemLibrary.is_valid(w.things[n]): w.things[n].set_actor_hidden_in_game(True); (w.things[n].light_component.set_visibility(False) if n=="DirectionalLight" else w.things[n].set_editor_property("enabled",False))
[w.eas.destroy_actor(w.things.pop(n)) for n in list(w.things) if n=="차" or n.startswith("차 ")]
s=w.add("Sun",unreal.DirectionalLight,(0,0,1500),R(-13,SUNY)).light_component; put(s,intensity=9.5,use_temperature=True,temperature=3900.0,light_source_angle=1.2,atmosphere_sun_light=False,cast_cloud_shadows=False)
for c in w.things["BP_HDRIBackdrop"].get_components_by_class(unreal.SkyLightComponent): c.set_visibility(False); put(c,affects_world=False)
k=w.add("하늘빛",unreal.SkyLight,(0,0,800)).light_component; put(k,source_type=unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP,cubemap=unreal.load_asset("/Game/AutomotiveBridgeScene/HDRI/T_WhiteCliffTop_HDRI"),source_cubemap_angle=70.0,intensity=2.4,lower_hemisphere_is_black=False); k.recapture_sky()
w.expose(.2); w.look_good(2); w.post(motion_blur_amount=.5,motion_blur_max=30.0,bloom_intensity=.5,vignette_intensity=.35,film_grain_intensity=.14,color_contrast=unreal.Vector4(1.08,1.08,1.08,1),color_gain_highlights=unreal.Vector4(1.06,1.0,.92,1),color_gain_shadows=unreal.Vector4(.95,1.0,1.08,1))
car=Car(w,"차","06",(-3000,330,0),0,PAINT,tint=.06,plate=None); car.lights(HEAD,TAIL)
p=Path([(-6200,330,0),(-3000,330,0),(0,330,0),(3000,330,0),(6500,330,0)]); f=Film(w,"광고",24); V0=2350; D=Drive(f,car,p); T=0
def shot(name,sec,lens,ap,start,at,to,hand=1.0,speed=V0,side=0):
    global T
    t0=T; cam=w.camera(name,at=(0,0,200),to=(500,0,100),lens=lens,f=ap); dist=lambda t: start+(t-t0)*speed; f.shot(cam,sec); D.run(t0,t0+sec,dist,side); D.camera(cam,t0,t0+sec,at,to,dist,side,hand); T+=sec
shot("낮은카메라",2.0,35,4,2100,lambda t:("world",(-1300,585,46)),lambda t:(40,0,66),.5)
shot("나란히",2.6,40,4,2700,lambda t:(150+t*60,-690,72),lambda t:(20+t*10,0,66),1.3)
shot("앞에서",2.4,50,4,3000,lambda t:(760-t*30,-330+t*70,54),lambda t:(40,0,58),1.2)
shot("뒤에서",2.0,45,4,3600,lambda t:(-620-t*30,-250+t*40,62),lambda t:(0,0,66),1.2)
shot("높이",2.8,28,8,3900,lambda t:(-1000-t*70,-520,430+t*80),lambda t:(700,60,60),.8)
f.seq.set_playback_end(round(T*24)); print("seconds",T)
tick = (Render(f, OUT + "/car_ad", (1920, 804), samples=(1, 48), warm=32) if FINAL else Render(f, OUT + "/car_ad_look", (1920, 804), samples=(1, 24), warm=24, step=26)).tick
