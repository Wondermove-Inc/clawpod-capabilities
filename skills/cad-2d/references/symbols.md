# Symbols

`v.put(name, x, y, face='S', …sizes)`. (back) = x, y is the middle of its back edge, put it on the wall; (centre) = x, y is its middle; (paper) = a sign in paper mm, same size at every scale. "takes w×d" = floor it covers in mm at its default sizes, chairs and door swings included, facing S; for E and W the two swap.
Not here? `v.equip('레이저 가공기', x, y, w=2400, d=1500, face='S', no=3)` draws any equipment as a body with its name, size and front.

## 가구

- `chair` 의자 (centre, takes 460×515) w=460, d=460
- `chair_office` 사무용 의자 (centre, takes 520×500) w=520
- `stool` 스툴 (centre, takes 380×380) d=380
- `desk` 책상(의자 포함) (back, takes 1400×1170) w=1400, d=700, chair=True, pc=True
- `desk_l` L형 책상(의자 포함) (back, takes 1800×1600) w=1800, d=800, side=1600, sd=500
- `meeting_table` 회의 테이블(의자 포함) (centre, takes 3400×2200) w=2400, d=1200, n=8, ends=True
- `round_table` 원형 테이블(의자 포함) (centre, takes 2750×2750) d=1800, n=8
- `cafe_table` 카페 테이블(의자 포함) (centre, takes 700×1610) w=700, d=700, n=2, round=False
- `table` 테이블 (centre, takes 1800×600) w=1800, d=600
- `seminar_desk` 강의용 책상(의자 포함) (back, takes 1500×985) w=1500, d=500, n=2
- `sofa` 소파 (back, takes 2000×850) w=2000, d=850, n=3
- `bench_seat` 붙박이 벤치석 (back, takes 3000×600) w=3000, d=600
- `bookshelf` 책장 (back, takes 900×350) w=900, d=350
- `cabinet` 수납장 (back, takes 900×450) w=900, d=450
- `locker` 사물함 (back, takes 900×500) w=900, d=500, n=3
- `bed` 침대 (back, takes 1500×2000) w=1500, d=2000
- `wardrobe` 옷장·행거 (back, takes 1800×600) w=1800, d=600
- `reception` 안내 데스크 (back, takes 2400×1250) w=2400, d=750, seats=1
- `lectern` 연단 (centre, takes 650×500) w=650, d=500
- `whiteboard` 화이트보드 (back, takes 1800×110) w=1800
- `screen` 스크린·대형 모니터 (back, takes 2000×80) w=2000, d=80
- `plant` 화분 (centre, takes 485×492) d=500
- `stage` 무대 (back, takes 6000×2960) w=6000, d=2400
- `booth` 행사 부스(3×3 m) (centre, takes 3000×3000) w=3000, d=3000, counter=True
- `partition_screen` 파티션 (centre, takes 1200×40) w=1200, t=40
- `booth_seat` 마주 보는 부스석(4인) (centre, takes 1200×1900) w=1200, d=1900

## 주거

- `dining_table` 식탁(의자 포함) (centre, takes 1500×1710) w=1500, d=800, n=4
- `sofa_corner` ㄱ자 소파 (back, takes 2800×1700) w=2800, d=1700, seat=900
- `kitchen_unit` 싱크·가스 일체 주방 (back, takes 2700×600) w=2700, d=600
- `washer` 세탁기·건조기 (back, takes 650×700) w=650, d=700
- `fridge_home` 가정용 냉장고 (back, takes 910×920) w=910, d=920
- `tv_stand` TV장 (back, takes 2000×400) w=2000, d=400
- `shoe_cabinet` 신발장 (back, takes 1200×350) w=1200, d=350
- `crib` 유아 침대 (back, takes 700×1300) w=700, d=1300
- `boiler` 보일러 (back, takes 450×350) w=450, d=350
- `aircon_unit` 에어컨 실외기 (back, takes 950×360) w=950, d=360

## 학교·학원

- `student_desk` 학생 책상(의자 포함) (back, takes 650×905) w=650, d=450
- `teacher_desk` 교탁 (back, takes 1200×600) w=1200, d=600
- `study_booth` 독서실 칸막이 책상 (back, takes 900×1095) w=900, d=700
- `piano` 업라이트 피아노 (back, takes 1500×1120) w=1500, d=600
- `lab_table` 실험대 (centre, takes 2400×1200) w=2400, d=1200
- `podium_screen` 전자칠판 (back, takes 2000×170) w=2000, d=130

## 미용·운동

