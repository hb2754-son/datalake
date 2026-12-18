# datalake (연습용 가상 데이터)

데이터레이크 대신 쓰는 **가짜 데이터**입니다. 실제 회사 데이터가 아닙니다.

## 파일
- `data/datalake_sample.xlsx` : 시트 5개짜리 엑셀
- `etl/make_excel.py` : 위 엑셀을 다시 만드는 스크립트 (seed 고정, 실행할 때마다 같은 값)

## 시트와 조인 키

| 시트 | 설명 | 행 수 | 조인 키 |
|---|---|---|---|
| `lines` | 라인 기준정보 | 10 | `line_id` |
| `products` | 제품 기준정보 | 100 | `product_code` |
| `equipment` | 설비 기준정보 | 100 | `equipment_id`, `line_id`로 `lines`와 연결 |
| `production` | 생산 실적 | 1,400 | `equipment_id`, `product_code`로 `equipment`, `products`와 연결 |
| `downtime_log` | 비가동 이력 | 1,674 | `work_date` + `shift` + `equipment_id`로 `production`과 연결 |

```
lines ─ equipment ─ production ─ products
                        │
                  downtime_log
```

- 시트는 이름으로 하나씩 읽을 수 있습니다. (예: pandas `read_excel(sheet_name="production")`)
- 비가동 시간의 합계는 `production.downtime_min`과 `downtime_log.minutes`가 같습니다.
