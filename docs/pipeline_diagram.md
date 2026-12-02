# Pipeline / Data Flow Diagram

![pipeline](pipeline_diagram.png)  (regenerate: `make diagram`)

```mermaid
flowchart LR
  SRC[(TLC: 24 Parquet + zone CSV)] --> C{1 check_batch<br/>_SUCCESS exists?}
  C -- yes --> SK[SKIPPED]
  C -- no --> I[2 ingest<br/>atomic download + sha256] --> RAW[(data/raw)]
  RAW --> V{3 validate<br/>file-level gate}
  V -- FAIL --> F[FAILED_VALIDATION<br/>no output, no marker]
  V -- PASS --> T[4 transform<br/>central schema + record rules]
  T --> TR[(warehouse/trusted)]
  T --> Q[(data/quarantine<br/>rejected + reason)]
  TR --> CU[5 curate<br/>zone join + derived cols] --> CUR[(warehouse/curated)]
  CUR --> VE{6 verify<br/>8 checks}
  VE -- pass --> M[[_SUCCESS.json]] --> R[7 report<br/>answer, DQ report, chart]
  VE -- fail --> N[no marker<br/>batch stays NEW]
```