- `salon_chair` 미용 의자(거울 앞) (back, takes 900×1050) w=900
- `shampoo_bed` 샴푸 의자 (back, takes 650×1650) w=650, d=1650
- `massage_bed` 관리 베드 (centre, takes 700×1900) w=700, d=1900
- `nail_table` 네일 테이블(의자 포함) (centre, takes 1000×1440) w=1000, d=450
- `treadmill` 러닝머신 (back, takes 850×2000) w=850, d=2000
- `spin_bike` 실내 자전거 (centre, takes 550×1150) w=550, d=1150
- `weight_machine` 웨이트 기구 (centre, takes 1300×1600) w=1300, d=1600
- `dumbbell_rack` 덤벨 랙 (back, takes 2200×600) w=2200, d=600
- `yoga_mat` 매트 (centre, takes 610×1830) w=610, d=1830

## 사무·매장

- `printer` 복합기 (back, takes 850×700) w=650, d=700
- `water` 정수기 (back, takes 350×450) w=350, d=450
- `rack_plan` 서버랙 (back, takes 600×1000) w=600, d=1000
- `phone_booth` 1인 부스 (back, takes 1000×1000) w=1000, d=1000
- `gondola` 곤돌라 진열대 (centre, takes 2700×900) w=2700, d=900, unit=900
- `wall_shelf` 벽면 진열대 (back, takes 1800×450) w=1800, d=450, unit=900
- `checkout` 계산대 (back, takes 1500×650) w=1500, d=650
- `hanger_rack` 행거 (centre, takes 1500×500) w=1500, d=500
- `fitting_room` 탈의실 (back, takes 1000×1160) w=1000, d=1100
- `showcase` 냉장 쇼케이스 (back, takes 1200×700) w=1200, d=700
- `kiosk` 키오스크 (back, takes 500×400) w=500, d=400
- `counter` 카운터·작업대 (back, takes 1800×700) w=1800, d=700

## 주방

- `sink` 싱크대 (back, takes 1200×600) w=1200, d=600, bowls=1
- `stove` 가스·인덕션 레인지 (back, takes 900×600) w=900, d=600, n=2
- `fridge` 냉장고 (back, takes 1200×800) w=1200, d=800
- `ice_maker` 제빙기 (back, takes 600×650) w=600, d=650
- `dishwasher` 식기세척기 (back, takes 600×650) w=600, d=650
- `oven` 오븐 (back, takes 900×800) w=900, d=800
- `espresso` 에스프레소 머신 (back, takes 750×610) w=750, d=550
- `grinder` 그라인더 (back, takes 230×368) d=230
- `hood` 배기 후드(상부) (back, takes 1200×800) w=1200, d=800
- `wok_range` 중화 레인지 (back, takes 1800×900) w=1800, d=900, n=2
- `grill` 그릴·철판 (back, takes 900×750) w=900, d=750
- `fryer` 튀김기 (back, takes 600×750) w=600, d=750, n=2
- `rice_cooker` 취반기 (back, takes 750×700) w=750, d=700
- `prep_fridge` 테이블 냉장고 (back, takes 1500×700) w=1500, d=700
- `worktable` 스테인리스 작업대 (centre, takes 1800×750) w=1800, d=750
- `grease_trap` 그리스 트랩 (centre, takes 700×450) w=700, d=450

## 위생

- `toilet` 양변기 (back, takes 400×700) w=400, d=700
- `urinal` 소변기 (back, takes 380×340) w=380, d=340
- `basin` 세면대 (back, takes 550×460) w=550, d=460
- `vanity` 세면 카운터 (back, takes 1800×550) w=1800, d=550, bowls=2
- `toilet_accessible` 장애인용 변기·손잡이 (back, takes 900×820)
- `cubicle` 화장실 칸(변기 포함) (back, takes 900×1500) w=900, d=1500
- `mop_sink` 청소용 싱크 (back, takes 550×550) w=550, d=550
- `shower` 샤워기 (back, takes 900×900) w=900, d=900
- `bathtub` 욕조 (back, takes 1600×750) w=1600, d=750

## 건축

- `elevator` 엘리베이터 (back, takes 1600×1560) w=1600, d=1500

## 병의원·동물병원

- `exam_bed` 진찰대 (back, takes 650×1850) w=650, d=1850
- `dental_chair` 치과 유니트체어 (centre, takes 1410×1610)
- `medical_cabinet` 약품장 (back, takes 900×400) w=900, d=400
- `patient_bed` 환자 침대 (back, takes 1080×2100) w=1000, d=2100
- `waiting_chairs` 대기 의자 (back, takes 2140×515) n=4, pitch=560
- `wheelchair` 휠체어 (centre, takes 650×920)
- `operating_table` 수술대 (centre, takes 600×1900) w=600, d=1900
- `exam_table` 진찰대(소동물) (centre, takes 1200×600) w=1200, d=600
- `surgical_light` 무영등(상부) (centre, takes 700×700) d=700
- `anesthesia` 마취기 (back, takes 650×650) w=650, d=650
- `xray_table` X-ray 촬영대 (back, takes 1500×840) w=1500, d=750
- `xray_stand` 흉부 촬영 스탠드 (back, takes 600×350) w=600, d=350
- `lead_screen` 방사선 차폐 칸막이 (centre, takes 1000×80) w=1000, t=80
- `cage` 입원장(케이지) (back, takes 1800×910) w=1800, d=700, n=3
- `treatment_cart` 드레싱 카트 (centre, takes 700×480) w=700, d=480
- `autoclave` 고압멸균기 (back, takes 600×650) w=600, d=650
- `ultrasound` 초음파 진단기 (back, takes 550×800) w=550, d=800
- `iv_stand` 수액걸이 (centre, takes 428×407) d=450
- `scale` 체중계 (back, takes 1000×600) w=1000, d=600
- `dental_console` 치과 진료장 (back, takes 1800×500) w=1800, d=500

