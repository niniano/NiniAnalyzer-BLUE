"""울라텍(3492) 트라이 결론 다섯 줄 · V1.1 (읽기 전용) · 인벤 신화 공략 기준선 반영

똬리와 같은 원칙: 첫 실수와 전멸 원인을 나누고, [확정]/[추정]/[미확정]을 붙이고, 파일을 쓰지 않는다.
판정 재료는 GOLD 엔진이 이미 저장한 mechanic_review.json(심장 노출, 막을 수 없는 분노,
고통스러운 절규 완료, 석회화한 시체)과 raid_review.json(붕괴), raid_facts.json(사망·로스터)이다.
raw.log 에서는 울라텍 HP, 절규(차단자·징표), 약화된 파멸비늘 생존, 결함: 약화(후보)만 추가로 읽는다.

공략 기준 (인벤 「신화 울라텍 공략」 + 「맹독심연 7,8넴 공략」(10/14 너프 후), 사용자 제공 2026-10-21):
  1심장 종료 보스 HP 마지노선 66% · 2심장에 약화된 파멸비늘을 심장에 붙여 녹인다(그렇게 해도 보스 약 40%)
  알은 3:50(늦어도 4:00)까지 가마솥 · 큰 알 집기/넣기 시각과 남쪽 구역 택틱은 공대마다 다름 → live/raid_plans.py (1.0.19)
  절규 차단은 별·다야·엑스·해골 4조
  유체(역병비늘)가 오래 살면 광폭 → 「산성 배출」 · 절규는 2짤이 심장·파도와 겹쳐 가장 어려움(원딜 커버)

    어디까지 · 첫 실수 · 전멸 원인 · 딜(심장 진도) · 다음 풀  (+ 심장 · 절규 줄)
"""
from __future__ import annotations

import csv
import math
import gzip
import json
from collections import Counter
from pathlib import Path

from live import raid_plans as RP

VERSION = "ULATEK-CONCLUSION-V3.2"   # 1.0.34 꼬리(선혈 방울꼬리) 평타 사망은 「꼬리 평타 · 탱이 꼬리에 없음」 · 시간 한계 전멸은 시간 초과 · 2심장 뒤 리셋은 1심장 미달 탓 안 함 · 놓친 절규 뒤 6초 안 3명 사망이면 절규 뿌리 · 로그 거리 밖 유체 산성 배출도 공대 피해로 셈 · 큰 알 늦음은 공대 계획 들기 시각 기준 · 절규 앞 산성 배출 표시 · 킬 참고 9:23~10:02 · 약화된 파멸비늘이 탱 먼저 → 줄줄이 · 1.0.33 빛의 잠재력 · 액화 광택제도 물약으로 셈 · 사이페 똬리 조원 빠짐 → 똬리 사망 → 막페 인원 부족 · 1.0.32 절규 놓침은 살무사 없어도 뿌리 · 알 운반 조언(꼬리 내려찍기 소킹까지) · 1.0.31 살무사 기준(리셋 · 몰살) · 절규 놓침 · 리셋 전 원인 (V2.6 1.0.30 흉물 돔 · 리셋)
BOSS_NPC = "-257758-"
CRY = 1305650
# 1.5.0 2페 파멸비늘 감시관 「악의」: 시전 1.5초 → 채널(공대 전체) · 끊으면 채널도 멈춤.
#   보통 3:03 · 3:06 쯤 감시관마다 1번씩 → 둘 다 차단. 시전이 성공해서 채널이 돈 동안 3명 넘게 죽으면 그게 뿌리.
MALICE = 1290779
MALICE_DEATH_AFTER = 3.0         # 채널 끝(끊김) 뒤 이 시간 안 사망까지 셈
MALICE_DEATHS_MIN = 3
FANG_LOW_HP = 50.0               # 1.5.0 송곳니 줄 첫 핏줄 틱 뒤 공대 피 중앙값이 이보다 낮으면 ⚠ (12/17 8트 36% → 전멸 · 킬 판 77~80%)
UNCHECKED_RAGE = 1301007
KILL_TIME_MYTHIC = "9:23~10:02 처치"   # 10/14 너프 후 다른 공대 신화 킬 10개 9:50~10:02 (WCL 2026-10-14~21) · 1.0.34 실측 신화 킬 9:23 · 9:45 (2심장 뒤 처치도 있음)
TIME_LIMIT_SEC = 603            # 킬은 전부 9:50~10:02, 10:08·10:11 전멸은 보스 1% → 약 10:05가 사실상 시간 한계
# 10/14 너프 후 신화 전멸 85개(10개 공대)의 「전멸 시각 → 보스 HP」 중앙값 (30초 구간). 다른 공대 진도 참고선.
REF_WIPE_HP = [(0, 100.0), (30, 91.5), (60, 88.9), (90, 85.7), (120, 80.0), (150, 74.7), (180, 65.3), (210, 64.9),
               (240, 64.3), (270, 63.5), (300, 60.2), (330, 46.0), (360, 42.3), (390, 38.6), (450, 32.1),
               (480, 22.6), (510, 21.3), (540, 14.2)]
KILL_HEARTS_MYTHIC = 3          # 공개 신화 킬 표본 2개 모두 3심장 노출 후 처치 (엔진 규칙 파일과 같음)
# 1.0.34: 킬 조건이 아님 (2심장 뒤 9:23 처치한 킬도 있음) · 전멸 원인 고를 때 「3심장까지 간 전멸」 나누는 데만 씀
# V1.8: 절규 시전 시간은 아직 실측 전(어느 로그에도 완료가 없음) → 늦은 차단은 표시만 하고 판정하지 않는다.
#       기준 = 다른 공대 신화 킬 3개 차단 39번: 시전 시작→차단 중앙 0.9초 · 최대 2.2초 (WCL boss_refs 2026-10-22)
LATE_CRY_SEC = 2.5
CONF = {"verified": "확정", "likely": "추정", "unknown": "미확정"}

# 인벤 신화 공략 기준선 (신화에만 씀)
HEART1_HP_LINE = 66.0           # 「심장딜 마지노선을 66% 정도로」
HEART2_HP_REF = 40.0            # 공략 「그렇게해도 40퍼」 · 다른 공대 6:00~7:00 전멸 HP 38~44%와 일치
HEART2_HP_WARN = 45.0           # 2심장 종료가 이보다 높으면 ⚠ (판정 원인으로는 안 씀)
EGG_SMALL_SEC, EGG_SMALL_MAX_SEC, EGG_BIG_SEC = 230, 240, 270   # 3:50 / 4:00 / 4:30 (1.0.17 공대 공략: 4:30쯤 넣기 · 전에는 4:27)
DOOMSCALE_NPC = "-269200-"      # 약화된 파멸비늘 (공개 신화 표본 절규 시전자)
ACID = 1313531                  # 산성 배출 · 유체(Blightscale Rawling)가 쓰면 광폭 = 실패 신호, 3페 비명꾼(Shrieker)이 쓰면 정상
RAWLING_NPC = "-261874-"        # 역병비늘 유체 (WCL 이벤트: 킬에서는 유체 산성 배출 0, 전멸 4:57·6:31 풀에서 유체가 시전)
# 1.0.34: 유체가 로그 거리 밖이면 시전(START·SUCCESS)은 안 찍히고 공대 피해만 찍힘 (실제 로그: 4:36 공대 전체 피해 · 시전 기록 없음)
#   유체가 준 산성 배출 피해가 ACID_HIT_GAP 초 넘게 떨어져 있으면 따로 1회 · 시전 ±ACID_HIT_GAP 안의 피해는 그 시전으로 봄
ACID_HIT_GAP = 4.0
SHRIEKER_NPC = "-273577-"       # 역병비늘 비명꾼 (3페, 킬에서도 8:36~9:16 산성 배출 정상)
EGG_DEFECT_LATE_SEC = 271       # 결함: 약화 첫 적용 · 공대 공략 4:30쯤 → 4:31 넘으면 늦음 (1.0.17 · 전에는 4:28)
WEAKNESS = 1303410              # 결함: 약화 · 큰 알 가마솥 신호 (WCL 다른 공대 5풀 모두 4:24~4:31 시작, 공략 4:27과 일치)
MARKERS = {1: "별", 2: "동그라미", 4: "다야", 8: "세모", 16: "달", 32: "네모", 64: "엑스", 128: "해골"}
GUIDE_GROUPS = ("별", "다야", "엑스", "해골")
# Viserio 신화 상위 킬 보스 타임라인 (2026-10-21 저장본): 심장 2:25/4:54/9:43 · 송곳니 끊기(역병의 핏줄) 3:26
# · 사이페 유령의 똬리 8번 5:36~5:54 · 3페 첫 뱀의 물어뜯기 6:42 · 사냥감 포위 7:20/8:11/9:12/10:07
# Viserio 울라텍 쿨기 공략 (사용자 제공 2026-10-21): 가장 많이 죽는 구간 = 2페 송곳니 두 번째 끊기(역병의 핏줄 3:26),
# 사이페 똬리 4쌍(5:37~), 3페 두 번째 사냥감 포위(두 번째 정화 직후 + 파도). WCL 다른 공대 사망 원인 1위 = 부식의 파도.
WAVE_SPELL = 1292403            # 부식의 파도 (피할 수 있는 파도)
FRONT_WAVE = 1319282            # 1.4.0 울라텍 앞 부식의 파도 (0:56 · 1:53 완료) — 1:53 시전 자리 = 울라텍 3시/9시
BITE_SOAK = 1313529             # 1.4.0 맹독 섭취 = 3페 뱀의 물어뜯기 흡수한 사람
BITE_SOAK_PLAN = 3              # 인벤 신화 공략 (Lucide 2026-10-14): 탱 포함 3명 흡수
# 1.4.0 1페 2차 알 꼬리 파도: 울라텍 자리(1:19 잠복 뒤 3시/9시)에 따라 1:53 · 2:03 · 2:09 꼬리 파도 자리가 정해짐
# (인벤 그림 2장 · 실제 로그 36트 전부 같음). 시계 방향은 맵 북쪽 12시 기준
SECOND_EGG_WAVES = {"3시": ("11시·7시", "12시·6시", "9시·2시"),
                    "9시": ("1시·3시", "12시·5시", "9시·10시")}
SECOND_EGG_WAVE_WIN = ((3.0, 11.5), (11.5, 18.5), (18.5, 25.0))   # 앞 파도(1:53) 뒤 몇 초에 맞으면 ①②③
VEIN_SPELL = 1311609            # 역병의 핏줄 (송곳니 끊기)
PREY_SPELL = 1315341            # 사냥감 포위
VEIN_REF_SEC, PREY2_REF_SEC = 206, 491    # 신화 기준 3:26 · 8:11
DEATH_WINDOWS = {
    "wave": ("파도 사망", "꼬리(분신) 파도 3개 방향과 앞파도를 미리 보고 피하기 · 앞파도는 점멸·소환진·종특으로 넘기."),
    "vein": ("송곳니 끊기", "송곳니 두 번째 끊기(그룹 끊기 콜)에 공대 뎀감을 양쪽 짝 맞춰 몰기 · 힐 쿨은 송곳니 박힐 때."),
    "coils": ("사이페 똬리", "사이페 똬리 4쌍: 첫 쌍에 긴 힐 쿨, 쌍마다 새 뎀감, 마지막 두 쌍용 힐 쿨 하나 남기기 · 똬리 조 자리 지키기."),
    "prey2": ("3페 2번째 포위", "두 번째 정화 직후 + 파도 겹치는 순간: 공대 뎀감 몰고, 내 정화는 다른 정화와 떨어져서."),
    # V1.7 와우보초 신성 성기사 울라텍 신화 공략 (사용자 제공 2026-10-22) · 주문으로만 센다 (시간 구간 아님)
    "egg": ("신화 알 운반", "알 운반자끼리 3미터 이상 떨어지기 (맹독성 분출 = 곧바로 부화) · 유독한 껍질이 떨어진 사람은 썩은 노른자 20초 동안 다시 들지 않기."),
    "brood": ("독성 배양·흉물", "탱: 독성 배양 독 줄기는 몸으로 막되 독성 화상 중첩 보고 교대 · 공대: 역병비늘 흉물 곪은 폭발은 10미터 밖을 치니 흉물 곁에 붙기."),
    "purge": ("불안정한 정화 겹침", "독을 흡수한 사람은 5초 뒤 7미터 폭발 · 흩어져 터뜨리기 (신화는 터진 자리에서 부식의 파도)."),
}
GUIDE_SPELLS = {"egg": {1307612, 1307635, 1312150}, "brood": {1302842, 1310763}, "purge": {1306086}}
GUIDE_NAMES = {"egg": ("유독한 껍질", "맹독성 분출", "썩은 노른자"), "brood": ("독성 화상", "곪은 폭발"),
               "purge": ("불안정한 정화",)}
MYTHIC_P3_SEC = 400             # 6:40 · 사이페와 3페 경계 (첫 뱀의 물어뜯기 6:42 직전)

# V1.9 공대 신화 공략 (2026-10-27) 판정
#  · 사이페 똬리 8대를 3개 조가 돌아가며 맞기 (1조 1·4·7타 · 2조 2·5·8타 · 3조 3·6타)
#    유령의 똬리 시전 1299010, 맞은 사람에게 영혼 압박자 1300685 (6초) — 영웅 10/3 킬 실측: 똬리마다 5~6명
#  · 2페 송곳니 줄 6개(움켜쥐는 송곳니 1311611) 동시에 끊기 — 영웅 10/3: 3:11~3:34 따로따로 끊김
#  · 물약: 풀 20초 전 선물약 → 4:46쯤 2심장 물약 → 3심장(9:44) 물약 (물약 쿨 5분)
#  · 알 든 사람끼리 스치면 살무사 (맹독성 분출 1307635, 신화만) · V2.0에서 실측 (아래)
COIL_CAST = 1299010
COIL_SOAK = 1300685
COILS_MYTHIC = 8
# 1.0.33 (공대 피드백): 막페 들어가기 전 사이페 똬리 — 자기 조(엑스 · 동그라미 · 해골) 차례에 몇 명이 안 들어가면
# 들어간 사람이 더 맞고 힐이 밀려 똬리에 사망 → 막페 인원이 모자라 딜 부족 (예: 1타 3명만 · 4명 빠짐 → 5:44~5:54 4명 사망 → 보스 1%)
COIL_SHORT_MISSING = 2          # 같은 조 다른 타보다 2명 넘게 빠지면 「조원 빠짐」
COIL_DEATHS_MIN = 2             # 똬리 구간에 똬리로 2명 넘게 죽으면 그게 뿌리
COIL_DEATH_AFTER = 6.0
COIL_LATE_WIPE_SEC = 60.0       # 마지막 똬리 뒤 1분 넘게 버텼으면 「막페 인원 부족」
FANG = 1311611
FANG_SYNC_SEC = 1.5
# 1.0.23: 송곳니 줄을 끊으면 공대 전체에 역병의 핏줄(1311609) · 2초마다 틱(1317955) 3번 (끊는 순간 + 2초 + 4초)
#  · 줄 하나 = 1중첩 · 틱당 방어 전 약 21.7만 × 중첩 (6중첩 130만) · 걸려 있는 동안 또 끊으면 중첩 +1 에 시간이 처음부터
#  · 그래서 2틱이 지난 뒤(첫 끊기 +2초~)에 끊으면 6중첩 틱이 한 번 더 → 신화 실측: 이런 풀 대부분 5~16명 사망
#  · 공략: 다 같이 끊고, 늦었으면 2틱 보고(핏줄이 끝난 뒤) 끊기 → 새 핏줄 1중첩부터 (늦게 끊은 풀 사망 0~2명)
VEIN_TICK = 1317955
FANG_LATE_SEC = 1.9               # 핏줄이 시작되고 이만큼 지나 걸려 있는 동안 끊으면 「늦게 끊음」 (2번째 틱 직전)
FANG_LATE_DEATH_SEC = 12.0        # 늦게 끊고 이 안에 붕괴가 시작되면 원인
EGG_BURST = 1307635
POTION_WORD = "물약"
# 1.0.33 이름에 「물약」이 없는 전투 물약 (빛의 잠재력) 도 센다 · 전에는 빠져서 선물약 · 심장 물약이 덜 셈
POTION_IDS = (1236616, 1236994, 1295132)   # 빛의 잠재력 · 무모함의 물약 · 액화 광택제 (1.0.33 · 같은 물약 쿨)
POTION_ID_STRS = {str(x) for x in POTION_IDS}
# V2.0 알 운반 → 살무사 (2026-11-03 신화 44트 실측 · 공대 공략 「알 든 상태에서 알끼리 닿거나 파도·살무사 맞으면 신화는 1시간 디버프」)
#  · 유독한 껍질 1307612 = 알 들고 있는 동안 (떨어지면 썩은 노른자 1312150)
#  · 알 든 사람이 부식의 파도에 맞거나(14트) 알끼리 부딪히면(맹독성 분출 · 8트) 0.1~6초 안에 역병비늘 살무사가 나온다
#  · 1.0.32 알은 내려놓을 수 없다. 꼬리 두 마리가 나와 내려찍는 데(2:14 · 2:17 무렵)에 소킹해서 맞아야
#    역병비늘 유체로 바뀐다 → 그때까지 40초 넘게 들고 꼬리 파도를 피해야 함 (알 든 사람 파도 맞음은 2:00 앞뒤에 많음)
#  · 살무사: 아무나 주시 → 점프해서 착지 범위 스턴 (석화의 독침 1305163) · 44트 중 35트가 살무사가 먼저 나온 뒤 붕괴
#  · 막을 수 없는 분노는 1:15~1:16(8트) · 1:25(12트)에 거의 같은 시각으로 반복 → 붕괴 20초보다 앞이면 첫 실수에서 뺀다
SHELL = 1307612
# 1.0.21: 썩은 노른자 1312150 = 작은 알(유독한 껍질)이 손을 떠나면 20초 (실측 모두 20초)
#  · 노른자가 남은 채로 작은 알을 또 집으면 그 알 껍질 피해가 약 5% 셈 (실측 틱 126,944 → 133,345 · 4,190번 중 18번)
#  · 큰 알(파멸비늘 껍질 1300312)은 노른자와 상관없음 (27번 · 125,000 그대로) → 판정은 작은 알만
#  · 맹독성 분출 1307635 은 알끼리 부딪혀 손을 떠날 때만 같이 붙음 (194번 중 192번 · 둘이 같이 70/117무리)
#    피해: 터질 때 약 47.6만~50만 + 10초 동안 7.9만~8.3만씩 (겹치면 커짐)
YOLK = 1312150
# 1.0.22: 죽음의 맹독 1297338 = 단상과 알방 사이 똥물에 빠짐 (와우헤드: 매초 피해 · 화면 효과 · 낙하 피해 -100%)
#  · 11/23 11트: 2:50~2:55 단상 끝(y 40~43)에서 16명이 빠져 틱당 11.7만 · 5초 넘게 그 자리 → 3:00~3:03 쓰러짐
VENOM_LAKE = 1297338
LAKE_NAME = "똥물에 빠짐 (죽음의 맹독)"
LAKE_CAUSE_MIN_DEAD = 2           # 빠진 사람 중 2명 넘게 죽고 붕괴 20초 안이면 원인
LAKE_DIED_AFTER = 3.0             # 맹독이 사라지고 3초 안에 죽으면 「빠진 채 사망」
# 1.0.29: 틱은 최대 생명력의 약 11% (탱 약 6.5%) · 시간 지나도 같음.
#  여러 공대 울라텍 409번 빠짐 중 빠진 채 죽은 286명의 마지막 피해: 죽음의 맹독 57 · 괴저 증기 48 · 근접 46 · 부패한 막 38 …
#  2초 이하로 잠깐 빠졌다 죽은 60명 중 똥물이 마지막 피해인 건 6명 (이미 피 2~19%) → 글에서 「똥물로 사망」(마지막 피해 = 죽음의 맹독)과
#  「빠진 채 다른 피해로 사망」을 나눔 · 원인 판정(여럿이 빠져서 몰살)은 그대로 「빠진 채 사망」 기준 (예전 판정 유지)
LAKE_TICK_PCT = 11
PRE_COLLAPSE_SEC = 10.0           # 붕괴 직전 사망 순서를 자동으로 적는 범위
# 1.0.22: 똥물 몰살은 결과 · 뿌리는 「살무사 딜하느라 1심장 미달」 (사용자 11/25: 넘어가는 시간은 같고, 살무사 딜 때문에 심장 딜이 모자람)
#  · 6일치 실측 2:38~2:52 똥물 5명+: 1심장 미달 8/25 (32%) · 통과 4/37 (11%)
#  · 1심장 전 40초~1심장 끝 살무사 딜 비중: 통과 중앙 0% · 미달 중앙 8.5% · 10% 넘은 6번은 모두 미달 (4번 몰살)
VIPER_DPS_BEFORE_H1 = 40.0        # 1심장 시작 40초 전부터 끝까지
VIPER_DPS_SHARE_ROOT = 5.0        # 살무사 딜이 이만큼(%) 넘으면 「살무사가 심장 딜을 먹음」
YOLK_REPICK_MIN = 0.5            # 같은 순간(내려놓고 바로 다시 잡힘 기록)은 빼기
EGG_BURST_DEATH_SEC = 10.5       # 분출 디버프 10초 안에 죽으면 「분출 뒤 사망」
VIPER_NPC = "-261915-"           # 역병비늘 살무사
VIPER_STING = 1305163            # 석화의 독침 (살무사 주시 · 5초 뒤 그 자리에 착지)
# V5.3.6: 착지 스턴은 따로 1303414 (주시 대상 + 착지 범위 안 사람) · 11/8 신화 9트 실측 주시 → 스턴 5.0~5.1초
VIPER_STUN = 1303414
# V5.3.8: 2페(알방) 큰 알 = 파멸비늘 알 4개 (2:54 부화하는 파멸 시작) · 들면 파멸비늘 껍질 1300312
#   공대 공략: 큰 알은 4:15 안에 들어야 함 · 다른 공대 가마솥 신호(약화) 4:24~4:31
BIG_EGG_SHELL = 1300312
BIG_EGG_HATCH = 1306862
BIG_EGG_COUNT = 4
BIG_EGG_PICK_BY_SEC = 255.0
BIG_EGG_HATCH_TO_DEADLINE = 85.0   # 11/9 월 6트: 부화 시작 2:54.0~2:54.1 → 4:15
# V5.4.0: 안 든 큰 알은 부화 시작 90.8초 뒤(4:24.8) 게걸스러운 파멸비늘로 나온다 (실측 5트 모두 4:24.8)
#         큰 알을 든 채 죽어도 그 자리에서 바로 나온다 · 제대로 넣으면 안 나옴
BIG_EGG_HATCH_TO_SPAWN = 90.8
BIG_EGG_PLAN_GRACE = 2.0   # 1.0.34 공대 계획 들기 + 2초 (4명이 차례로 집는 시간)
# V5.4.11: 큰 알 판정은 공대 NSRT 알림 기준 (4:05 준비 · 4:12 「큰 알 들기!」 · 4:19 「큰 알 마지막 - 5초 뒤 부화」)
#   부화 시작(2:54) 기준 +78초 = 들기 알림 · +85초 = 마지막 알림(이때까지 들면 제때 · 위 DEADLINE) · +90.8초 = 게걸스러운 파멸비늘
BIG_EGG_HATCH_TO_PICK_ALERT = 84.0   # (1.0.19 부터 안 씀 · 들기 시각은 공대 계획)
# V5.4.11: 안 든 큰 알 → 게걸스러운 파멸비늘이 「공포의 포효」(1305775, 2.5초 시전) → 공대 공포
DEVOURING_ROAR = 1305775
ROAR_MIN_HITS = 3
# 개인 임무 파일 (live/personal_duties.json) 은 GOLD 전용 · BLUE 에는 없어서 공용 큰 알 줄만 나온다
PERSONAL_DUTIES_FILE = Path(__file__).resolve().parent / "personal_duties.json"
VIPER_MARK_TO_STUN = (3.5, 7.0)
VIPER_TRIGGER_SEC = 6.0          # 원인 → 살무사 출현 (실측 0.1~5.9초)
VIPER_CLUSTER_SEC = 4.0
# 1.0.24: 살무사보다 뒤에 맞은 파도가 원인으로 잡힘 → 살무사 앞(+0.3초까지) 일을 먼저 · 알 든 채 사망도 적기
#   · 예: 알 든 사람 사망 → 알 깨짐(부패한 막) → 살무사 · 그 뒤에 맞은 파도는 원인 아님
VIPER_PRE_TOL = 0.3
LAKE_DEAD_BEFORE_SHARE = 0.5     # 1.0.24 똥물 전에 공대 절반이 이미 죽었으면 똥물은 뿌리가 아님
RAGE_ROUTINE = (74.0, 87.0)       # 1.0.24 1:14~1:27 막을 수 없는 분노는 매 풀 같은 시각 (킬에서도 첫 실수로 안 씀)
VIPER_DROP_SEC = 1.0             # 파도·충돌이 없을 때: 살무사 1초 안쪽 직전에 알(유독한 껍질)이 사라진 사람 (44트 중 27무리)
# 1.0.18: 알이 깨지면 공대 전체에 「부패한 막」(1301268)이 한 번에 걸린다 (실측 73번 중 68번이 같은 순간 알 든 사람의 유독한 껍질이
#   사라짐 · 가마솥에 넣을 때는 안 걸림) → 0.1~6초 뒤 살무사. 껍질이 안 사라졌는데 걸리면 아무도 안 든 알이 깨진 것.
EGG_MEMBRANE = 1301268
MEMBRANE_MIN_HITS = 5
MEMBRANE_TO_VIPER_SEC = 12.0   # 살무사는 처음 기록(주시 · 공격)이 늦게 찍히기도 함 (실측: 막 4:37 → 첫 기록 4:47)
# 1.0.19 알방 구조 (신화 270트 실측 · 좌표): 동·서 두 갈래 × 북쪽 구역(x≈1610~1640) · 남쪽 구역(x≈1475)
#   큰 알(파멸비늘 알)은 구역마다 1개 = 4개 · 가마솥은 두 구역 사이 (x≈1500~1570)
#   북쪽: 3:00 감시관 「꿈틀거리는 잉태」 → 알 5개가 산란무리 → 7초 뒤 유체 · 나머지 알은 보호막(강화) 깨고 들어 가마솥 (넣을 때마다 유체 1)
#   남쪽: 큰 알 + 보호막 알 2개. 보호막 알을 안 깨고 큰 알을 집으면 그 2개가 0.5~1초 안에 산란무리 → 6~7초 뒤 그 자리 유체
#   큰 알은 들고 최대 19.8초 (127번 · 20초 타이머) · 유체 광폭(산성 배출)은 처음 기록 뒤 30~36초 (137번 · 중앙 35.5초)
BROOD_EGG_NPC = "-268121-"       # 역병비늘 자손 (알방 알 · 보호막 = 강화)
SWARM_NPC = "-263535-"           # 역병비늘 산란무리 (주인 = 알)
EGG_SHIELD = 1299650             # 강화 (알 보호막)
CASCADE_WINDOW_SEC = 10.0         # 1.4.0 붕괴 기록이 없을 때 쓸림(한 명씩 이어 죽음) 창
SOUTH_X = 1550.0                 # 이보다 작으면 남쪽 구역
SOUTH_EGG_AFTER_HATCH = 60.0     # 좌표가 없으면: 부화 시작 60초 뒤에 처음 보인 알 = 남쪽 (북쪽 알은 +5~+37초 · 남쪽은 +80초~)
OOZE_ENRAGE_SEC = 30.0
VIPER_BEFORE_COLLAPSE_SEC = 25.0 # 살무사가 붕괴 25초 안쪽에서 먼저 나오면 붕괴 원인으로 본다
FIRST_MISTAKE_WINDOW_SEC = 20.0  # 첫 실수(막을 수 없는 분노)는 붕괴 20초 안쪽만
POTION_H2_SEC, POTION_H2_LATE_SEC = 286, 290      # 4:46 (+4초 여유)
POTION_H3_REF_SEC = 584                           # 9:44 막심장
POTION_CD_SEC = 300
TANK_SPECS = {66, 73, 104, 250, 268, 581}
# 1.0.30 역병비늘 흉물 「곪은 폭발」 1310763 (1심장 전 흉물 돔 안으로 안 돌아와서 전멸 → 리트하려고 똥물에 빠진 풀)
#  · 흉물이 0:38 · 1:10 · 1:48 · 2:20(1심장 직전)에 시전 → 10미터 밖 사람을 침 (탱은 늘 맞음) · 맞으면 도트
#  · 신화 실측으로 다시 판정: 이 규칙으로 바뀐 풀은 일부뿐 (살무사 · 큰 알 · 송곳니 판정은 그대로)
#  · 이 폭발이 1심장 미달 · 붕괴 · 똥물보다 먼저면 뿌리 (살무사 · 큰 알 · 송곳니가 먼저면 그쪽)
#  · 그 뒤 몇 명이 한꺼번에 똥물에 빠진 건 실수가 아니라 리셋(일부러 빠짐)으로 적음
ABOM_NPC = "-263942-"            # 역병비늘 흉물
PUS_BLAST = 1310763              # 곪은 폭발
PUS_HIT_SEC = 1.5                # 시전 성공 1.5초 안 첫 피해 = 그 폭발에 맞음
PUS_KILL_SEC = 10.0              # 시전 10초 안에 마지막 피해가 곪은 폭발이면 폭발로 사망
PUS_FAIL_HITS = 5                # 탱 빼고 5명 넘게 맞으면 돔 실패
#  · 밖에 있으면 한 방 약 103만 = 딜러 최대 생명력 100~112% (생존기·보호막 있으면 버팀) · 돔 안은 이 폭발 피해 0
PUS_FAIL_DEAD = 2                # 또는 폭발로 2명 넘게 사망
PUS_TO_COLLAPSE_SEC = 25.0       # 폭발 25초 안에 붕괴 · 전멸이면 뿌리
PUS_TO_LAKE_SEC = 40.0           # 폭발 40초 안에 똥물 몰살이면 그 똥물은 결과(리셋)
PUS_BITE_SEC = 10.0              # 1.5.2 곪은 폭발을 맞고 10초 안에 그 사람이 석회화한 시체가 되면 폭발이 뿌리
LAKE_RESET_MIN = 3               # 폭발 뒤 10초 안에 3명 넘게 빠지면 「리셋」
LAKE_RESET_SPAN = 10.0
# 1.0.23 탱 사망 → 붕괴
#  · 붕괴 3~20초 앞에 탱이 죽었고 다른 뿌리(살무사 · 큰 알 · 송곳니 · 똥물)가 없으면 그게 뿌리
#  · 신화 실측: 4:28~4:56 약화된 파멸비늘에 탱이 죽는 풀이 잦음 (한 방 85만 · 2마리 동시면 2초에 170만)
LAKE_RESET_TIGHT = 6.0           # 리셋 무리: 6초 안에 3명 넘게
LAKE_RESET_DEAD_SHARE = 0.6      # 그 무리의 60% 넘게 빠진 채 사망
RESET_ROOT_SEC = 30.0            # 리셋 전 이 안쪽의 실수 · 사망만 리셋 이유로 봄
# 1.0.31 리셋 앞 원인: 살무사 2마리+ (1마리는 보통 딜로 잡음) · 알방 전 사망 2명+ (알방 딜 부족)
RESET_VIPER_MIN = 2
RESET_VIPER_QUICK_SEC = 15.0     # 살무사 나오고 15초 안에 리셋했으면 1마리라도 그게 이유
RESET_VIPER_STALE_SEC = 60.0
RESET_PRE_DEATHS = 2
# 1.6.0 (사용자 12/31) 리셋은 그 전에 원인이 있어서 함 — 초반 리셋 이유는 대부분
#   살무사 2마리+ · 탱이 유체/꼬리에 안 붙어 파도 · 평타가 공대로 · 피해가 세게 들어옴 (+ 누가 먼저 죽음)
#   12/28 6트: 한 사람이 풀 시작부터 최대 생명력 35%(35만 · 평소 99만) → 0:49 유해한 난타 한 방 → 전투부활 → 1:02 파도 → 1:15 리셋
PULL_LOW_HP_SHARE = 0.5          # 풀 시작 20초 안 최대 생명력이 공대 중앙값의 50% 아래
PULL_HP_WINDOW = 20.0
TANKLESS_NONTANK_MIN = 3         # 유체 · 꼬리 평타를 탱(가장 많이 맞은 2명) 말고 10초 안에 3명 이상 → 탱이 안 붙음 (1.7.0: 2명은 킬 판에도 나옴 · 3명은 킬 5판의 5분 안에 0번)
# 1.7.0 부식의 파도 피해는 모두 울라텍 이름이지만 시전은 셋: 울라텍 앞 1319282 · 큰 꼬리 1311807 (0:56 · 1:53) · 꼬리 분신 1298570.
#   12월 신화 74판에서 꼬리 분신 파도는 0:38 · 0:59 · 1:09 · 1:56 · 2:06 · 2:12 · 2:24 · 2:37 · 4:53 · 5:06 에만 나옴 (예외 0) · 유체가 쓴 파도 0
WAVE_CASTS = {1319282: "앞", 1311807: "앞", 1298570: "꼬리"}
WAVE_HIT_SEC = 14.0
RESET_WAVE_MIN = 4               # 부식의 파도 한 번에 4명 넘게
RESET_RAID_HP_LOW = 40.0         # 공대 피 중앙값이 40% 아래로
RESET_ROOT_CODES = {"EGG_VIPER", "VIPER_HEART1_LAKE", "HEART1_LAKE", "LAKE_RESET", "UNCHECKED_RAGE", "COLLAPSE", "UNKNOWN"}
TANK_DEATH_BEFORE = (3.0, 20.0)
TANK_NEXT_BY_SOURCE = (   # 탱이 맞은 것 중 앞에 있는 것으로 조언 (보스 근접은 탱이 원래 맞는 것이라 맨 뒤)
    ("약화된 파멸비늘", "doomscale_tank"),
    ("역병비늘 흉물", "brood_tank"),
    ("역병비늘 유체", "ooze_melee"),
    ("울라텍", "unchecked_rage"),
)
TANK_IGNORE_SPELLS = {1286835}
DOOMSCALE_NAME = "약화된 파멸비늘"
DOOM_FOLLOW_SEC = 25.0       # 1.0.34 탱 다음 이 안에 파멸비늘에 죽은 사람
DOOM_FOLLOW_MIN = 3   # 괴저 증기 (공대 전체 장판 · 탱만의 원인이 아님)
HEALER_SPECS = {65, 105, 256, 257, 264, 270, 1468}

