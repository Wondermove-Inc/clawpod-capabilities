"""걸어 다니며 바꿔 보는 거실: 1 소파 천, 2 벽 대리석, 3 러그, N 낮과 저녁. 먼저 samples/living.py로 거실을 짓는다.
다른 공간: World 이름과 start(문 앞, 눈이 볼 방향), 바꿀 물건 이름과 재질 칸 번호만 고친다. 재질 칸은 w.things["소파"].static_mesh_component.static_mesh.static_materials의 차례."""
w = World("거실", fresh=False)
# 저녁: 해를 끄고 짙은 파란 하늘만 남긴다. 등이 방을 밝힌다. 노출도 저녁용을 따로 둔다
eve = w.add("밤하늘", unreal.SkyLight, (0, 0, 520)).light_component; put(eve, source_type=unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP, cubemap=library.sky("canary_wharf", "4k"), intensity=.05, light_color=unreal.Color(r=120, g=150, b=255, a=255), lower_hemisphere_is_black=False)
night = w.add("밤노출", unreal.PostProcessVolume); night.set_editor_property("unbound", True); s = night.settings
for k, v in {"auto_exposure_method": unreal.AutoExposureMethod.AEM_MANUAL, "auto_exposure_apply_physical_camera_exposure": False, "auto_exposure_bias": -5.6}.items(): s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
night.set_editor_property("settings", s); put(night, priority=2.0, blend_weight=0.0)
p = Play(w, start=(-150, 60, 0), turn=8)
p.choice("One", "소파 천", ["소파"], 1, ["ms:Plain_Wool #CDC4B5 52 rough chunky fabric", "ms:Plain_Wool #7C3B22 50 rough fabric", "ms:Furniture #3E4A3C 60 rough fabric", "ms:Furniture #26303F 60 rough fabric"])
p.choice("Two", "벽 대리석", ["대리석판0", "대리석판1"], 0, ["ms:Bardiglio #C9C6C0 300 gloss", "ms:Black_Marble 260 gloss", "ms:Walnut 100 satin", "ms:Wall_Paint #B7ADA0 200 matt"])
p.choice("Three", "러그", ["러그"], 0, ["ms:Plush #B9B1A3 130 rough fabric", "ms:Plush #4B4640 130 rough fabric", "ms:Plush #8A4B33 130 rough fabric"])
p.mood("N", "낮과 저녁", [n for n in ("Sun", "Sky", "하늘창", "뒤창", "오른채움", "도시") if n in w.things], ["밤하늘"], [], ["밤노출"]); print("walls and furniture that stop the walker:", p.solid()); p.smooth(); p.done()
# 스스로 걸어 보고 눌러 보며 다섯 번 찍는다: 그림을 보고 벽을 뚫지 않는지, 바뀐 것이 보이는지 확인한다
t = Try(OUT + "/walk", keys=[(1.4, "W", 1.6), (3.4, "One"), (3.7, "Two"), (3.9, "Three"), (5.6, "N"), (7.6, "One")], shots=(1.2, 3.2, 5.4, 7.4, 8.6), seconds=9, size=(1600, 900))
def tick(dt):
    try: return t.tick(dt)
    except Exception: sub(unreal.LevelEditorSubsystem).editor_request_end_play(); raise
