# 🚕 NYC Taxi — Reproducible Data Pipeline

**Submission 2 · Assignment: NYC Taxi — Data Lifecycle & Pipeline · วิชา CS341 Big Data Engineering**

| | |
|---|---|
| ผู้จัดทำ | นาย ศุภณัฐ จันทร์เลข |
| รหัสนักศึกษา | 6709616897 |

> **โจทย์:** *Which taxi type was the most used in the first half of 2024?*
> (ช่วงครึ่งปีแรกของ 2024 taxi ประเภทไหนถูกใช้มากที่สุด)

---

## 📌 สรุปคำตอบ (อ่านตรงนี้ก่อน)

นิยามที่ใช้: **"most used" = taxi ประเภทที่มีจำนวนเที่ยววิ่งที่ใช้ได้ (valid trip) มากที่สุด** ช่วง ม.ค.–มิ.ย. 2024
ผลที่ได้มาจากข้อมูลที่ตรวจผ่านครบ **24 จาก 24 ชุด**

| อันดับ | ประเภท | จำนวน valid trips | สัดส่วน |
|:---:|---|---:|---:|
| 🥇 1 | **FHVHV** (Uber, Lyft ฯลฯ) | **120,864,668** | 80.76% |
| 🥈 2 | Yellow | 20,331,644 | 13.59% |
| 🥉 3 | FHV | 8,119,228 | 5.43% |
| 4 | Green | 339,763 | 0.23% |

![กราฟจำนวน trip แยกตามประเภท](outputs/trips_by_type.png)

**ข้อสังเกตที่ควรรู้**
- **FHVHV ชนะขาด** แต่ FHVHV คือรถเรียกผ่านแอป ไม่ใช่ taxi เรียกริมถนนแบบดั้งเดิม ถ้านับเฉพาะ taxi ของ TLC (Yellow + Green) ผู้ชนะคือ **Yellow** (98.4% ของสองประเภทนี้) จึงรายงานทั้งสองแบบไว้ใน [`outputs/answer.md`](outputs/answer.md)
- การทำความสะอาดข้อมูลตัดออกแค่ **493 แถว จาก 149.7 ล้านแถว** และ **ไม่ทำให้อันดับเปลี่ยน**
- ผลนี้ **ตรงกับ Submission 1 ทุกตัวเลข** (ดูหัวข้อ 6)

---

## 1. ข้อมูลที่ใช้

| แหล่งข้อมูล | รูปแบบ | จำนวน |
|---|---|---|
| NYC TLC Trip Records: Yellow, Green, FHV, FHVHV | Parquet (โครงสร้างต่างกันทุกประเภท) | 4 ประเภท × 6 เดือน = **24 ไฟล์** |
| TLC Taxi Zone Lookup (รหัสพื้นที่ → ย่าน/เขต) | CSV | 1 ไฟล์ |

- ที่มา: `https://d37ci6vzurychx.cloudfront.net/trip-data/{ประเภท}_tripdata_2024-{01..06}.parquet` และ `https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv`
- ขนาดรวมประมาณ **149.7 ล้านแถว / 3.2 GB**
- **ปัญหาที่พบจากไฟล์จริง:** ชื่อคอลัมน์เวลาและพื้นที่ต่างกันทั้ง 4 ประเภท (เช่น FHV ใช้ `dropOff_datetime`), FHV/FHVHV ไม่มีจำนวนผู้โดยสาร, FHV ไม่มีระยะทางและค่าโดยสาร → ดูรายละเอียดที่ [`docs/schema_profile.md`](docs/schema_profile.md)
- **วิธีรวมข้อมูล:** แปลงทุกประเภทให้เป็น schema กลางตัวเดียว ([`config/schema_mapping.yml`](config/schema_mapping.yml)) ฟิลด์ที่ต้นทางไม่มีจะเป็น `NULL` ไม่เดาค่าเอง

**Schema กลาง (11 ฟิลด์):** `taxi_type, batch_id, pickup_ts, dropoff_ts, pu_location_id, do_location_id, passenger_count, trip_distance, fare_amount, source_file, ingested_at`

---

## 2. โครงสร้าง Pipeline (Data Flow Diagram)

ข้อมูลถูกประมวลผลทีละ **batch** โดย 1 batch = 1 ประเภท taxi × 1 เดือน (เช่น `yellow / 2024-01`) รวม 24 batch