## 공장·창고

- `machine_tool` 공작기계(머시닝센터) (back, takes 2600×2300) w=2600, d=2300
- `lathe` 선반(CNC) (back, takes 2800×1600) w=2800, d=1600
- `press` 프레스 (back, takes 1500×1800) w=1500, d=1800
- `compressor_unit` 공기압축기 (back, takes 1300×900) w=1300, d=900
- `air_tank` 에어 탱크 (centre, takes 800×800) d=800
- `workbench` 작업대(바이스) (back, takes 1800×810) w=1800, d=750
- `conveyor` 컨베이어 (centre, takes 4000×700) w=4000, d=700
- `robot` 산업용 로봇 (centre, takes 3200×3200) reach=1600
- `forklift` 지게차 (centre, takes 1330×3300) w=1150, d=3300
- `pallet` 파렛트 (centre, takes 1100×1100) w=1100, d=1100
- `pallet_rack` 파렛트 랙 (centre, takes 5400×1000) w=5400, d=1000, bays=2
- `shelf_rack` 경량 선반 (centre, takes 1800×450) w=1800, d=450, bays=2
- `dock_leveler` 도크 레벨러 (back, takes 2000×2500) w=2000, d=2500
- `air_shower` 에어샤워 (centre, takes 1400×1600) w=1400, d=1600

## 외부

- `car` 승용차 (back, takes 2110×4700) w=1850, d=4700
- `truck` 트럭(5톤) (back, takes 2300×8300) w=2300, d=8300
- `wheelchair_mark` 장애인 표시 (centre, takes 729×979) d=1100
- `tree` 교목 (centre, takes 3766×3837) d=3500
- `conifer` 상록교목 (centre, takes 2963×2963) d=3000
- `shrub` 관목 (centre, takes 1098×1098) d=1000
- `bench` 벤치 (back, takes 1600×450) w=1600, d=450
- `bike` 자전거 거치대 (back, takes 2500×1700) n=5, pitch=500
- `lamp` 보안등 (centre, takes 792×792) d=700
- `manhole` 맨홀 (centre, takes 900×900) d=900

## 문·창

- `door_swing` 여닫이문 (centre, takes 900×900) w=900, t=100
- `door_double` 양여닫이문 (centre, takes 1800×900) w=1800, t=100
- `door_slide` 미닫이문 (centre, takes 1755×35) w=900, t=100
- `door_double_slide` 양미닫이문 (centre, takes 3600×35) w=1800, t=100
- `door_auto` 자동문 (centre, takes 1800×185) w=1800, t=100
- `door_folding` 접이문 (centre, takes 1800×255) w=1800, t=100
- `door_shutter` 셔터 (centre, takes 3000×310) w=3000, t=100
- `window_slide` 미닫이창 (centre, takes 1800×200) w=1800, t=200
- `window_fix` 고정창 (centre, takes 1800×200) w=1800, t=200

## 전기 평면

- `aircon_ceiling` 천장형 냉난방기(4방향) (centre, takes 950×950) w=950
- `outlet` 콘센트 2구 (paper, back)
- `outlet_1` 콘센트 1구 (paper, back)
- `outlet_wp` 방수 콘센트 (paper, back)
- `outlet_gnd` 전용 콘센트(접지) (paper, back)
- `outlet_floor` 바닥 콘센트 (paper, back)
- `switch` 스위치 (paper, back) n=1, mark=''
- `light` 매입등 (paper, centre)
- `light_wall` 벽부등 (paper, back)
- `light_emergency` 비상조명등 (paper, centre)
- `light_panel` LED 평판등 (centre, takes 600×600) w=600, d=600
- `light_line` LED 라인등 (centre, takes 1200×80) w=1200, d=80
- `board` 분전반 (paper, back)
- `board_control` 제어반 (paper, back)
- `motor` 전동기 (paper, centre) mark='M'
- `aircon` 냉난방기 전원 (paper, centre)
- `junction` 정션박스 (paper, centre)
- `sensor_motion` 동작 감지기 (paper, centre)

