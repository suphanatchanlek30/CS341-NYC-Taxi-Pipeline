# Submission 2 — Reproducible Data Pipeline
**Assignment: NYC Taxi — Data Lifecycle & Pipeline** · วิชา CS341 Big Data Engineering

| | |
|---|---|
| ผู้จัดทำ | นาย ศุภณัฐ จันทร์เลข |
| รหัสนักศึกษา | 6709616897 |

**โจทย์:** *Which taxi type was the most used in the first half of 2024?*

## คำตอบ

ภายใต้นิยาม **most used = จำนวน valid trip records สูงสุด** (ม.ค.–มิ.ย. 2024, ตรวจแล้วครบ 24/24 batch):

| อันดับ | taxi type | valid trips | สัดส่วน |
|---:|---|---:|---:|
| 1 | **FHVHV** | **120,864,668** | 80.76% |
| 2 | Yellow | 20,331,644 | 13.59% |
| 3 | FHV | 8,119,228 | 5.43% |
| 4 | Green | 339,763 | 0.23% |

![trips by type](outputs/trips_by_type.png)

- **FHVHV** (Uber/Lyft ฯลฯ) ใช้งานมากที่สุด
- ถ้านับเฉพาะ taxi แบบ street-hail ของ TLC (Yellow + Green) ผู้ชนะคือ **Yellow** (98.4% ของสองประเภทนี้) คำตอบจึงขึ้นกับว่าถือว่า FHV/FHVHV เป็น "taxi" หรือไม่ รายงานทั้งสองแบบไว้ใน [`outputs/answer.md`](outputs/answer.md)
- การทำ cleaning (กัน 493 แถวจาก 149.7 ล้านแถว) **ไม่เปลี่ยนอันดับ**

---

## 1. ข้อมูลที่ใช้

| แหล่ง | รูปแบบ | จำนวน | URL |
|---|---|---|---|
| NYC TLC Trip Records — Yellow, Green, FHV, FHVHV | Parquet (schema ต่างกันทุกประเภท) | 4 ประเภท × 6 เดือน = **24 ไฟล์** | `https://d37ci6vzurychx.cloudfront.net/trip-data/{type}_tripdata_2024-{01..06}.parquet` |
| TLC Taxi Zone Lookup | CSV | 1 ไฟล์ | `https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv` |

รวมประมาณ **149.7 ล้านแถว / 3.2 GB** ความต่างของ schema ที่พบจากไฟล์จริง (ชื่อคอลัมน์ pickup/dropoff/location ต่างกัน, FHV/FHVHV ไม่มี passenger_count, FHV ไม่มี distance/fare) อยู่ใน [`docs/schema_profile.md`](docs/schema_profile.md) และการแมปเข้า schema กลางอยู่ใน [`config/schema_mapping.yml`](config/schema_mapping.yml)

**Schema กลาง (data contract):** `taxi_type, batch_id, pickup_ts, dropoff_ts, pu_location_id, do_location_id, passenger_count, trip_distance, fare_amount, source_file, ingested_at` — ฟิลด์ที่ต้นทางไม่มีเก็บเป็น NULL ไม่เดาค่า

## 2. โครงสร้าง Pipeline

![pipeline diagram](docs/pipeline_diagram.png)

(เวอร์ชัน Mermaid: [`docs/pipeline_diagram.md`](docs/pipeline_diagram.md))

1 **batch** = 1 taxi type × 1 เดือน (เช่น `yellow / 2024-01`) แต่ละ batch ผ่าน 6 ขั้น แล้วสร้าง report รวม

| ขั้น | โมดูล | ทำอะไร |
|---|---|---|
| 1 check | `check.py` | มี `_SUCCESS.json` แล้ว → `SKIPPED` (ไม่ทำซ้ำ) |
| 2 ingest | `ingest.py` | ดาวน์โหลดแบบ atomic (`.part` → rename), ตรวจขนาด, เก็บ sha256 ใน `evidence/manifest.json` |
| 3 validate | `validate.py` | ด่านระดับไฟล์: อ่าน Parquet ได้, คอลัมน์ที่ต้องใช้ครบ, มีแถว > 0 — ไม่ผ่านหยุดทั้ง batch |
| 4 transform | `transform.py` | แมปเข้า schema กลาง, แยก **trusted** กับ **quarantine** ตามกฎระดับแถว |
| 5 curate | `curate.py` | join zone lookup (CSV), เพิ่ม `pickup_date`, `pickup_hour`, `trip_duration_min`, borough/zone |
| 6 verify | `verify.py` | ตรวจ 8 ข้อแล้วจึงเขียน `_SUCCESS.json` เป็น**ขั้นสุดท้าย** |
| report | `report.py` | สร้างคำตอบ/ตาราง/กราฟ/DQ report จากเฉพาะ batch ที่มี marker |