```mermaid
flowchart TD
    SRC[("☁️ แหล่งข้อมูล TLC<br/>Parquet 24 ไฟล์ + CSV zone")]:::source

    subgraph BATCH["⚙️ ทำทีละ batch  (ประเภท taxi × เดือน)"]
        direction TB
        C1{"① check<br/>เคยทำเสร็จแล้วหรือยัง?"}:::decide
        C2["② ingest<br/>โหลดไฟล์แบบ atomic<br/>เก็บขนาด + sha256"]:::step
        C3{"③ validate<br/>ไฟล์ใช้งานได้ไหม?"}:::decide
        C4["④ transform<br/>แปลงเป็น schema กลาง<br/>แยกแถวดี / แถวเสีย"]:::step
        C5["⑤ curate<br/>join zone lookup<br/>เพิ่มวัน ชั่วโมง ระยะเวลา"]:::step
        C6{"⑥ verify<br/>ตรวจความถูกต้อง 8 ข้อ"}:::decide
        C1 -- "ยังไม่เคย" --> C2 --> C3
        C3 -- "ผ่าน" --> C4 --> C5 --> C6
    end

    SKIP(["⏭️ SKIPPED<br/>ข้าม ไม่ทำซ้ำ"]):::skip
    FAIL(["❌ FAILED_VALIDATION<br/>หยุด ไม่สร้างผลลัพธ์"]):::bad
    FAILV(["❌ FAILED_VERIFY<br/>ไม่มี marker → รอบหน้าทำใหม่"]):::bad

    RAW[("📁 data/raw<br/>ต้นฉบับ ไม่แก้")]:::store
    QUA[("🗑️ data/quarantine<br/>แถวที่ถูกปฏิเสธ + เหตุผล")]:::bad
    TRU[("📁 warehouse/trusted<br/>schema กลาง ผ่านกฎแล้ว")]:::store
    CUR[("📁 warehouse/curated<br/>พร้อมนำไปวิเคราะห์")]:::store
    MARK[["✅ _SUCCESS.json<br/>เขียนเป็นขั้นสุดท้าย"]]:::good
    REP["⑦ report<br/>คำตอบ ตาราง กราฟ DQ report<br/>(ใช้เฉพาะ batch ที่มี marker)"]:::good
    OUT[("📊 outputs/ + evidence/<br/>sample_data/")]:::good

    SRC --> C1
    C1 -- "มี marker แล้ว" --> SKIP
    C2 --> RAW
    C3 -- "ไม่ผ่าน" --> FAIL
    C4 --> TRU
    C4 --> QUA
    C5 --> CUR
    C6 -- "ผ่านทั้ง 8 ข้อ" --> MARK --> REP --> OUT
    C6 -- "ไม่ผ่าน" --> FAILV

    classDef source fill:#fff3cd,stroke:#b8860b,color:#333
    classDef step fill:#dbe9f4,stroke:#2a6f97,color:#111
    classDef decide fill:#e8e0f5,stroke:#6b4fa3,color:#111
    classDef store fill:#eeeeee,stroke:#777,color:#111
    classDef good fill:#d9ecd0,stroke:#3b7a2a,color:#111
    classDef bad fill:#f8d7da,stroke:#b02a37,color:#111
    classDef skip fill:#e2e3e5,stroke:#6c757d,color:#111
```

**สถานะของแต่ละ batch** (ใช้ตัดสินว่าต้องรันซ้ำหรือไม่)

```mermaid
stateDiagram-v2
    [*] --> NEW : ข้อมูลมาถึง
    NEW --> FAILED_VALIDATION : ไฟล์เสีย หรือคอลัมน์ไม่ครบ
    NEW --> PROCESSING : ผ่าน validate
    PROCESSING --> SUCCESS : verify ผ่าน และเขียน _SUCCESS.json
    PROCESSING --> NEW : ล้มกลางทาง ไม่มี marker
    SUCCESS --> SKIPPED : สั่งรันซ้ำ ข้ามทันที
    SUCCESS --> NEW : สั่ง force ตั้งใจทำใหม่
    FAILED_VALIDATION --> NEW : แก้ไฟล์แล้วรันใหม่
```

### แต่ละขั้นทำอะไร