## 통신·CCTV

- `lan` 통신 콘센트(LAN) (paper, back) n=2
- `phone` 전화 (paper, back)
- `ap` 무선 AP (paper, centre)
- `cam_dome` 돔 카메라 (paper, centre)
- `cam_bullet` 불릿 카메라 (paper, centre)
- `net_router` 라우터 (paper, centre)
- `net_firewall` 방화벽 (paper, centre)
- `net_core` 백본 스위치 (paper, centre)
- `net_switch` 액세스 스위치 (paper, centre)
- `net_poe` PoE 스위치 (paper, centre)
- `net_server` 서버 (paper, centre)
- `net_nvr` NVR 녹화기 (paper, centre)
- `net_nas` 저장장치 (paper, centre)
- `net_pc` PC (paper, centre)
- `net_monitor` 관제 모니터 (paper, centre)
- `net_cloud` 인터넷 회선 (paper, centre)

## 소방·피난

- `extinguisher` 소화기 (paper, centre)
- `hydrant` 옥내소화전 (paper, centre)
- `call_point` 발신기 (paper, centre)
- `alarm_bell` 경종(비상벨) (paper, centre)
- `smoke` 연기감지기 (paper, centre)
- `heat` 열감지기 (paper, centre)
- `sprinkler` 스프링클러 헤드 (paper, centre)
- `exit` 비상구 (paper, centre)
- `stairs_exit` 피난계단 (paper, centre)
- `exit_light` 유도등 (paper, centre)
- `descender` 완강기 (paper, centre)
- `aed` 자동심장충격기(AED) (paper, centre)
- `first_aid` 구급함 (paper, centre)
- `assembly` 집결지 (paper, centre)
- `here` 현재 위치 (paper, centre)

## 단선결선도

- `sld_mccb` 배선용차단기(MCCB) (paper, centre)
- `sld_elb` 누전차단기(ELB) (paper, centre)
- `sld_mc` 전자접촉기(MC) (paper, centre)
- `sld_thr` 열동계전기(THR) (paper, centre)
- `sld_fuse` 퓨즈 (paper, centre)
- `sld_ds` 단로기·부하개폐기 (paper, centre) mark=''
- `sld_cb` 차단기(VCB·ACB) (paper, centre) mark='VCB'
- `sld_tr` 변압기 (paper, centre)
- `sld_ct` 변류기(CT) (paper, centre)
- `sld_wh` 전력량계 (paper, centre) mark='WH'
- `sld_la` 피뢰기·서지보호기 (paper, centre) mark='SPD'
- `sld_ground` 접지 (paper, centre)
- `sld_generator` 발전기 (paper, centre) mark='G'
- `sld_motor` 전동기 (paper, centre) mark='M'
- `sld_ats` 자동절체스위치(ATS) (paper, centre)
- `sld_meter` 계기 (paper, centre) mark='V'
- `sld_out` 부하로 나가는 회로 (paper, centre)

## 배관·계장

- `valve_gate` 게이트 밸브 (paper, centre)
- `valve_globe` 글로브 밸브 (paper, centre)
- `valve_ball` 볼 밸브 (paper, centre)
- `valve_butterfly` 버터플라이 밸브 (paper, centre)
- `valve_check` 체크 밸브 (paper, centre)
- `valve_control` 조절 밸브 (paper, centre)
- `valve_solenoid` 솔레노이드 밸브 (paper, centre)
- `valve_motor` 전동 밸브 (paper, centre)
- `valve_relief` 안전 밸브 (paper, centre)
- `strainer` Y형 스트레이너 (paper, centre)
- `reducer` 레듀서 (paper, centre)
- `flange` 플랜지 (paper, centre)
- `flex` 플렉시블 조인트 (paper, centre)
- `flowmeter` 유량계 (paper, centre)
- `gauge` 압력계 (paper, centre) mark='P'
- `instrument` 계기(현장) (paper, centre) kind='PI', no='101', panel=False
- `pump` 원심 펌프 (paper, centre) r=5
- `blower` 송풍기 (paper, centre) r=5
- `tank` 저장 탱크 (paper, centre) w=30, d=36, cone=False, name=''
- `tank_open` 개방형 수조 (paper, centre) w=36, d=22, level=0.7
- `drum` 횡형 탱크 (paper, centre) w=40, d=16
- `heat_exchanger` 열교환기 (paper, centre) w=30, d=12
- `agitator` 교반기 (paper, centre) d=24
- `filter` 여과기 (paper, centre) w=14, d=18
- `compressor` 압축기 (paper, centre) r=5
- `drain` 배수 (paper, centre)

## 기타

- `body` 이름을 쓰는 일반 장비(v.equip이 씀) (back, takes 1000×600) w=1000, d=600, round=False