**Data zones:** `data/raw` (ต้นฉบับ ไม่แก้) → `warehouse/trusted` (schema กลาง ผ่านกฎ) → `warehouse/curated` (พร้อมวิเคราะห์) และ `data/quarantine` (แถวที่ถูกปฏิเสธ พร้อมเหตุผล)

**กฎระดับแถว (reject → quarantine):** เวลา pickup/dropoff เป็น null · dropoff ก่อน pickup · pickup อยู่นอกเดือนของ batch
**ตรวจแต่ไม่ reject (soft flags):** ระยะทางเป็นศูนย์/ลบ, fare ติดลบ, passenger_count เป็น null — นับเป็นหลักฐาน DQ เพราะไม่กระทบเมตริกจำนวน trip

## 3. วิธีติดตั้งและรัน

ต้องมี Python 3 (พัฒนาและทดสอบบน Python 3.15 / macOS), พื้นที่ว่างประมาณ 8 GB, อินเทอร์เน็ต (ดาวน์โหลด ~3 GB)

```bash
make setup     # สร้าง .venv และติดตั้ง dependencies
make run       # รันครบ 24 batch (+ สร้าง outputs/ และ evidence/)  ~2–10 นาทีตามความเร็วเน็ต
make rerun     # รันซ้ำ → ทุก batch ถูก SKIPPED, ข้อมูลไม่เปลี่ยน
make test      # 16 tests (ไม่ใช้เน็ต)
make report    # สร้างรายงานใหม่จาก batch ที่ตรวจแล้ว
make force     # ประมวลผลใหม่ทั้งหมดโดยตั้งใจ

# batch เดียว / เดือนใหม่
PYTHONPATH=src .venv/bin/python -m pipeline.cli run --type green --month 2024-07
```
เพิ่มเดือนถาวรได้โดยแก้ `months:` ใน [`config/pipeline.yml`](config/pipeline.yml)

## 4. หลักฐานการรันและผลตรวจคุณภาพ

| หลักฐาน | ไฟล์ |
|---|---|
| สถานะแต่ละ task ของทุก batch (OK / PASS / FAIL / SKIPPED + จำนวนแถว) | `evidence/run_log_*.jsonl` |
| **ผลตรวจ data quality** ต่อ batch | [`evidence/dq_report.md`](evidence/dq_report.md), `dq_report.json` |
| ไฟล์ต้นทาง ขนาด sha256 | `evidence/manifest.json` |
| สรุปการรันซ้ำ / เดือนใหม่ / ไฟล์เสีย | [`evidence/rerun_proof.md`](evidence/rerun_proof.md) + `evidence/demo_*_output.txt` |
| Success marker รายงาน batch | `warehouse/trusted/taxi_type=*/batch_id=*/_SUCCESS.json` (สร้างตอนรัน, ไม่ commit) |
| **ตัวอย่างชุดข้อมูลพร้อมวิเคราะห์** (1,000 แถวต่อประเภท จาก curated) | [`sample_data/curated_sample.csv`](sample_data/curated_sample.csv) |
| **ผลวิเคราะห์ที่ตอบโจทย์** | [`outputs/answer.md`](outputs/answer.md), `trips_by_type*.csv`, `alt_metrics_by_type.csv`, `trips_by_type.png` |

**ผล data quality (H1 2024):** raw 149,655,796 แถว → trusted 149,655,303 แถว, **quarantine 493 แถว** (Yellow 449, Green 44; FHV/FHVHV 0) แยกเป็น dropoff ก่อน pickup 300 และ pickup นอกเดือน 193 · ทุก batch ผ่าน verify 8/8

**พิสูจน์การรันซ้ำ (การรันจริง):**

