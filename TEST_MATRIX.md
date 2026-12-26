# Test matrix

| Check | Source | Status |
|---|---|---|
| Java regressions | `bash test.sh` | Baseline reproduced |
| Python regressions | `python -m pytest -q computational camera_dev` | Baseline reproduced |
| Full-resolution RAW replay | Sprint 23 checkpoint | 21 cases passed previously |
| Uploaded firmware 4.01 RAW decode | Java `RawValidate` versus LibRaw | Both supplied compressed files match |
| Android APK reproducibility | Sprint 23 checkpoint | Two matching clean unsigned builds previously |
| On-camera operation | ILCE-7M2 firmware 4.01 | Pending |
