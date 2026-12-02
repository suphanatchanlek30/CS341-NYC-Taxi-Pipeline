# Schema profile (ม.ค. 2024, ตรวจจากไฟล์จริง)

| ประเภท | แถว | คอลัมน์ | pickup / dropoff | location | passenger | distance | fare |
|---|---:|---:|---|---|---|---|---|
| Yellow | 2,964,624 | 19 | tpep_pickup/dropoff_datetime | PULocationID (INT) | ✔ | trip_distance | fare_amount |
| Green | 56,551 | 20 | lpep_pickup/dropoff_datetime | PULocationID (INT) | ✔ | trip_distance | fare_amount |
| FHV | 1,290,116 | 7 | pickup_datetime / **dropOff**_datetime | **PUlocationID (BIGINT)** | ✘ | ✘ | ✘ |
| FHVHV | 19,663,930 | 24 | pickup/dropoff_datetime | PULocationID (INT) | ✘ | trip_miles | base_passenger_fare (ใกล้เคียง) |

zone lookup (CSV): LocationID, Borough, Zone, service_zone (join ด้วย PU/DO location id)

## ปัญหาคุณภาพที่พบจริง (ม.ค. 2024)
| ประเภท | pickup ช่วงที่พบ | นอกเดือน | dropoff<pickup | null เวลา |
|---|---|---:|---:|---:|
| Yellow | 2002-12-31 → 2024-02-01 | **18** | **56** | 0 |
| Green | 2023-12-31 → 2024-01-31 | **2** | 0 | 0 |
| FHV | อยู่ในเดือน | 0 | 0 | 0 |
| FHVHV | อยู่ในเดือน | 0 | 0 | 0 |

## ข้อสังเกตที่มีผลต่อการออกแบบ
- ชื่อคอลัมน์ต่างกัน 4 แบบ → ต้องมี schema_mapping (config/schema_mapping.yml)
- FHV/FHVHV ไม่มี passenger_count → เมตริกเสริม "ผู้โดยสาร" เทียบครบ 4 ประเภทไม่ได้ (เทียบได้เฉพาะ Yellow/Green)
- FHV ไม่มี distance/fare → เมตริกเสริมเทียบได้เฉพาะบางประเภท; เมตริกหลักจึงต้องเป็นจำนวน trip
- กฎ "pickup นอกเดือน" และ "dropoff<pickup" ใช้งานจริง (มีแถวเข้าเงื่อนไขใน Yellow/Green)
- ปริมาณ: FHVHV ม.ค. อย่างเดียว ~19.7M แถว มากกว่า Yellow ราว 6.6 เท่า