| ขั้น | โมดูล (`src/pipeline/`) | หน้าที่ |
|---|---|---|
| ① check | `check.py` | ถ้ามี `_SUCCESS.json` แล้ว ให้ข้าม batch นี้ |
| ② ingest | `ingest.py` | โหลดเป็นไฟล์ชั่วคราว (`.part`) ตรวจขนาดแล้วค่อยเปลี่ยนชื่อ จึงไม่มีไฟล์โหลดค้างครึ่งๆ เก็บ sha256 ใน `evidence/manifest.json` |
| ③ validate | `validate.py` | ตรวจระดับไฟล์: อ่าน Parquet ได้ มีคอลัมน์ที่ต้องใช้ และมีแถวอย่างน้อย 1 แถว ถ้าไม่ผ่านจะหยุดทั้ง batch |
| ④ transform | `transform.py` | แปลงเป็น schema กลาง แล้วแยกแถวที่ผ่านกฎ (trusted) กับแถวที่ไม่ผ่าน (quarantine) |
| ⑤ curate | `curate.py` | join กับ zone lookup (ได้ borough/zone) และเพิ่ม `pickup_date`, `pickup_hour`, `trip_duration_min` |
| ⑥ verify | `verify.py` | ตรวจ 8 ข้อว่าผลถูกจริง ผ่านแล้วจึงเขียน `_SUCCESS.json` |
| ⑦ report | `report.py` | สรุปคำตอบ กราฟ และรายงาน DQ จากเฉพาะ batch ที่ verify ผ่าน |

**พื้นที่เก็บข้อมูล 3 ชั้น:** `raw` (ต้นฉบับ) → `trusted` (ผ่านกฎและเป็น schema กลาง) → `curated` (เติมข้อมูลพร้อมวิเคราะห์) และ `quarantine` สำหรับแถวที่ถูกปฏิเสธ

**กฎคุณภาพข้อมูล**
- ❌ **ปฏิเสธ (ส่งไป quarantine):** เวลารับหรือส่งเป็นค่าว่าง · เวลาส่งมาก่อนเวลารับ · เวลารับอยู่นอกเดือนของไฟล์ (เช่น มีแถวปี 2002 ในไฟล์ Yellow เดือน ม.ค. 2024)
- 🚩 **แค่นับเป็นหลักฐาน ไม่ปฏิเสธ:** ระยะทางเป็นศูนย์/ติดลบ, ค่าโดยสารติดลบ, ไม่มีจำนวนผู้โดยสาร (ไม่กระทบเมตริก "จำนวนเที่ยว")

**ตรวจ 8 ข้อใน verify:** ① raw = trusted + quarantine (อ่านไฟล์ต้นฉบับซ้ำเพื่อนับใหม่) ② สถิติตรงกับไฟล์จริง ③ curated = trusted ④ schema ตรงตามที่กำหนด ⑤ ฟิลด์สำคัญไม่มีค่าว่าง ⑥ เวลารับอยู่ในเดือนที่ถูกต้อง ⑦ ไม่มีเวลาส่งก่อนเวลารับ ⑧ มี batch_id เดียว

---

## 3. วิธีติดตั้งและรัน

ต้องมี: Python 3, พื้นที่ว่างประมาณ 8 GB, อินเทอร์เน็ต (ต้องโหลดข้อมูล ~3 GB)
(พัฒนาและทดสอบบน Python 3.15 / macOS)

```bash
make setup      # สร้าง .venv และติดตั้งไลบรารี
make run        # รันครบ 24 batch แล้วสร้าง outputs/ และ evidence/ (ใช้เวลา ~2–10 นาที ขึ้นกับความเร็วเน็ต)
make rerun      # รันซ้ำ → ทุก batch ถูกข้าม ข้อมูลไม่เปลี่ยน
make test       # ทดสอบ 16 ข้อ (ไม่ต้องใช้เน็ต)
make report     # สร้างรายงานใหม่จาก batch ที่ตรวจแล้ว
make force      # ประมวลผลใหม่ทั้งหมดโดยตั้งใจ

# เพิ่มข้อมูลเดือนใหม่ / batch เดียว
PYTHONPATH=src .venv/bin/python -m pipeline.cli run --type green --month 2024-07
```

ถ้าต้องการเพิ่มเดือนแบบถาวร ให้แก้รายการ `months:` ใน [`config/pipeline.yml`](config/pipeline.yml)

---

## 4. หลักฐานการรันและผลตรวจคุณภาพข้อมูล

