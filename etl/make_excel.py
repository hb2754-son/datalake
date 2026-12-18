# make_excel.py : 데이터레이크 대신 쓸 연습용 엑셀(가짜 데이터)을 만드는 프로그램
# 시트 5개가 서로 조인되도록 만든다. 전부 가짜 값이고 실행할 때마다 같은 값이 나온다. (seed 고정)
# 실행 : python etl\make_excel.py  →  data\datalake_sample.xlsx 가 만들어진다.
#
# 시트 구성과 조인 키
#   lines          라인 기준정보   (키: line_id)
#   products       제품 기준정보   (키: product_code)
#   equipment      설비 기준정보   (키: equipment_id, line_id로 lines와 조인)
#   production     생산 실적       (equipment_id, product_code로 위 둘과 조인)
#   downtime_log   비가동 이력     (work_date+shift+equipment_id로 production과 조인)
#
# 행 수 : 라인 10 / 제품 100 / 설비 100 / 생산 1,400 / 비가동 이력 1,000여 건 (라인은 10개라서 100행이 되지 않는다)
#
# 작업 순서 : ① 기준정보 3개 만들기 → ② 생산 실적과 비가동 이력 만들기 → ③ 엑셀로 저장 → ④ main에서 순서대로 호출
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent     # 프로젝트 폴더 (D:\S3)
OUT_FILE = ROOT / "data" / "datalake_sample.xlsx"  # 만들어질 엑셀 파일
DAYS = 7                                           # 만들 날짜 수 (2026-12-01부터)
LINE_COUNT = 10                                    # 라인 수
EQUIPMENT_PER_LINE = 10                            # 라인마다 설비 수 (전체 100대)
PRODUCT_COUNT = 100                                # 제품 수
PRODUCT_BASE = ["베어링", "기어", "샤프트", "하우징", "브래킷", "플랜지", "부싱", "커플링", "스프링", "핀"]  # 제품 기본 이름
CATEGORIES = ["부품", "축류", "외장", "체결"]       # 제품 분류
SHIFTS = ["주간", "야간"]                           # 근무조
DOWNTIME_REASONS = ["설비고장", "자재대기", "품질점검", "금형교체", "청소"]  # 비가동 사유


# ① make_master_tables : 기준정보 3개(라인, 제품, 설비)를 만드는 함수
# 역할 : 거의 바뀌지 않는 고정 정보를 표(DataFrame)로 만든다. 라인 10개, 제품 100개, 설비 100대(라인마다 10대)이다.
# 입력 : 없음
# 결과 : (lines 표, products 표, equipment 표) 세 개를 돌려준다.
def make_master_tables():
    plants = ["서울공장", "부산공장"]
    managers = ["김민수", "이지은", "박준호", "최서연", "정우진", "한지민", "오세훈", "윤하늘", "장도윤", "임수빈"]
    lines = pd.DataFrame([
        {"line_id": f"L{n:02d}", "line_name": f"{n}라인", "plant": plants[(n - 1) // 5],
         "manager": managers[n - 1]}
        for n in range(1, LINE_COUNT + 1)
    ])
    products = pd.DataFrame([
        {"product_code": f"P-{n:03d}", "product_name": f"{PRODUCT_BASE[(n - 1) % 10]} {(n - 1) // 10 + 1}형",
         "category": CATEGORIES[(n - 1) % 10 % 4], "unit_cost": random.randrange(500, 10000, 100),
         "std_cycle_sec": random.choice([20, 30, 45, 60, 90])}
        for n in range(1, PRODUCT_COUNT + 1)
    ])
    equipment = pd.DataFrame([
        {"equipment_id": f"EQ-{line_id}-{k:02d}", "line_id": line_id, "equipment_name": f"{line_id} {k}호기",
         "install_date": date(2018 + k % 6, (k % 12) + 1, 1).isoformat(),
         "capacity_per_hour": random.choice([60, 80, 100, 120, 150])}
        for line_id in lines["line_id"] for k in range(1, EQUIPMENT_PER_LINE + 1)
    ])
    return lines, products, equipment


# ② make_production_and_downtime : 생산 실적과 비가동 이력을 만드는 함수
# 역할 : 날짜 x 근무조 x 설비마다 그때 만든 제품 하나의 생산량을 만들고, 비가동 시간을 사유별 이력으로 나눈다.
# 입력 : products(제품 표), equipment(설비 표)
# 결과 : (production 표, downtime_log 표). 이력의 분 합계는 production의 downtime_min과 같다.
def make_production_and_downtime(products, equipment):
    production_rows, downtime_rows = [], []
    event_no = 0
    for n in range(DAYS):
        day = (date(2026, 12, 1) + timedelta(days=n)).isoformat()
        for shift in SHIFTS:
            for equipment_id in equipment["equipment_id"]:
                code = random.choice(list(products["product_code"]))  # 설비마다 그 근무조에 만든 제품
                planned = random.randrange(200, 601, 10)
                produced = int(planned * random.uniform(0.85, 1.05))
                defect = int(produced * random.uniform(0, 0.05))
                downtime = random.choice([0, 0, 0, 10, 20, 40, 60])
                production_rows.append({
                    "work_date": day, "shift": shift, "equipment_id": equipment_id,
                    "product_code": code, "planned_qty": planned, "produced_qty": produced,
                    "defect_qty": defect, "downtime_min": downtime,
                })
                left = downtime  # 비가동 시간을 10분 단위 사건으로 쪼개서 이력에 남긴다
                while left > 0:
                    minutes = min(left, random.choice([10, 20, 30]))
                    event_no += 1
                    downtime_rows.append({
                        "event_id": f"E{event_no:05d}", "work_date": day, "shift": shift,
                        "equipment_id": equipment_id, "reason": random.choice(DOWNTIME_REASONS),
                        "minutes": minutes,
                    })
                    left -= minutes
    return pd.DataFrame(production_rows), pd.DataFrame(downtime_rows)


# ③ save_excel : 표 5개를 시트로 나눠 엑셀 파일 하나로 저장하는 함수
# 역할 : 시트 이름을 표 이름과 같게 해서 data 폴더에 저장한다. 폴더가 없으면 만든다.
# 입력 : tables(시트 이름과 표를 짝지은 딕셔너리)
# 결과 : data\datalake_sample.xlsx 가 만들어지고, 시트별 행 수가 화면에 출력된다.
def save_excel(tables):
    OUT_FILE.parent.mkdir(exist_ok=True)
    with pd.ExcelWriter(OUT_FILE) as writer:
        for name, df in tables.items():
            df.to_excel(writer, sheet_name=name, index=False)
            print(f"시트 {name:13s} {len(df):4d}행  열: {', '.join(df.columns)}")
    print(f"저장함: {OUT_FILE}")


# ④ main : 프로그램 전체를 순서대로 실행하는 함수
# 역할 : 기준정보 만들기 → 생산·비가동 만들기 → 엑셀 저장 순서로 위의 함수들을 호출한다.
# 입력 : 없음
# 결과 : 연습용 엑셀 파일이 만들어진다. (seed를 고정해서 다시 실행해도 같은 데이터)
def main():
    random.seed(42)
    lines, products, equipment = make_master_tables()
    production, downtime_log = make_production_and_downtime(products, equipment)
    save_excel({"lines": lines, "products": products, "equipment": equipment,
                "production": production, "downtime_log": downtime_log})


main()