NEXT = {
    "unchecked_rage": "탱 교대·도발 공백 없이 울라텍 근접 대상을 유지하세요 (막을 수 없는 분노 0회).",
    "bite_oversoak": "뱀의 물어뜯기는 빨간원 대상 + 미리 정한 흡수자만 (탱 포함 3명) · 나머지는 빨간원에서 떨어지기 — 흡수한 사람마다 13초 뒤 불안정한 정화가 터져 옆 사람까지 맞힘.",
    "malice": "감시관 악의: 감시관마다 3:03 · 3:06 쯤 한 번씩 · 시전 1.5초 안에 차단 (1번 · 2번 차단자 정하고 서브 1명) · 시전이 끝나면 채널이라 바로 끊기.",
    "anguished_cry": "절규 차단: 파멸비늘마다 징 조(별·다야·엑스·해골)가 주시 잡고 브레스 직후 차단 · 2짤은 심장·파도와 겹치니 원딜 커버 2명.",
    "acid_purge": "유체 찍딜 콜(피 많은 유체 먼저) · 탱이 유체 뭉치기 · 광폭 「산성 배출」 시전엔 배정 CC(혼회·충파).",
    "heart1_dps": "1심장 66% 미달: 작쫄은 기력 보충용이라 광딸 금지, 심장 구간엔 심장 타겟 딜 집중.",
    "doomscale_alive": "약화된 파멸비늘을 심장에 최대한 붙여 파킹(웅덩이 감수)하고 2심장 동안 심장 타겟 광.",
    "calcified_corpse": "뱀의 물어뜯기 만료 전에 흡수 담당이 받으세요 (석회화한 시체 0명).",
    "pull_low_hp": "풀 걸기 전에 전원 최대 생명력 확인 (부활 덜 됨 · 장비 · 버프) · 낮은 사람 있으면 풀 미루기 — 1페 0:49 유해한 난타(꼬리)는 공대 전체를 2초마다 침.",
    "tankless_adds": "꼬리(선혈 방울꼬리) · 유체는 탱이 바로 붙기 · 평타가 공대로 가면 리셋 콜이 나옴.",
    "pus_bite": "물어뜯기 빨간원 대상이 흉물 곪은 폭발 때 돔 밖이면 폭발 + 물어뜯기를 같이 맞아 죽고 석회화한 시체가 터짐 · 곪은 폭발(7:45 무렵)엔 반드시 돔 안 · 대상은 생존기.",
    "egg_ground": "바닥에 알 남기지 않기: 아무도 안 든 알이 깨지면 공대 전체 「부패한 막」 + 살무사 · 알 담당 인원과 순서 확인 · 비는 알은 가까운 사람이 바로 줍기.",
    "big_egg_unpicked": "큰 알 4개 다 집기: 담당 4명이 정한 시각에 집기 · 4:19 마지막 알림 때 남은 알은 가까운 사람이 집기 (안 집은 알은 4:24 게걸스러운 파멸비늘 → 공포의 포효) · 들고 20초 안에 가마솥.",
    "south_shield": "남쪽 구역: 보호막 알 2개를 먼저 깨고 → 큰 알 집기 → 보호막 알과 같이 가마솥에 (보호막 알이 남은 채 큰 알을 집으면 산란무리 → 유체).",
    "south_ooze": "남쪽 구역: 큰 알 집으면 산란무리 → 7초 뒤 유체 · 유체는 30초쯤 광폭이니 바로 찍딜 · 탱이 모아 잡기.",
    "ooze_melee": "유체가 사람을 때리고 있음: 탱이 유체를 모아 잡고 · 유체 찍딜 콜(피 많은 유체 먼저) · 광폭 「산성 배출」엔 배정 CC.",
    "fang_late": "송곳니 줄은 끊기 콜에 다 같이 (2초 안) · 늦었으면 역병의 핏줄 2틱 보고(핏줄이 끝난 뒤) 끊기 — 걸려 있는 동안 끊으면 중첩이 그대로 연장돼 공대 전체가 틱당 100만 넘게 한 번 더 맞음.",
    "doomscale_tank": "탱: 약화된 파멸비늘 2마리는 탱 둘이 하나씩 (한 방 85만 · 혼자 둘이면 2초에 170만) · 잡는 동안 방어 버프·생존기 끊기지 않게 · 탱이 죽으면 파멸비늘이 딜·힐을 한 방에 죽이니 바로 도발.",
    "brood_tank": "탱: 독성 배양 독 줄기는 몸으로 막되 독성 화상 중첩 보고 교대 · 흉물 곪은 폭발 때 생존기 · 힐러는 막는 탱 집중.",
    "tank_death": "탱 생존기 순서와 교대 시점 확인 · 탱이 죽으면 다른 탱이 바로 도발.",
    "pus_dome": "1심장 직전 2:20 흉물 「곪은 폭발」 전에 전원 흉물 곁 10미터 안(돔)으로 복귀 · 밖에 있으면 한 방에 최대 생명력만큼(약 100만) 맞아 거의 즉사 · 돌아올 길 미리 비우기.",
    "venom_lake": "알방으로 갈 때 단상 끝에서 뛰어내리지 말고 정해진 길로 건너기 · 똥물(죽음의 맹독)에 빠지면 바로 나오기 (1초에 생명력 약 11% · 잠깐은 버티지만 오래 있거나 피 낮으면 쓰러짐).",
    "egg_died": "알 든 사람이 죽으면 그 자리에서 알이 깨져 공대 전체 부패한 막 + 살무사 · 알 운반자 힐·생존기 우선.",
    "egg_viper": "꼬리 내려찍기 소킹(2:14 무렵)까지 들고 파도 피하기가 최우선 (꼬리 파도 방향 미리 · 2:00 앞뒤 파도 · 이동기 아끼기) · 알끼리 3미터 · 살무사 주시 대상은 공대에서 떨어지고 나머지는 착지 자리 피하기 (석화의 독침 스턴).",
}
EGG_VIPER_KIND = "알 운반 → 살무사"


def short(name) -> str:
    return str(name or "").split("-")[0]


def mmss(sec) -> str:
    if sec is None:
        return "-"
    sec = max(0.0, float(sec))
    return f"{int(sec // 60)}:{int(sec % 60):02d}"


def read_json(path) -> dict:
    import json
    try:
        x = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        return x if isinstance(x, dict) else {}
    except Exception:
        return {}


def _dmg_bucket(raw: bytes, start, out: dict) -> None:
    """1.0.22: 플레이어(소환수 포함) → 적 피해를 초 단위로 더함 · 살무사는 따로."""
    try:
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        head, _, payload = line.partition("  ")
        f = payload.split(",")
        if not (f[1].startswith("Player-") or f[1].startswith("Pet-")) or f[5].startswith(("Player-", "Pet-")):
            return
        amt = float(f[-11] if f[-1].strip() in ("ST", "AOE") else f[-10])
        s = _ts_sec(head, start)
        if s is None or amt <= 0:
            return
    except (IndexError, ValueError):
        return
    k = int(s)
    out["dmgAll"][k] = out["dmgAll"].get(k, 0.0) + amt
    if VIPER_NPC in f[5]:
        out["dmgViper"][k] = out["dmgViper"].get(k, 0.0) + amt


def viper_dmg_share(raw: dict, a: float, b: float) -> float | None:
    """1.0.22: a~b 초 동안 공대 딜 중 살무사에 들어간 비중(%)."""
    def tot(d):
        return sum(float(v) for k, v in (d or {}).items() if a <= int(k) <= b)
    allv = tot((raw or {}).get("dmgAll"))
    if allv <= 0:
        return None
    return round(tot((raw or {}).get("dmgViper")) / allv * 100.0, 1)


def _ts_sec(ts: str, start):
    from datetime import datetime
    try:
        d, t = ts.split()[:2]
        mo, dd, yy = d.split("/")
        hh, mi, ss = t.split(":")
        sec, frac = (ss.split(".") + ["0"])[:2]
        dt = datetime(int(yy), int(mo), int(dd), int(hh), int(mi), int(sec), int(frac.ljust(6, "0")[:6]))
        return (dt - start).total_seconds()
    except Exception:
        return None


def _brood_line(b: dict, f: list, ev: str, s: float) -> None:
    """1.0.19 알방 알(보호막) · 산란무리 · 유체: 처음 본 시각 · 보호막 깨짐 · 주인 알 · 좌표 · 죽음."""
    for col in (1, 5):
        g = f[col]
        if BROOD_EGG_NPC in g:
            b["eggs"].setdefault(g[-10:], {"first": round(s, 3), "shieldOff": None, "x": None, "y": None})
        elif SWARM_NPC in g:
            b["swarm"].setdefault(g[-10:], {"first": round(s, 3), "owner": None, "x": None, "y": None})
        elif RAWLING_NPC in g:
            b["ooze"].setdefault(g[-10:], {"first": round(s, 3), "died": None})
    dst = f[5]
    if ev == "UNIT_DIED" and RAWLING_NPC in dst:
        b["ooze"][dst[-10:]]["died"] = round(s, 3)
    elif ev == "SPELL_AURA_REMOVED" and len(f) > 9 and f[9] == str(EGG_SHIELD) and BROOD_EGG_NPC in dst:
        b["eggs"][dst[-10:]]["shieldOff"] = round(s, 3)
    elif ev in ("SPELL_DAMAGE", "SPELL_PERIODIC_DAMAGE", "RANGE_DAMAGE") and len(f) > 27 and (BROOD_EGG_NPC in dst or SWARM_NPC in dst):
        e = (b["eggs"] if BROOD_EGG_NPC in dst else b["swarm"])[dst[-10:]]
        if e["x"] is None:
            try:
                e["x"], e["y"] = round(float(f[26]), 1), round(float(f[27]), 1)
            except ValueError:
                pass
        if SWARM_NPC in dst and e.get("owner") is None and BROOD_EGG_NPC in f[13]:
            e["owner"] = f[13][-10:]


def scan_raw(raw_path, start_ts: str) -> dict:
    """울라텍 HP 와 고통스러운 절규(시전 시작/완료/차단자), 소환수 주인만 읽는다."""
    out = {"hp": [], "cry": [], "petOwner": {}, "doomSeen": {}, "doomDied": {}, "weakness": [], "acid": [], "vein": [], "prey": [], "available": False,
           "coilCasts": [], "coilSoak": [], "fang": [], "eggBurst": [], "potions": [],
           "shell": [], "yolk": [], "lake": [], "veinFresh": [], "veinTick": [], "dmgAll": {}, "dmgViper": {}, "waveHits": [], "viperSeen": {}, "viperSting": [], "viperStun": [], "rage": [],
           "bigEgg": [], "bigEggHatch": [], "roar": [], "membrane": [],
           "brood": {"eggs": {}, "swarm": {}, "ooze": {}}, "pus": [], "frontWave": [], "biteSoak": [],
           "malice": [], "veinHp": []}
    p = Path(raw_path) if raw_path else None
    if p is None or not p.is_file():
        for name in ("raw.log.gz", "raw.log"):
            if p is not None and (p.parent / name).is_file():
                p = p.parent / name
                break
        else:
            return out
    from datetime import datetime
    try:
        d, t = start_ts.split()[:2]
        mo, dd, yy = d.split("/")
        hh, mi, ss = t.split(":")
        sec, frac = (ss.split(".") + ["0"])[:2]
        start = datetime(int(yy), int(mo), int(dd), int(hh), int(mi), int(sec), int(frac.ljust(6, "0")[:6]))
    except Exception:
        return out
    cry_tok = f",{CRY},".encode()
    weak_tok = f",{WEAKNESS},".encode()
    acid_tok = f",{ACID},".encode()
    vein_tok = f",{VEIN_SPELL},".encode()
    prey_tok = f",{PREY_SPELL},".encode()
    doom_tok = DOOMSCALE_NPC.encode()
    coil_tok, soak_tok = f",{COIL_CAST},".encode(), f",{COIL_SOAK},".encode()
    fang_tok, egg_tok = f",{FANG},".encode(), f",{EGG_BURST},".encode()
    pot_toks = (POTION_WORD.encode(),) + tuple(f",{x},".encode() for x in POTION_IDS)
    shell_tok, wave_tok = f",{SHELL},".encode(), f",{WAVE_SPELL},".encode()
    yolk_tok = f",{YOLK},".encode()
    lake_tok = f",{VENOM_LAKE},".encode()
    vtick_tok = f",{VEIN_TICK},".encode()
    viper_tok, sting_tok, rage_tok = VIPER_NPC.encode(), f",{VIPER_STING},".encode(), f",{UNCHECKED_RAGE},".encode()
    big_tok, hatch_tok = f",{BIG_EGG_SHELL},".encode(), f",{BIG_EGG_HATCH},".encode()
    roar_tok = f",{DEVOURING_ROAR},".encode()
    memb_tok = f",{EGG_MEMBRANE},".encode()
    brood_toks = (BROOD_EGG_NPC.encode(), SWARM_NPC.encode(), RAWLING_NPC.encode())
    pus_tok = f",{PUS_BLAST},".encode()
    front_tok, bsoak_tok = f",{FRONT_WAVE},".encode(), f",{BITE_SOAK},".encode()
    malice_tok = f",{MALICE},".encode()
    opener = gzip.open if str(p).endswith(".gz") else open
    last_hp = -1.0
    with opener(p, "rb") as fh:
        for raw in fh:
            is_boss = BOSS_NPC.encode() in raw
            is_cry = cry_tok in raw
            is_pet = b"SPELL_CAST_SUCCESS,Pet-" in raw or b"SPELL_SUMMON,Player-" in raw
            is_doom = doom_tok in raw
            is_weak = weak_tok in raw
            is_acid = acid_tok in raw and (b"SPELL_CAST_START" in raw or b"SPELL_CAST_SUCCESS" in raw
                                           or (b"SPELL_DAMAGE" in raw and RAWLING_NPC.encode() in raw))
            is_vein = vein_tok in raw and b"SPELL_AURA_APPLIED" in raw
            is_prey = prey_tok in raw and b"SPELL_CAST_START" in raw
            is_plan = (coil_tok in raw or soak_tok in raw or fang_tok in raw or egg_tok in raw
                       or (vtick_tok in raw and b"SPELL_DAMAGE," in raw[:60])
                       or (any(t in raw for t in pot_toks) and b"SPELL_AURA_" in raw))
            is_egg2 = (shell_tok in raw and b"SPELL_AURA_" in raw) or (yolk_tok in raw and b"SPELL_AURA_" in raw) or (lake_tok in raw and b"SPELL_AURA_" in raw) or (wave_tok in raw and b",Player-" in raw) \
                or viper_tok in raw or (sting_tok in raw and b"SPELL_AURA_APPLIED" in raw) \
                or (rage_tok in raw and b"SPELL_CAST_SUCCESS" in raw) \
                or (big_tok in raw and b"SPELL_AURA_" in raw) or (hatch_tok in raw and b"SPELL_CAST_START" in raw) \
                or (roar_tok in raw and (b"SPELL_CAST_SUCCESS" in raw or b"SPELL_AURA_APPLIED" in raw)) \
                or (memb_tok in raw and b"SPELL_AURA_APPLIED" in raw)
            is_brood = any(t in raw for t in brood_toks)
            is_pus = pus_tok in raw and (b"SPELL_CAST_SUCCESS," in raw[:60] or b"SPELL_DAMAGE," in raw[:60] or b"SPELL_MISSED," in raw[:60])
            if b"_DAMAGE," in raw[:90] and (b",Player-" in raw[:120] or b",Pet-" in raw[:120]):
                _dmg_bucket(raw, start, out)   # 1.0.22 공대가 무엇을 쳤나 (초 단위 합)
            is_x = ((front_tok in raw and b"SPELL_CAST_SUCCESS" in raw)
                    or (bsoak_tok in raw and b"SPELL_AURA_APPLIED" in raw and b",Player-" in raw)
                    or (malice_tok in raw and (b"SPELL_CAST_" in raw[:60] or b"SPELL_INTERRUPT" in raw[:60]
                                               or b"SPELL_AURA_REMOVED" in raw[:60])))
            if not (is_boss or is_cry or is_pet or is_doom or is_weak or is_acid or is_vein or is_prey or is_plan or is_egg2 or is_brood or is_pus or is_x):
                continue
            line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
            head, _, payload = line.partition("  ")
            try:
                f = next(csv.reader([payload]))
            except Exception:
                continue
            ev = f[0] if f else ""
            s = _ts_sec(head, start)
            if s is None:
                continue
            if is_plan and len(f) > 10:
                sid = f[9]
                if sid == str(COIL_CAST) and ev == "SPELL_CAST_SUCCESS":
                    out["coilCasts"].append(round(s, 3))
                elif sid == str(COIL_SOAK) and ev in ("SPELL_AURA_APPLIED", "SPELL_AURA_REFRESH", "SPELL_AURA_REMOVED"):
                    out["coilSoak"].append({"sec": round(s, 3), "event": ev, "target": short(f[6])})
                elif sid == str(FANG) and ev in ("SPELL_AURA_APPLIED", "SPELL_AURA_REMOVED"):
                    out["fang"].append({"sec": round(s, 3), "event": ev, "target": short(f[6])})
                elif sid == str(VEIN_TICK) and ev == "SPELL_DAMAGE" and f[5].startswith("Player-"):
                    try:   # 1.0.23 역병의 핏줄 틱 (방어 전 피해)
                        out["veinTick"].append((round(s, 3), int(float(f[-10]))))
                    except (TypeError, ValueError, IndexError):
                        pass
                    try:   # 1.5.0 틱 맞은 뒤 그 사람 HP% (고급 전투 기록 · 정보 유닛 = 맞은 사람)
                        if len(f) > 15 and f[12] == f[5] and int(f[15]) > 0:
                            out["veinHp"].append((round(s, 3), round(100.0 * int(f[14]) / int(f[15]), 1)))
                    except (TypeError, ValueError, IndexError):
                        pass
                elif sid == str(EGG_BURST):
                    row = {"sec": round(s, 3), "event": ev, "source": short(f[2]), "target": short(f[6])}
                    if ev in ("SPELL_DAMAGE", "SPELL_PERIODIC_DAMAGE"):
                        try:
                            row["amount"] = int(float(f[-10]))      # 방어 전 피해 (1.0.21)
                        except (TypeError, ValueError, IndexError):
                            pass
                    out["eggBurst"].append(row)
                elif ((POTION_WORD in f[10] or f[9] in POTION_ID_STRS) and ev in ("SPELL_AURA_APPLIED", "SPELL_AURA_REMOVED")
                      and f[1].startswith("Player-") and f[1] == f[5]):
                    out["potions"].append({"sec": round(s, 3), "event": ev, "player": short(f[2]), "name": f[10]})
            if is_egg2 and len(f) > 6:
                # V2.0 알 운반 → 살무사
                for g in (f[1], f[5]):
                    if VIPER_NPC in g:
                        out["viperSeen"].setdefault(g, round(s, 3))
                sid = f[9] if len(f) > 9 else ""
                if sid == str(SHELL) and ev in ("SPELL_AURA_APPLIED", "SPELL_AURA_REMOVED") and f[5].startswith("Player-"):
                    out["shell"].append({"sec": round(s, 3), "event": ev, "target": short(f[6])})
                elif sid == str(YOLK) and ev in ("SPELL_AURA_APPLIED", "SPELL_AURA_REMOVED") and f[5].startswith("Player-"):
                    out["yolk"].append({"sec": round(s, 3), "event": ev, "target": short(f[6])})
                elif sid == str(VENOM_LAKE) and ev in ("SPELL_AURA_APPLIED", "SPELL_AURA_REMOVED") and f[5].startswith("Player-"):
                    out["lake"].append({"sec": round(s, 3), "event": ev, "target": short(f[6])})
                elif sid == str(WAVE_SPELL) and ev.startswith("SPELL") and f[5].startswith("Player-"):
                    out["waveHits"].append({"sec": round(s, 3), "target": short(f[6])})
                elif sid == str(VIPER_STING) and ev == "SPELL_AURA_APPLIED" and f[5].startswith("Player-"):
                    out["viperSting"].append({"sec": round(s, 3), "target": short(f[6])})
                elif sid == str(VIPER_STUN) and ev == "SPELL_AURA_APPLIED" and f[5].startswith("Player-"):
                    out["viperStun"].append({"sec": round(s, 3), "target": short(f[6])})
                elif sid == str(BIG_EGG_SHELL) and ev in ("SPELL_AURA_APPLIED", "SPELL_AURA_REMOVED") and f[5].startswith("Player-"):
                    out["bigEgg"].append({"sec": round(s, 3), "event": ev, "target": short(f[6])})
                elif sid == str(BIG_EGG_HATCH) and ev == "SPELL_CAST_START":
                    if not out["bigEggHatch"] or s - out["bigEggHatch"][-1] > 5:
                        out["bigEggHatch"].append(round(s, 3))
                elif sid == str(DEVOURING_ROAR) and ev == "SPELL_CAST_SUCCESS":
                    out["roar"].append({"sec": round(s, 3), "hits": 0})
                elif sid == str(DEVOURING_ROAR) and ev == "SPELL_AURA_APPLIED" and f[5].startswith("Player-"):
                    if out["roar"] and s - out["roar"][-1]["sec"] <= 1.5:
                        out["roar"][-1]["hits"] += 1
                    else:
                        out["roar"].append({"sec": round(s, 3), "hits": 1})
                elif sid == str(EGG_MEMBRANE) and ev == "SPELL_AURA_APPLIED" and f[5].startswith("Player-"):
                    if out["membrane"] and s - out["membrane"][-1]["sec"] <= 0.3:
                        out["membrane"][-1]["hits"] += 1
                    else:
                        out["membrane"].append({"sec": round(s, 3), "hits": 1})
                elif sid == str(UNCHECKED_RAGE) and ev == "SPELL_CAST_SUCCESS":
                    if not out["rage"] or s - out["rage"][-1] > 1.0:
                        out["rage"].append(round(s, 3))
            if is_brood and len(f) > 6:
                _brood_line(out["brood"], f, ev, s)
            if is_x and len(f) > 9:
                if f[9] == str(FRONT_WAVE) and ev == "SPELL_CAST_SUCCESS":
                    try:
                        xy = (round(float(f[26]), 1), round(float(f[27]), 1))
                    except (ValueError, IndexError):
                        xy = (None, None)
                    out["frontWave"].append({"sec": round(s, 3), "x": xy[0], "y": xy[1]})
                elif f[9] == str(BITE_SOAK) and ev == "SPELL_AURA_APPLIED" and f[5].startswith("Player-"):
                    out["biteSoak"].append({"sec": round(s, 3), "target": short(f[6])})
                elif f[9] == str(MALICE) and ev in ("SPELL_CAST_START", "SPELL_CAST_SUCCESS", "SPELL_AURA_REMOVED"):
                    out["malice"].append({"sec": round(s, 3), "event": ev, "src": f[1]})
            if is_x and len(f) > 12 and ev == "SPELL_INTERRUPT" and f[12] == str(MALICE):
                out["malice"].append({"sec": round(s, 3), "event": ev, "src": f[5], "by": short(f[2])})
            if is_pus and len(f) > 9 and f[9] == str(PUS_BLAST):
                if ev == "SPELL_CAST_SUCCESS":
                    if not out["pus"] or s - out["pus"][-1]["sec"] > 3.0:
                        out["pus"].append({"sec": round(s, 3), "hits": []})
                elif ev in ("SPELL_DAMAGE", "SPELL_MISSED") and f[5].startswith("Player-") and out["pus"] \
                        and s - out["pus"][-1]["sec"] <= PUS_HIT_SEC:
                    n = short(f[6])
                    if n not in out["pus"][-1]["hits"]:
                        out["pus"][-1]["hits"].append(n)
            if is_pet and len(f) > 13:
                if ev == "SPELL_CAST_SUCCESS" and f[1].startswith("Pet-") and f[13].startswith("Player-"):
                    out["petOwner"].setdefault(f[1], f[13])
                elif ev == "SPELL_SUMMON" and f[1].startswith("Player-"):
                    out["petOwner"].setdefault(f[5], f[1])
            if is_doom and len(f) > 6:
                for g in (f[1], f[5]):
                    if DOOMSCALE_NPC in g:
                        out["doomSeen"].setdefault(g, round(s, 3))
                if ev == "UNIT_DIED" and DOOMSCALE_NPC in f[5]:
                    out["doomDied"].setdefault(f[5], round(s, 3))
            if is_acid and len(f) > 9 and f[9] == str(ACID) and ev in ("SPELL_CAST_START", "SPELL_CAST_SUCCESS") \
                    and SHRIEKER_NPC not in f[1]:
                out["acid"].append({"sec": round(s, 3), "kind": "start" if ev == "SPELL_CAST_START" else "done", "src": f[1][-10:],
                                    "rawling": RAWLING_NPC in f[1]})
            elif is_acid and len(f) > 9 and f[9] == str(ACID) and ev == "SPELL_DAMAGE" \
                    and RAWLING_NPC in f[1] and f[5].startswith("Player-"):
                hits = out.setdefault("acidHit", [])
                if not hits or s - hits[-1]["last"] > ACID_HIT_GAP:
                    hits.append({"sec": round(s, 3), "last": s, "src": f[1][-10:], "n": 0})
                hits[-1]["last"] = s
                hits[-1]["n"] += 1
            if is_vein and ev == "SPELL_AURA_APPLIED" and len(f) > 9 and f[9] == str(VEIN_SPELL):
                if not out["veinFresh"] or s - out["veinFresh"][-1] > 0.5:   # 1.0.23 새 핏줄 (중첩 아님)
                    out["veinFresh"].append(round(s, 3))
                if not out["vein"] or s - out["vein"][-1] > 20:
                    out["vein"].append(round(s, 3))
            if is_prey and ev == "SPELL_CAST_START" and len(f) > 9 and f[9] == str(PREY_SPELL):
                if not out["prey"] or s - out["prey"][-1] > 20:
                    out["prey"].append(round(s, 3))
            if is_weak and ev == "SPELL_AURA_APPLIED" and len(f) > 9 and f[9] == str(WEAKNESS):
                out["weakness"].append({"sec": round(s, 3), "target": short(f[6])})
            if is_cry and len(f) > 9:
                if ev == "SPELL_CAST_START" and f[9] == str(CRY):
                    out["cry"].append({"sec": round(s, 3), "kind": "start", "add": f[1][-10:], "mark": marker_of(f[4])})
                elif ev == "SPELL_CAST_SUCCESS" and f[9] == str(CRY):
                    out["cry"].append({"sec": round(s, 3), "kind": "done", "add": f[1][-10:], "mark": marker_of(f[4])})
                elif ev == "SPELL_INTERRUPT" and len(f) > 12 and f[12] == str(CRY):
                    out["cry"].append({"sec": round(s, 3), "kind": "kick", "add": f[5][-10:], "mark": marker_of(f[8]),
                                       "by": short(f[2]), "byGuid": f[1]})
                continue
            if is_boss and s - last_hp >= 0.5 and len(f) > 15:
                base = 9 if ev.startswith("SWING_DAMAGE") else 12 if ev.startswith(("SPELL_DAMAGE", "SPELL_PERIODIC_DAMAGE", "RANGE_DAMAGE")) else None
                if base is not None and len(f) > base + 3 and BOSS_NPC in f[base]:
                    try:
                        cur, mx = float(f[base + 2]), float(f[base + 3])
                    except ValueError:
                        continue
                    if mx > 0:
                        out["hp"].append((round(s, 3), round(cur * 100.0 / mx, 2)))
                        last_hp = s
    out["available"] = True
    out["path"], out["startTs"] = str(p), start_ts   # 1.6.0 리셋 전 신호를 다시 읽을 때 씀
    return out