| สิ่งที่ผู้ตรวจต้องการ | ไฟล์ |
|---|---|
| **สถานะการทำงานของ pipeline** (ทุก task ของทุก batch) | `evidence/run_log_*.jsonl` |
| **ผลตรวจคุณภาพข้อมูล** | [`evidence/dq_report.md`](evidence/dq_report.md) และ `dq_report.json` |
| ไฟล์ต้นทาง ขนาด และ sha256 | `evidence/manifest.json` |
| ตัวอย่างไฟล์ `_SUCCESS.json` | [`evidence/sample_success_marker.json`](evidence/sample_success_marker.json) |
| หลักฐานรันซ้ำ / เดือนใหม่ / ไฟล์เสีย | [`evidence/rerun_proof.md`](evidence/rerun_proof.md) และ `evidence/demo_*_output.txt` |
| **ตัวอย่างชุดข้อมูลพร้อมวิเคราะห์** (curated, 1,000 แถวต่อประเภท) | [`sample_data/curated_sample.csv`](sample_data/curated_sample.csv) |
| **ผลวิเคราะห์ที่ตอบโจทย์หลัก** | [`outputs/answer.md`](outputs/answer.md), `outputs/trips_by_type*.csv`, `outputs/alt_metrics_by_type.csv` |

### ผลตรวจคุณภาพข้อมูล (ม.ค.–มิ.ย. 2024)

| ประเภท | แถวดิบ | ผ่าน (trusted) | ถูกปฏิเสธ | เหตุผล |
|---|---:|---:|---:|---|
| Yellow | 20,332,093 | 20,331,644 | 449 | เวลาส่งก่อนเวลารับ + เวลารับนอกเดือน |
| Green | 339,807 | 339,763 | 44 | เวลารับนอกเดือน |
| FHV | 8,119,228 | 8,119,228 | 0 | – |
| FHVHV | 120,864,668 | 120,864,668 | 0 | – |
| **รวม** | **149,655,796** | **149,655,303** | **493** | เวลาส่งก่อนรับ 300 · นอกเดือน 193 |

ทุก batch ผ่าน verify 8/8 ข้อ (ตารางแยกรายเดือนอยู่ใน `evidence/dq_report.md`)

### ตัวอย่างหลักฐานจริงที่ pipeline สร้าง

**Run log** (ย่อจาก `evidence/run_log_20261202T203006-1c42.jsonl` — หนึ่งบรรทัดต่อหนึ่ง task) batch ใหม่ผ่านครบทุกขั้น:
```text
check     OK       state=NEW            green 2024-07
ingest    OK       action=downloaded    green 2024-07
validate  PASS     row_count=51837      green 2024-07
transform OK       ...
curate    OK       ...
verify    PASS     8/8 checks           green 2024-07
```

**`_SUCCESS.json`** ของ Yellow ม.ค. 2024 (เขียนเมื่อ verify ผ่านเท่านั้น):
```json
{ "taxi_type": "yellow", "batch_id": "2024-01",
  "raw_rows": 2964624, "trusted_rows": 2964550, "quarantined_rows": 74, "curated_rows": 2964550,
  "checks": { "raw_equals_trusted_plus_quarantine": true, "stats_match_files": true,
              "curated_equals_trusted": true, "schema_matches_contract": true,
              "required_fields_no_nulls": true, "all_pickups_in_batch_month": true,
              "no_dropoff_before_pickup": true, "single_batch_id": true },
  "finished_at": "2026-12-02T20:28:21" }
```

### พิสูจน์ว่ารันซ้ำและอัปเดตข้อมูลใหม่ได้ (รันจริง)

| สถานการณ์ | สิ่งที่เกิดขึ้น |
|---|---|
| รันซ้ำด้วยข้อมูลเดิม | ทั้ง 24 batch ถูก `SKIPPED` · จำนวนแถว curated ก่อนและหลังเท่ากัน (149,655,303) · `answer.md` เหมือนเดิม |
| มีข้อมูลเดือนใหม่ (green 2024-07) | ผ่านครบทุกขั้นถึง `SUCCESS` และ batch อื่นไม่ถูกแตะ |
| ไฟล์เสียมาถึง (ไฟล์ขยะ) | `validate` ไม่ผ่าน → `FAILED_VALIDATION` ไม่มี output และไม่มี marker |
| ล้มกลางทาง (หลัง transform ก่อน verify) | ทดสอบด้วย test: รันใหม่แล้วกู้ได้ ไม่มีแถวซ้ำ |

---

## 5. การตัดสินใจสำคัญในการออกแบบ (เหตุผลเต็มอยู่ใน [`docs/decisions.md`](docs/decisions.md))