| สถานการณ์ | ผล |
|---|---|
| รันซ้ำด้วยข้อมูลเดิม | 24/24 batch `SKIPPED`; จำนวนแถว curated ก่อน/หลังเท่ากัน (149,655,303); `answer.md` เหมือนเดิม |
| เดือนใหม่มาถึง (green 2024-07) | ผ่านครบ 6 ขั้นถึง `SUCCESS`; batch อื่นไม่ถูกแตะ |
| ไฟล์เสียมาถึง (ไฟล์ขยะ) | `validate` FAIL → `FAILED_VALIDATION`; ไม่มี output และไม่มี marker |
| ล้มกลางทาง (หลัง transform ก่อน verify) | ครอบด้วย test: รันใหม่แล้วกู้คืนได้ ไม่มีแถวซ้ำ |

## 5. การตัดสินใจสำคัญในการออกแบบ (รายละเอียดใน [`docs/decisions.md`](docs/decisions.md))

1. **Quarantine แทนการลบ** — แถวที่ถูกกรองยังตรวจย้อนกลับได้ และ `raw = trusted + quarantine` ถูกตรวจในทุก batch (ตามแนวคิด Module 05: failed data ต้อง traceable)
2. **เขียน success marker เป็นขั้นสุดท้าย + เขียนไฟล์แบบ atomic** — ถ้าล้มกลางทางจะไม่มี marker ทำให้ batch นั้นถูกประมวลผลใหม่ทั้งชุด (แทนที่ ไม่ต่อท้าย) จึงไม่เกิดข้อมูลซ้ำ และรันซ้ำ batch ที่เสร็จแล้วไม่เปลี่ยนผลลัพธ์ (idempotent)
3. **ใช้ DuckDB อ่าน Parquet โดยตรง ไม่โหลดเข้า Pandas** — ข้อมูล ~150 ล้านแถว (FHVHV อย่างเดียว ~121 ล้าน) ไม่ควรโหลดเข้า memory ทั้งก้อน
4. **เก็บ raw ไว้ไม่แก้ และแยก zone raw → trusted → curated** — ถ้ากฎเปลี่ยนสามารถประมวลผลใหม่จากต้นฉบับได้
5. **เมตริกหลัก = จำนวน valid trips เหมือน Submission 1** — เป็นเมตริกเดียวที่มีครบทั้ง 4 ประเภท และรายงาน Yellow+Green แยกต่างหากเพราะผู้ชนะขึ้นกับนิยามคำว่า "taxi"

## 6. Submission 2 พัฒนาจาก Submission 1 อย่างไร

**Submission 1** เป็น Colab notebook ที่ให้ DuckDB อ่าน Parquet จาก URL โดยตรง ตรวจ schema, map เฉพาะ `pickup/dropoff` เป็น view, จัดกลุ่ม quality status ใน view แล้วนับ valid trips ได้คำตอบ **FHVHV** พร้อม row accounting และ sensitivity check

**ผลลัพธ์ตรงกัน:** Submission 2 ให้จำนวน valid trips เท่า Submission 1 ทุกประเภท (FHVHV 120,864,668 / Yellow 20,331,644 / FHV 8,119,228 / Green 339,763) และจำนวนแถวที่ถูกกรองเท่ากัน (Yellow 449, Green 44) — ใช้เป็นการตรวจสอบข้ามวิธีว่า pipeline ใหม่ไม่ทำให้คำตอบเพี้ยน

| ด้าน | Submission 1 (baseline) | Submission 2 (pipeline) |
|---|---|---|
| รูปแบบงาน | Notebook รันเป็นเซลล์ ใน Colab | Python package + CLI + Makefile รันบนเครื่อง ขั้นตอนแยกเป็นโมดูล |
| การเข้าถึงข้อมูล | อ่านจาก URL ตอนรัน ไม่เก็บสำเนา | ดาวน์โหลดแบบ atomic เก็บ raw + sha256 ใน manifest |
| การรวมข้อมูล | map เฉพาะ pickup/dropoff ของ 4 Parquet | schema กลาง 11 ฟิลด์ (location, passenger, distance, fare, lineage) + join **CSV zone lookup** (ต่างรูปแบบ) |
| ผลลัพธ์ระดับ trip | ไม่เก็บ (view ชั่วคราว เก็บแค่ summary) | เก็บ **trusted** และ **curated** เป็น Parquet พร้อมวิเคราะห์ต่อ |
| แถวที่ไม่ผ่านกฎ | จัดกลุ่มใน view และนับเท่านั้น | เก็บใน **quarantine** พร้อมเหตุผล |
| การรันซ้ำ / ข้อมูลใหม่ | รันใหม่ทั้งหมดทุกครั้ง | `_SUCCESS.json` ข้าม batch ที่เสร็จ, เพิ่มเดือนด้วยคำสั่งเดียว, `--force` ชัดเจน |
| ความล้มเหลว | assertion หยุด notebook | validation gate + verify; batch ที่ล้มไม่ทิ้งผลที่ดูเหมือนสำเร็จ |
| การตรวจสอบ | assert ใน notebook | verify 8 ข้อ/batch, DQ report, run log, manifest, tests 16 ข้อ |