def reset_probe(raw_path, start_ts: str, until_sec: float) -> dict:
    """1.6.0 리셋 전 신호 — 풀 시작 최대 생명력 · 사망(같은 사람 반복 포함) · 유체/꼬리 평타 대상 · 파도 인원 · 공대 피."""
    out = {"pullMaxHp": {}, "deaths": [], "melee": {}, "meleeCount": {}, "waves": {}, "waveCasts": [], "raidHp": {}, "available": False}
    p = Path(raw_path) if raw_path else None
    if p is None or not p.is_file():
        return out
    from datetime import datetime
    try:
        d, t = start_ts.split()[:2]
        mo, dd, yy = d.split("/")
        hh, mi, ss = t.split(":")
        sec, frac = (ss.split(".") + ["0"])[:2]
        start = datetime(int(yy), int(mo), int(dd), int(hh), int(mi), int(sec), int(frac.ljust(6, "0")[:6]))
    except Exception:
        return out
    opener = gzip.open if str(p).endswith(".gz") else open
    hp, last = {}, {}
    with opener(p, "rb") as fh:
        for raw in fh:
            head = raw[:110]
            dmg = b"_DAMAGE," in head and b",Player-" in raw[:200]
            died = b"UNIT_DIED," in head
            wcast = b"SPELL_CAST_SUCCESS," in head and any(f",{i},".encode() in raw[:400] for i in WAVE_CASTS)
            if not (dmg or died or wcast):
                continue
            line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
            ts, _, payload = line.partition("  ")
            s = _ts_sec(ts, start)
            if s is None:
                continue
            if s > until_sec:
                break
            f = payload.split(",")
            if wcast:
                if len(f) > 9 and f[9].isdigit() and int(f[9]) in WAVE_CASTS:
                    out["waveCasts"].append((round(s, 1), WAVE_CASTS[int(f[9])]))
                continue
            if len(f) < 7 or not f[5].startswith("Player-"):
                continue
            who = short(f[6].strip('"'))
            if died:
                if f[-1].strip() == "1":
                    continue   # 1.7.0 죽은 척하기는 사망이 아님
                out["deaths"].append((round(s, 2), who, last.get(who, "")))
                continue
            if not f[1].startswith(("Player-", "Pet-")):
                last[who] = "근접" if f[0] == "SWING_DAMAGE" else (f[10].strip('"') if len(f) > 10 else "")
            if f[0] == "SWING_DAMAGE" and (RAWLING_NPC in f[1] or TAIL_NPC in f[1]):
                out["melee"].setdefault(int(s // 10) * 10, set()).add(who)
                out["meleeCount"][who] = out["meleeCount"].get(who, 0) + 1
            if f[0] == "SPELL_DAMAGE" and len(f) > 10 and f[10].strip('"') == "부식의 파도":
                out["waves"].setdefault(int(round(s)), set()).add(who)
            if len(f) > 16 and f[12] == f[5]:
                try:
                    cur, mx = int(f[14]), int(f[15])
                except ValueError:
                    continue
                if mx <= 0:
                    continue
                if s <= PULL_HP_WINDOW:
                    out["pullMaxHp"].setdefault(who, mx)
                hp.setdefault(int(s), {})[who] = 100.0 * cur / mx
    import statistics as _st
    out["raidHp"] = {k: _st.median(v.values()) for k, v in hp.items() if len(v) >= 8}
    out["available"] = True
    return out


def wave_origin(casts, sec) -> str:
    """1.7.0 파도에 맞은 시각 → 어느 파도였나 「2:12 꼬리 파도」. 앞 · 꼬리가 겹치면 둘 다 적음 · 못 찾으면 빈칸."""
    near = [(t, k) for t, k in casts or [] if 0.5 <= float(sec) - t <= WAVE_HIT_SEC]
    if not near:
        return ""
    kinds = {k for _t, k in near}
    if len(kinds) > 1:
        return f"{mmss(min(t for t, _k in near))} 앞 파도나 {mmss(max(t for t, k in near if k == '꼬리'))} 꼬리 파도"
    ts = []
    for t, _k in sorted(near):
        if not ts or t - ts[-1] > 2.0:
            ts.append(t)
    return "·".join(mmss(t) for t in ts[-2:]) + f" {near[0][1]} 파도"


def ref_hp_at(sec):
    """다른 공대 같은 시각 전멸 HP 중앙값 (가장 가까운 앞 구간)."""
    if sec is None:
        return None
    best = None
    for t, v in REF_WIPE_HP:
        if float(sec) >= t:
            best = v
    return best


def marker_of(flags) -> str | None:
    try:
        v = int(str(flags), 16) & 0xFF
    except (TypeError, ValueError):
        return None
    return MARKERS.get(v)


def stage_at(sec, hearts, p3_sec=None) -> str:
    """공략 단계 이름: 1페 → 1심장 → 2페(알방) → 2심장 → 인터미션·3페 → 3심장."""
    if sec is None:
        return "-"
    sec = float(sec)
    for h in hearts:
        if h.get("startSec") is not None and h.get("endSec") is not None and float(h["startSec"]) <= sec <= float(h["endSec"]):
            return f"{h.get('index')}심장"
    ends = [float(h["endSec"]) for h in hearts if h.get("endSec") is not None]
    done = sum(1 for e in ends if e < sec)
    if done == 2 and p3_sec is not None:
        return "사이페" if sec < float(p3_sec) else "3페"
    return {0: "1페", 1: "2페(알방)", 2: "사이페·3페"}.get(done, "막페")


def _last_spell(d: dict):
    lh = d.get("lastHit") or {}
    try:
        sid = int(lh.get("canonicalSpellID") or lh.get("spellID") or 0)
    except (TypeError, ValueError):
        sid = 0
    return sid, str(lh.get("canonicalMechanic") or lh.get("spellName") or "")


def ulatek_stages(duration, hearts, p3_sec=None, kill=False, mythic=False) -> list[dict]:
    """공략 단계 (Viserio): ① 1페(알·꼬리·똬리 → 1심장) ② 2페(양쪽·송곳니·알 → 2심장) ③ 사이페(똬리 4쌍) ④ 3페(물어뜯기·포위 → 3심장)."""
    d = float(duration or 0)
    ends = {h.get("index"): h.get("endSec") for h in hearts if h.get("endSec") is not None}
    b1 = ends.get(1)
    b2 = ends.get(2)
    b3 = float(p3_sec) if p3_sec is not None and b2 is not None else None
    bounds = [("1페", 0.0, b1), ("2페", b1, b2)]
    # 신화는 사이페(똬리)·3페를 늘 따로 보여 준다 (3페 시작을 못 찾았으면 3페는 아직).
    bounds += [("사이페", b2, b3), ("3페", b3, None)] if (p3_sec is not None or mythic) else [("사이페·3페", b2, None)]
    out = []
    for name, start, end in bounds:
        if start is None or (not kill and d < float(start)):
            status = "todo"
        elif kill or (end is not None and d > float(end) + 0.5):
            status = "done"
        else:
            status = "fail"
        out.append({"name": name, "start": start, "end": end if status == "done" else (d if status == "fail" else None),
                    "status": status})
    return out


def death_windows(deaths, hearts, raw, mythic, cutoff=None) -> dict:
    """공략에서 가장 많이 죽는 구간별 사망 (붕괴가 시작된 뒤 3초까지만 센다)."""
    raw = raw or {}
    h2 = next((h for h in hearts if h.get("index") == 2), None)
    vein0 = (raw.get("vein") or [None])[0] or (VEIN_REF_SEC if mythic else None)
    preys = raw.get("prey") or []
    prey2 = preys[1] if len(preys) >= 2 else (PREY2_REF_SEC if mythic else None)
    coil_from = (float(h2["endSec"]) + 10) if h2 and h2.get("endSec") is not None else None
    coil_to = MYTHIC_P3_SEC if mythic else (coil_from + 40 if coil_from is not None else None)
    out = {k: [] for k in DEATH_WINDOWS}
    for d in deaths:
        sec = float(d.get("sec") or 0)
        if cutoff is not None and sec > float(cutoff) + 3:
            continue
        sid, sname = _last_spell(d)
        who = (short(d.get("name")), sec)
        guide = next((k for k, ids in GUIDE_SPELLS.items()
                      if sid in ids or any(n in sname for n in GUIDE_NAMES[k])), None)
        if guide is not None:
            out[guide].append(who)
        elif sid == WAVE_SPELL or "부식의 파도" in sname:
            out["wave"].append(who)
        elif sid == VEIN_SPELL or "핏줄" in sname or (vein0 is not None and vein0 - 2 <= sec <= vein0 + 20):
            out["vein"].append(who)
        elif coil_from is not None and coil_to is not None and coil_from <= sec <= coil_to:
            out["coils"].append(who)
        elif prey2 is not None and prey2 - 3 <= sec <= prey2 + 8:
            out["prey2"].append(who)
    return out


def _window_at(sec, dwin) -> str | None:
    """붕괴 시각이 어느 구간 사망 무리와 겹치나 (그 구간 마지막 사망 ±6초)."""
    if sec is None:
        return None
    for k in ("egg", "brood", "purge", "vein", "coils", "prey2"):
        if any(abs(float(sec) - t) <= 6 for _n, t in dwin.get(k) or []):
            return k
    return None


def _miss_txt(m: dict) -> str:
    return mmss(m.get("sec")) + (" %s짤" % m["nth"] if m.get("nth") else "")


def cry_review(raw: dict, guid_names: dict | None = None) -> dict:
    """절규를 누가 몇 초 만에 끊었는지, 완료(놓침)는 몇 번인지."""
    owners = (raw or {}).get("petOwner") or {}
    names = guid_names or {}
    starts = {}
    nth = Counter()
    kicks, misses = [], []
    for e in sorted((raw or {}).get("cry") or [], key=lambda x: x["sec"]):
        if e["kind"] == "start":
            starts[e["add"]] = e["sec"]
            nth[e["add"]] += 1
            continue
        e = dict(e, nth=nth.get(e["add"]) or None)
        if e["kind"] == "kick":
            by = names.get(owners.get(e.get("byGuid")), e["by"]) if e.get("byGuid") in owners else e["by"]
            st = starts.pop(e["add"], None)
            kicks.append({"sec": e["sec"], "by": by, "mark": e.get("mark"), "nth": e.get("nth"),
                          "delay": round(e["sec"] - st, 1) if st is not None else None, "startSec": st})
        elif e["kind"] == "done":
            st = starts.pop(e["add"], None)
            misses.append({"sec": e["sec"], "mark": e.get("mark"), "nth": e.get("nth"), "castSec": round(e["sec"] - st, 1) if st is not None else None,
                           "startSec": st})
    who = Counter(k["by"] for k in kicks)
    groups = []
    marks = [m for m in GUIDE_GROUPS if any(x.get("mark") == m for x in kicks + misses)]
    marks += sorted({x.get("mark") or "징없음" for x in kicks + misses} - set(marks))
    for m in marks:
        ks = [k for k in kicks if (k.get("mark") or "징없음") == m]
        ms = [x for x in misses if (x.get("mark") or "징없음") == m]
        c = Counter(k["by"] for k in ks)
        groups.append(f"{m} " + (" ".join(f"{k}{v}" for k, v in c.most_common(3)) or "-") + (f" ❌{len(ms)}" if ms else ""))
    miss_nth = Counter(f"{m['nth']}짤" for m in misses if m.get("nth"))
    late = [k for k in kicks if LATE_CRY_SEC is not None and k.get("delay") is not None and k["delay"] >= LATE_CRY_SEC]
    late_txt = (f"늦은 차단({LATE_CRY_SEC:g}초+) {len(late)}번 (" + ", ".join(f"{k['by']} {mmss(k['sec'])} {k['delay']:.1f}초" for k in late[:3])
                + (" …" if len(late) > 3 else "") + ") · 다른 공대 킬 최대 2.2초 [표시만]") if late else None
    cast_secs = sorted(m["castSec"] for m in misses if m.get("castSec") is not None)
    # 1.4.0 「2심장 절규를 몇 번째로 끊었나」: 거의 동시에 시작한 절규(6초 안)를 한 라운드로 묶고
    #   라운드 안 · 전체 차단 순서를 매김 (파멸비늘 4마리가 약 16초마다 · 신화 킬 실측)
    all_starts = sorted(float(e["sec"]) for e in ((raw or {}).get("cry") or []) if e.get("kind") == "start")
    round_starts = [c[0] for c in _clusters(all_starts, 6.0)]
    def _round_of(st):
        if st is None:
            return None
        idx = None
        for i, r0 in enumerate(round_starts, 1):
            if float(st) >= r0 - 0.01:
                idx = i
        return idx
    ordered = sorted([dict(k, ok=True) for k in kicks] + [dict(m, ok=False) for m in misses], key=lambda x: x["sec"])
    pos_in = Counter()
    for n, x in enumerate(ordered, 1):
        x["order"] = n
        x["round"] = _round_of(x.get("startSec"))
        pos_in[x["round"]] += 1
        x["posInRound"] = pos_in[x["round"]]
    rounds = []
    for r in sorted({x["round"] for x in ordered if x.get("round")}):
        xs = [x for x in ordered if x.get("round") == r]
        rounds.append(f"{r}라운드 {mmss(round_starts[r - 1])} " + " → ".join(
            (x["by"] if x["ok"] else "❌놓침") for x in xs))
    order_line = " · ".join(rounds) if rounds else None
    # 1.4.0 쫄(징)마다 1 · 2 · 3짤을 누가 끊었는지 한 줄씩 — 차단 조가 쫄(징)별이라 이쪽이 바로 보임
    add_rows: dict = {}
    for e in sorted((raw or {}).get("cry") or [], key=lambda x: x["sec"]):
        a = add_rows.setdefault(e["add"], {"mark": None, "casts": []})
        if e.get("mark"):
            a["mark"] = e["mark"]
        if e["kind"] == "start":
            if a["casts"] and a["casts"][-1]["result"] is None:
                a["casts"][-1]["result"] = "–"          # 다음 절규 전에 결과가 없으면 쫄이 시전 중 죽은 것
            a["casts"].append({"sec": e["sec"], "result": None})
        elif a["casts"] and a["casts"][-1]["result"] is None:
            if e["kind"] == "kick":
                by = names.get(owners.get(e.get("byGuid")), e["by"]) if e.get("byGuid") in owners else e["by"]
                a["casts"][-1]["result"] = by
            elif e["kind"] == "done":
                a["casts"][-1]["result"] = "❌놓침"
    add_grid = []
    for n, (key, a) in enumerate(add_rows.items(), 1):
        casts = [dict(c, result=c["result"] or "–") for c in a["casts"]]
        add_grid.append({"label": a["mark"] or f"쫄{n}", "casts": casts})
    return {"kicks": kicks, "misses": misses, "byPlayer": dict(who), "groups": groups, "missNth": dict(miss_nth),
            "late": late, "lateLine": late_txt, "castSecs": cast_secs,
            "ordered": ordered, "roundStarts": round_starts, "orderLine": order_line, "addGrid": add_grid,
            "line": (f"차단 {len(kicks)} · 놓침 {len(misses)}"
                     + (" (" + ", ".join(_miss_txt(m) for m in misses[:4]) + ")" if misses else "")
                     + (" · 차단자 " + ", ".join(f"{k} {v}" for k, v in who.most_common(6)) if who else ""))}


def cry_grid_lines(cr: dict | None, me: str = "") -> list[str]:
    """쫄(징)마다 「별   1 누구 · 2 누구 · 3 ❌놓침」 (1.4.0 · 로그 주인을 알면 (나))."""
    out = []
    for row in (cr or {}).get("addGrid") or []:
        cells = [f"{i} {c['result']}" + (" (나)" if me and c["result"] == me else "")
                 for i, c in enumerate(row["casts"], 1)]
        if cells:
            out.append(f"{row['label']:<4} " + " · ".join(cells))
    return out


def cry_card_lines(cr: dict | None, me: str = "") -> list[dict]:
    """「절규 · 쫄(징)별 차단」 카드 (알 운반 카드와 같은 모양): 쫄(징)마다 1 · 2 · 3짤 누가 끊었나.

    꼬리표: bad = 놓침 · wipe = 시전 중 쫄 죽음(–) · owner = 로그 주인 (1.4.0)."""
    out = []
    for row in (cr or {}).get("addGrid") or []:
        parts, miss = [], 0
        for i, c in enumerate(row["casts"], 1):
            res = c["result"]
            tag = "bad" if res == "❌놓침" else ("wipe" if res == "–" else ("owner" if me and res == me else None))
            miss += res == "❌놓침"
            parts.append((f"{i} {res}", tag))
        if parts:
            n = len(parts)
            out.append({"head": row["label"], "count": f"놓침 {miss}" if miss else f"{n}/{n} ✓", "parts": parts})
    return out


def log_owner(meta: dict | None, facts: dict | None = None) -> str:
    """로그 주인 짧은 이름: meta.factsPlayer → facts.player → 원본에서 찾은 주인(하나로 확실할 때만)."""
    m = meta or {}
    name = m.get("factsPlayer") or (facts or {}).get("player")
    if not name and not m.get("playerIdentityAmbiguous"):
        counts = m.get("playerIdentityCounts") or {}
        if isinstance(counts, dict) and len(counts) == 1:
            name = next(iter(counts))
    return short(name or "")


def my_cry_line(cr: dict | None, me: str) -> str | None:
    """로그 주인이 끊은 절규: 몇 라운드 몇 번째 · 전체 몇 번째 · 시각 · 징 · 그 쫄 몇 짤 (1.4.0)."""
    if not me or not cr or not cr.get("ordered"):
        return None
    mine = [x for x in cr["ordered"] if x.get("ok") and x.get("by") == me]
    if not mine:
        return f"없음 (절규 {len(cr['ordered'])}번 중)"
    return " · ".join(
        (f"{x['round']}라운드 {x['posInRound']}번째" if x.get("round") else "라운드 모름")
        + f" (전체 {x['order']}번째 · {mmss(x['sec'])}"
        + (f" · {x['mark']}" if x.get("mark") else "") + (f" · 그 쫄 {x['nth']}짤" if x.get("nth") else "") + ")"
        for x in mine)


def _clusters(times, gap):
    out = []
    for t in sorted(times):
        if out and t - out[-1][-1] <= gap:
            out[-1].append(t)
        else:
            out.append([t])
    return out


def soul_coil_review(raw: dict, mythic: bool, duration: float) -> dict | None:
    """V1.9 사이페 똬리: 내려찍기마다 맞은 사람(영혼 압박자)과 3개 조 순서 (1조 1·4·7타 · 2조 2·5·8타 · 3조 3·6타)."""
    groups = [c for c in _clusters((raw or {}).get("coilCasts") or [], 8.0) if len(c) >= 4]
    if not groups:
        return None
    slams = groups[-1]
    soak = [x for x in raw.get("coilSoak") or [] if x["event"] in ("SPELL_AURA_APPLIED", "SPELL_AURA_REFRESH")]
    per = []
    for t in slams:
        per.append(sorted({x["target"] for x in soak if t - 0.3 <= x["sec"] <= t + 0.6}))
    team = {0: Counter(), 1: Counter(), 2: Counter()}
    for k, names in enumerate(per):
        team[k % 3].update(names)
    owner = {}
    cross = []
    for name in sorted({n for names in per for n in names}):
        teams = [g for g in range(3) if team[g][name]]
        if len(teams) > 1:
            cross.append(f"{name}({'·'.join(str(g + 1) for g in teams)}조)")
        owner[name] = max(teams, key=lambda g: team[g][name])
    empty = [k + 1 for k, names in enumerate(per) if not names]
    # 1.0.33 조원 빠짐: 이 타와 가장 많이 겹치는 다른 타의 소킹 인원을 「같은 조」로 보고, 그중 이 타에 안 들어온 사람
    #  (조 순서가 1·4·7 로 딱 맞지 않아도 됨 · 킬 트라이에서도 6타를 1조가 맞기도 함) · 이미 죽은 사람은 뺌
    dead_at = raw.get("deathSecs") or {}
    short = []
    for k, names in enumerate(per):
        if not names:
            continue
        best = None
        for j, other in enumerate(per):
            if j == k or not other:
                continue
            ov = len(set(names) & set(other))
            if ov >= 2 and (best is None or (ov, len(other)) > best[0]):
                best = ((ov, len(other)), other)
        if best is None:
            continue
        miss = [n for n in best[1] if n not in names and not (dead_at.get(n) is not None and dead_at[n] < slams[k])]
        if len(miss) >= COIL_SHORT_MISSING:
            short.append({"no": k + 1, "sec": slams[k], "n": len(names), "missing": miss})
    expect = COILS_MYTHIC if mythic else None
    cut_short = bool(expect and len(slams) < expect and duration < slams[-1] + 6.0)
    missing = bool(expect and len(slams) < expect and not cut_short)
    ok = not empty and not missing          # 다른 조 차례에 스친 사람은 참고로만 (판정 안 함)
    def team_txt(g):
        idx = "·".join(str(k + 1) for k in range(len(per)) if k % 3 == g)
        names = sorted(n for n, o in owner.items() if o == g)
        return f"{g + 1}조({idx}타) " + (" ".join(names[:7]) + (" 외" if len(names) > 7 else "") if names else "-")
    line = (f"사이페 똬리 {len(slams)}" + (f"/{expect}" if expect else "") + f"타 {mmss(slams[0])}~{mmss(slams[-1])}"
            + (" (전멸로 끊김)" if cut_short else "")
            + " · 맞은 인원 " + "·".join(str(len(n)) for n in per)
            + (" ✅" if ok else " ❌")
            + (f" · 아무도 안 맞음 {', '.join(str(k) + '타' for k in empty)}" if empty else "")
            + "".join(f" · {x['no']}타 조원 {len(x['missing'])}명 빠짐 ({' '.join(x['missing'][:5])})" for x in short))
    return {"slams": slams, "soakers": per, "empty": empty, "cross": cross, "ok": ok and not short, "short": short, "line": line,
            "teamLine": " · ".join(team_txt(g) for g in range(3) if any(k % 3 == g for k in range(len(per))))
                        + (f" · 다른 조 차례에도 맞음: {', '.join(cross[:6])}" if cross else "")}


def _vein_ticks(ticks: list, a: float, b: float) -> list[tuple]:
    """역병의 핏줄 틱을 0.6초 안쪽끼리 묶어 [(시각, 평균 피해)]."""
    out = []
    for t, v in sorted(x for x in (ticks or []) if a <= x[0] <= b):
        if out and t - out[-1][0] <= 0.6:
            out[-1][2].append(v)
        else:
            out.append([t, t, [v]])
    return [(g[0], sum(g[2]) / len(g[2])) for g in out]


def fang_review(raw: dict) -> list[dict]:
    """V1.9 2페 송곳니 줄(움켜쥐는 송곳니): 줄마다 끊긴(풀린) 시각 · 공략은 6개 동시에.
    1.0.23: 역병의 핏줄이 걸려 있는 동안 2틱 뒤에 끊은 사람 = 늦게 끊음 (중첩 그대로 틱 추가) ·
    핏줄이 끝난 뒤 끊으면 새 핏줄 1중첩이라 괜찮음 (공략: 늦으면 2틱 보고 끊기)."""
    raw = raw or {}
    rows = sorted(raw.get("fang") or [], key=lambda x: x["sec"])
    fresh = sorted(raw.get("veinFresh") or [])
    applies = [x for x in rows if x["event"] == "SPELL_AURA_APPLIED"]
    out = []
    for grp in _clusters([x["sec"] for x in applies], 15.0):
        lo, hi = grp[0], grp[-1]
        tg = [x for x in applies if lo <= x["sec"] <= hi]
        broke = []
        for a in tg:
            r = next((x for x in rows if x["event"] == "SPELL_AURA_REMOVED" and x["target"] == a["target"] and x["sec"] >= a["sec"]), None)
            if r is not None:
                broke.append((r["sec"], a["target"]))
        broke.sort()
        spread = round(broke[-1][0] - broke[0][0], 1) if broke else None
        sync = bool(broke and len(broke) == len(tg) and spread <= FANG_SYNC_SEC)
        late, waited = [], []
        if broke and not sync:
            b0 = broke[0][0]
            for t, n in broke[1:]:
                if fresh:
                    st = max((x for x in fresh if b0 - 0.5 <= x <= t + 0.3), default=b0)
                    if abs(st - t) <= 0.3 and st > b0 + 0.3:
                        waited.append((t, n, round(t - b0, 1)))      # 핏줄이 끝난 뒤 끊어 새 핏줄 시작 ✅
                        continue
                else:
                    st = b0
                if t - st >= FANG_LATE_SEC:
                    late.append((t, n, round(t - st, 1)))
        ticks = _vein_ticks(raw.get("veinTick"), broke[0][0] - 0.5, broke[-1][0] + 8.0) if broke else []
        dots = 1 + len({round(w[0]) for w in waited}) if broke else 0
        extra = max(0, len(ticks) - 3 * dots) if ticks else 0
        peak = max((v for _, v in ticks), default=0)
        if sync:
            judge = " · 동시 ✅"
        elif late:
            judge = (" · 늦게 끊음 ❌ " + ", ".join(f"{n} {mmss(t)} (+{d:.1f}초)" for t, n, d in late[:6])
                     + (f" → 핏줄 틱 {len(ticks)}번 (보통 {3 * dots}번 · 가장 큰 틱 {peak / 10000:.0f}만)" if extra else ""))
        elif broke and waited and len(broke) == len(tg):
            judge = " · 늦었지만 핏줄 끝나고 끊음 ✅ (" + ", ".join(f"{n} +{d:.1f}초" for _, n, d in waited[:6]) + ")"
        elif broke:
            judge = " · 따로 끊김 ❌ (" + ", ".join(f"{n} {mmss(t)}" for t, n in broke[:6]) + ")"
        else:
            judge = ""
        # 1.5.0 첫 틱 뒤 공대 피 (중앙값) — 12/17 8트 36% 에서 다음 틱 108만에 13명 사망 · 킬 판은 77~80%
        hp1 = sorted(h for t, h in (raw.get("veinHp") or []) if broke and abs(float(t) - broke[0][0]) <= 0.6)
        hp_med = hp1[len(hp1) // 2] if len(hp1) >= 5 else None
        line = (f"송곳니 줄 {len(tg)}개 {mmss(lo)}" + (f" · 끊김 {mmss(broke[0][0])}~{mmss(broke[-1][0])} ({spread:.1f}초 차이)" if broke else " · 안 끊김")
                + judge + (f" · {len(tg) - len(broke)}개 안 끊김" if broke and len(broke) < len(tg) else "")
                + (f" · 첫 틱 뒤 공대 피 중앙 {hp_med:.0f}%" + (" ⚠ 낮음" if hp_med < FANG_LOW_HP else "") if hp_med is not None else ""))
        out.append({"sec": lo, "count": len(tg), "broken": len(broke), "spread": spread, "sync": sync, "line": line,
                    "late": [{"name": n, "sec": t, "after": d} for t, n, d in late],
                    "waited": [{"name": n, "sec": t, "after": d} for t, n, d in waited],
                    "ticks": len(ticks), "extraTicks": extra, "peakTick": round(peak), "hpMed": hp_med})
    return out


def potion_review(raw: dict, hearts: list, facts: dict, duration: float) -> dict | None:
    """V1.9 물약 (딜러만): 선물약(풀 20초 전) → 2심장 4:46쯤 → 3심장 9:44. 쿨 5분이라 2심장 물약이 늦으면 3심장에 없다."""
    pots = (raw or {}).get("potions") or []
    if not raw.get("available"):
        return None
    roster = {short(r.get("name")): r.get("specID") for r in ((facts or {}).get("roster") or [])}
    dps = sorted(n for n, sp in roster.items() if sp is not None and int(sp) not in TANK_SPECS | HEALER_SPECS)
    if not dps:
        dps = sorted({p["player"] for p in pots})
    if not dps:
        return None
    h3 = next((h for h in hearts if h.get("index") == 3), None)
    h3_sec = float(h3["startSec"]) if h3 and h3.get("startSec") is not None else POTION_H3_REF_SEC
    by = {n: sorted([p for p in pots if p["player"] == n], key=lambda p: p["sec"]) for n in dps}
    pre, pull, h2_ok, h2_late, h2_none, h3_ok, h3_none = [], [], [], [], [], [], []
    for n, ev in by.items():
        applied = [p["sec"] for p in ev if p["event"] == "SPELL_AURA_APPLIED"]
        first_removed = next((p["sec"] for p in ev if p["event"] == "SPELL_AURA_REMOVED"), None)
        if first_removed is not None and first_removed <= 35 and not any(a <= first_removed for a in applied):
            pre.append(n)
        elif any(a <= 5 for a in applied):
            pull.append(n)
        mid = [a for a in applied if 180 <= a <= 340]
        if duration >= POTION_H2_LATE_SEC + 10:
            if mid and mid[0] <= POTION_H2_LATE_SEC:
                h2_ok.append(n)
            elif mid:
                h2_late.append((n, mid[0]))
            else:
                h2_none.append(n)
        if duration >= h3_sec + 10:
            if any(h3_sec - 30 <= a <= h3_sec + 30 for a in applied):
                h3_ok.append(n)
            else:
                h3_none.append(n)
    parts = [f"선물약 {len(pre)}/{len(dps)}" + (f" (풀 때 먹음 {', '.join(pull[:4])})" if pull else "")]
    if duration >= POTION_H2_LATE_SEC + 10:
        parts.append(f"2심장(4:46) {len(h2_ok)}/{len(dps)}"
                     + (" · 늦음 " + ", ".join(f"{n} {mmss(t)}(쿨 {mmss(t + POTION_CD_SEC)})" for n, t in h2_late[:5]) if h2_late else "")
                     + (" · 안 먹음 " + ", ".join(h2_none[:6]) if h2_none else ""))
    if duration >= h3_sec + 10:
        parts.append(f"3심장({mmss(h3_sec)}) {len(h3_ok)}/{len(dps)}" + (" · 안 먹음 " + ", ".join(h3_none[:6]) if h3_none else ""))
    return {"dps": len(dps), "pre": pre, "pull": pull, "h2Ok": h2_ok, "h2Late": [n for n, _ in h2_late], "h2None": h2_none,
            "h3Ok": h3_ok, "h3None": h3_none, "line": "딜러 물약 · " + " · ".join(parts)}


def viper_review(raw: dict) -> dict | None:
    """V2.0 살무사가 언제 나왔고, 바로 앞(6초)에 알 든 사람이 파도를 맞았는지 · 알끼리 부딪혔는지."""
    raw = raw or {}
    seen = sorted((raw.get("viperSeen") or {}).values())
    if not seen:
        return None
    carry = {}
    spans = {}
    for x in sorted(raw.get("shell") or [], key=lambda x: x["sec"]):
        if x["event"] == "SPELL_AURA_APPLIED":
            carry[x["target"]] = x["sec"]
        elif x["target"] in carry:
            spans.setdefault(x["target"], []).append((carry.pop(x["target"]), x["sec"]))
    for n, a in carry.items():
        spans.setdefault(n, []).append((a, float("inf")))

    def carrying(n, t):
        return any(a - 0.05 <= t <= b + 0.35 for a, b in spans.get(n, []))
    waves = []
    for w in sorted(raw.get("waveHits") or [], key=lambda x: x["sec"]):
        if carrying(w["target"], w["sec"]) and not any(v[1] == w["target"] and abs(v[0] - w["sec"]) < 2 for v in waves):
            waves.append((w["sec"], w["target"]))
    bursts = [(x["sec"], x["target"]) for x in raw.get("eggBurst") or []
              if x.get("event") == "SPELL_AURA_APPLIED" and x.get("target") and x["target"] != "nil"]
    drops = [(x["sec"], x["target"]) for x in raw.get("shell") or [] if x["event"] == "SPELL_AURA_REMOVED"]
    membs = [float(m["sec"]) for m in raw.get("membrane") or [] if int(m.get("hits") or 0) >= MEMBRANE_MIN_HITS]
    out = []
    for grp in _clusters(seen, VIPER_CLUSTER_SEC):
        t = grp[0]
        # V5.3.6: 무리(4초 안 연달아 나온 살무사) 안쪽에서 맞은 알 든 사람도 같이 적는다
        wv = [(s, n) for s, n in waves if t - VIPER_TRIGGER_SEC <= s <= grp[-1] + 0.5]
        bs = [(s, n) for s, n in bursts if t - VIPER_TRIGGER_SEC <= s <= grp[-1] + 0.5]
        dr = [(s, n) for s, n in drops if t - VIPER_DROP_SEC <= s <= t + 0.3]
        mb = [m for m in membs if t - MEMBRANE_TO_VIPER_SEC <= m <= t + 0.3]
        br = [(s, n) for s, n in drops if any(abs(s - m) <= 0.3 for m in mb)]
        # 1.0.24: 살무사 앞에 일어난 것 중 가장 이른 것 (뒤에 맞은 파도는 무리 안 추가 피해일 뿐)
        pre = sorted([(s0, "wave") for s0, _n in wv if s0 <= t + VIPER_PRE_TOL]
                     + [(s0, "burst") for s0, _n in bs if s0 <= t + VIPER_PRE_TOL]
                     + [(s0, "break") for s0, _n in br if t - VIPER_TRIGGER_SEC <= s0 <= t + VIPER_PRE_TOL])
        first_kind = None
        if pre:   # 가장 이른 일 1초 안쪽에서는 원래 순서 (파도 > 충돌 > 깨짐 · 파도·충돌로 알이 깨지면 같은 순간)
            e0 = pre[0][0]
            near = {k for s0, k in pre if s0 <= e0 + 1.0}
            first_kind = next(k for k in ("wave", "burst", "break") if k in near)
        if first_kind == "break":
            kind, names, tsec = "break", sorted({n for _s, n in br}), br[0][0]
        elif first_kind == "burst":
            kind, names, tsec = "burst", sorted({n for _s, n in bs}), bs[0][0]
        elif wv:
            kind, names, tsec = "wave", sorted({n for _s, n in wv}), wv[0][0]
        elif bs:
            kind, names, tsec = "burst", sorted({n for _s, n in bs}), bs[0][0]
        elif br:   # 1.0.18 알 든 사람의 알이 깨짐 (껍질 사라짐 + 공대 전체 부패한 막)
            kind, names, tsec = "break", sorted({n for _s, n in br}), br[0][0]
        elif mb and not dr:   # 1.0.18 껍질 사라진 사람 없이 부패한 막 = 아무도 안 든 알이 깨짐
            kind, names, tsec = "ground", [], mb[-1]
        elif dr:
            kind, names, tsec = "drop", sorted({n for _s, n in dr}), dr[0][0]
        else:
            kind, names, tsec = None, [], None
        out.append({"sec": t, "count": len(grp), "trigger": kind, "names": names, "triggerSec": tsec})
    stung = sorted({x["target"] for x in raw.get("viperSting") or []})
    return {"clusters": out, "waves": waves, "bursts": bursts, "stung": stung, "stingCount": len(raw.get("viperSting") or []),
            "marks": viper_marks(raw)}


def viper_marks(raw: dict) -> list[dict]:
    """V5.3.6 살무사 주시(석화의 독침 1305163) → 5초 뒤 착지 스턴(1303414). 스턴 걸린 사람을 주시 대상과 묶는다."""
    stuns = sorted((raw or {}).get("viperStun") or [], key=lambda x: x["sec"])
    groups = []
    for x in stuns:
        if groups and x["sec"] - groups[-1][0]["sec"] <= 0.6:
            groups[-1].append(x)
        else:
            groups.append([x])
    used = set()
    out = []
    for m in sorted((raw or {}).get("viperSting") or [], key=lambda x: x["sec"]):
        lo, hi = VIPER_MARK_TO_STUN
        hit = next((i for i, g in enumerate(groups) if i not in used and lo <= g[0]["sec"] - m["sec"] <= hi), None)
        if hit is None:
            out.append({"sec": m["sec"], "target": m["target"], "stunSec": None, "stunned": []})
            continue
        used.add(hit)
        names = []
        for x in groups[hit]:
            if x["target"] not in names:
                names.append(x["target"])
        if m["target"] in names:
            names.remove(m["target"])
            names.insert(0, m["target"])
        out.append({"sec": m["sec"], "target": m["target"], "stunSec": groups[hit][0]["sec"], "stunned": names})
    for i, g in enumerate(groups):   # 주시 기록 없이 스턴만 남은 경우
        if i not in used:
            names = []
            for x in g:
                if x["target"] not in names:
                    names.append(x["target"])
            out.append({"sec": None, "target": None, "stunSec": g[0]["sec"], "stunned": names})
    return sorted(out, key=lambda x: x["stunSec"] if x["stunSec"] is not None else x["sec"])


def load_personal_duty() -> dict | None:
    """GOLD 전용: live/personal_duties.json 의 울라텍 알방 개인 임무. 없으면(BLUE) None."""
    try:
        d = json.loads(PERSONAL_DUTIES_FILE.read_text(encoding="utf-8"))
    except Exception:
        return None
    duty = ((d or {}).get("ulatek") or {}).get("eggRoom")
    return duty if isinstance(duty, dict) and (duty.get("player") or duty.get("players")) else None


def duty_player(duty: dict | None, roster_names=None) -> str | None:
    """개인 임무를 맡은 내 캐릭터 고르기 (players 목록 중 이 풀에 있는 첫 캐릭터).

    roster 를 모르면 player. 목록 캐릭터가 아무도 없으면 None → 개인 임무 줄 안 씀
    (다른 캐릭터로 간 날 「첫 알 안 듦」으로 잘못 적히던 것).
    """
    if not duty:
        return None
    names = [str(x) for x in (duty.get("players") or []) if x] or ([str(duty["player"])] if duty.get("player") else [])
    if roster_names is None:
        return names[0] if names else None
    present = {short(n) for n in roster_names if n}
    return next((n for n in names if n in present), None)


def acid_events(raw: dict) -> list:
    """1.0.34 유체 광폭 산성 배출 (시전 완료 + 시전이 안 찍힌 공대 피해 묶음) · 시각 순."""
    done = [a for a in (raw.get("acid") or []) if a.get("kind") == "done"]
    out = list(done)
    for h in raw.get("acidHit") or []:
        if not any(abs(float(h["sec"]) - float(a["sec"])) <= ACID_HIT_GAP for a in done):
            out.append({"sec": h["sec"], "kind": "hit", "src": h.get("src"), "rawling": True, "hits": h.get("n")})
    return sorted(out, key=lambda a: float(a["sec"]))


def next_big_egg(plan: dict | None) -> str:
    """1.0.19 큰 알 안 집음 조언: 공대 계획 시각이 있으면 넣는다."""
    pick = (plan or {}).get("bigEggPick")
    put = (plan or {}).get("bigEggPut")
    txt = NEXT["big_egg_unpicked"]
    if pick is not None:
        txt = txt.replace("담당 4명이 정한 시각에 집기", f"{mmss(pick)}에 담당 4명이 집기")
    if put is not None:
        txt = txt.replace("들고 20초 안에 가마솥", f"{mmss(put)}쯤 가마솥 (들고 20초 안)")
    return txt


def big_egg_review(raw: dict, hearts: list, deaths: list, duration: float, duty: dict | None = None,
                   roster_names=None, plan: dict | None = None) -> dict | None:
    """V5.3.8 2페(알방) 큰 알(파멸비늘 알 4개): 누가 언제 들고 넣었나 · 4:15 기한 · (GOLD) 개인 임무.

    알방 구간 = 1심장 끝 뒤. 그 전에 전멸했거나 부화 시작이 없으면 None.
    """
    hatch = raw.get("bigEggHatch") or []
    h1_end = None
    for h in hearts or []:
        if h.get("endSec") is not None:
            h1_end = float(h["endSec"])
            break
    room_start = h1_end if h1_end is not None else (hatch[0] - 20 if hatch else None)
    if room_start is None or not hatch:
        return None
    deadline = hatch[0] + BIG_EGG_HATCH_TO_DEADLINE if hatch else BIG_EGG_PICK_BY_SEC
    picks, open_ = [], {}
    death_at: dict = {}
    for d in deaths or []:
        death_at.setdefault(short(d.get("name")), []).append(d)
    for x in sorted(raw.get("bigEgg") or [], key=lambda x: x["sec"]):
        if x["event"] == "SPELL_AURA_APPLIED":
            open_[x["target"]] = len(picks)
            picks.append({"name": x["target"], "pick": x["sec"], "drop": None})
        elif x["target"] in open_:
            picks[open_.pop(x["target"])]["drop"] = x["sec"]
    # V5.3.9: 「4:15 이내」 = 4:15.x 까지 제때 (4:15.6 · 4:15.8 에 든 큰 알도 다른 큰 알과 같이 넣음)
    def _late_by(t: float, by: float) -> int:
        return int(float(t)) - int(float(by))
    late = [p for p in picks if _late_by(p["pick"], deadline) > 0]
    # 1.0.34: 공대 계획 들기가 마지막 알림보다 늦으면 (예: 계획 4:20 · 마지막 4:19) 계획 +BIG_EGG_PLAN_GRACE 초까지 제때
    #   (부화 4:24.8 전에 집으면 됨 · 예전엔 계획대로 집어도 넷 다 「늦음」)
    _plan_pick = (plan or {}).get("bigEggPick")
    if _plan_pick is not None and float(_plan_pick) > deadline:
        late = [p for p in picks if float(p["pick"]) - float(_plan_pick) > BIG_EGG_PLAN_GRACE]
    # V5.4.0: 든 채 죽어서 떨어진 큰 알 (놓은 시각 ±1초에 그 사람 사망)
    for p in picks:
        if p.get("drop") is None:
            continue
        d = next((d for d in death_at.get(p["name"], []) if abs(float(d.get("sec") or 0) - float(p["drop"])) <= 1.0), None)
        if d:
            p["died"] = float(d["sec"])
            p["diedBy"] = ((d.get("lastHit") or {}).get("spellName") or "").strip()
    spawn_at = hatch[0] + BIG_EGG_HATCH_TO_SPAWN
    unpicked = max(0, BIG_EGG_COUNT - len(picks))
    if duration < hatch[0] + 45 and not picks:
        return None   # 알방 알 단계 전에 끝남
    parts = [f"{p['name']} {mmss(p['pick'])}" + (f"→{mmss(p['drop'])}" if p.get("drop") is not None else "")
             + (" 들고 사망" if p.get("died") is not None else "") for p in picks]
    tail = []
    if unpicked and duration >= spawn_at - 0.5:
        tail.append(f"안 든 큰 알 {unpicked}개 → {mmss(spawn_at)} 게걸스러운 파멸비늘")
    dead_drop = [p for p in picks if p.get("died") is not None]
    if dead_drop:
        tail.append("들고 사망 → 그 자리 게걸스러운 파멸비늘 " + ", ".join(f"{p['name']} {mmss(p['died'])}" for p in dead_drop))
    # 1.0.19: 들기 시각은 공대 계획 (없으면 안 씀) · 마지막(부화 5초 전)은 보스 기믹
    pick_alert = (plan or {}).get("bigEggPick")
    alert = (f"들기 {mmss(pick_alert)} · " if pick_alert is not None else "") + f"마지막 {mmss(deadline)}"
    line = (f"알방 큰 알 {len(picks)}/{BIG_EGG_COUNT} ({alert}"
            + (f" · {mmss(duration)} 전멸" if duration < deadline + 30 else "") + ")"
            + (" · " + ", ".join(parts) if parts else "")
            + (f" · 늦음 {', '.join(p['name'] for p in late)}" if late else "")
            + ("".join(f" · {t}" for t in tail)))
    # V5.4.2: 화면 「참고」 줄은 누가 들었는지 빼고 짧게 (누가 = 「알 운반」 카드)
    short_line = (f"알방 큰 알 {len(picks)}/{BIG_EGG_COUNT} ({alert}"
                  + (f" · {mmss(duration)} 전멸" if duration < deadline + 30 else "") + ")"
                  + (f" · 늦음 {len(late)}" if late else "")
                  + (f" · 안 든 큰 알 {unpicked}개 → {mmss(spawn_at)} 게걸스러운 파멸비늘" if unpicked and duration >= spawn_at - 0.5 else "")
                  + (f" · 들고 사망 {len(dead_drop)} → 게걸스러운 파멸비늘" if dead_drop else ""))
    out = {"deadline": round(deadline, 1), "pickAlert": round(pick_alert, 1) if pick_alert is not None else None,
           "picks": picks, "late": [p["name"] for p in late],
           "unpicked": unpicked, "spawnAt": round(spawn_at, 1), "diedHolding": [p["name"] for p in dead_drop]}
    who = duty_player(duty, roster_names)
    small_only = bool(duty and who and who in (duty.get("smallEggOnly") or []))
    if duty and who and small_only:
        # V5.4.2: 작은 알만 드는 캐릭터 (개인 임무 smallEggOnly) → 큰 알 판정 안 함
        shells = [x for x in (raw.get("shell") or []) if x["target"] == who and x["sec"] >= room_start - 5.0]
        spans, on = [], None
        for x in shells:
            if x["event"] == "SPELL_AURA_APPLIED":
                on = x["sec"]
            elif on is not None:
                spans.append((on, x["sec"]))
                on = None
        if on is not None:
            spans.append((on, None))
        died = next((d for d in deaths if short(d.get("name")) == who and float(d.get("sec") or 0) >= room_start - 5.0), None)
        died_before = next((d for d in deaths if short(d.get("name")) == who and float(d.get("sec") or 0) < room_start - 5.0), None)
        if died_before and not spans:
            spell = ((died_before.get("lastHit") or {}).get("spellName") or "").strip()
            bits = [f"알방 전 사망 {mmss(float(died_before['sec']))}" + (f"({spell})" if spell else "")]
        elif spans:
            bits = ["작은 알 " + ", ".join(mmss(a) + (f"→{mmss(b)}" if b is not None else "") for a, b in spans)]
        elif died:
            spell = ((died.get("lastHit") or {}).get("spellName") or "").strip()
            bits = [f"작은 알 전 사망 {mmss(float(died['sec']))}" + (f"({spell})" if spell else "")]
        elif duration < room_start + 60:
            bits = [f"작은 알 전 전멸 ({mmss(duration)})"]
        else:
            bits = ["작은 알 안 듦"]
        if died and spans and any(b is not None and abs(float(died["sec"]) - b) <= 1.0 for a, b in spans):
            spell = ((died.get("lastHit") or {}).get("spellName") or "").strip()
            bits.append(f"들고 사망 {mmss(float(died['sec']))}" + (f"({spell})" if spell else ""))
        prefix = f"{who} 알방(작은 알): " + " · ".join(bits)
        line = prefix + " | " + line
        short_line = prefix + " | " + short_line
        out["duty"] = {"player": who, "smallEggOnly": True, "smallEggs": spans}
    elif duty and who:
        by = float(duty.get("bigEggBySec") or deadline)
        shells = [x for x in (raw.get("shell") or []) if x["target"] == who and x["sec"] >= room_start]
        first_on = next((x for x in shells if x["event"] == "SPELL_AURA_APPLIED"), None)
        first_off = next((x for x in shells if first_on and x["event"] == "SPELL_AURA_REMOVED" and x["sec"] >= first_on["sec"]), None)
        mine = next((p for p in picks if p["name"] == who), None)
        died = next((d for d in deaths if short(d.get("name")) == who and float(d.get("sec") or 0) >= room_start), None)
        died_before = next((d for d in deaths if short(d.get("name")) == who and float(d.get("sec") or 0) < room_start), None)
        bits = []
        if died_before and not first_on and not mine:
            spell = ((died_before.get("lastHit") or {}).get("spellName") or "").strip()
            bits.append(f"알방 전 사망 {mmss(float(died_before['sec']))}" + (f"({spell})" if spell else ""))
        elif first_on:
            bits.append(f"첫 알 {mmss(first_on['sec'])}" + (f"→{mmss(first_off['sec'])}" if first_off else ""))
        else:
            bits.append("첫 알 안 듦")
        if died_before and not first_on and not mine:
            pass
        elif mine:
            gap = _late_by(mine["pick"], by)
            bits.append(f"큰 알 {mmss(mine['pick'])} " + ("✓" if gap <= 0 else f"늦음 +{gap}초"))
            others = sorted(float(p["drop"]) for p in picks if p is not mine and p.get("drop") is not None)
            if mine.get("died") is not None:
                # V5.4.0: 들고 가다 사망 → 알에서 게걸스러운 파멸비늘
                bits.append(f"들고 사망 {mmss(mine['died'])}" + (f"({mine['diedBy']})" if mine.get("diedBy") else "")
                            + " → 알에서 게걸스러운 파멸비늘")
            # V5.3.9: 큰 알은 같이 넣는다 · 다른 큰 알보다 5초+ 먼저 놓았으면 표시
            elif mine.get("drop") is not None and others and others[0] - float(mine["drop"]) >= 5.0:
                bits.append(f"혼자 먼저 놓음 {mmss(mine['drop'])} (나머지 {mmss(others[0])}~{mmss(others[-1])})")
        elif died and float(died["sec"]) < by + 0.5:
            spell = ((died.get("lastHit") or {}).get("spellName") or "").strip()
            bits.append(f"큰 알 전 사망 {mmss(float(died['sec']))}" + (f"({spell})" if spell else ""))
        elif duration < by + 0.5:
            bits.append(f"큰 알 마지막 알림 전 전멸 ({mmss(duration)})")
        else:
            # 4개 다 다른 사람이 들었으면 부화 없음
            bits.append(f"큰 알 안 듦 (기한 {mmss(by)})"
                        + (f" → {mmss(spawn_at)} 게걸스러운 파멸비늘" if unpicked and duration >= spawn_at - 0.5
                           else (f" · 큰 알 {len(picks)}개 다른 사람이 듦" if len(picks) >= BIG_EGG_COUNT else "")))
        line = f"{who} 알방: " + " · ".join(bits) + " | " + line
        short_line = f"{who} 알방: " + " · ".join(bits) + " | " + short_line
        out["duty"] = {"player": who, "firstEgg": first_on and first_on["sec"], "firstEggOff": first_off and first_off["sec"],
                       "bigEgg": mine and mine["pick"], "by": by}
    out["line"] = line
    out["short"] = short_line
    return out


EGG_ROUND_GAP_SEC = 25.0         # V5.4.2 알 운반 차수: 집은 시각이 25초 넘게 벌어지면 다음 차 (1차 0:15~0:34 · 2차 1:25~1:56)
EGG_EARLY_DROP_SEC = 3.0         # 같은 차 다른 사람보다 3초+ 먼저 놓음 (1·2차는 다 같이 넣는다)
EGG_WIPE_DEATHS = 3              # 알 든 사람 3명+ 이 2초 안에 같이 죽으면 그 차는 전멸로 끝남 (예: 유령의 똬리로 한꺼번에)


def egg_carry_review(raw: dict, deaths: list, vr: dict | None, room_start: float | None,
                     big: dict | None = None, owner: str | None = None, collapse_at: float | None = None) -> dict | None:
    """V5.4.2 「알 운반」 카드: 차수마다 누가 작은 알(유독한 껍질)을 들었고 어떻게 끝났나 + 큰 알.

    결과: 넣음(표시 없음) · 파도 m:ss · 충돌 m:ss · 사망 m:ss · 먼저 놓음 m:ss · → 살무사 (그 사람이 원인인 살무사 무리).
    """
    shell = sorted((raw or {}).get("shell") or [], key=lambda x: x["sec"])
    if not shell and not (big or {}).get("picks"):
        return None
    spans, open_ = [], {}
    for x in shell:
        if x["event"] == "SPELL_AURA_APPLIED":
            open_[x["target"]] = len(spans)
            spans.append({"name": x["target"], "pick": float(x["sec"]), "drop": None})
        elif x["target"] in open_:
            spans[open_.pop(x["target"])]["drop"] = float(x["sec"])
    death_at: dict = {}
    for d in deaths or []:
        death_at.setdefault(short(d.get("name")), []).append(d)
    waves = list((vr or {}).get("waves") or [])
    bursts = list((vr or {}).get("bursts") or [])
    clusters = list((vr or {}).get("clusters") or [])
    rounds = []
    for sp in spans:
        if rounds and sp["pick"] - rounds[-1]["picks"][-1] <= EGG_ROUND_GAP_SEC:
            rounds[-1]["spans"].append(sp)
            rounds[-1]["picks"].append(sp["pick"])
        else:
            rounds.append({"spans": [sp], "picks": [sp["pick"]]})
    out_rounds, n_p1 = [], 0
    for r in rounds:
        room = room_start is not None and r["picks"][0] >= float(room_start) - 5.0
        if not room:
            n_p1 += 1
        drops = sorted(sp["drop"] for sp in r["spans"] if sp["drop"] is not None)
        # 넣는 묶음 = 놓은 시각이 4초 안으로 이어진 가장 큰 무리 (2:14 · 2:17 두 번에 나눠 넣어도 한 무리)
        groups = _clusters(drops, 4.0) if drops else []
        main = max(groups, key=len) if groups else []
        main_from = main[0] if main else None
        main_to = main[-1] if main else None
        items = []
        for sp in r["spans"]:
            a, b, n = sp["pick"], sp["drop"], sp["name"]
            end = b if b is not None else float("inf")
            flags = []
            d = next((d for d in death_at.get(n, []) if b is not None and abs(float(d.get("sec") or 0) - b) <= 1.0), None)
            if d:
                spell = ((d.get("lastHit") or {}).get("spellName") or "").strip()
                flags.append({"kind": "died", "sec": float(d["sec"]), "text": f"사망 {mmss(d['sec'])}" + (f"({spell})" if spell else "")})
            w = next((s for s, wn in waves if wn == n and a - 0.05 <= s <= end + 0.35), None)
            if w is not None:
                flags.append({"kind": "wave", "sec": w, "text": f"파도 {mmss(w)}"})
            bs = next((s for s, bn in bursts if bn == n and a - 0.05 <= s <= end + 1.0), None)
            if bs is not None:
                flags.append({"kind": "burst", "sec": bs, "text": f"충돌 {mmss(bs)}"})
            if not flags and not room and b is not None and main_from is not None and len(main) >= 3:
                if main_from - b >= EGG_EARLY_DROP_SEC:
                    flags.append({"kind": "early", "sec": b, "text": f"먼저 놓음 {mmss(b)}"})
                elif b - main_to >= 5.0:
                    flags.append({"kind": "late", "sec": b, "text": f"늦게까지 들고 {mmss(b)}"})
            viper = next((c for c in clusters if n in (c.get("names") or [])
                          and c.get("triggerSec") is not None and a - 0.5 <= float(c["triggerSec"]) <= end + 1.0), None)
            if viper:
                flags.append({"kind": "viper", "sec": float(viper["sec"]), "text": f"→ 살무사 {mmss(viper['sec'])}"})
            items.append({"name": n, "pick": round(a, 1), "drop": None if b is None else round(b, 1),
                          "flags": flags, "owner": bool(owner and n == owner)})
        # 전멸 순간(붕괴 시작 뒤 · 또는 알 든 사람 여럿이 같이 사망·충돌)에 생긴 것은 「전멸」 하나로 묶는다 (실수 아님)
        dts = sorted((f["sec"], it["name"]) for it in items for f in it["flags"] if f["kind"] == "died")
        wipe_at = next((t for i, (t, _n) in enumerate(dts)
                        if len({n for u, n in dts[i:] if u - t <= 2.0}) >= EGG_WIPE_DEATHS), None)
        if collapse_at is not None:
            later = sorted(f["sec"] for it in items for f in it["flags"]
                           if f["kind"] in ("died", "burst") and f["sec"] >= float(collapse_at) - 1.5)
            if later and (wipe_at is None or later[0] < wipe_at):
                wipe_at = later[0]
        for it in items:
            if wipe_at is not None:
                keep = [f for f in it["flags"] if f["sec"] < wipe_at - 1.0]
                if len(keep) != len(it["flags"]):
                    keep.append({"kind": "wipe", "sec": wipe_at, "text": f"전멸 {mmss(wipe_at)}"})
                it["flags"] = keep
            it["bad"] = any(f["kind"] not in ("wipe",) for f in it["flags"])
        label = "알방" if room else f"{n_p1}차"
        items.sort(key=lambda it: (not it["bad"], min([f["sec"] for f in it["flags"]] or [it["pick"]])) if it["bad"] else (True, it["pick"]))
        out_rounds.append({"label": label, "room": room, "start": round(r["picks"][0], 1), "wipeAt": wipe_at,
                           "end": round(max(drops), 1) if drops else None,
                           "count": len(items), "bad": sum(1 for i in items if i["bad"]), "items": items})
    out = {"rounds": out_rounds}
    if big and big.get("picks") is not None:
        late = set(big.get("late") or [])
        out["big"] = {"deadline": big.get("deadline"), "pickAlert": big.get("pickAlert"), "count": BIG_EGG_COUNT, "unpicked": big.get("unpicked"),
                      "spawnAt": big.get("spawnAt"),
                      "items": [{"name": p["name"], "pick": round(float(p["pick"]), 1),
                                 "drop": None if p.get("drop") is None else round(float(p["drop"]), 1),
                                 "late": p["name"] in late, "died": p.get("died"), "diedBy": p.get("diedBy") or "",
                                 "owner": bool(owner and p["name"] == owner)} for p in big["picks"]]}
    return out


def egg_carry_lines(ec: dict | None) -> list[dict]:
    """V5.4.2 카드 글: [{"head": "1차 0:15", "count": "8명", "parts": [(글, 꼬리표)]}] · 꼬리표 bad/late/ok/owner."""
    if not ec:
        return []
    lines = []
    for r in ec.get("rounds") or []:
        parts = []
        for it in r["items"]:
            tag = "bad" if it["bad"] else ("wipe" if it["flags"] else ("owner" if it.get("owner") else None))
            txt = it["name"]
            if it["flags"]:
                txt += " " + " ".join(f["text"] for f in it["flags"])
            elif r["room"] and it.get("owner"):   # 알방 작은 알 시각은 내 캐릭터만 (카드 짧게)
                txt += f" {mmss(it['pick'])}" + (f"→{mmss(it['drop'])}" if it.get("drop") is not None else "")
            parts.append((txt, tag))
        head = f"{r['label']} {mmss(r['start'])}"
        lines.append({"head": head, "count": f"{r['count']}명" + (f" · 문제 {r['bad']}" if r["bad"] else " ✓"), "parts": parts})
    big = ec.get("big")
    if big is not None:
        parts = []
        for it in big["items"]:
            txt = f"{it['name']} {mmss(it['pick'])}" + (f"→{mmss(it['drop'])}" if it.get("drop") is not None else "")
            if it.get("died") is not None:
                txt += f" 들고 사망 {mmss(it['died'])}" + (f"({it['diedBy']})" if it.get("diedBy") else "")
                tag = "bad"
            elif it.get("late"):
                txt += " 늦음"
                tag = "late"
            else:
                txt += " ✓"
                tag = "owner" if it.get("owner") else None
            parts.append((txt, tag))
        if big.get("unpicked"):
            parts.append((f"안 든 큰 알 {big['unpicked']}개 → {mmss(big.get('spawnAt') or 0)} 게걸스러운 파멸비늘", "bad"))
        _dl = float(big.get('deadline') or BIG_EGG_PICK_BY_SEC)
        _pa = big.get("pickAlert")
        lines.append({"head": "큰 알 " + (f"들기 {mmss(_pa)} · " if _pa is not None else "") + f"마지막 {mmss(_dl)}",
                      "count": f"{len(big['items'])}/{big['count']}", "parts": parts})
    return lines


def egg_viper_notes(vr: dict | None, limit: int = 6, names: bool = True) -> list[str]:
    """V5.3.6 화면 「참고」 줄: 알 든 사람 파도 전부 · 살무사 주시 → 스턴 전부.

    V5.4.2 names=False: 누가 맞았는지는 「알 운반」 카드에 있으니 횟수만 (참고 칸 짧게).
    """
    if not vr:
        return []
    out = []
    cl = vr.get("clusters") or []
    total = sum(c["count"] for c in cl)
    waves = vr.get("waves") or []
    head = f"알 든 사람 부식의 파도 {len(waves)}번"
    if waves and names:
        head += " · " + ", ".join(f"{n} {mmss(s)}" for s, n in waves[:limit]) + (f" 외 {len(waves) - limit}" if len(waves) > limit else "")
    bursts = vr.get("bursts") or []
    if bursts and names:
        head += " · 알 충돌 " + "·".join(sorted({n for _s, n in bursts})[:4]) + f" {mmss(bursts[0][0])}"
    elif bursts:
        head += f" · 알 충돌 {len({round(s) for s, _n in bursts})}번"
    head += f" → 살무사 {total}마리 (" + " · ".join(f"{mmss(c['sec'])} {c['count']}" for c in cl[:limit]) + (" …" if len(cl) > limit else "") + ")"
    out.append(head)
    marks = [m for m in vr.get("marks") or [] if m.get("stunned") or m.get("target")]
    if marks:
        parts = []
        for m in marks[:limit]:
            t = m["stunSec"] if m.get("stunSec") is not None else m["sec"]
            if m.get("stunned"):
                parts.append(f"{mmss(t)} " + "+".join(m["stunned"][:4]) + (f" 외 {len(m['stunned']) - 4}" if len(m["stunned"]) > 4 else ""))
            else:
                parts.append(f"{mmss(t)} {m['target']} 주시(스턴 없음)")
        n_stun = sum(len(m.get("stunned") or []) for m in marks)
        out.append(f"살무사 주시→스턴 {len(marks)}번 · {n_stun}명 · " + ", ".join(parts) + (f" 외 {len(marks) - limit}번" if len(marks) > limit else ""))
    return out


CRY_DEATH_SEC = 6.0     # 1.0.34 놓친 절규 뒤 이 시간 안 사망
CRY_DEATHS_MIN = 3      #        이만큼 죽으면 절규가 뿌리
CRY_BEFORE_COLLAPSE_SEC = 30.0   # 1.0.34 붕괴보다 이만큼 앞의 놓친 절규까지 봄
TAIL_NPC = "-259555-"   # 1.0.34 선혈 방울꼬리 (꼬리 · 평타) — 2:05 탱이 꼬리에 늦으면 가까운 사람을 침 (실제 로그)


def _death_spell_txt(d: dict) -> str:
    """사망 마지막 피해 이름 · 꼬리 평타면 「꼬리 평타 · 탱이 꼬리에 없음」 (1.0.34)."""
    lh = d.get("lastHit") or {}
    sp = str(lh.get("spellName") or "")
    if TAIL_NPC in str(lh.get("sourceGUID") or "") and (sp in ("근접 공격", "근접공격", "") or str(lh.get("event") or "").startswith("SWING")):
        return "꼬리 평타 · 탱이 꼬리에 없음"
    return sp


def _trigger_txt(c: dict) -> str:
    if c.get("trigger") in ("break", "drop") and c.get("diedHolding"):   # 1.0.24 알 든 채 사망
        d0 = c["diedHolding"][0]
        return (f"알 든 {d0['name']} 사망 {mmss(d0['sec'])}" + (f" ({d0['spell']})" if d0.get("spell") else "")
                + (" → 알 깨짐 (공대 전체 부패한 막)" if c["trigger"] == "break" else " → 알 떨어짐"))
    if c.get("trigger") == "wave":
        return f"알 든 {'·'.join(c['names'][:3])} 부식의 파도 {mmss(c['triggerSec'])}"
    if c.get("trigger") == "burst":
        return f"알 충돌 {'·'.join(c['names'][:3])} {mmss(c['triggerSec'])}"
    if c.get("trigger") == "drop":
        return f"알 든 {'·'.join(c['names'][:3])} 알 놓침 {mmss(c['triggerSec'])} (물·피격?)"
    if c.get("trigger") in ("break", "drop") and c.get("lakeFall"):   # 1.0.30 알 든 채 똥물
        return f"알 든 {'·'.join(c['lakeFall'][:3])} 똥물에 빠짐 {mmss(c['triggerSec'])} → 알 깨짐 (공대 전체 부패한 막)"
    if c.get("trigger") == "break":
        return f"알 든 {'·'.join(c['names'][:3])} 알 깨짐 {mmss(c['triggerSec'])} (공대 전체 부패한 막)"
    if c.get("trigger") == "ground":
        return f"아무도 안 든 알 깨짐 {mmss(c['triggerSec'])} (공대 전체 부패한 막)"
    return "원인 미확인 (알 운반 밖)"


def egg_burst_deaths(raw: dict, deaths: list | None) -> list[tuple]:
    """1.0.21: 맹독성 분출을 받고 10초 안에 죽은 사람 [(이름, 분출 초, 사망 초)]."""
    got = {}
    for x in (raw or {}).get("eggBurst") or []:
        if x["event"] == "SPELL_AURA_APPLIED" and x.get("target") and x["target"] != "nil":
            got.setdefault(x["target"], []).append(float(x["sec"]))
    out = []
    for d in deaths or []:
        n, ds = short(d.get("name")), float(d.get("sec") or 0)
        b = next((b for b in got.get(n, []) if 0 <= ds - b <= EGG_BURST_DEATH_SEC), None)
        if b is not None:
            out.append((n, b, ds))
    return out


def egg_burst_line(raw: dict, deaths: list | None = None) -> str | None:
    ev = [x for x in (raw or {}).get("eggBurst") or [] if x["event"] in ("SPELL_DAMAGE", "SPELL_AURA_APPLIED", "SPELL_CAST_SUCCESS")]
    if not ev:
        return None
    firsts = []
    for t in _clusters([x["sec"] for x in ev], 3.0):
        names = sorted({x["target"] for x in ev if t[0] <= x["sec"] <= t[-1] and x["target"] and x["target"] != "nil"})
        firsts.append(f"{mmss(t[0])}" + (f" {'·'.join(names[:3])}" if names else ""))
    line = f"알 충돌(맹독성 분출) {len(firsts)}번 · " + ", ".join(firsts[:5]) + " → 곧바로 살무사 (V2.0 실측)"
    dead = egg_burst_deaths(raw, deaths)
    if dead:
        line += " · 분출 뒤 10초 안 사망 " + ", ".join(f"{n} {mmss(ds)}" for n, _b, ds in dead[:4])
    return line


def yolk_pick_review(raw: dict) -> list[dict]:
    """1.0.21: 썩은 노른자가 남은 채로 작은 알(유독한 껍질)을 또 집은 사람 [{sec, name, age}] (age = 노른자 몇 초째)."""
    evs = [(x["sec"], 0, "yolk", x) for x in (raw or {}).get("yolk") or []] \
        + [(x["sec"], 1, "shell", x) for x in (raw or {}).get("shell") or []]
    active, out = {}, []
    for sec, _o, kind, x in sorted(evs, key=lambda e: (e[0], e[1])):
        n = x.get("target")
        if not n or n == "nil":
            continue
        if kind == "yolk":
            if x["event"] == "SPELL_AURA_APPLIED":
                active[n] = sec
            else:
                active.pop(n, None)
        elif x["event"] == "SPELL_AURA_APPLIED" and n in active and sec - active[n] >= YOLK_REPICK_MIN:
            out.append({"sec": round(sec, 1), "name": n, "age": round(sec - active[n], 1)})
    return out


def yolk_pick_line(picks: list[dict]) -> str | None:
    if not picks:
        return None
    return (f"썩은 노른자 남은 채로 작은 알 집음 {len(picks)}번 · "
            + ", ".join(f"{mmss(p['sec'])} {p['name']}(노른자 {p['age']:.0f}초째)" for p in picks[:5])
            + " → 그 알 껍질 피해 약 5% 더 (노른자 20초 지나고 집기)")


def lake_review(raw: dict, deaths: list | None = None, end_sec: float | None = None) -> list[dict]:
    """1.0.22: 똥물(죽음의 맹독)에 빠진 사람 [{name, sec, dur, died}] · 한 사람이 여러 번 빠지면 따로."""
    deaths_by = {}
    for d in deaths or []:
        deaths_by.setdefault(short(d.get("name")), []).append(float(d.get("sec") or 0))
    on, out = {}, []
    for x in sorted((raw or {}).get("lake") or [], key=lambda e: e["sec"]):
        n = x.get("target")
        if not n or n == "nil":
            continue
        if x["event"] == "SPELL_AURA_APPLIED":
            on.setdefault(n, float(x["sec"]))
        elif n in on:
            a = on.pop(n)
            out.append({"name": n, "sec": round(a, 1), "end": float(x["sec"])})
    for n, a in on.items():
        out.append({"name": n, "sec": round(a, 1), "end": float(end_sec if end_sec is not None else a)})
    last_by = {}
    for d in deaths or []:
        last_by[(short(d.get("name")), round(float(d.get("sec") or 0), 1))] = (d.get("lastHit") or {})
    for r in out:
        r["dur"] = round(max(0.0, r["end"] - r["sec"]), 1)
        r["died"] = next((round(t, 1) for t in deaths_by.get(r["name"], []) if r["sec"] <= t <= r["end"] + LAKE_DIED_AFTER), None)
        lh = last_by.get((r["name"], r["died"])) or {} if r["died"] is not None else {}
        r["lakeKill"] = bool(r["died"] is not None and (int(lh.get("spellID") or 0) == VENOM_LAKE
                                                       or str(lh.get("spellName") or "") == "죽음의 맹독"))   # 1.0.29
        if r["died"] is not None and not r["lakeKill"] and lh.get("spellName"):
            r["killedBy"] = str(lh.get("spellName"))
        r.pop("end")
    return sorted(out, key=lambda r: r["sec"])


def lake_line(rows: list[dict]) -> str | None:
    if not rows:
        return None
    lk = [r for r in rows if r.get("lakeKill")]
    other = [r for r in rows if r.get("died") is not None and not r.get("lakeKill")]
    return (f"{LAKE_NAME} {len({r['name'] for r in rows})}명 · "
            + ", ".join(f"{mmss(r['sec'])} {r['name']}({r['dur']:.0f}초"
                        + (" · 똥물로 사망)" if r.get("lakeKill") else " · 사망)" if r.get("died") is not None else ")") for r in rows[:6])
            + (" …" if len(rows) > 6 else "")
            + (f" → 똥물로 사망 {len(lk)}명" if lk else "")
            + (f" · 빠진 채 다른 피해로 사망 {len(other)}명" if other else "")
            + (f" · 그중 리셋(일부러 빠짐) {len({r['name'] for r in rows if r.get('reset')})}명" if any(r.get("reset") for r in rows) else ""))


def pus_review(raw: dict, deaths: list | None = None, tanks: set | None = None) -> list[dict]:
    """1.0.30 흉물 곪은 폭발: 시전마다 [{sec, hits(탱 뺀 이름), tanks, killed, fail}]."""
    tanks = tanks or set()
    out = []
    for c in (raw or {}).get("pus") or []:
        t = float(c["sec"])
        hits = [n for n in c.get("hits") or [] if n not in tanks]
        killed = []
        for d in deaths or []:
            ds = float(d.get("sec") or 0)
            lh = d.get("lastHit") or {}
            if t <= ds <= t + PUS_KILL_SEC and (int(lh.get("spellID") or 0) == PUS_BLAST or str(lh.get("spellName") or "") == "곪은 폭발"):
                n = short(d.get("name"))
                if n not in killed:
                    killed.append(n)
        out.append({"sec": round(t, 1), "hits": hits, "tanks": len(c.get("hits") or []) - len(hits), "killed": killed,
                    "fail": len(hits) >= PUS_FAIL_HITS or len(killed) >= PUS_FAIL_DEAD})
    return out


def lake_reset(rows: list[dict], after: float) -> dict | None:
    """1.0.30 리셋 = 리트하려고 일부러 똥물에 빠짐.
    6초 안에 3명 넘게 한꺼번에 빠지고(창을 밀어 가며 찾음), 그 무리(10초 안) 열에 여섯 넘게 빠진 채 죽음.
    빠졌다 나와서 싸움을 이어 가면(알방에서 빠졌다 나온 경우) 리셋 아님."""
    xs = sorted((r for r in rows or [] if float(r["sec"]) >= float(after)), key=lambda r: float(r["sec"]))
    if not xs:
        return None
    best = None
    for k, r0 in enumerate(xs):
        t0 = float(r0["sec"])
        tight = {r["name"] for r in xs[k:] if float(r["sec"]) <= t0 + LAKE_RESET_TIGHT}
        grp = [r for r in xs[k:] if float(r["sec"]) <= t0 + LAKE_RESET_SPAN]
        names = list(dict.fromkeys(r["name"] for r in grp))
        dead = {r["name"] for r in grp if r.get("died") is not None}
        ok = len(tight) >= LAKE_RESET_MIN and len(dead) >= LAKE_RESET_DEAD_SHARE * len(names)
        if ok:
            return {"sec": round(t0, 1), "n": len(names), "names": names, "reset": True}
        if best is None:
            best = {"sec": round(t0, 1), "n": len(names), "names": names, "reset": False}
    return best


def pre_collapse_txt(deaths: list, at) -> str | None:
    """1.0.22: 「붕괴 직전 10초를 직접 확인하세요」 대신 그 10초 사망 순서 (BLUE 에는 사망 타임라인이 없음)."""
    if at is None:
        return None
    rows = [d for d in deaths or [] if float(at) - PRE_COLLAPSE_SEC <= float(d.get("sec") or 0) <= float(at) + 3.0]
    if not rows:
        return None
    def spell(d):
        lh = d.get("lastHit") or {}
        return lh.get("canonicalMechanic") or lh.get("spellName") or "?"
    return ("붕괴 직전 사망: " + " · ".join(f"{mmss(d.get('sec'))} {short(d.get('name'))}({spell(d)})" for d in rows[:5])
            + (" …" if len(rows) > 5 else "") + " → 맨 앞 기술부터 막기")


def _melee_source(deaths: list, col_start, spell: str = "근접 공격") -> str | None:
    """V5.4.11 붕괴 「근접 공격」을 누가 쳤나 (붕괴 시작부터 15초 사이 사망의 마지막 타격 출처 중 가장 많은 것)."""
    if col_start is None:
        return None
    srcs = Counter()
    for d in deaths or []:
        sec = float(d.get("sec") or 0)
        lh = d.get("lastHit") or {}
        if float(col_start) - 1.0 <= sec <= float(col_start) + 15.0 and str(lh.get("spellName") or "") == spell:
            src = str(lh.get("sourceName") or "").strip()
            if src and src != "nil":
                srcs[src] += 1
    return srcs.most_common(1)[0][0] if srcs else None


def _spell_txt(top: str, deaths: list, col_start) -> str:
    if top in ("근접 공격", "근접공격"):
        src = _melee_source(deaths, col_start, top)
        if src:
            return f"{src} {top}"
    return top


def second_egg_review(raw: dict) -> dict | None:
    """1.4.0 1페 2차 알: 울라텍 자리(3시/9시) → 꼬리 파도 ①②③ 자리 · 알 든 채 맞은 사람 (파도 번호별).

    울라텍 자리 = 1:53 앞 파도 시전 때 울라텍 좌표 (y > 0 = 9시 · y < 0 = 3시 · 맵 가운데 y ≈ 0).
    """
    fw = [w for w in raw.get("frontWave") or [] if 100.0 <= float(w["sec"]) <= 130.0 and w.get("y") is not None]
    if not fw:
        return None
    w0 = fw[0]
    y = float(w0["y"])
    side = "9시" if y > 10.0 else ("3시" if y < -10.0 else None)
    if side is None:
        return None
    t0 = float(w0["sec"])
    spans: dict = {}
    for e in sorted(raw.get("shell") or [], key=lambda x: x["sec"]):
        lst = spans.setdefault(e["target"], [])
        if e["event"] == "SPELL_AURA_APPLIED":
            lst.append([float(e["sec"]), None])
        elif lst and lst[-1][1] is None:
            lst[-1][1] = float(e["sec"])

    def _holding(name, t):
        return any(a - 0.05 <= t <= (b if b is not None else 1e9) + VIPER_PRE_TOL for a, b in spans.get(name, []))

    hits = [[], [], []]
    for h in sorted(raw.get("waveHits") or [], key=lambda x: x["sec"]):
        dt = float(h["sec"]) - t0
        for i, (lo, hi) in enumerate(SECOND_EGG_WAVE_WIN):
            if lo <= dt < hi and _holding(h["target"], float(h["sec"])) and h["target"] not in hits[i]:
                hits[i].append(h["target"])
    order = SECOND_EGG_WAVES[side]
    line = (f"울라텍 {side} (앞 파도 {mmss(t0)}) → 꼬리 파도 ① {order[0]} · ② {order[1]} · ③ {order[2]}"
            + (" · 알 든 채 맞음 " + " · ".join(f"{'①②③'[i]} {', '.join(n)}" for i, n in enumerate(hits) if n)
               if any(hits) else " · 알 든 채 맞은 사람 없음 ✅"))
    return {"side": side, "frontSec": t0, "order": list(order), "hits": hits, "line": line}


def malice_review(raw: dict, deaths: list | None = None) -> list[dict]:
    """1.5.0 2페 파멸비늘 감시관 「악의」 시전마다 [{sec, kicked, by, chan:(시작, 끝) | None, stopBy, dead}].

    끊긴 시전 = 시전 시작 뒤 성공 전에 차단 · 못 끊은 시전 = 성공(채널 시작) → 채널 끝(오라 사라짐 · 채널 중 차단).
    dead = 채널 시작 ~ 끝 + 3초 안에 마지막 타격이 악의인 사망.
    """
    ev = sorted((raw or {}).get("malice") or [], key=lambda e: float(e["sec"]))
    out = []
    for i, e in enumerate(ev):
        if e["event"] != "SPELL_CAST_START":
            continue
        t0, src = float(e["sec"]), e.get("src")
        nxt = next((x for x in ev[i + 1:] if x.get("src") == src and x["event"] in ("SPELL_CAST_START", "SPELL_CAST_SUCCESS", "SPELL_INTERRUPT")), None)
        row = {"sec": round(t0, 1), "kicked": False, "by": None, "chan": None, "stopBy": None, "dead": []}
        if nxt and nxt["event"] == "SPELL_INTERRUPT":
            row.update(kicked=True, by=nxt.get("by"))
        elif nxt and nxt["event"] == "SPELL_CAST_SUCCESS":
            c0 = float(nxt["sec"])
            j = ev.index(nxt)
            stop = next((x for x in ev[j + 1:] if x.get("src") == src and x["event"] in ("SPELL_AURA_REMOVED", "SPELL_INTERRUPT", "SPELL_CAST_START")), None)
            c1 = float(stop["sec"]) if stop and stop["event"] != "SPELL_CAST_START" else c0 + 6.0
            row["chan"] = (round(c0, 1), round(c1, 1))
            if stop and stop["event"] == "SPELL_INTERRUPT":
                row["stopBy"] = stop.get("by")
            elif stop and stop["event"] == "SPELL_AURA_REMOVED":
                k = ev.index(stop)
                kk = next((x for x in ev[k:k + 3] if x["event"] == "SPELL_INTERRUPT" and abs(float(x["sec"]) - c1) <= 0.1), None)
                if kk:
                    row["stopBy"] = kk.get("by")
            for d in deaths or []:
                ds = float(d.get("sec") or 0)
                lh = d.get("lastHit") or {}
                if c0 <= ds <= c1 + MALICE_DEATH_AFTER and (int(lh.get("spellID") or 0) == MALICE or str(lh.get("spellName") or "") == "악의"):
                    n = short(d.get("name"))
                    if n not in row["dead"]:
                        row["dead"].append(n)
        else:
            continue
        out.append(row)
    return out


def malice_line(rows: list[dict]) -> str | None:
    if not rows:
        return None
    parts = []
    for r in rows:
        if r["kicked"]:
            parts.append(f"{mmss(r['sec'])} 차단 ✅ {r['by'] or ''}".rstrip())
        else:
            c0, c1 = r["chan"]
            parts.append(f"{mmss(r['sec'])} 못 끊음 ❌ → 채널 {mmss(c0)}~{mmss(c1)}"
                         + (f" ({r['stopBy']} 끊음)" if r.get("stopBy") else "")
                         + (f" · 악의로 {len(r['dead'])}명 사망" if r["dead"] else ""))
    return "감시관 악의 " + " · ".join(parts)


def bite_soak_review(raw: dict) -> list[dict]:
    """1.4.0 3페 뱀의 물어뜯기 흡수(맹독 섭취) 인원 — 물어뜯기마다 (3초 안 묶음). 인벤 기준 탱 포함 3명."""
    out: list[dict] = []
    for e in sorted(raw.get("biteSoak") or [], key=lambda x: x["sec"]):
        t = float(e["sec"])
        if not out or t - out[-1]["sec"] > 3.0:
            out.append({"sec": t, "names": []})
        if e["target"] not in out[-1]["names"]:
            out[-1]["names"].append(e["target"])
    return out


def death_cascade_start(deaths: list, roster_n: int, window: float = CASCADE_WINDOW_SEC) -> float | None:
    """1.4.0 붕괴 기록(2.5초 안 5명)이 없을 때: 한 명씩 이어 죽는 쓸림 — 10초 안 첫 사망 max(5, 공대 25%) 명 이상인 가장 이른 시각.

    실제 로그 예: 8:37.8 두 번째 탱 사망부터 1초 간격으로 15명 (2.5초 창에는 4명까지라 붕괴 기록이 안 남음).
    """
    seen, firsts = set(), []
    for d in sorted(deaths or [], key=lambda x: float(x.get("sec") or 0)):
        key = short(d.get("name")) or d.get("guid")
        if not key or key in seen or d.get("sec") is None:
            continue
        seen.add(key)
        firsts.append(float(d["sec"]))
    need = max(5, math.ceil(max(int(roster_n or 0), 1) * 0.25))
    for i, t in enumerate(firsts):
        if sum(1 for x in firsts[i:] if x <= t + window) >= need:
            return t
    return None


def south_review(raw: dict, duration: float, plan: dict | None = None) -> dict | None:
    """1.0.19 남쪽 구역: 보호막 알 2개(갈래마다) 깼나 · 들었나 · 큰 알 집을 때 산란무리 → 유체 · 유체 광폭.

    남쪽 알 = 좌표 x < SOUTH_X (없으면 부화 시작 +60초 뒤 처음 보인 알). 남쪽에 아무도 안 갔으면 None.
    """
    b = raw.get("brood") or {}
    hatch = raw.get("bigEggHatch") or []
    if not hatch or not b.get("eggs"):
        return None
    h0 = float(hatch[0])

    def _south(e) -> bool:
        if e.get("x") is not None:
            return float(e["x"]) < SOUTH_X
        return float(e["first"]) >= h0 + SOUTH_EGG_AFTER_HATCH

    eggs = {g: e for g, e in b["eggs"].items() if float(e["first"]) >= h0 and _south(e)}
    if not eggs:
        return None
    broken = sorted(float(e["shieldOff"]) for e in eggs.values() if e.get("shieldOff") is not None)
    swarm = sorted(float(w["first"]) for w in (b.get("swarm") or {}).values() if w.get("owner") in eggs)
    arrive = min(float(e["first"]) for e in eggs.values())
    carried = sorted(float(x["sec"]) for x in raw.get("shell") or []
                     if x["event"] == "SPELL_AURA_APPLIED" and float(x["sec"]) >= arrive - 1.0)
    ooze = []
    if swarm:
        lo, hi = swarm[0] + 3.0, swarm[-1] + 15.0
        ooze = [(g, o) for g, o in (b.get("ooze") or {}).items() if lo <= float(o["first"]) <= hi]
    ooze_ids = {g for g, _o in ooze}
    acid = [a for a in raw.get("acid") or [] if a.get("kind") == "start" and a.get("src") in ooze_ids]
    acid_n = len({a["src"] for a in acid})
    dead = sorted(float(o["died"]) for _g, o in ooze if o.get("died") is not None)
    # 실제로 한 방식 (로그로 판단 · 계획과 상관없이)
    if swarm and not broken:
        actual = "big_first"
    elif len(broken) == 2 and len(eggs) >= 4:
        # 정확히 2개를 깬 방식은 남은 알에서 산란무리가 나올 수 있다.
        # 이 정보만으로 큰 알 픽업 순서를 확정할 수는 없다.
        actual = "shield_two_then_big"
    elif broken and not swarm:
        actual = "shield_first"
    elif broken and swarm:
        actual = "mixed"
    else:
        actual = None
    tactic = (plan or {}).get("south")
    verdict = None
    if tactic == "shield_first":
        verdict = "bad" if swarm else ("ok" if broken else None)
    elif tactic == "shield_two_then_big":
        # 공대 택틱: 4개 중 2개만 처리한다. 남은 2개에서 산란무리/유체가
        # 나오는 것은 전술 위반이 아니다. 산성 배출/유체 처치는 별도 경고.
        # 일부 알만 수집된 자료라면 잘못 실패로 단정하지 않는다.
        if len(eggs) >= 4:
            verdict = "ok" if len(broken) >= 2 else ("bad" if swarm else None)
    elif tactic == "big_first" and ooze:
        verdict = "bad" if acid_n else ("ok" if len(dead) == len(ooze) else None)
    line = f"보호막 알 {len(eggs)}개 · 깸 {len(broken)}" + (f" ({mmss(broken[0])}~{mmss(broken[-1])})" if broken else "")
    line += f" · 듦 {len(carried)}" if broken else ""
    if swarm:
        line += f" → 큰 알 집을 때 산란무리 {len(swarm)} ({mmss(swarm[0])})"
        if ooze:
            line += f" → 유체 {len(ooze)} ({mmss(min(float(o['first']) for _g, o in ooze))})"
            line += (f" · 처치 {len(dead)}/{len(ooze)}" + (f" {mmss(dead[0])}~{mmss(dead[-1])}" if dead else ""))
            if acid_n:
                line += f" · 광폭(산성 배출) {acid_n}마리 ⚠"
    if actual:
        line += " | 실제 " + ({"big_first": "2번처럼 (보호막 알 안 깨고 큰 알 먼저)",
                               "shield_two_then_big": "보호막 알 2개 깸 (큰 알과의 선후는 별도 확인)",
                               "shield_first": "1번처럼 (보호막 알 먼저 깸)",
                               "mixed": "섞임 (보호막 알 일부만 깨고 큰 알)"}[actual])
    if tactic:
        line += f" | 계획 {RP.SOUTH_TACTICS[tactic]}"
        if verdict == "bad" and tactic == "shield_first":
            line += " ⚠ 보호막 알이 남은 채 큰 알을 집음"
        elif verdict == "bad" and tactic == "shield_two_then_big":
            line += " ⚠ 보호막 알 2개 처리 미확인"
        elif verdict == "ok":
            line += " ✅"
            if tactic == "shield_two_then_big":
                line += " (2개 이상 처리 확인 · 큰 알 선후는 추가 검수)"
    return {"eggs": len(eggs), "broken": len(broken), "carried": len(carried), "swarm": len(swarm),
            "swarmAt": swarm[0] if swarm else None, "ooze": len(ooze), "oozeDead": len(dead), "oozeEnraged": acid_n,
            "tactic": tactic, "actual": actual, "verdict": verdict, "line": line}


def big_egg_timeline_line(be: dict | None, weakness: list, plan: dict | None = None) -> str | None:
    """V5.4.11 큰 알 한 줄: 들기(공대 계획) → 실제 · 마지막 알림 · 부화 · 넣음 (1.0.19 늦음 = 공대 계획 넣기 +1초)."""
    if not be or not be.get("picks"):
        return None
    picks = be["picks"]
    p0, p1 = min(float(p["pick"]) for p in picks), max(float(p["pick"]) for p in picks)
    drops = [float(p["drop"]) for p in picks if p.get("drop") is not None and p.get("died") is None]
    put = None
    if weakness:
        put = float(weakness[0]["sec"])
    elif drops:
        put = min(drops)
    plan_put = (plan or {}).get("bigEggPut")
    late_put = put is not None and plan_put is not None and put > plan_put + 1.0
    txt = ((f"큰 알 들기 {mmss(be['pickAlert'])} → 실제 " if be.get("pickAlert") is not None else "큰 알 들기 ")
           + mmss(p0) + (f"~{mmss(p1)}" if int(p1) != int(p0) else "")
           + f" · 마지막 알림 {mmss(be.get('deadline') or 0)}"
           + (f" (늦음 {', '.join(be['late'])})" if be.get("late") else "")
           + f" · 부화 {mmss(be.get('spawnAt') or 0)}")
    if be.get("unpicked"):
        txt += f" · 안 든 알 {be['unpicked']}개"
    if put is not None:
        txt += f" · 넣음 {mmss(put)}" + (f"~{mmss(max(drops))}" if drops and int(max(drops)) > int(put) else "")
        if plan_put is not None:
            txt += (" ⚠ 늦음" if late_put else " ✅") + f" (계획 {mmss(plan_put)}쯤)"
    return txt


def build(meta: dict, mech: dict, raid: dict, facts: dict, raw: dict | None = None) -> dict:
    raw = raw or {}
    obs = (mech or {}).get("observations") or {}
    duration = float(meta.get("durationSec") or 0)
    result = str(meta.get("result") or (mech.get("encounter") or {}).get("result") or "").lower()
    diff = int(meta.get("difficultyID") or (mech.get("encounter") or {}).get("difficultyID") or 0)
    if meta.get("analysisExcluded") or meta.get("resetPull") or 0 <= duration < 1.0:
        return {"version": VERSION, "tryNo": meta.get("tryNo"), "excluded": True, "durationSec": duration,
                "lines": {"어디까지": f"가짜/리셋 풀 · {duration:.1f}초", "첫 실수": "-", "전멸 원인": "판정 제외",
                          "딜·힐": "-", "다음 풀": "-"},
                "cause": {"group": "판정 제외", "code": "EXCLUDED"}, "hearts": 0, "extraLines": []}
    hearts = obs.get("heartWindows") or []
    hp = raw.get("hp") or []
    end_hp = hp[-1][1] if hp and result != "kill" else None
    # V5.3.7: 심장 도중 전멸이면 그 심장 창의 끝 = 전멸 시각. 「종료 HP · 미달」로 읽으면 안 된다 (11/9 월 6트).
    def _heart_done(h) -> bool:
        return result == "kill" or (h.get("endSec") is not None and float(h["endSec"]) < duration - 1.0)
    proj = (obs.get("heartProjection") or {}).get("label")

    # 1. 어디까지
    mythic = diff == 16
    p3 = MYTHIC_P3_SEC if mythic else None
    if result == "kill":
        reach = f"킬 {mmss(duration)} · 심장 {len(hearts)}회"
    else:
        _stage = stage_at(duration - 0.5, hearts, p3)
        _cut = hearts and not _heart_done(hearts[-1])
        reach = (f"{_stage}{' 도중' if _cut else ''}" + ("" if _stage == f"{len(hearts)}심장" else f" · {len(hearts)}심장")
                 + f" · {mmss(duration)} 전멸" + (f" · 보스 HP {end_hp:.2f}%" if end_hp is not None and 0 < float(end_hp) < 1.0   # 1.0.34 0.02% 를 0.0% 로 안 보이게
                                                 else f" · 보스 HP {end_hp:.1f}%" if end_hp is not None else ""))

    # 공략 기준선 (신화)
    h1 = next((h for h in hearts if h.get("index") == 1), None)
    h2 = next((h for h in hearts if h.get("index") == 2), None)
    h1_hp = float(h1["endBossHpPct"]) if h1 and h1.get("endBossHpPct") is not None and _heart_done(h1) else None
    h1_cut = bool(h1 and not _heart_done(h1))
    h1_short = bool(mythic and h1_hp is not None and h1_hp > HEART1_HP_LINE)
    doom_alive = None
    _fall_at = None   # 1.5.1 리셋 전 따로 똥물에 빠진 첫 시각
    if raw.get("available") and h2 and h2.get("endSec") is not None and raw.get("doomSeen"):
        cut = float(h2["endSec"]) + 2.0
        seen = [g for g, t in raw["doomSeen"].items() if t <= cut]
        died = raw.get("doomDied") or {}
        doom_alive = {"total": len(seen), "alive": sum(1 for g in seen if not (g in died and died[g] <= cut))}
    acid_done = acid_events(raw)
    # 1.0.19 공대 계획 (공대원으로 고름 · 없으면 시각 판정 안 함)
    roster_names = [r.get("name") for r in ((facts or {}).get("roster") or [])] if (facts or {}).get("roster") else None
    rplan = RP.resolve(roster_names) if mythic else None
    plan_put = (rplan or {}).get("bigEggPut")
    egg_late = bool(mythic and plan_put is not None and raw.get("weakness")
                    and float(raw["weakness"][0]["sec"]) > plan_put + 1.0)

    # 2. 첫 실수
    fm = obs.get("firstVerifiedFailure") or {}
    if (result == "kill" and fm.get("kind") == "unchecked_rage" and fm.get("sec") is not None
            and RAGE_ROUTINE[0] <= float(fm["sec"]) <= RAGE_ROUTINE[1]):
        fm = {}   # 1.0.24 킬에서 1:15 · 1:25 분노는 매 풀 같은 시각이라 첫 실수로 안 씀
    if fm.get("sec") is not None:
        who = ", ".join(short(p) for p in (fm.get("players") or [])[:2])
        first = (f"{stage_at(fm['sec'], hearts, p3)} {mmss(fm['sec'])} {fm.get('label') or fm.get('kind')}"
                 + (f" · {who}" if who else ""))
    else:
        first = "확정된 첫 실수 없음"
    deaths = sorted([d for d in ((facts or {}).get("deaths") or []) if isinstance(d, dict)], key=lambda d: float(d.get("sec") or 0))
    _col0 = ((raid or {}).get("collapse") or {}).get("startSec")
    dwin = death_windows(deaths, hearts, raw, mythic, cutoff=_col0 if result != "kill" else None)
    if fm.get("sec") is None and dwin["wave"]:
        w_name, w_sec = dwin["wave"][0]
        first = f"{stage_at(w_sec, hearts, p3)} {mmss(w_sec)} 부식의 파도 사망 · {w_name} [추정]"
    first_kind = fm.get("kind")

    # V2.0 알 운반 → 살무사: 붕괴 25초 안쪽에서 살무사가 먼저 나왔으면 그게 뿌리
    vr = viper_review(raw) if (raw.get("available") and mythic) else None
    _lake_pre = lake_review(raw, deaths, duration) if raw.get("available") else []   # 1.0.30 살무사 · 리셋 판정에 같이 씀
    for _c in (vr or {}).get("clusters") or []:   # 1.0.24 알 깨짐 = 알 든 사람이 죽어서인지
        if _c.get("trigger") in ("break", "drop") and _c.get("triggerSec") is not None:
            _dh = [{"name": short(d.get("name")), "sec": float(d.get("sec") or 0),
                    "spell": _death_spell_txt(d)}
                   for d in deaths if short(d.get("name")) in _c["names"]
                   and abs(float(d.get("sec") or 0) - float(_c["triggerSec"])) <= 0.5]
            if _dh:
                _c["diedHolding"] = _dh
            _lf = [r["name"] for r in _lake_pre if r["name"] in _c["names"] and abs(float(r["sec"]) - float(_c["triggerSec"])) <= 1.0]
            if _lf and not _dh:
                _c["lakeFall"] = list(dict.fromkeys(_lf))   # 1.0.30 알 든 채 똥물에 빠져 알이 깨짐
                # 1.5.2 (12/28 6트): 공대가 한꺼번에 똥물로 들어가는(리셋) 중에 알 든 사람도 빠졌으면 알은 리셋의 결과
                #   1:15 첫 사람 · 1:20 5명 · 1:22 알 든 사람 → 1:24 알 깨짐 · 살무사 → 뿌리는 리셋 앞에서 찾음
                _tt = float(_c["triggerSec"])
                _rsf = lake_reset([r for r in _lake_pre if _tt - LAKE_RESET_SPAN <= float(r["sec"]) <= _tt + 1.0], 0.0)
                if _rsf and _rsf.get("reset") and float(_rsf["sec"]) <= _tt and any(n in _rsf["names"] for n in _c["lakeFall"]):
                    _c["resetFall"] = _rsf
    vchain = None
    # 1.0.30 붕괴 기록이 없으면 몰살 시작(없으면 전멸 시각) · 리셋(한꺼번에 똥물)이 먼저면 리셋 시작이 기준
    _v_at = float(_col0) if _col0 is not None else None
    if _v_at is None and mythic and result != "kill":
        # 붕괴 기록이 없으면 6초 안 3명 넘게 죽기 시작한 때 (없으면 전멸 시각) · 몰살이 먼저 시작된 뒤의 알 깨짐은 결과
        _ds = [float(d.get("sec") or 0) for d in deaths]
        _v_at = next((t for i, t in enumerate(_ds) if i + 2 < len(_ds) and _ds[i + 2] - t <= 6.0), float(duration))
    _v_col = _v_at
    _v_reset = None
    if _v_at is not None and _lake_pre:
        _rw0 = min(_v_at, float(duration)) - FIRST_MISTAKE_WINDOW_SEC   # 리셋은 붕괴(없으면 몰살 시작) 20초 전 ~ 전멸
        _rsv = lake_reset([r for r in _lake_pre if _rw0 <= float(r["sec"]) <= float(duration) + 3.0], 0.0)
        if _rsv and _rsv["reset"]:
            _v_at = min(_v_at, float(_rsv["sec"]))
            _v_reset = _rsv
    _R_reset = _v_reset   # 1.0.31 리셋 앞 원인 고르기에 씀
    if vr and result != "kill" and _v_at is not None:
        _cl = list(vr["clusters"])
        _vu = max(_v_at, _v_col) + 1.0   # 위쪽은 붕괴(또는 리셋 중 늦은 쪽) · 아래쪽은 이른 쪽 25초 전
        inwin = [c for c in _cl if not c.get("resetFall") and _v_at - VIPER_BEFORE_COLLAPSE_SEC <= c["sec"] <= _vu
                 and float(c["triggerSec"] if c.get("triggerSec") is not None else c["sec"]) <= _v_col + 1.0]
        if inwin:
            # 살무사가 25초 안쪽 간격으로 이어 나왔으면 그 줄의 맨 앞이 뿌리
            k = _cl.index(inwin[0])
            while k > 0 and float(_cl[k]["sec"]) - float(_cl[k - 1]["sec"]) <= VIPER_BEFORE_COLLAPSE_SEC:
                k -= 1
            vchain = _cl[k]
    # 1.0.30 붕괴가 고통스러운 절규면 절규 놓침이 뿌리
    # 1.0.32 살무사가 없어도 (2심장에 절규 2짤을 놓치면 전멸)
    _cry_root = None
    if raw.get("available") and _col0 is not None and result != "kill":
        _cr0 = cry_review(raw, {r.get("guid"): short(r.get("name")) for r in ((facts or {}).get("roster") or [])})
        _miss = [m for m in (_cr0.get("misses") or []) if float(_col0) - 5.0 <= float(m["sec"]) <= float(_col0) + 1.0]
        _cs = ((raid or {}).get("collapse") or {}).get("spells") or {}
        if _miss:   # 1.0.32 같은 짤에서 붕괴 뒤에 끝난 놓침도 셈
            _m0 = float(_miss[0]["sec"])
            _miss = [m for m in (_cr0.get("misses") or []) if _m0 <= float(m["sec"]) <= _m0 + 6.0]
        # 1.0.34 붕괴 맨 위 기술이 절규가 아니어도 (심장 「구속된 자의 격노」 4초 맥박 · 떨어지는 파편 · 증기로 마무리)
        #   놓친 절규가 끝난 뒤 6초 안에 3명 넘게 죽었으면 절규가 뿌리 · 붕괴 30초 앞까지 봄
        def _dead_after(t0):
            return [d for d in deaths if float(t0) <= float(d.get("sec") or 0) <= float(t0) + CRY_DEATH_SEC]
        _cry_dead = _dead_after(_miss[0]["sec"]) if _miss else []
        if not (_miss and len(_cry_dead) >= CRY_DEATHS_MIN):
            for m in (_cr0.get("misses") or []):
                if float(_col0) - CRY_BEFORE_COLLAPSE_SEC <= float(m["sec"]) < float(_col0) - 5.0 and len(_dead_after(m["sec"])) >= CRY_DEATHS_MIN:
                    _miss = [x for x in (_cr0.get("misses") or []) if float(m["sec"]) <= float(x["sec"]) <= float(m["sec"]) + 6.0]
                    _cry_dead = _dead_after(m["sec"])
                    break
        if _miss and ((_cs and max(_cs.items(), key=lambda kv: kv[1])[0] == "고통스러운 절규") or len(_cry_dead) >= CRY_DEATHS_MIN):
            _cry_root = {"sec": float(_miss[0]["sec"]), "n": len(_miss), "nth": [m.get("nth") for m in _miss],
                         "viper": vchain}
            vchain = None
    # 1.5.0 감시관 악의 못 끊음 → 채널 동안 3명 넘게 사망 → 붕괴 · 절규처럼 차단 실패 뿌리
    #   (_cry_root 에 kind="malice" 로 실어서 절규와 같은 자리에서 다른 뿌리를 막음)
    if _cry_root is None and raw.get("available") and _col0 is not None and result != "kill":
        for _mr in malice_review(raw, deaths):
            if _mr["chan"] and len(_mr["dead"]) >= MALICE_DEATHS_MIN and float(_mr["chan"][0]) - 2.0 <= float(_col0) <= float(_mr["chan"][1]) + 5.0:
                _cry_root = {"kind": "malice", "sec": float(_mr["sec"]), "n": 1, "nth": [], "viper": vchain, "row": _mr}
                vchain = None
                break
    # V5.4.11 안 든 큰 알 → 4:24 게걸스러운 파멸비늘 → 공포의 포효 N명 → 붕괴 (11/19 7트)
    roar_chain = None
    if raw.get("available") and mythic and result != "kill" and _col0 is not None:
        be0 = big_egg_review(raw, hearts, deaths, duration, plan=rplan)
        roar_hit = [r for r in (raw.get("roar") or []) if int(r.get("hits") or 0) >= ROAR_MIN_HITS
                    and float(_col0) - VIPER_BEFORE_COLLAPSE_SEC <= float(r["sec"]) <= float(_col0) + 3.0]
        if be0 and (be0.get("unpicked") or be0.get("diedHolding")) and roar_hit:
            root = (f"큰 알 {be0['unpicked']}개 안 집음 (마지막 알림 {mmss(be0['deadline'])})" if be0.get("unpicked")
                    else "큰 알 들고 사망 " + ", ".join(be0["diedHolding"]))
            root_sec = float(be0["deadline"]) if be0.get("unpicked") else min(
                float(p["died"]) for p in be0["picks"] if p.get("died") is not None)
            roar_chain = {"root": root, "rootSec": root_sec, "spawnAt": be0["spawnAt"],
                          "roarSec": float(roar_hit[0]["sec"]), "hits": int(roar_hit[0]["hits"])}
            if vchain and float(vchain.get("triggerSec") or vchain["sec"]) < root_sec:
                roar_chain = None   # 살무사가 먼저면 그쪽이 뿌리
    # 1.0.22 똥물에 빠짐 (죽음의 맹독): 빠진 사람 중 2명 넘게 죽었고 붕괴 20초 안쪽이면 뿌리 (11/23 4트 · 11트)
    lake_rows = _lake_pre   # 1.0.30 위에서 한 번 읽은 것 (리셋 표시를 같이 씀)
    lake_chain = None
    _lk_at = _col0 if _col0 is not None else duration   # 붕괴 기록이 없으면 전멸 시각 기준 (11/23 10트)
    if lake_rows and result != "kill" and _lk_at is not None and not roar_chain and not vchain:
        lk_dead = [r for r in lake_rows if r.get("died") is not None   # 빠진 채 사망 (마지막 피해는 글에만 나눠 적음 · 1.0.29)
                   and float(_lk_at) - FIRST_MISTAKE_WINDOW_SEC <= float(r["sec"]) <= float(_lk_at) + 3.0]
        lk_in = [r for r in lake_rows if float(_lk_at) - FIRST_MISTAKE_WINDOW_SEC <= float(r["sec"]) <= float(_lk_at) + 3.0]
        dead_before = [d for d in deaths if lk_in and float(d.get("sec") or 0) < float(lk_in[0]["sec"]) - 0.5]
        _n_raid = len((facts or {}).get("roster") or []) or 20
        if len(lk_dead) >= LAKE_CAUSE_MIN_DEAD and len(dead_before) < _n_raid * LAKE_DEAD_BEFORE_SHARE:
            lake_chain = {"sec": lk_in[0]["sec"], "n": len({r["name"] for r in lk_in}), "dead": len(lk_dead),
                          "lakeKill": sum(1 for r in lk_dead if r.get("lakeKill")),
                          "names": [r["name"] for r in lk_in]}
            # 1.0.30 대부분 똥물은 전멸하려고 일부러 빠짐: 10초 안에 3명 넘게 한꺼번에 = 리셋 → 뿌리 아님
            _rs = lake_reset(lk_in, lk_in[0]["sec"])
            if _rs and _rs["reset"]:
                lake_chain.update(reset=True, resetSec=_rs["sec"], resetN=_rs["n"])
                for r in lk_in:
                    if r["name"] in _rs["names"] and float(r["sec"]) <= float(_rs["sec"]) + LAKE_RESET_SPAN:
                        r["reset"] = True
            # 1.0.22 똥물은 결과: 1심장 미달이면 그 앞(살무사가 딜을 먹었나)을 뿌리로
            # 1.0.34 2심장까지 간 뒤의 똥물 · 리셋은 1심장 미달 탓이 아님 (실제 로그: 10:02 · 5:24 리셋)
            _h2s = float(h2["startSec"]) if h2 and h2.get("startSec") is not None else None
            _lk_t = float(lake_chain.get("resetSec") or lake_chain["sec"])
            if h1_short and h1 and not (_h2s is not None and _lk_t >= _h2s):
                h1a = float(h1.get("startSec") or 0)
                h1b = float(h1.get("endSec") or h1a)
                lake_chain["h1"] = h1_hp
                lake_chain["vshare"] = viper_dmg_share(raw, h1a - VIPER_DPS_BEFORE_H1, h1b)
                pre = [c for c in ((vr or {}).get("clusters") or []) if float(c["sec"]) <= h1b]
                if pre:
                    lake_chain["vip"] = {"first": pre[0], "count": sum(int(c.get("count") or 0) for c in pre)}
            # 1.0.30 1심장 도중에 리셋했으면 1심장 미달은 리셋의 결과
            if lake_chain.get("reset") and lake_chain.get("h1") is not None and not (
                    lake_chain.get("vip") and (lake_chain.get("vshare") or 0) >= VIPER_DPS_SHARE_ROOT) \
                    and h1 and float(h1.get("endSec") or 0) > float(lake_chain["resetSec"]) + 1.0:
                lake_chain["h1"] = None
    # 1.0.23 송곳니 줄 늦게 끊음 → 역병의 핏줄 중첩 틱 추가 → 붕괴
    fang_chain = None
    if raw.get("available") and mythic and result != "kill" and not roar_chain:
        for g in fang_review(raw):
            for x in g.get("late") or []:
                t = float(x["sec"])
                # 붕괴가 늦게 끊은 직후 시작됐거나 (붕괴 기록이 없을 때) 그 뒤 12초 안에 3명 넘게 죽음
                near = [d for d in deaths if t - 2.0 <= float(d.get("sec") or 0) <= t + FANG_LATE_DEATH_SEC]
                if (_col0 is not None and t - 1.0 <= float(_col0) <= t + FANG_LATE_DEATH_SEC) or (_col0 is None and len(near) >= 3):
                    fang_chain = {"sec": t, "late": [y for y in g["late"] if float(y["sec"]) >= t], "ticks": g["ticks"],
                                  "extra": g["extraTicks"], "peak": g["peakTick"], "first": g["sec"], "dead": len(near)}
                    break
            if fang_chain:
                break
        _cs = ((raid or {}).get("collapse") or {}).get("spells") or {}
        _vein_top = bool(_cs) and max(_cs.items(), key=lambda kv: kv[1])[0] == "역병의 핏줄"
        if fang_chain and vchain and not _vein_top and _col0 is not None and float(vchain.get("triggerSec") if vchain.get("triggerSec") is not None else vchain["sec"]) < fang_chain["sec"]:
            fang_chain = None   # 살무사가 먼저면 그쪽이 뿌리 (붕괴가 역병의 핏줄이면 송곳니 쪽)
        if fang_chain:
            vchain, lake_chain = None, None
    # 1.0.30 흉물 곪은 폭발 돔 밖 → 1심장 미달 · 붕괴 · 똥물 (살무사 · 큰 알 · 송곳니가 먼저면 그쪽)
    pus_rows = pus_review(raw, deaths, {short(r.get("name")) for r in ((facts or {}).get("roster") or [])
                                        if int(r.get("specID") or 0) in TANK_SPECS}) if raw.get("available") else []
    pus_chain = None
    # 폭발이 알 든 사람을 죽여 알이 깨졌으면 폭발이 뿌리
    _vt = float(vchain["triggerSec"] if vchain and vchain.get("triggerSec") is not None else vchain["sec"]) if vchain else None
    _pus_first = vchain is not None and any(c["fail"] and _vt - 3.0 <= c["sec"] <= _vt + 0.5 for c in pus_rows)
    if pus_rows and mythic and result != "kill" and not (roar_chain or (vchain and not _pus_first) or fang_chain or _cry_root):
        _h1_end = float(h1["endSec"]) if h1 and h1.get("endSec") is not None else None
        _vip_t = None
        if lake_chain and lake_chain.get("vip") and (lake_chain.get("vshare") or 0) >= VIPER_DPS_SHARE_ROOT:
            _c0 = lake_chain["vip"]["first"]
            _vip_t = float(_c0["triggerSec"] if _c0.get("triggerSec") is not None else _c0["sec"])
        # 리셋(한꺼번에 똥물)이 시작된 뒤의 폭발은 리셋하는 사람이 맞은 것
        _rs0 = lake_reset([r for r in lake_rows if float(_lk_at) - FIRST_MISTAKE_WINDOW_SEC <= float(r["sec"]) <= float(_lk_at) + 3.0], 0.0) \
            if _lk_at is not None else None
        _rs0_t = float(_rs0["sec"]) if _rs0 and _rs0["reset"] else None
        for c in pus_rows:
            if not c["fail"] or (_vip_t is not None and _vip_t < c["sec"]) or (_rs0_t is not None and c["sec"] >= _rs0_t):
                continue
            t = float(c["sec"])
            to_h1 = bool(h1_short and _h1_end is not None and t <= _h1_end)
            to_col = bool(_lk_at is not None and t - 1.0 <= float(_lk_at) <= t + PUS_TO_COLLAPSE_SEC)
            to_lake = bool(lake_chain and t <= float(lake_chain["sec"]) <= t + PUS_TO_LAKE_SEC)
            if to_h1 or to_col or to_lake:
                pus_chain = dict(c, h1=h1_hp if to_h1 else None, lake=lake_reset(lake_rows, t))   # 폭발 뒤 리셋
                break
        if pus_chain:
            if vchain:
                pus_chain["viper"] = vchain
                vchain = None
            lake_chain = None
            for r in lake_rows:
                if pus_chain["lake"] and pus_chain["lake"]["reset"] and r["name"] in pus_chain["lake"]["names"] \
                        and float(pus_chain["lake"]["sec"]) <= float(r["sec"]) <= float(pus_chain["lake"]["sec"]) + LAKE_RESET_SPAN:
                    r["reset"] = True
    # 1.0.30 리셋 똥물은 뿌리가 아님: 1심장 미달(+ 살무사)이 없으면 다른 판정(탱 · 붕괴)으로
    reset_at = reset_n = None
    if lake_chain and lake_chain.get("reset") and lake_chain.get("h1") is None:
        reset_at, reset_n = float(lake_chain["resetSec"]), int(lake_chain["resetN"])
        lake_chain = None
    # 1.0.23 탱 사망 → 붕괴 (다른 뿌리가 없을 때)
    tank_chain = None
    if result != "kill" and _col0 is not None and not (roar_chain or vchain or fang_chain or lake_chain or pus_chain or _cry_root):
        _spec = {short(r.get("name")): r.get("specID") for r in ((facts or {}).get("roster") or [])}
        _lake_dead = {(r["name"], r["died"]) for r in lake_rows if r.get("died") is not None}
        for d in deaths:
            try:
                _sp = int(_spec.get(short(d.get("name"))) or 0)
            except (TypeError, ValueError):
                _sp = 0
            gap = float(_col0) - float(d.get("sec") or 0)
            if reset_at is not None and float(d.get("sec") or 0) >= reset_at - 0.5:
                break   # 1.0.30 리셋 뒤 죽은 탱은 리셋
            if (short(d.get("name")), round(float(d.get("sec") or 0), 1)) in _lake_dead:
                continue   # 1.0.30 똥물에 빠진 채 죽은 탱은 탱 사망 아님
            if _sp in TANK_SPECS and TANK_DEATH_BEFORE[0] <= gap <= TANK_DEATH_BEFORE[1]:
                srcs = {}
                for h in list(d.get("recentDamage") or []) + [d.get("lastHit") or {}]:
                    if h.get("hostileSource") and h.get("sourceName") and h.get("spellID") not in TANK_IGNORE_SPELLS:
                        srcs[h["sourceName"]] = srcs.get(h["sourceName"], 0.0) + float(h.get("amount") or 0)
                tops = sorted(srcs.items(), key=lambda kv: -kv[1])[:3]
                nk = next((k for nm, k in TANK_NEXT_BY_SOURCE if nm in srcs), "tank_death")
                tank_chain = {"sec": float(d["sec"]), "name": short(d.get("name")), "tops": tops, "next": nk,
                              "dmg8": float(d.get("damage8s") or 0)}
                break
    # 1.0.34: 약화된 파멸비늘 2마리가 같은 탱을 동시에 쳐서 탱이 맨 먼저 죽고 → 파멸비늘이 딜·힐을 줄줄이
    #  처치 → 리셋. 붕괴 시작이 곧 탱 사망이라 위(붕괴 3~20초 앞) 조건에 안 걸림 → 첫 사망이 파멸비늘에 맞은 탱이고
    #  뒤이어 파멸비늘에 DOOM_FOLLOW_MIN 명 넘게 죽었으면 그게 뿌리
    if (tank_chain is None and result != "kill"
            and not (roar_chain or vchain or fang_chain or lake_chain or pus_chain or _cry_root)):
        _spec = {short(r.get("name")): r.get("specID") for r in ((facts or {}).get("roster") or [])}
        _pre = [d for d in deaths if reset_at is None or float(d.get("sec") or 0) < reset_at - 0.5]
        def _by_doom(d):
            hs = list(d.get("recentDamage") or []) + [d.get("lastHit") or {}]
            return any(DOOMSCALE_NAME in str(h.get("sourceName") or "") for h in hs)
        # 1.5.1: 47초 전에 딜러 1명이 따로 죽은 판도 잡도록 — 첫 사망이 아니어도
        #   파멸비늘에 죽은 탱이 붕괴 시작(±) 이면 그 탱을 출발점으로 본다
        def _tank_doom(d):
            try:
                return int(_spec.get(short(d.get("name"))) or 0) in TANK_SPECS and _by_doom(d)
            except (TypeError, ValueError):
                return False
        _cand = [d for d in _pre if _tank_doom(d)
                 and (d is _pre[0] or (_col0 is not None and float(d.get("sec") or 0) - 3.0 <= float(_col0) <= float(d.get("sec") or 0) + 10.0))]
        if _cand:
            d0 = _cand[0]
            if True:
                t0 = float(d0.get("sec") or 0)
                foll = [d for d in deaths[deaths.index(d0) + 1:]
                        if t0 < float(d.get("sec") or 0) <= t0 + DOOM_FOLLOW_SEC
                        and str((d.get("lastHit") or {}).get("sourceName") or "").startswith(DOOMSCALE_NAME)]
                if len(foll) >= DOOM_FOLLOW_MIN:
                    srcs = {}
                    for h in list(d0.get("recentDamage") or []) + [d0.get("lastHit") or {}]:
                        if h.get("hostileSource") and h.get("sourceName") and h.get("spellID") not in TANK_IGNORE_SPELLS:
                            srcs[h["sourceName"]] = srcs.get(h["sourceName"], 0.0) + float(h.get("amount") or 0)
                    tank_chain = {"sec": t0, "name": short(d0.get("name")), "next": "doomscale_tank",
                                  "tops": sorted(srcs.items(), key=lambda kv: -kv[1])[:3],
                                  "dmg8": float(d0.get("damage8s") or 0), "doomFollow": len(foll),
                                  "doomLast": float(foll[-1].get("sec") or t0)}
    # 실제 로그 예: 첫 탱커 8:02, 마지막 탱커 8:37,
    # 마지막 사망 직후 8:43 막을 수 없는 분노. 기존 3~20초 단일 사망
    # 탐색으로 놓치는 경우다. **두 실제 사망 + 후속 분노**만 정보성 연쇄로 연결.
    # 첫 분노(7:34)는 이 뒤 붕괴의 자동 원인으로 사용하지 않는다.
    # 1.4.0: raid_review 붕괴 기록이 없는 판 (1초 간격 쓸림) → 쓸림 시작을 대신 씀
    _tc_cascade = None
    if _col0 is None and result != "kill":
        _tc_cascade = death_cascade_start(deaths, len((facts or {}).get("roster") or []) or 20)
    _tc0 = _col0 if _col0 is not None else _tc_cascade
    if (tank_chain is None and result != "kill" and _tc0 is not None
            and not (roar_chain or vchain or fang_chain or lake_chain or pus_chain or _cry_root)):
        _tank_spec = {short(r.get("name")): r.get("specID") for r in ((facts or {}).get("roster") or [])}
        _tank_deaths = []
        for _d in deaths:
            try:
                _specid = int(_tank_spec.get(short(_d.get("name"))) or 0)
                _t = float(_d.get("sec"))
            except (TypeError, ValueError):
                continue
            if _specid in TANK_SPECS and _t <= float(_tc0) + 8:
                _tank_deaths.append(_d)
        _tank_deaths.sort(key=lambda x: float(x["sec"]))
        _returns = (facts or {}).get("playerReturns") or []
        _rage_times = sorted(float(x) for x in (raw.get("rage") or []) if x is not None)
        for _second in reversed(_tank_deaths):
            _s2 = float(_second["sec"])
            if not float(_tc0) - 8.0 <= _s2 <= float(_tc0) + 5.0:
                continue
            _after_rage = next((r for r in _rage_times if _s2 <= r <= _s2 + 10.0), None)
            if _after_rage is None:
                continue
            for _first in reversed(_tank_deaths):
                _s1 = float(_first["sec"])
                if _s1 >= _s2 or _s2 - _s1 > 60.0:
                    continue
                _name1 = short(_first.get("name"))
                _name2 = short(_second.get("name"))
                if _name1 == _name2:
                    continue
                # A battle-resurrection offer is not a real return. Only successful
                # player action after death (raid_facts.playerReturns) negates the chain.
                _revived = any(
                    short(x.get("playerName")) == _name1
                    and _s1 <= float(x.get("sec") or -1) <= _after_rage
                    for x in _returns if isinstance(x, dict))
                if _revived:
                    continue
                tank_chain = {"sec": _s1, "name": _name1, "secondSec": _s2, "cascadeAt": _tc_cascade,
                              "secondName": _name2, "rageAt": _after_rage, "dual": True,
                              "tops": [], "dmg8": float(_first.get("damage8s") or 0),
                              "next": "tank_death"}
                break
            if tank_chain is not None:
                break

    if _cry_root and _cry_root.get("kind") == "malice":
        first = f"{stage_at(_cry_root['sec'], hearts, p3)} {mmss(_cry_root['sec'])} 감시관 악의 못 끊음 [확정]"
    elif _cry_root:
        first = (f"{stage_at(_cry_root['sec'], hearts, p3)} {mmss(_cry_root['sec'])} 고통스러운 절규 {_cry_root['n']}번 못 끊음"
                 + (" (" + "·".join(f"{x}짤" for x in _cry_root["nth"] if x) + ")" if any(_cry_root["nth"]) else "") + " [확정]")
        first_kind = "anguished_cry"
    elif tank_chain and tank_chain.get("dual"):
        first = (f"{stage_at(tank_chain['sec'], hearts, p3)} {mmss(tank_chain['sec'])} 탱 {tank_chain['name']} 사망"
                 f" → {mmss(tank_chain['secondSec'])} 탱 {tank_chain['secondName']} 사망"
                 f" → {mmss(tank_chain['rageAt'])} 막을 수 없는 분노 [추정]")
        first_kind = "tank_death_chain"
    elif tank_chain:
        _src = " · ".join(f"{n} {v / 10000:.0f}만" for n, v in tank_chain["tops"])
        first = (f"{stage_at(tank_chain['sec'], hearts, p3)} {mmss(tank_chain['sec'])} 탱 사망 · {tank_chain['name']}"
                 + (f" ({_src})" if _src else "") + " [추정]")
        first_kind = "tank_death"
    elif fang_chain:
        _who = ", ".join(f"{x['name']} +{float(x['after']):.1f}초" for x in fang_chain["late"][:3])
        first = f"{stage_at(fang_chain['sec'], hearts, p3)} {mmss(fang_chain['sec'])} 송곳니 줄 늦게 끊음 · {_who} [확정]"
        first_kind = "fang_late"
    elif roar_chain:
        first = (f"{stage_at(roar_chain['rootSec'], hearts, p3)} {roar_chain['root']} → {mmss(roar_chain['spawnAt'])} 게걸스러운 파멸비늘"
                 f" → 공포의 포효 {roar_chain['hits']}명 {mmss(roar_chain['roarSec'])} [확정]")
        first_kind = "big_egg_unpicked"
        vchain = None
    elif vchain:
        t0 = vchain["triggerSec"] if vchain.get("triggerSec") is not None else vchain["sec"]
        first = (f"{stage_at(t0, hearts, p3)} {mmss(t0)} {_trigger_txt(vchain)} → 살무사 {mmss(vchain['sec'])}"
                 + (" [확정]" if vchain.get("trigger") in ("wave", "burst", "break") or vchain.get("diedHolding") else " [추정]"))
        first_kind = EGG_VIPER_KIND
    elif pus_chain:
        _who = pus_chain["killed"] or pus_chain["hits"]
        first = (f"{stage_at(pus_chain['sec'], hearts, p3)} {mmss(pus_chain['sec'])} 흉물 곪은 폭발 돔 밖 {len(pus_chain['hits'])}명"
                 + (f" (폭발로 사망 {len(pus_chain['killed'])}명)" if pus_chain["killed"] else "")
                 + (" · " + "·".join(_who[:3]) if _who else "") + " [확정]")
        first_kind = "pus_dome"
    elif lake_chain and lake_chain.get("vip") and (lake_chain.get("vshare") or 0) >= VIPER_DPS_SHARE_ROOT:
        c0 = lake_chain["vip"]["first"]
        t0 = c0["triggerSec"] if c0.get("triggerSec") is not None else c0["sec"]
        first = (f"{stage_at(t0, hearts, p3)} {mmss(t0)} {_trigger_txt(c0)} → 살무사 {mmss(c0['sec'])}"
                 + (" [확정]" if c0.get("trigger") in ("wave", "burst", "break") or c0.get("diedHolding") else " [추정]"))
        first_kind = EGG_VIPER_KIND
    elif lake_chain and lake_chain.get("reset"):
        first = (f"1심장 {mmss(h1.get('endSec'))} 종료 보스 {lake_chain['h1']:.1f}% (공략 {HEART1_HP_LINE:.0f}%) 미달 [확정]"
                 + f" ({mmss(lake_chain['resetSec'])} 똥물 {lake_chain['resetN']}명은 리셋)")
        first_kind = "heart1_dps"
    elif lake_chain:
        first = (f"{stage_at(lake_chain['sec'], hearts, p3)} {mmss(lake_chain['sec'])} {LAKE_NAME} {lake_chain['n']}명 · "
                 + "·".join(lake_chain["names"][:3]) + " [확정]")
        first_kind = "venom_lake"
    elif (fm.get("sec") is not None and _col0 is not None and result != "kill" and (
            (fm.get("kind") == "unchecked_rage"
             and (float(fm["sec"]) < float(_col0) - FIRST_MISTAKE_WINDOW_SEC or float(fm["sec"]) > float(_col0)))
            # V5.4.11: 붕괴가 시작되고 1초 넘게 지난 절규 미차단도 결과 (11/19 7트: 4:34 붕괴 · 4:41 절규)
            or (fm.get("kind") == "anguished_cry" and float(fm["sec"]) > float(_col0) + 1.0))):
        # 1:16 · 1:25 처럼 붕괴보다 한참 앞선 막을 수 없는 분노는 첫 실수로 치지 않는다 (참고로만)
        # V5.4.9: 붕괴가 이미 시작된 뒤(붕괴 1:11 · 분노 1:15)의 분노도 결과이지 첫 실수가 아니다
        rage_after = float(fm["sec"]) > float(_col0)
        fm_label = "막을 수 없는 분노" if fm.get("kind") == "unchecked_rage" else (fm.get("label") or "고통스러운 절규 미차단")
        near_fail = [f for f in (obs.get("verifiedFailures") or []) if f.get("sec") is not None
                     and f.get("kind") not in ("unchecked_rage", fm.get("kind"))
                     and float(_col0) - FIRST_MISTAKE_WINDOW_SEC <= float(f["sec"]) <= float(_col0) + 1.0]
        near_wave = [(n, t) for n, t in dwin["wave"]
                     if float(_col0) - FIRST_MISTAKE_WINDOW_SEC <= float(t) <= float(_col0) + 1.0]
        if near_fail:
            nf = near_fail[0]
            who2 = ", ".join(short(x) for x in (nf.get("players") or [])[:2])
            first = (f"{stage_at(nf['sec'], hearts, p3)} {mmss(nf['sec'])} {nf.get('label') or nf.get('kind')}"
                     + (f" · {who2}" if who2 else ""))
            first_kind = nf.get("kind")
        elif near_wave:
            # V5.4.11: 붕괴 20초 안쪽 파도 사망만 (11/19 27트: 1:02 파도 사망이 5:05 붕괴의 첫 실수로 나옴)
            w_name, w_sec = near_wave[0]
            first = f"{stage_at(w_sec, hearts, p3)} {mmss(w_sec)} 부식의 파도 사망 · {w_name} [추정]"
            first_kind = "wave_death"
        else:
            first = f"붕괴({mmss(_col0)}) 20초 안 확정 실패 없음"
            first_kind = None
        first += (f" ({fm_label} {mmss(fm['sec'])}는 붕괴가 시작된 뒤라 결과로 봄)" if rage_after
                  else f" ({fm_label} {mmss(fm['sec'])}는 붕괴보다 한참 앞이라 참고만)")

    # 3. 전멸 원인
    collapse = (raid or {}).get("collapse") or {}
    if not collapse and tank_chain and tank_chain.get("cascadeAt") is not None:
        # 1.4.0 붕괴 기록 없이 쓸린 판: 쓸림 10초 안 사망 기술로 붕괴를 대신 적음
        _c0 = float(tank_chain["cascadeAt"])
        _cw = [d for d in deaths if _c0 <= float(d.get("sec") or 0) <= _c0 + CASCADE_WINDOW_SEC]
        collapse = {"startSec": _c0, "cascade": True,
                    "spells": dict(Counter(str((d.get("lastHit") or {}).get("spellName") or "?") for d in _cw))}
    col_start = collapse.get("startSec")
    spells = collapse.get("spells") or {}
    failures = obs.get("verifiedFailures") or []
    if result == "kill":
        cause = {"group": "킬", "code": "KILL", "label": "킬", "confidence": "verified", "next": "-"}
    elif _cry_root and _cry_root.get("kind") == "malice":
        _mr = _cry_root["row"]
        _all = malice_review(raw, deaths)
        _kk = [r for r in _all if r["kicked"] and float(r["sec"]) < float(_mr["sec"])]
        _miss = [r for r in _all if r["chan"] and 0.0 <= float(r["sec"]) - float(_mr["sec"]) <= 10.0]
        if len(_miss) > 1:   # 감시관 둘 다 못 끊음 (3:04 · 3:07)
            _dd = list(dict.fromkeys(n for r in _miss for n in r["dead"]))
            _mr = dict(_mr, chan=(_miss[0]["chan"][0], max(r["chan"][1] for r in _miss)), dead=_dd,
                       stopBy=next((r["stopBy"] for r in reversed(_miss) if r.get("stopBy")), None))
        _top = max(spells.items(), key=lambda kv: kv[1]) if spells else None
        cause = {"group": "감시관 악의 못 끊음", "code": "MALICE_MISS", "confidence": "verified",
                 "label": ((f"감시관 악의 {len(_miss)}번 다 못 끊음 (" + " · ".join(mmss(r['sec']) for r in _miss) + ")"
                            if len(_miss) > 1 else f"감시관 악의 {mmss(_mr['sec'])} 못 끊음")
                           + (f" (앞 시전은 {', '.join(str(r['by']) for r in _kk[:2])} 차단)" if _kk else "")
                           + f" → 채널 {mmss(_mr['chan'][0])}~{mmss(_mr['chan'][1])}"
                           + (f" ({_mr['stopBy']} 끊음)" if _mr.get("stopBy") else "")
                           + f" → 악의로 {len(_mr['dead'])}명 사망"
                           + (f" → 붕괴 {_spell_txt(_top[0], deaths, col_start)} {_top[1]}명 ({mmss(col_start)})" if _top and col_start is not None else "")),
                 "next": NEXT["malice"]}
    elif _cry_root:
        top, n = max(spells.items(), key=lambda kv: kv[1])
        _v = _cry_root["viper"]
        # 1.0.34 절규 앞 3~40초 안 유체 광폭(산성 배출) · 공대 피가 빠진 채 절규
        _ac = [a for a in acid_done if float(_cry_root["sec"]) - 40.0 <= float(a["sec"]) <= float(_cry_root["sec"]) - 3.0]
        cause = {"group": "절규 못 끊음", "code": "CRY_MISS", "confidence": "verified",
                 "label": (f"고통스러운 절규 {_cry_root['n']}번 못 끊음 {mmss(_cry_root['sec'])} → 붕괴 {top} {n}명 ({mmss(col_start)})"
                           + (f" · 그 전에 살무사 {mmss(_v['sec'])}" if _v else "")
                           + (f" · 그 전에 유체 산성 배출 {', '.join(mmss(a['sec']) for a in _ac[:3])}" if _ac else "")),
                 "next": NEXT["anguished_cry"]}
    elif tank_chain:
        top_txt = ""
        if spells:
            top, n = max(spells.items(), key=lambda kv: kv[1])
            top_txt = f" {_spell_txt(top, deaths, col_start)} {n}명"
        _src = " · ".join(n for n, _ in tank_chain["tops"])
        rage_mid = [t for t in (raw.get("rage") or []) if tank_chain["sec"] <= t <= float(col_start) + 1.0]
        cause = {"group": "탱 사망", "code": "TANK_DEATH", "confidence": "likely",
                 "label": (f"탱 {tank_chain['name']} 사망 {mmss(tank_chain['sec'])}"
                           + (f" (8초 {tank_chain['dmg8'] / 10000:.0f}만 · {_src})" if tank_chain["dmg8"] else (f" ({_src})" if _src else ""))
                           + (f" → 막을 수 없는 분노 {len(rage_mid)}회" if rage_mid else "")
                           + f" → 붕괴{top_txt} ({mmss(col_start)})"),
                 "next": NEXT[tank_chain["next"]]}
        if tank_chain.get("dual"):
            cause["code"] = "TANK_DEATH_CHAIN"
            cause["label"] = (f"탱 {tank_chain['name']} {mmss(tank_chain['sec'])} 사망"
                              f" → 탱 {tank_chain['secondName']} {mmss(tank_chain['secondSec'])} 사망"
                              f" → {mmss(tank_chain['rageAt'])} 막을 수 없는 분노"
                              f" → 공대 붕괴 {mmss(col_start)} [선후 관계 관측 · 탱킹 공백 인과 추정]")
        if tank_chain.get("doomFollow"):   # 1.0.34 탱이 붕괴 첫 사망 · 그 뒤 파멸비늘이 줄줄이
            cause["label"] = ((f"약화된 파멸비늘 {doom_alive['alive']}/{doom_alive['total']}마리 2심장 끝까지 생존 → "
                               if doom_alive and doom_alive["alive"] and h2 and h2.get("endSec") is not None
                               and float(tank_chain["sec"]) > float(h2["endSec"]) else "")
                              + f"탱 {tank_chain['name']} 약화된 파멸비늘에 사망 {mmss(tank_chain['sec'])}"
                              + (f" (8초 {tank_chain['dmg8'] / 10000:.0f}만)" if tank_chain["dmg8"] else "")
                              + f" → 파멸비늘에 {tank_chain['doomFollow']}명 더 사망 ({mmss(tank_chain['sec'])}~{mmss(tank_chain['doomLast'])})"
                              + (f" → {mmss(reset_at)} 똥물 리셋" if reset_at is not None else "")
                              + f" → {stage_at(duration - 0.5, hearts, p3)} {mmss(duration)} 전멸")
            cause["chainDone"] = True
            if doom_alive and doom_alive["alive"] and h2 and h2.get("endSec") is not None and float(tank_chain["sec"]) > float(h2["endSec"]):
                cause["next"] = NEXT["doomscale_alive"] + " / " + str(cause.get("next") or "")   # 1.5.1
    elif fang_chain:
        top_txt = ""
        if spells:
            top, n = max(spells.items(), key=lambda kv: kv[1])
            top_txt = f" {_spell_txt(top, deaths, col_start)} {n}명"
        _who = ", ".join(f"{x['name']} +{float(x['after']):.1f}초" for x in fang_chain["late"][:3])
        cause = {"group": "송곳니 줄 늦게 끊음", "code": "FANG_LATE", "confidence": "verified",
                 "label": (f"송곳니 줄 늦게 끊음 ({_who}) → 역병의 핏줄 중첩 그대로 연장"
                           + (f" · 틱 {fang_chain['ticks']}번 (가장 큰 틱 {fang_chain['peak'] / 10000:.0f}만)" if fang_chain.get("extra") else "")
                           + (f" → 붕괴{top_txt} ({mmss(col_start)})" if col_start is not None
                              else f" → {fang_chain['dead']}명 사망 → {mmss(duration)} 전멸")),
                 "next": NEXT["fang_late"]}
    elif roar_chain:
        top_txt = ""
        if spells:
            top, n = max(spells.items(), key=lambda kv: kv[1])
            if top != "공포의 포효":
                top_txt = f" {_spell_txt(top, deaths, col_start)} {n}명"
        cause = {"group": "큰 알 → 공포의 포효", "code": "BIG_EGG_ROAR", "confidence": "verified",
                 "label": (f"{roar_chain['root']} → {mmss(roar_chain['spawnAt'])} 게걸스러운 파멸비늘 → 공포의 포효 "
                           f"{roar_chain['hits']}명 {mmss(roar_chain['roarSec'])} → 붕괴{top_txt} ({mmss(col_start)})"),
                 "next": next_big_egg(rplan)}
    elif vchain:
        top_txt = ""
        if spells:
            top, n = max(spells.items(), key=lambda kv: kv[1])
            top_txt = f" {_spell_txt(top, deaths, col_start)} {n}명"
        _vend = float(col_start) if col_start is not None else float(duration)   # 붕괴 기록 없으면 전멸 시각
        if _v_reset:   # 리셋은 살무사 원인 뒤에 시작한 무리로 (먼저 알 든 채 빠진 사람은 원인 쪽)
            _vt0 = float(vchain["triggerSec"] if vchain.get("triggerSec") is not None else vchain["sec"])
            _v_reset = lake_reset([r for r in lake_rows if float(r["sec"]) >= float(_v_reset["sec"]) - 0.1], _vt0 + 0.5) or _v_reset
            if not _v_reset.get("reset"):
                _v_reset = None
        rage_mid = [t for t in (raw.get("rage") or []) if vchain["sec"] <= t <= _vend + 1.0]
        cause = {"group": EGG_VIPER_KIND, "code": "EGG_VIPER",
                 "confidence": "verified" if vchain.get("trigger") in ("wave", "burst", "break") or vchain.get("diedHolding") else "likely",
                 "label": (f"{_trigger_txt(vchain)} → 살무사 {vchain['count']}마리 {mmss(vchain['sec'])}"
                           + (f" → 1심장 {h1_hp:.1f}% 미달" if h1_short and h1 and float(h1.get("startSec") or 0) > float(vchain["sec"]) else "")
                           + ((f" → {mmss(_v_reset['sec'])} 똥물 {_v_reset['n']}명 (리셋) → {stage_at(duration - 0.5, hearts, p3)} {mmss(duration)} 전멸")
                              if _v_reset else f" → 붕괴{top_txt} ({mmss(col_start)})" if col_start is not None
                              else f" → {stage_at(duration - 0.5, hearts, p3)} {mmss(duration)} 전멸")
                           + (f" · 그 사이 막을 수 없는 분노 {len(rage_mid)}회" if rage_mid else "")),
                 "next": (NEXT["egg_ground"] if vchain.get("trigger") == "ground"
                          else NEXT["egg_died"] if vchain.get("diedHolding") else NEXT["egg_viper"])}
    elif pus_chain:
        top_txt = ""
        if spells:
            top, n = max(spells.items(), key=lambda kv: kv[1])
            top_txt = f" {_spell_txt(top, deaths, col_start)} {n}명"
        lk = pus_chain.get("lake")
        lk_txt = ""
        if lk and lk["reset"]:
            lk_txt = f" → {mmss(lk['sec'])} 똥물 {lk['n']}명 (리셋)"
        cause = {"group": "흉물 곪은 폭발 (돔 밖)", "code": "PUS_DOME",
                 "confidence": "verified" if len(pus_chain["killed"]) >= PUS_FAIL_DEAD else "likely",
                 "label": (f"{mmss(pus_chain['sec'])} 흉물 곪은 폭발 돔 밖 {len(pus_chain['hits'])}명"
                           + (f" · 폭발로 사망 {len(pus_chain['killed'])}명" if pus_chain["killed"] else "")
                           + (f" → 알 깨짐 · 살무사 {mmss(pus_chain['viper']['sec'])}" if pus_chain.get("viper") else "")
                           + (f" → 1심장 {pus_chain['h1']:.1f}% 미달" if pus_chain.get("h1") is not None else "")
                           + (lk_txt if lk_txt else (f" → 붕괴{top_txt} ({mmss(col_start)})" if col_start is not None else ""))
                           + f" → {stage_at(duration - 0.5, hearts, p3)} {mmss(duration)} 전멸"),
                 "next": NEXT["pus_dome"]}
    elif lake_chain:
        top_txt = ""
        if spells:
            top, n = max(spells.items(), key=lambda kv: kv[1])
            top_txt = f" {_spell_txt(top, deaths, col_start)} {n}명"
        _lkk = int(lake_chain.get("lakeKill") or 0)
        tail = (f"{LAKE_NAME} {lake_chain['n']}명 {mmss(lake_chain['sec'])} → 빠진 채 {lake_chain['dead']}명 사망"
                + (f" (똥물이 마지막 피해 {_lkk}명)" if _lkk < lake_chain["dead"] else "")
                + (f" → 붕괴{top_txt} ({mmss(col_start)})" if col_start is not None
                   else f" → {stage_at(duration - 0.5, hearts, p3)} {mmss(duration)} 전멸"))
        if lake_chain.get("reset"):   # 1.0.30 리셋 똥물
            tail = (f"{mmss(lake_chain['resetSec'])} 똥물 {lake_chain['resetN']}명 (리셋)"
                    f" → {stage_at(duration - 0.5, hearts, p3)} {mmss(duration)} 전멸")
        if lake_chain.get("h1") is not None:
            # 1.0.22: 똥물은 결과 · 1심장 미달(+ 살무사 딜)이 뿌리
            vs = lake_chain.get("vshare")
            vip = lake_chain.get("vip")
            root_v = bool(vip and (vs or 0) >= VIPER_DPS_SHARE_ROOT)
            head = ((f"{_trigger_txt(vip['first'])} → 살무사 {vip['count']}마리 → " if root_v else "")
                    + f"1심장 {lake_chain['h1']:.1f}% 미달"
                    + (f" (그동안 공대 딜의 {vs:.0f}%가 살무사)" if vs else ""))
            _rs = bool(lake_chain.get("reset"))
            cause = {"group": ("살무사 → 1심장 미달" if root_v else "1심장 미달") + ("" if _rs else " → 똥물"),
                     "code": "VIPER_HEART1_LAKE" if root_v else "HEART1_LAKE", "confidence": "likely",
                     "label": f"{head} → {tail}",
                     "next": (NEXT["egg_viper"] + (" 살무사를 치느라 1심장 딜이 모자랐음 (그 뒤 똥물은 리셋)." if _rs
                                                   else f" 살무사를 치느라 1심장 딜이 모자랐고, 그 뒤 {mmss(lake_chain['sec'])} 똥물에서 몰살.")) if root_v
                     else NEXT["heart1_dps"]}
        else:
            cause = {"group": LAKE_NAME, "code": "VENOM_LAKE", "confidence": "verified",
                     "label": tail, "next": NEXT["venom_lake"]}
    elif spells:
        top, n = max(spells.items(), key=lambda kv: kv[1])
        near = [f for f in failures if f.get("sec") is not None and col_start is not None
                and 0 <= float(col_start) - float(f["sec"]) <= 12]
        link = near[-1] if near else None
        if top == "산성 배출" and not link:
            cause = {"group": "유체 광폭(산성 배출)", "code": "ACID_PURGE", "confidence": "likely",
                     "label": f"유체 광폭 산성 배출 → {top} {n}명 ({mmss(col_start)})"}
            link = {"kind": "acid_purge"}
        elif top in ("막을 수 없는 분노",) or (link and link.get("kind") == "unchecked_rage"):
            cause = {"group": "막을 수 없는 분노", "code": "UNCHECKED_RAGE", "confidence": "verified",
                     "label": f"막을 수 없는 분노 → {top} {n}명 ({mmss(col_start)})"}
        elif link:
            cause = {"group": str(link.get("label")), "code": str(link.get("kind")).upper(), "confidence": "likely",
                     "label": f"{link.get('label')} {mmss(link.get('sec'))} → {top} {n}명 ({mmss(col_start)})"}
        else:
            win = _window_at(col_start, dwin)
            if win:
                title, advice = DEATH_WINDOWS[win]
                cause = {"group": f"{title} 붕괴", "code": "WINDOW_" + win.upper(), "confidence": "likely",
                         "label": f"{title} 구간 붕괴 · {top} {n}명 ({mmss(col_start)}) · 그 전에 {title} 사망 {len(dwin[win])}명"}
                link = {"kind": "window_" + win}
                if win == "brood" and vr and any(c["sec"] < float(col_start) for c in vr.get("clusters") or []):
                    # 1.0.22: 독성 배양은 탱 몫 · 그 전에 알 → 살무사가 있었으면 공대 조언은 알 쪽 (11/23 1트)
                    advice = NEXT["egg_viper"]
                NEXT["window_" + win] = advice
            else:
                top_disp = _spell_txt(top, deaths, col_start)
                if "유체" in top_disp and top_disp != top:
                    # V5.4.11 유체가 사람을 쳐서 무너짐 (11/19 8트) → 유체 조언
                    cause = {"group": "유체 근접 붕괴", "code": "OOZE_MELEE", "confidence": "likely",
                             "label": f"{top_disp} {n}명 중심 붕괴 ({mmss(col_start)})"}
                    link = {"kind": "ooze_melee"}
                else:
                    cause = {"group": f"{top_disp} 중심 붕괴", "code": "COLLAPSE", "confidence": "unknown",
                             "label": f"{top_disp} {n}명 중심 붕괴 ({mmss(col_start)})"}
        _nk = str((link or fm).get("kind"))
        if link is None and fm.get("sec") is not None and col_start is not None and (
                float(fm["sec"]) < float(col_start) - FIRST_MISTAKE_WINDOW_SEC or float(fm["sec"]) > float(col_start) + 1.0):
            _nk = ""   # V5.4.11 붕괴와 먼 첫 검증 실패(1:15 분노 등)로 다음 풀 조언을 고르지 않는다 (11/19 8트)
        cause["next"] = NEXT.get(_nk) or pre_collapse_txt(deaths, col_start) or "붕괴 직전 10초를 직접 확인하세요."
    elif failures:
        last = max(failures, key=lambda f: float(f.get("sec") or 0))
        cause = {"group": str(last.get("label")), "code": str(last.get("kind")).upper(), "confidence": "likely",
                 "label": f"{last.get('label')} ({mmss(last.get('sec'))}) → {mmss(duration)} 전멸 · 붕괴 기록 없음"}
        cause["next"] = NEXT.get(str(last.get("kind"))) or pre_collapse_txt(deaths, duration) or "붕괴 직전 10초를 직접 확인하세요."
    elif acid_done and result != "kill":
        cause = {"group": "유체 광폭(산성 배출)", "code": "ACID_PURGE", "confidence": "likely",
                 "label": f"유체 광폭 산성 배출 {len(acid_done)}회 (첫 {stage_at(acid_done[0]['sec'], hearts, p3)} {mmss(acid_done[0]['sec'])}) → {mmss(duration)} 전멸"}
        cause["next"] = NEXT["acid_purge"]
    elif egg_late and duration < float((h2 or {}).get("endSec") or 330) + 30:
        cause = {"group": "큰 알 가마솥 늦음", "code": "EGG_LATE", "confidence": "likely",
                 "label": f"큰 알 가마솥 {mmss(raw['weakness'][0]['sec'])} (계획 {mmss(plan_put)}쯤) → {stage_at(duration - 0.5, hearts, p3)} {mmss(duration)} 전멸"}
        cause["next"] = (f"작은 알은 3:50(늦어도 4:00), 큰 알은 "
                         + (f"{mmss(rplan['bigEggPick'])}에 집어 " if rplan.get("bigEggPick") is not None else "")
                         + f"{mmss(plan_put)}쯤 가마솥에. 남쪽방 출발 데드라인을 정하세요.")
    elif doom_alive and doom_alive["alive"] and duration > float(h2["endSec"]):
        cause = {"group": "파멸비늘 미처치", "code": "DOOMSCALE_ALIVE", "confidence": "likely",
                 "label": f"약화된 파멸비늘 {doom_alive['alive']}/{doom_alive['total']}마리 2심장 끝까지 생존 → {stage_at(duration - 0.5, hearts, p3)} {mmss(duration)} 전멸"}
        cause["next"] = NEXT["doomscale_alive"]
    elif h1_short and len(hearts) < KILL_HEARTS_MYTHIC:
        cause = {"group": "1심장 딜 미달", "code": "HEART1_DPS", "confidence": "likely",
                 "label": f"1심장 종료 보스 {h1_hp:.1f}% (공략 66%) → {stage_at(duration - 0.5, hearts, p3)} {mmss(duration)} 전멸"}
        cause["next"] = NEXT["heart1_dps"]
    elif mythic and duration >= TIME_LIMIT_SEC:
        cause = {"group": "시간 초과(딜 부족)", "code": "TIME_LIMIT", "confidence": "likely",
                 "label": f"{mmss(duration)} 전멸 · 신화 킬은 {KILL_TIME_MYTHIC} → 시간 안에 못 잡음 (딜 부족)"}
        cause["next"] = "3심장(9:43) 전에 보스를 더 깎아야 합니다: 1심장 66%·2심장 40%를 먼저 확인하고, 3심장에 블러드·물약."
    elif len(hearts) >= KILL_HEARTS_MYTHIC and diff == 16:
        cause = {"group": "3심장 후 마무리 실패", "code": "LATE_DPS", "confidence": "unknown",
                 "label": f"{len(hearts)}심장 후 {mmss(duration)} 전멸 · 확정 실패 없음 → 딜 부족 의심"}
        cause["next"] = "3심장 직후 쿨기·물약을 몰아서 마무리 딜을 당기세요."
    elif max((len(v) for k, v in dwin.items() if k != "wave"), default=0) >= 3:
        win = max((k for k in dwin if k != "wave"), key=lambda k: len(dwin[k]))
        title, advice = DEATH_WINDOWS[win]
        cause = {"group": f"{title} 사망", "code": "WINDOW_" + win.upper(), "confidence": "likely",
                 "label": f"{title} 구간 사망 {len(dwin[win])}명 (첫 {dwin[win][0][0]} {mmss(dwin[win][0][1])}) → {mmss(duration)} 전멸"}
        cause["next"] = advice
    else:
        cause = {"group": "원인 미확정", "code": "UNKNOWN", "confidence": "unknown",
                 "label": f"{len(hearts)}심장 · {mmss(duration)} 전멸 · 확정 실패 없음"}
        cause["next"] = pre_collapse_txt(deaths, col_start if col_start is not None else duration) or "붕괴 직전 10초를 직접 확인하세요."
    if reset_at is not None and result != "kill" and not (tank_chain or fang_chain or roar_chain or vchain or lake_chain or pus_chain
                                                          or (_cry_root and float(_cry_root["sec"]) < float(reset_at))):   # 1.0.34 절규가 리셋보다 먼저면 절규가 뿌리
        # 1.0.30 리셋 (일부러 똥물) · 뿌리는 리셋 전에서
        pre = [d for d in deaths if float(d.get("sec") or 0) < reset_at - 0.5]
        def _sp_of(d):
            lh = d.get("lastHit") or {}
            return lh.get("canonicalMechanic") or lh.get("spellName") or "?"
        # 1.0.30 리셋 전에 한두 명이 따로 빠져 죽었으면 그게 뿌리
        _fall = [r for r in _lake_pre if float(r["sec"]) < reset_at - 0.5 and not r.get("reset")
                 and reset_at - float(r["sec"]) <= RESET_ROOT_SEC]
        _fall_dead = [r for r in _fall if r.get("died") is not None and float(r["died"]) < reset_at]
        _fall_txt = ""
        _fall_at = float(_fall[0]["sec"]) if _fall_dead else None
        if _fall_dead:
            _fn = list(dict.fromkeys(r["name"] for r in _fall))
            _fall_txt = (f"{mmss(_fall[0]['sec'])} 똥물에 빠짐 " + "·".join(_fn[:3])
                         + f" (빠진 채 사망 {len({r['name'] for r in _fall_dead})}명) → ")
        cause = {"group": "똥물에 빠짐 → 리셋" if _fall_txt else "리셋", "code": "LAKE_FALL_RESET" if _fall_txt else "LAKE_RESET",
                 "confidence": "likely",
                 "label": (_fall_txt + f"{mmss(reset_at)} 똥물 {reset_n}명 (리셋) → {stage_at(duration - 0.5, hearts, p3)} {mmss(duration)} 전멸"
                           + (f" · 리셋 전 사망 {len(pre)}명 (첫 {short(pre[0].get('name'))} {mmss(pre[0].get('sec'))} {_sp_of(pre[0])})" if pre else ""))}
        near = [d for d in pre if float(d.get("sec") or 0) >= reset_at - PRE_COLLAPSE_SEC * 2]
        cause["next"] = (("리셋 전 사망: " + " · ".join(f"{mmss(d.get('sec'))} {short(d.get('name'))}({_sp_of(d)})" for d in near[:5])
                          + (" …" if len(near) > 5 else "") + " → 맨 앞 기술부터 막기") if near
                         else "리셋 전에 확정 실패 없음 · 리셋 콜 이유를 공대에서 확인")
        _fs = fm.get("sec") if fm.get("sec") is not None else (dwin["wave"][0][1] if dwin["wave"] else None)
        if _fall_txt:
            first = (f"{stage_at(_fall[0]['sec'], hearts, p3)} {mmss(_fall[0]['sec'])} 똥물에 빠짐 "
                     + "·".join(list(dict.fromkeys(r["name"] for r in _fall))[:3]) + f" (빠진 채 사망 {len({r['name'] for r in _fall_dead})}명) [확정]")
            first_kind = "venom_lake"
            cause["next"] = NEXT["venom_lake"]
        elif (_fs is None or float(_fs) >= reset_at - 0.5 or reset_at - float(_fs) > RESET_ROOT_SEC or str(first).startswith("붕괴(")
              or (fm.get("kind") == "unchecked_rage" and RAGE_ROUTINE[0] <= float(fm.get("sec") or 0) <= RAGE_ROUTINE[1])):
            # 1.0.30 리셋보다 30초 넘게 앞선 사망은 리셋 이유로 보지 않음
            first = (f"리셋({mmss(reset_at)}) 전 확정 실패 없음"
                     + (f" · 리셋 전 첫 사망 {short(pre[0].get('name'))} {mmss(pre[0].get('sec'))} ({_sp_of(pre[0])}) [추정]" if pre else ""))
            first_kind = None
    # 1.0.31 똥물 리셋은 대부분 살무사가 나오거나 누가 먼저 죽어서 → 리셋 앞 원인을 고른다
    #  · 1심장 전 살무사 1마리는 보통 딜로 잡음 · 2마리 넘게 나오면 실패로 보고 똥물 → 알 특임 실패가 뿌리
    #  · 알방 가기 전 2명 넘게 죽으면 알방 딜이 모자라 실패 → 그 사망들이 뿌리
    #  · 사망 원인 예: 1페 유령의 똬리 안 들어옴 · 알 특임 파도/충돌 → 살무사 · 심장 때 바닥 · 돔 안 들어옴 /
    #    알방 송곳니 끊기 타이밍 · 광폭 · 차단 실패 · 힐 부족 · 바닥
    _RR = _R_reset if (_R_reset and _R_reset.get("reset") and result != "kill") else None
    _code0 = str(cause.get("code") or "")
    # 1.5.1: 똥물에 빠진 사람보다 먼저 알 든 사람이 죽어 살무사가 나오고 그 살무사에게 사람이 죽었으면
    #   똥물 빠짐보다 그 알이 뿌리 (4:19 알 든 채 사망 → 4:22 살무사에게 사망 → 4:33 똥물 → 4:49 리셋)
    _fall_at0 = _fall_at if _code0 == "LAKE_FALL_RESET" else None
    _vct = (float(vchain["triggerSec"] if vchain.get("triggerSec") is not None else vchain["sec"]) if vchain else None)
    if (_RR and (_code0 in RESET_ROOT_CODES or _code0.startswith("WINDOW_") or _fall_at0 is not None)
            and not (_vct is not None and _vct >= float(_RR["sec"]) - 0.5)):   # 리셋 뒤 살무사로 이미 잡은 판정은 그대로
        R = float(_RR["sec"])
        # 리셋에 가장 가까운 살무사 줄 (25초 간격으로 이어진 무리)
        _vc = [c for c in ((vr or {}).get("clusters") or [])
               if float(c["triggerSec"] if c.get("triggerSec") is not None else c["sec"]) < R]
        _chain = []
        for c in _vc:
            if _chain and float(c["sec"]) - float(_chain[-1]["sec"]) > VIPER_BEFORE_COLLAPSE_SEC:
                _chain = []
            _chain.append(c)
        _ct = (lambda c: float(c["triggerSec"] if c.get("triggerSec") is not None else c["sec"]))
        if _chain and R - _ct(_chain[-1]) > RESET_VIPER_STALE_SEC:
            _chain = []   # 1분 넘게 지난 살무사는 처리된 것으로 봄
        nV = sum(int(c.get("count") or 1) for c in _chain)
        _egg_start = float(h1["endSec"]) if h1 and h1.get("endSec") is not None and _heart_done(h1) else None
        _cut = min(R, _egg_start) if _egg_start is not None else R
        D = [d for d in deaths if float(d.get("sec") or 0) < _cut - 0.5]
        _rs_txt = f"{mmss(R)} 똥물 {_RR['n']}명 (리셋) → {stage_at(duration - 0.5, hearts, p3)} {mmss(duration)} 전멸"
        _vkill = [d for d in deaths if _chain and _ct(_chain[0]) <= float(d.get("sec") or 0) < R
                  and "살무사" in str((d.get("lastHit") or {}).get("sourceName") or "")]   # 살무사에게 죽음 = 못 잡음
        if _chain and _v_col is not None and _ct(_chain[0]) > float(_v_col) + 1.0:
            _chain, nV, _vkill = [], 0, []   # 몰살이 먼저 시작됐으면 그 뒤 살무사는 결과
        if _fall_at0 is not None and not (_chain and _ct(_chain[0]) < _fall_at0 and (_vkill or _chain[0].get("diedHolding"))):
            pass   # 똥물 빠짐이 먼저 (또는 살무사가 사람을 안 죽임) → 똥물 빠짐 판정 그대로
        elif _chain and (nV >= RESET_VIPER_MIN or R - _ct(_chain[-1]) <= RESET_VIPER_QUICK_SEC or _vkill):
            c0 = _chain[0]
            if True:
                cause = {"group": EGG_VIPER_KIND, "code": "EGG_VIPER",
                         "confidence": "verified" if c0.get("trigger") in ("wave", "burst", "break") or c0.get("diedHolding") else "likely",
                         "label": (f"{_trigger_txt(c0)} → 살무사 {nV}마리 ({mmss(c0['sec'])}~)"
                                   + (f" → 1심장 {h1_hp:.1f}% 미달" if h1_short and h1 and float(h1.get("startSec") or 0) > float(c0["sec"]) else "")
                                   + (f" → 살무사에게 {len(_vkill)}명 사망" if _vkill else "")
                                   + " → " + _rs_txt),
                         "next": (NEXT["egg_ground"] if c0.get("trigger") == "ground"
                                  else NEXT["egg_died"] if c0.get("diedHolding") else NEXT["egg_viper"])}
                first = f"{stage_at(_ct(c0), hearts, p3)} {mmss(_ct(c0))} {_trigger_txt(c0)} → 살무사 {nV}마리 [{CONF[cause['confidence']]}]"
                first_kind = "egg_viper"
        elif len(D) >= RESET_PRE_DEATHS and _fall_at0 is None:
            from collections import Counter as _C
            def _sp(d):
                lh = d.get("lastHit") or {}
                n = str(lh.get("canonicalMechanic") or lh.get("spellName") or "?")
                if n == "곪은 폭발":
                    return "흉물 돔 밖(곪은 폭발)"
                if n in ("근접 공격", "근접") and lh.get("sourceName"):
                    return f"{short(lh.get('sourceName'))} 근접"
                return n
            _cnt = _C(_sp(d) for d in D)
            _sum = " · ".join(f"{k} {v}" for k, v in _cnt.most_common(4))
            _where = "알방 전" if _egg_start is not None and _egg_start <= R else "리셋 전"
            cause = {"group": "리셋 전 사망 2명+", "code": "PRE_RESET_DEATHS", "confidence": "likely",
                     "label": (f"{_where} 사망 {len(D)}명 ({_sum})"
                               + (" → 알방 딜 부족" if _where == "알방 전" else "")
                               + (f" · 살무사 {nV}마리" if _chain else "")
                               + " → " + _rs_txt),
                     "next": ("알방 가기 전에 죽지 않기 (2명 넘게 죽으면 알방 딜이 모자람) · 먼저 죽은 기술: "
                              + " · ".join(f"{mmss(d.get('sec'))} {short(d.get('name'))}({_sp(d)})" for d in D[:4])
                              + (" …" if len(D) > 4 else ""))}
            first = (f"{stage_at(D[0].get('sec'), hearts, p3)} {mmss(D[0].get('sec'))} {short(D[0].get('name'))} 사망 ({_sp(D[0])})"
                     f" · {_where} 사망 {len(D)}명 [추정]")
            first_kind = "pre_reset_deaths"
    # 1.6.0 (사용자 12/31) 리셋은 그 전에 원인이 있어서 하는 것 → 리셋 전 신호를 다시 읽어 뿌리를 찾음
    #   ① 풀 시작부터 최대 생명력이 공대 중앙값의 절반 아래인 사람이 리셋 전에 죽음 (12/28 6트 35%)
    #   ② 리셋 전 사망 2번+ (같은 사람이 전투부활 뒤 또 죽은 것도 셈)
    #   ③ 유체 · 꼬리 평타가 10초 안에 3명 넘게 → 탱이 안 붙음 ④ 부식의 파도 한 번에 4명 넘게 ⑤ 공대 피 중앙값 40% 아래
    _probe = None
    if _RR and result != "kill" and raw.get("path"):
        try:
            _probe = reset_probe(raw["path"], str(raw.get("startTs") or ""), float(_RR["sec"]))
        except Exception:
            _probe = None
    reset_signals = []
    if _probe and _probe.get("available"):
        R = float(_RR["sec"])
        _rs_txt = f"{mmss(R)} 똥물 {_RR['n']}명 (리셋) → {stage_at(duration - 0.5, hearts, p3)} {mmss(duration)} 전멸"
        _mx = _probe["pullMaxHp"]
        _med = sorted(_mx.values())[len(_mx) // 2] if len(_mx) >= 8 else None
        _low = sorted(((n, m) for n, m in _mx.items() if _med and m < PULL_LOW_HP_SHARE * _med), key=lambda x: x[1])
        _pd = [(t, n) for t, n, _sp0 in _probe["deaths"] if t < R - 0.5]
        _dsp = {(t, n): sp for t, n, sp in _probe["deaths"]}
        _dn = {}
        for t, n in _pd:
            _dn.setdefault(n, []).append(t)
        def _last_spell(n, t):
            return str(_dsp.get((t, n)) or "")
        # 평타를 가장 많이 맞은 2명 = 탱 · 그 밖의 사람이 10초 안에 2명 넘게 맞으면 탱이 안 붙은 것
        _tanks = {n for n, _c in sorted((_probe.get("meleeCount") or {}).items(), key=lambda kv: -kv[1])[:2]}
        _tl = [(k, v - _tanks) for k, v in sorted(_probe["melee"].items()) if len(v - _tanks) >= TANKLESS_NONTANK_MIN]
        _wv = [(k, v) for k, v in sorted(_probe["waves"].items()) if len(v) >= RESET_WAVE_MIN]
        _hpk = min(_probe["raidHp"].items(), key=lambda kv: kv[1]) if _probe["raidHp"] else None
        if _low:
            reset_signals.append("풀 시작 최대 생명력 낮음 " + " · ".join(f"{n} {m / 10000:.0f}만 ({100 * m / _med:.0f}%)" for n, m in _low[:3]))
        if _pd:
            _dl = list(_dn.items())
            reset_signals.append(f"리셋 전 사망 {len(_pd)}번 " + " · ".join(
                f"{n}" + (f" {len(ts)}번" if len(ts) > 1 else "") + " (" + ", ".join(mmss(t) for t in ts) + ")" for n, ts in _dl[:4])
                + (" …" if len(_dl) > 4 else ""))
        if _tl:
            reset_signals.append("유체·꼬리 평타가 탱 말고 " + " · ".join(f"{mmss(k)}~ {len(v)}명" for k, v in _tl[:3]) + " (탱이 안 붙음?)")
        if _wv:
            reset_signals.append("부식의 파도 " + " · ".join(
                f"{mmss(k)} {len(v)}명" + (f" ({wave_origin(_probe.get('waveCasts'), k)})" if wave_origin(_probe.get("waveCasts"), k) else "")
                for k, v in _wv[:3]))
        if _hpk:
            reset_signals.append(f"공대 피 최저 {_hpk[1]:.0f}% ({mmss(_hpk[0])})" + (" ⚠" if _hpk[1] < RESET_RAID_HP_LOW else ""))
        _code1 = str(cause.get("code") or "")
        if _code1 in ("LAKE_RESET", "PRE_RESET_DEATHS", "UNKNOWN"):
            _lowdead = [(n, m) for n, m in _low if n in _dn]
            if _lowdead:
                n, m = _lowdead[0]
                ts = _dn[n]
                _how = " → ".join(f"{mmss(t)} 사망" + (f" ({_last_spell(n, t)})" if _last_spell(n, t) else "") for t in ts)
                cause = {"group": "풀 시작 생명력 낮음 → 사망 → 리셋", "code": "PULL_LOW_HP", "confidence": "verified",
                         "label": (f"{n} 풀 시작 최대 생명력 {m / 10000:.0f}만 (공대 중앙값 {_med / 10000:.0f}만의 {100 * m / _med:.0f}%) → "
                                   + _how + (" (전투부활 뒤 또)" if len(ts) > 1 else "") + " → " + _rs_txt),
                         "next": NEXT["pull_low_hp"]}
                first = f"풀 시작 {n} 최대 생명력 {100 * m / _med:.0f}% → {stage_at(ts[0], hearts, p3)} {mmss(ts[0])} 사망 [확정]"
                first_kind = "pull_low_hp"
            elif len(_pd) >= RESET_PRE_DEATHS and _code1 != "PRE_RESET_DEATHS":
                cause = {"group": "리셋 전 사망 2명+", "code": "PRE_RESET_DEATHS", "confidence": "likely",
                         "label": (f"리셋 전 사망 {len(_pd)}번 (" + " · ".join(
                             f"{n} {mmss(t)}" + (f" {_last_spell(n, t)}" if _last_spell(n, t) else "") for t, n in _pd[:4]) + ") → " + _rs_txt),
                         "next": "리셋 전에 죽은 기술부터 막기 · 전투부활 뒤 바로 또 죽으면 리셋 콜이 나옴"}
                t0, n0 = _pd[0]
                first = f"{stage_at(t0, hearts, p3)} {mmss(t0)} {n0} 사망" + (f" ({_last_spell(n0, t0)})" if _last_spell(n0, t0) else "") + f" · 리셋 전 사망 {len(_pd)}번 [추정]"
                first_kind = "pre_reset_deaths"
            elif _tl and _code1 != "PRE_RESET_DEATHS":
                k, v = _tl[0]
                cause = {"group": "유체·꼬리에 탱 없음 → 리셋", "code": "TANKLESS_ADDS", "confidence": "likely",
                         "label": f"{mmss(k)}~ 유체·꼬리 평타 {len(v)}명 (탱이 안 붙음) → " + _rs_txt,
                         "next": NEXT["tankless_adds"]}
                first = f"{stage_at(k, hearts, p3)} {mmss(k)}~ 유체·꼬리 평타 {len(v)}명 [추정]"
                first_kind = "tankless_adds"
    # 1.5.0 3페 뱀의 물어뜯기를 정원(3)보다 많이 흡수 → 리셋 · 붕괴 (6:42 13명 → 6:48 똥물 리셋)
    #   흡수한 사람은 13초 뒤 불안정한 정화가 터져 옆 사람까지 맞힘 → 정원 넘게 먹으면 공대가 못 버팀
    if result != "kill" and mythic and raw.get("available") and (str(cause.get("code") or "") in RESET_ROOT_CODES | {"LAKE_FALL_RESET", "PRE_RESET_DEATHS"}
                                                                 or str(cause.get("code") or "").startswith("WINDOW_")):
        _end = reset_at if reset_at is not None else (col_start if col_start is not None else duration)
        _over = [b for b in bite_soak_review(raw) if len(b["names"]) > BITE_SOAK_PLAN
                 and 0.0 <= float(_end) - float(b["sec"]) <= RESET_ROOT_SEC]
        if _over:
            b0 = _over[-1]
            _pur = [d for d in deaths if float(d.get("sec") or 0) >= float(b0["sec"])
                    and str((d.get("lastHit") or {}).get("spellName") or "") == "불안정한 정화"]
            cause = {"group": "물어뜯기 흡수 인원 초과", "code": "BITE_OVERSOAK", "confidence": "likely",
                     "label": (f"뱀의 물어뜯기 {mmss(b0['sec'])} {len(b0['names'])}명 흡수 (정원 탱 포함 {BITE_SOAK_PLAN}명)"
                               + (f" → {mmss(reset_at)} 똥물 {reset_n}명 (리셋)" if reset_at is not None
                                  else f" → 붕괴 ({mmss(col_start)})" if col_start is not None else "")
                               + (f" → 불안정한 정화로 {len(_pur)}명 사망" if _pur else "")
                               + f" → {stage_at(duration - 0.5, hearts, p3)} {mmss(duration)} 전멸"),
                     "next": NEXT["bite_oversoak"]}
            first = f"{stage_at(b0['sec'], hearts, p3)} {mmss(b0['sec'])} 뱀의 물어뜯기 {len(b0['names'])}명 흡수 (정원 {BITE_SOAK_PLAN}) [확정]"
            first_kind = "bite_oversoak"
    # 1.5.2 (12/28 1트 7:45~7:50): 석회화한 시체의 뿌리가 흉물 곪은 폭발 돔 밖인 판
    #   7:45 곪은 폭발 돔 밖 2명(그중 물어뜯기 대상) → 7:46 물어뜯기 대상 → 7:47 대상 사망 → 석회화한 시체 → 7:48~7:49 14명
    #   폭발을 맞은 사람이 2명이라 폭발 자체는 실패 기준(3명)에 못 미치지만, 대상이 폭발 + 물어뜯기를 같이 맞아 죽은 것
    if result != "kill" and mythic and raw.get("available") and str(cause.get("code") or "") == "CALCIFIED_CORPSE":
        _cf = [f for f in failures if f.get("kind") == "calcified_corpse" and f.get("sec") is not None
               and not f.get("targetDeadBeforeApply")]
        _hit = None
        for f in _cf:
            _tg = short(f.get("target"))
            for c in pus_rows:
                if _tg and _tg in (c.get("hits") or []) and 0.0 <= float(f["sec"]) - float(c["sec"]) <= PUS_BITE_SEC:
                    _hit = (c, f)
                    break
            if _hit:
                break
        if _hit:
            c, f = _hit
            _tg = short(f.get("target"))
            _others = [n for n in c["hits"] if n != _tg]
            _cd = [d for d in deaths if float(d.get("sec") or 0) >= float(f["sec"])
                   and str((d.get("lastHit") or {}).get("spellName") or "") == "석회화한 시체"]
            _span = ""
            if _cd:
                _a, _b = mmss(_cd[0].get("sec")), mmss(_cd[-1].get("sec"))
                _span = f" ({_a}~{_b})" if _a != _b else f" ({_a})"
            cause = {"group": "흉물 곪은 폭발 (돔 밖)", "code": "PUS_DOME", "confidence": "verified",
                     "label": (f"{mmss(c['sec'])} 흉물 곪은 폭발 돔 밖 {_tg}" + (f"·{'·'.join(_others[:2])}" if _others else "")
                               + f" → 물어뜯기 대상 {_tg} 사망 → 석회화한 시체 {mmss(f['sec'])}"
                               + (f" → {len(_cd)}명 사망{_span}" if _cd else "")
                               + f" → {stage_at(duration - 0.5, hearts, p3)} {mmss(duration)} 전멸"),
                     "next": NEXT["pus_bite"]}
            first = f"{stage_at(c['sec'], hearts, p3)} {mmss(c['sec'])} 흉물 곪은 폭발 돔 밖 {_tg} (물어뜯기 대상) [확정]"
            first_kind = "pus_bite"
    # 1.5.0 붕괴가 역병의 핏줄인데 송곳니 줄 끊을 때 공대 피가 낮았으면 그걸 붙여 적음 (12/17 8트 36% · 킬 판 77~80%)
    if result != "kill" and mythic and raw.get("available") and spells and max(spells.items(), key=lambda kv: kv[1])[0] == "역병의 핏줄" \
            and str(cause.get("code") or "") != "FANG_LATE":
        _low = [x for x in fang_review(raw) if x.get("hpMed") is not None and x["hpMed"] < FANG_LOW_HP]
        if _low:
            cause["label"] = str(cause.get("label") or "") + f" · 송곳니 줄 {mmss(_low[0]['sec'])} 첫 핏줄 틱 뒤 공대 피 중앙 {_low[0]['hpMed']:.0f}% (킬 판 77~80%)"
            cause["next"] = (str(cause.get("next") or "") + " · 송곳니 줄은 공대 피를 채운 뒤 끊기 (공대 생존기를 끊는 콜에 맞추기)").lstrip(" ·")
    # 1.0.33 (공대 피드백) 사이페 똬리 조원 빠짐 → 똬리 사망 2명+ → 막페 인원 부족 · 리셋/리셋 전 사망보다 앞선 뿌리
    if result != "kill" and (str(cause.get("code") or "") in RESET_ROOT_CODES | {"LAKE_FALL_RESET", "PRE_RESET_DEATHS"}
                             or str(cause.get("code") or "").startswith("WINDOW_")):
        _raw2 = dict(raw or {})
        _raw2["deathSecs"] = {}
        for d in deaths:
            _raw2["deathSecs"].setdefault(short(d.get("name")), float(d.get("sec") or 0))
        _cs = soul_coil_review(_raw2, mythic, duration)
        _sh = (_cs or {}).get("short") or []
        if _sh:
            s0 = _sh[0]
            def _is_coil(d):
                lh = d.get("lastHit") or {}
                return "유령의 똬리" in str(lh.get("canonicalMechanic") or lh.get("spellName") or "")
            _cd = [d for d in deaths if _is_coil(d)
                   and float(s0["sec"]) - 0.5 <= float(d.get("sec") or 0) <= float(_cs["slams"][-1]) + COIL_DEATH_AFTER]
            if len(_cd) >= COIL_DEATHS_MIN:
                _tail = f"{stage_at(duration - 0.5, hearts, p3)} {mmss(duration)} 전멸" + (f" · 보스 HP {end_hp:.1f}%" if end_hp is not None else "")
                # 똬리 구간 안에서 바로 무너졌으면 「막페 인원 부족」이 아니라 그 자리 전멸 (예: 6:12 사이페에서 바로 전멸)
                _late = duration - float(_cs["slams"][-1]) > COIL_LATE_WIPE_SEC
                cause = {"group": "사이페 똬리 조원 빠짐", "code": "COIL_SHORT",
                         "confidence": "verified" if len(s0["missing"]) >= 3 else "likely",
                         "label": (f"사이페 똬리 {s0['no']}타 {mmss(s0['sec'])} 조원 {len(s0['missing'])}명 안 들어감"
                                   f" ({' '.join(s0['missing'][:5])}) · 소킹 {s0['n']}명"
                                   f" → 똬리 사망 {len(_cd)}명 ({mmss(_cd[0].get('sec'))}~{mmss(_cd[-1].get('sec'))})"
                                   + (" → 막페 인원 부족" if _late else "") + f" → {_tail}"),
                         "next": ("막페 들어가기 전 사이페 똬리: 알 들고 자기 조(엑스 · 동그라미 · 해골) 차례에 다 들어가서 소킹 · "
                                  f"한 명이라도 빠지면 들어간 사람이 더 맞아 힐이 밀리고 똬리에 터짐 ({s0['no']}타 빠진 사람: "
                                  + " ".join(s0["missing"][:6]) + ")")}
                first = (f"{stage_at(s0['sec'], hearts, p3)} {mmss(s0['sec'])} 사이페 똬리 {s0['no']}타 조원 "
                         f"{len(s0['missing'])}명 안 들어감 ({' '.join(s0['missing'][:5])}) [{CONF[cause['confidence']]}]")
                first_kind = "coil_short"
    # 1.0.34 시간 한계까지 버틴 전멸 = 시간 초과 (실제 로그: 10:11 전멸 · 보스 HP 0.02% · 10:02 공대 전체 똥물)
    #   리셋 · 리셋 전 사망 · 똥물로 적지 않음 (그 똥물은 시간 한계에서 일어난 일)
    if (mythic and result != "kill" and duration >= TIME_LIMIT_SEC
            and str(cause.get("code") or "") in RESET_ROOT_CODES | {"LAKE_FALL_RESET", "PRE_RESET_DEATHS", "VENOM_LAKE"}
            and (reset_at is None or float(reset_at) >= TIME_LIMIT_SEC - 8.0)):
        _hp_txt = (f" · 보스 HP {float(end_hp):.2f}%" if end_hp is not None and float(end_hp) < 1.0
                   else f" · 보스 HP {float(end_hp):.1f}%" if end_hp is not None else "")
        cause = {"group": "시간 초과(딜 부족)", "code": "TIME_LIMIT", "confidence": "likely",
                 "label": f"{mmss(duration)} 전멸{_hp_txt} · 신화 킬은 {KILL_TIME_MYTHIC} → 시간 안에 못 잡음 (딜 부족)",
                 "next": "3심장(9:43) 전에 보스를 더 깎아야 합니다: 1심장 66%·2심장 40%를 먼저 확인하고, 3심장에 블러드·물약.",
                 "chainDone": True}
        first = f"시간 한계 {mmss(duration)}{_hp_txt} [추정]"
        first_kind = None
    if col_start is not None and not cause.get("chainDone") and cause.get("code") not in ("LAKE_RESET", "LAKE_FALL_RESET", "PRE_RESET_DEATHS", "COIL_SHORT"):
        before = [d for d in deaths if float(d.get("sec") or 0) < float(col_start)]
        if before:
            cause["label"] += f" · 붕괴 전 사망 {len(before)}명 (첫 {short(before[0].get('name'))} {mmss(before[0].get('sec'))})"
    cause_line = f"{cause['label']} [{CONF[cause['confidence']]}]"

    # 4. 딜 = 심장 진도
    bits = []
    if result == "kill":
        bits.append("킬")
    elif not hearts:
        bits.append("심장 전 전멸" + (f" · 보스 HP {end_hp:.1f}%" if end_hp is not None else ""))
    if h1_hp is not None:
        if mythic:
            gap = h1_hp - HEART1_HP_LINE
            bits.append(f"1심장 종료 {h1_hp:.1f}% ({'미달 ' + format(gap, '+.1f') + '%p' if gap > 0 else '66% 통과'})")
        else:
            bits.append(f"1심장 종료 {h1_hp:.1f}%")
    if h1_cut:
        bits.append(f"1심장 도중 전멸 ({mmss(h1.get('startSec'))} 시작 · {float(h1.get('durationSec') or 0):.0f}초 만) · 딜 판정 안 함")
    if h2 and not _heart_done(h2):
        bits.append(f"2심장 도중 전멸 ({mmss(h2.get('startSec'))} 시작) · 딜 판정 안 함")
    elif h2 and h2.get("endBossHpPct") is not None:
        _h2 = float(h2['endBossHpPct'])
        bits.append(f"2심장 종료 {_h2:.1f}%" + ((" ⚠" if _h2 > HEART2_HP_WARN else "") + " (다른 공대 약 40%)" if mythic else ""))
    if doom_alive:
        bits.append(f"파멸비늘 {doom_alive['total'] - doom_alive['alive']}/{doom_alive['total']} 처치" + (" ⚠" if doom_alive["alive"] else ""))
    if result != "kill" and mythic and end_hp is not None:
        ref = ref_hp_at(duration)
        if ref is not None:
            bits.append(f"같은 시각 다른 공대 전멸 HP 중앙 {ref:.0f}% (우리 {end_hp - ref:+.0f}%p)")
    if result != "kill" and hearts and mythic:
        bits.append(f"신화 킬 참고 {KILL_TIME_MYTHIC}")
    if result == "kill" and proj:
        bits.append(proj)
    if hearts and not bits:
        bits.append(f"{len(hearts)}심장 도달")
    dps = " · ".join(bits)
    # 확정 실패로 원인을 잡았어도 딜 미달이면 다음 풀에 한 줄 더
    if h1_short and cause.get("code") not in ("HEART1_DPS", "HEART1_LAKE", "KILL", "PUS_DOME", "LAKE_RESET", "LAKE_FALL_RESET", "CRY_MISS"):
        cause["next"] += " / " + NEXT["heart1_dps"]

    extra = []
    notes = []   # V1.8 화면 「참고」 줄
    for h in hearts:
        hp_txt = (f" · 보스 {float(h['startBossHpPct']):.1f}%→{float(h['endBossHpPct']):.1f}%"
                  if h.get("startBossHpPct") is not None and h.get("endBossHpPct") is not None else "")
        dps_txt = f" · 심장 딜 {float(h['heartDps']) / 1e6:.1f}M/s" if h.get("heartDps") else ""
        extra.append(f"심장   {h.get('index')}심장 {mmss(h.get('startSec'))}~{mmss(h.get('endSec'))}{hp_txt}{dps_txt}")
    if reset_signals:   # 1.6.0 리셋 전 신호
        extra.append("리셋전 " + " · ".join(reset_signals))
    cr = cry_review(raw, {r.get("guid"): short(r.get("name")) for r in ((facts or {}).get("roster") or [])})
    if raw.get("available") and (cr["kicks"] or cr["misses"]):
        extra.append("절규   " + cr["line"])
        if cr["groups"]:
            extra.append("절규조 " + " · ".join(cr["groups"]))
        for _g in cry_grid_lines(cr, log_owner(meta, facts)):
            extra.append("절규쫄 " + _g)
        _mine = my_cry_line(cr, log_owner(meta, facts))
        if _mine:
            extra.append("내 차단 " + _mine)
        if cr.get("lateLine"):
            extra.append("절규   " + cr["lateLine"])
            notes.append("절규 " + cr["lateLine"])
        if cr.get("castSecs"):
            extra.append(f"절규   놓친 시전 길이 실측 {cr['castSecs'][0]:.1f}초" + (f"~{cr['castSecs'][-1]:.1f}초" if len(cr["castSecs"]) > 1 else "")
                         + " (늦은 차단 기준을 이 값으로 바꿀 수 있음)")
            notes.append(extra[-1].replace("절규   ", "절규 ", 1))
    if any(dwin.values()):
        extra.append("사망 구간 " + " · ".join(f"{DEATH_WINDOWS[k][0]} {len(v)}" for k, v in dwin.items() if v)
                     + (" (파도: " + ", ".join(f"{n} {mmss(t)}" for n, t in dwin["wave"][:3]) + ")" if dwin["wave"] else ""))
    if acid_done:
        extra.append(f"유체   광폭 산성 배출 {len(acid_done)}회 (" + ", ".join(mmss(a["sec"]) for a in acid_done[:4]) + ") → 유체 딜·CC 확인")
    _mal = malice_line(malice_review(raw, deaths)) if (raw.get("available") and mythic) else None
    if _mal:
        extra.append("악의   " + _mal.replace("감시관 악의 ", "감시관 ", 1))
    if cr.get("missNth"):
        extra.append("절규짤 놓친 순번 " + " · ".join(f"{k} {v}" for k, v in sorted(cr["missNth"].items())))
    wk = raw.get("weakness") or []
    _be_line = (big_egg_timeline_line(big_egg_review(raw, hearts, deaths, duration, plan=rplan), wk, rplan)
                if (raw.get("available") and mythic) else None)
    if _be_line:
        extra.append("알     " + _be_line)
    elif wk and mythic:
        extra.append(f"알     큰 알 가마솥(결함: 약화) 첫 {mmss(wk[0]['sec'])}"
                     + ((" ⚠ 늦음" if egg_late else " ✅") + f" (계획 {mmss(plan_put)}쯤)" if plan_put is not None else ""))
    # 1.0.19 공대 계획 · 남쪽 구역
    if mythic and raw.get("available"):
        extra.append("계획   " + RP.plan_line(rplan))
    sr = south_review(raw, duration, rplan) if (raw.get("available") and mythic) else None
    # 1.4.0 1페 2차 알 파도 배치 · 3페 물어뜯기 흡수 인원
    se = second_egg_review(raw) if (raw.get("available") and mythic) else None
    if se:
        extra.append("2차알  " + se["line"])
    bites = bite_soak_review(raw) if (raw.get("available") and mythic) else []
    if bites:
        extra.append("물어뜯기 흡수 " + " · ".join(
            f"{mmss(b['sec'])} {len(b['names'])}명 ({', '.join(b['names'])})" + (" ⚠" if len(b["names"]) > BITE_SOAK_PLAN else "")
            for b in bites) + f" | 인벤 기준 탱 포함 {BITE_SOAK_PLAN}명")
    if sr:
        extra.append("남쪽   " + sr["line"])
        if sr["verdict"] == "bad":
            notes.insert(0, NEXT["south_shield"] if sr["tactic"] in ("shield_first", "shield_two_then_big") else NEXT["south_ooze"])
        # 계획 준수와 잔여 유체 관리 실패는 별개의 피드백이다.
        if sr.get("oozeEnraged") and NEXT["south_ooze"] not in notes:
            notes.insert(0, NEXT["south_ooze"])
    # V1.9 공대 공략 판정 (신화 공략이라 신화에서만)
    plan = {}
    if rplan:
        plan["raidPlan"] = rplan
    if sr:
        plan["south"] = sr
    if raw.get("available") and mythic:
        fr = fang_review(raw)
        for x in fr:
            extra.append("줄     " + x["line"])
        if fr:
            plan["fang"] = [{"sync": x["sync"], "spread": x["spread"], "count": x["count"],
                             "late": [y["name"] for y in x["late"]], "extraTicks": x["extraTicks"]} for x in fr]
        sc = soul_coil_review(raw, mythic, duration)
        if sc:
            extra.append("똬리   " + sc["line"])
            extra.append("똬리조 " + sc["teamLine"])
            plan["coil"] = {"slams": len(sc["slams"]), "ok": sc["ok"], "empty": sc["empty"], "cross": sc["cross"]}
            if sc["empty"] and cause.get("code") not in ("KILL",):
                cause["next"] += f" / 사이페 똬리 {', '.join(str(k) + '타' for k in sc['empty'])}를 아무도 안 맞음: 조 순서(1조 1·4·7 · 2조 2·5·8 · 3조 3·6) 확인."
        pr = potion_review(raw, hearts, facts, duration)
        if pr and (pr["pre"] or pr["pull"] or pr["h2Ok"] or pr["h2Late"] or pr["h3Ok"]):
            extra.append("물약   " + pr["line"])
            plan["potion"] = {k: pr[k] for k in ("dps", "pre", "pull", "h2Ok", "h2Late", "h2None", "h3Ok", "h3None")}
        eb = egg_burst_line(raw, deaths)
        if eb:
            extra.append("알충돌 " + eb)
            plan["eggBurstDeaths"] = [{"name": n, "burst": b, "died": ds} for n, b, ds in egg_burst_deaths(raw, deaths)]
        yp = yolk_pick_review(raw)
        if yp:
            extra.append("노른자 " + yolk_pick_line(yp))
            plan["yolkRepick"] = yp
        if lake_rows:
            extra.append("똥물 " + lake_line(lake_rows))
            plan["venomLake"] = lake_rows
        _pf = [c for c in pus_rows if c["sec"] >= 120 or c["fail"]]
        if _pf:   # 1.0.30 흉물 곪은 폭발 (1심장 직전 2:20 과 실패한 시전)
            extra.append("곪은폭발 " + " · ".join(f"{mmss(c['sec'])} 돔 밖 {len(c['hits'])}명" + (f"(사망 {len(c['killed'])})" if c["killed"] else "")
                                               for c in _pf[:4]) + " (탱 제외)")
            plan["pusBlast"] = pus_rows
        if vr:
            cl = vr["clusters"]
            extra.append(f"살무사 첫 {mmss(cl[0]['sec'])} · {sum(c['count'] for c in cl)}마리 · "
                         + ", ".join(f"{mmss(c['sec'])} {c['count']}마리 ← {_trigger_txt(c)}" for c in cl[:8])
                         + (f" · 석화의 독침 스턴 {vr['stingCount']}번" if vr.get("stingCount") else ""))
            plan["viper"] = {"first": cl[0]["sec"], "chain": bool(vchain),
                             "trigger": (vchain or {}).get("trigger"), "names": (vchain or {}).get("names") or [],
                             "waveCarriers": [n for _s, n in vr["waves"]], "bursts": [n for _s, n in vr["bursts"]],
                             "stuns": [{"sec": m["stunSec"], "target": m["target"], "stunned": m["stunned"]} for m in vr.get("marks") or []]}
            notes[:0] = egg_viper_notes(vr, names=False)   # 화면 참고 칸은 4줄까지라 알·살무사를 앞에 · 누가 = 알 운반 카드
        duty = load_personal_duty()
        # 1.0.19: 개인 임무는 정해 둔 공대 풀에서만 (다른 공대 풀이면 임무 줄 안 씀)
        if duty and duty.get("raidPlans") and roster_names and len(roster_names) >= 10 \
                and (rplan or {}).get("id") not in duty["raidPlans"]:
            duty = None
        be = big_egg_review(raw, hearts, deaths, duration, duty, roster_names, plan=rplan)
        if be:
            plan["bigEgg"] = be
            notes.insert(0, be.get("short") or be["line"])
        # V5.4.2 「알 운반」 카드 (오른쪽 기믹 수행 체크 칸 아래): 차수마다 누가 들었나 · 큰 알
        h1_end = next((float(h["endSec"]) for h in hearts or [] if h.get("endSec") is not None), None)
        hatch = raw.get("bigEggHatch") or []
        room_start = h1_end if h1_end is not None else (hatch[0] - 20 if hatch else None)
        ec = egg_carry_review(raw, deaths, vr, room_start, be, duty_player(duty, roster_names),
                              _col0 if result != "kill" else None)
        if ec:
            plan["eggCarry"] = ec
    ac = obs.get("anguishedCry") or {}
    if not raw.get("available") and (ac.get("startCount") or ac.get("completedCount")):
        extra.append(f"절규   시전 {ac.get('startCount', 0)} · 완료(놓침) {ac.get('completedCount', 0)}")
    ur = (obs.get("uncheckedRage") or {}).get("count")
    if ur:
        rg = raw.get("rage") or []
        extra.append(f"분노   막을 수 없는 분노 {ur}회 (탱 공백)" + (" · " + ", ".join(mmss(t) for t in rg[:6]) if rg else ""))
    cc = (obs.get("calcifiedCorpse") or {}).get("count")
    if cc:
        names = sorted({short(x.get("target") or x.get("player") or x.get("targetName")) for x in (obs.get("calcifiedCorpse") or {}).get("events") or [] if isinstance(x, dict)})
        extra.append(f"석회화 {cc}명" + (f" ({', '.join(n for n in names if n)})" if any(names) else ""))

    return {
        "version": VERSION, "tryNo": meta.get("tryNo"), "durationSec": duration,
        "lines": {"어디까지": reach, "첫 실수": first, "전멸 원인": cause_line, "딜·힐": dps, "다음 풀": cause["next"]},
        "cause": cause, "hearts": len(hearts), "heartWindows": hearts, "extraLines": extra, "notes": notes,
        "cry": {"kicks": len(cr["kicks"]), "misses": len(cr["misses"]), "byPlayer": cr["byPlayer"], "missNth": cr.get("missNth") or {}, "late": len(cr.get("late") or [])},
        "cryCard": cry_card_lines(cr, log_owner(meta, facts)) if raw.get("available") else [],
        "cryGrid": [{"label": r["label"], "by": [c["result"] for c in r["casts"]]} for r in (cr.get("addGrid") or [])] if raw.get("available") else [],
        "secondEgg": se, "biteSoak": bites,
        "myCry": my_cry_line(cr, log_owner(meta, facts)) if raw.get("available") else None,
        "firstKind": first_kind, "heart1EndHp": h1_hp, "rosterNames": sorted({short(r.get("name")) for r in ((facts or {}).get("roster") or [])}), "heart1Short": h1_short, "doomscale": doom_alive, "stages": ulatek_stages(duration, hearts, p3, result == "kill", mythic), "acidCount": len(acid_done), "deathWindows": {k: len(v) for k, v in dwin.items()},
        "plan": plan,
    }


def build_from_dir(try_dir, use_raw: bool = True) -> dict:
    d = Path(try_dir)
    meta = read_json(d / "meta.json")
    mech = read_json(d / "mechanic_review.json")
    raid = read_json(d / "raid_wipe_review.json") or read_json(d / "raid_review.json")
    facts = read_json(d / "raid_facts.json")
    raw = scan_raw(d / str(meta.get("rawFile") or "raw.log.gz"), str(meta.get("startTimestamp") or "")) if use_raw else {}
    return build(meta, mech, raid, facts, raw)