1. **เก็บแถวที่ไม่ผ่านไว้ใน quarantine ไม่ลบทิ้ง**
   *เหตุผล:* ตรวจย้อนกลับได้ว่าตัดอะไรออกเพราะอะไร และตรวจได้ว่าแถวไม่หายเงียบๆ (`raw = trusted + quarantine`)
2. **เขียน `_SUCCESS.json` เป็นขั้นสุดท้าย และเขียนไฟล์แบบ atomic**
   *เหตุผล:* ถ้าล้มกลางทางจะไม่มี marker รอบหน้าจึงทำ batch นั้นใหม่ทั้งชุด (แทนที่ ไม่ต่อท้าย) ข้อมูลจึงไม่ซ้ำ และ batch ที่เสร็จแล้วรันซ้ำก็ไม่เปลี่ยนผล
3. **ใช้ DuckDB อ่าน Parquet โดยตรง ไม่โหลดเข้า Pandas**
   *เหตุผล:* ข้อมูลมี ~150 ล้านแถว (FHVHV อย่างเดียว ~121 ล้าน) โหลดเข้า memory ทั้งก้อนไม่เหมาะ
4. **เก็บ raw ไว้ไม่แก้ และแยก 3 ชั้น raw → trusted → curated**
   *เหตุผล:* ถ้ากฎเปลี่ยน สามารถประมวลผลใหม่จากต้นฉบับได้
5. **ใช้เมตริก "จำนวน valid trips" เหมือน Submission 1**
   *เหตุผล:* เป็นเมตริกเดียวที่มีครบทั้ง 4 ประเภท และรายงาน Yellow+Green แยกไว้เพราะผู้ชนะขึ้นกับนิยามคำว่า "taxi"

---

## 6. Submission 2 พัฒนาจาก Submission 1 อย่างไร

**Submission 1** เป็น Colab notebook ที่ให้ DuckDB อ่าน Parquet จาก URL โดยตรง ตรวจ schema และ map เฉพาะเวลารับ/ส่ง จัดกลุ่มคุณภาพข้อมูลใน view แล้วนับ valid trips ได้คำตอบ FHVHV
**Submission 2** ทำให้ขั้นตอนทั้งหมดเป็น pipeline ที่รันซ้ำได้ มีการเก็บผลลัพธ์ระดับ trip และตรวจสอบอัตโนมัติ

✅ **ตรวจข้ามกับ Submission 1:** จำนวน valid trips เท่ากันทุกประเภท (FHVHV 120,864,668 · Yellow 20,331,644 · FHV 8,119,228 · Green 339,763) และจำนวนแถวที่ถูกกรองเท่ากัน (Yellow 449, Green 44) แสดงว่า pipeline ใหม่ไม่ทำให้คำตอบเพี้ยน

| ด้าน | Submission 1 | Submission 2 (pipeline นี้) |
|---|---|---|
| รูปแบบงาน | Notebook รันทีละเซลล์บน Colab | โปรแกรม Python แยกโมดูล + คำสั่ง `make` |
| การเข้าถึงข้อมูล | อ่านจาก URL ตอนรัน ไม่เก็บสำเนา | โหลดมาเก็บ ตรวจขนาดและ sha256 |
| การรวมข้อมูล | map เฉพาะเวลารับ/ส่งของ 4 ไฟล์ Parquet | schema กลาง 11 ฟิลด์ + join กับ **CSV zone lookup** (ต่างรูปแบบ) |
| ข้อมูลระดับ trip | ไม่เก็บ (เป็น view ชั่วคราว เก็บแค่สรุป) | เก็บ **trusted** และ **curated** เป็น Parquet พร้อมวิเคราะห์ต่อ |
| แถวที่ไม่ผ่านกฎ | นับใน view เท่านั้น | เก็บใน **quarantine** พร้อมเหตุผล |
| รันซ้ำ / ข้อมูลใหม่ | รันทั้งหมดใหม่ทุกครั้ง | ข้าม batch ที่เสร็จแล้ว เพิ่มเดือนใหม่ด้วยคำสั่งเดียว |
| เมื่อล้มเหลว | assertion หยุด notebook | มีด่าน validate + verify, batch ที่ล้มไม่ทิ้งผลที่ดูเหมือนสำเร็จ |
| การตรวจสอบ | assert ใน notebook | verify 8 ข้อต่อ batch, DQ report, run log, manifest, tests 16 ข้อ |