## 7. Learning Reflection

<!-- NOTE (ศุภณัฐ): ย่อหน้านี้เป็นร่าง ให้อ่านและแก้เป็นภาษา/ความเข้าใจของตัวเองก่อนส่ง -->
จากการพัฒนา Submission 1 เป็น pipeline ผมเรียนรู้ว่าการได้คำตอบที่ถูกยังไม่พอ ต้องมีหลักฐานว่าคำตอบมาจากข้อมูลที่ครบและผ่านการตรวจแล้ว เช่น การเก็บแถวที่ถูกปฏิเสธไว้ใน quarantine และการเขียน success marker เป็นขั้นสุดท้าย ทำให้รันซ้ำได้โดยไม่เกิดข้อมูลซ้ำ ผมยังเห็นว่านิยามของคำว่า "taxi" และ "most used" มีผลต่อคำตอบมากกว่าตัว code เพราะ FHVHV ชนะเมื่อนับทั้ง 4 ประเภท แต่ Yellow ชนะเมื่อนับเฉพาะ taxi ของ TLC และข้อมูลจริงก็สกปรกกว่าที่คิด เช่นมีแถวที่ลงวันที่ปี 2002 ในไฟล์ Yellow เดือนมกราคม 2024 ครั้งหน้าผมอยากเพิ่มการตรวจ schema drift และใช้ scheduler รันอัตโนมัติ

## 8. ข้อจำกัดของ pipeline ปัจจุบัน

- ทำงานบนเครื่องเดียว ไม่มี scheduler (ต้องสั่งรันเองหรือตั้ง cron) และไม่มีระบบแจ้งเตือนเมื่อล้มเหลว; ยังไม่ได้ทดสอบบน AWS
- กฎคุณภาพเป็นกฎเชิงตรรกะ (null / ลำดับเวลา / เดือน) ยังไม่ใช่การตรวจ outlier เชิงสถิติ; zero distance และ fare ติดลบแค่ flag ไม่ reject
- การนับ FHV/FHVHV เป็น "taxi" เป็นการตัดสินใจเชิงนิยาม ผลหลักจะเปลี่ยนเป็น Yellow ถ้านับเฉพาะ taxi ของ TLC
- มีเพียงจำนวน trip ที่เทียบได้ครบทั้ง 4 ประเภท (ไม่มี passenger ใน FHV/FHVHV, ไม่มี distance/fare ใน FHV, และ `base_passenger_fare` ของ FHVHV ไม่เท่ากับ `fare_amount` ของ taxi)
- ถ้าเปลี่ยนกฎ DQ ต้องสั่ง `--force` เพื่อประมวลผลใหม่ เพราะ marker ยืนยันเฉพาะว่า batch นั้นเคยเสร็จ ไม่ได้ยืนยันว่ากฎยังเป็นเวอร์ชันปัจจุบัน
- ตรวจ schema drift เฉพาะการมีอยู่ของคอลัมน์ที่ใช้ ถ้า TLC เปลี่ยนความหมายหรือ type ของคอลัมน์จะไม่ถูกจับ
- ไม่ใช้ orchestrator จริง (Airflow / Step Functions) ถ้าจะขยายขึ้น AWS สามารถแมปแต่ละขั้นเป็น Lambda ภายใต้ Step Functions และเก็บข้อมูลบน S3 + Glue/Athena ได้ตามโครงสร้างเดิม

## 9. โครงสร้างโฟลเดอร์

```
├── README.md
├── Makefile  requirements.txt  pytest.ini
├── config/        pipeline.yml, schema_mapping.yml
├── src/pipeline/  check, ingest, validate, transform, curate, verify, report, cli, common
├── tests/         16 tests (ข้อมูลจำลอง ไม่ใช้เน็ต)
├── docs/          pipeline diagram, decisions, schema profile
├── evidence/      run logs, DQ report, manifest, หลักฐานรันซ้ำ
├── outputs/       คำตอบ ตาราง กราฟ
├── sample_data/   ตัวอย่าง curated 4,000 แถว
└── data/ warehouse/   สร้างตอนรัน (ไม่ commit)
```