---

## 7. Learning Reflection

<!-- หมายเหตุถึงศุภณัฐ: ย่อหน้านี้เป็นร่าง ให้อ่านและแก้เป็นภาษา/ความเข้าใจของตัวเองก่อนส่ง แล้วลบ comment นี้ -->
จากการพัฒนา Submission 1 มาเป็น pipeline ผมได้เรียนรู้ว่าการได้คำตอบที่ถูกยังไม่พอ ต้องมีหลักฐานว่าคำตอบมาจากข้อมูลที่ครบและผ่านการตรวจแล้ว เช่น การเก็บแถวที่ถูกปฏิเสธไว้ใน quarantine และการเขียน success marker เป็นขั้นสุดท้าย ทำให้รันซ้ำได้โดยไม่เกิดข้อมูลซ้ำ ผมยังเห็นว่านิยามของคำว่า "taxi" และ "most used" มีผลต่อคำตอบมากกว่าตัว code เพราะ FHVHV ชนะเมื่อนับทั้ง 4 ประเภท แต่ Yellow ชนะเมื่อนับเฉพาะ taxi ของ TLC และข้อมูลจริงก็สกปรกกว่าที่คิด เช่น มีแถวที่ลงวันที่ปี 2002 อยู่ในไฟล์ Yellow เดือนมกราคม 2024 ครั้งหน้าผมอยากเพิ่มการตรวจว่า schema เปลี่ยนหรือไม่ และใช้ scheduler รันอัตโนมัติ

---

## 8. ข้อจำกัดของ pipeline ปัจจุบัน

- รันบนเครื่องเดียว ไม่มี scheduler (ต้องสั่งเองหรือตั้ง cron) ไม่มีระบบแจ้งเตือนเมื่อล้มเหลว และยังไม่ได้ทดสอบบน AWS
- กฎคุณภาพเป็นกฎเชิงตรรกะ (ค่าว่าง ลำดับเวลา เดือน) ยังไม่ใช่การตรวจค่าผิดปกติเชิงสถิติ ส่วนระยะทางศูนย์และค่าโดยสารติดลบแค่ทำเครื่องหมาย ไม่ปฏิเสธ
- การนับ FHV/FHVHV เป็น "taxi" เป็นการตัดสินใจเชิงนิยาม ผลหลักจะเปลี่ยนเป็น Yellow ถ้านับเฉพาะ taxi ของ TLC
- เมตริกที่เทียบได้ครบ 4 ประเภทมีแค่จำนวน trip (FHV/FHVHV ไม่มีผู้โดยสาร, FHV ไม่มีระยะทางและค่าโดยสาร, `base_passenger_fare` ของ FHVHV ไม่เท่ากับ `fare_amount` ของ taxi)
- ถ้าแก้กฎคุณภาพ ต้องสั่ง `--force` เพื่อประมวลผลใหม่ เพราะ marker บอกแค่ว่า batch เคยเสร็จ ไม่ได้บอกว่าเป็นกฎเวอร์ชันล่าสุด
- ตรวจการเปลี่ยนของ schema เฉพาะว่าคอลัมน์ที่ใช้ยังมีอยู่ ถ้า TLC เปลี่ยนความหมายหรือชนิดข้อมูลจะจับไม่ได้
- ยังไม่ใช้ orchestrator จริง (เช่น Airflow, AWS Step Functions) ถ้าจะขยายขึ้น AWS แต่ละขั้นสามารถเป็น Lambda ภายใต้ Step Functions และเก็บข้อมูลบน S3 + Glue/Athena ได้ตามโครงสร้างเดิม

---

## 9. โครงสร้างโฟลเดอร์

```text
├── README.md
├── Makefile  requirements.txt  pytest.ini
├── config/        pipeline.yml (ค่าตั้งต้น), schema_mapping.yml (การแมป schema)
├── src/pipeline/  check, ingest, validate, transform, curate, verify, report, cli, common
├── tests/         ทดสอบ 16 ข้อ (ข้อมูลจำลอง ไม่ใช้เน็ต)
├── docs/          decisions.md, schema_profile.md
├── evidence/      run log, DQ report, manifest, หลักฐานรันซ้ำ
├── outputs/       คำตอบ ตาราง กราฟ
├── sample_data/   ตัวอย่าง curated 4,000 แถว
└── data/ warehouse/   สร้างตอนรัน (ไม่ commit เพราะมีขนาดใหญ่)
```
