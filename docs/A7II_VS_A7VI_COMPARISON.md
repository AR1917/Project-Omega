# Sony α7 II (`ILCE-7M2` + Project Omega) vs. Modern Sony α7 / α7R-Series (α7 VI & α7R VI-Class)

> **Honesty & Hardware Boundary Note (`AGENTS.md`):**  
> The Sony α7 II (`ILCE-7M2`, firmware `4.01`) runs an older BIONZ X / Android 4.x ARMv7-A SoC with a 24.3 MP front-illuminated CMOS sensor and UHS-I SD interface. Software injected via PMCA (`OM-Kamera-A7II`) **cannot** alter physical sensor readout speed, add a hardware AI NPU, or bypass factory bootloader/firmware protections. Software-only items can improve **capture scheduling, NEON/JNI throughput, memory streaming, atomic SD I/O, focus/exposure assistance, and host-side computational reconstruction**.

## 1. Feature Comparison

| Domain | Sony α7 II (`ILCE-7M2` Stock) | Project Omega (`OM-Kamera-A7II` + `computational/`) | Modern α7-Series (α7 IV / α7 V / α7 VI-Class) | Modern α7R-Series (α7R V / α7R VI-Class) | Gap & Feasibility on A7 II Chip |
|---|---|---|---|---|---|
| **Sensor & Bit Depth** | 24.3 MP, 14-bit compressed/uncompressed ARW | Verified 14-bit decode (`RawFile.java`, `verified_arw.py`), per-phase black/white/defect contracts (`host_contract`) | 33–44 MP, 14-bit lossless compressed, fast readout | 61 MP+ high-res BSI CMOS, 14-bit lossless compressed | Hardware sensor fixed; **lossless/tiled host & JNI packing** feasible |
| **Multi-Frame NR & SR** | Basic JPEG Multi-Frame NR | `AlphaBurstScheduler`, `cfa_inverse.py`, `cfa_multiscale.py`, `omega_pipeline.py` (0/66 regressions on host) | Composite RAW NR (4–32 frames) | 4/16-shot Pixel Shift Multi Shoot (up to 240 MP composite) | **Feasible:** bounded 2–8 frame capture on-camera + full 24/48 MP host reconstruction |
| **Autofocus & Tracking** | 117-pt phase + 25-pt contrast AF, basic Eye AF | `AlphaEyeTarget`, `AlphaSubject`, `AlphaFocusAssist`, `AlphaCaptureModesContract` (`host_contract`) | Real-time AI subject/eye/animal/bird/vehicle recognition | Dedicated AI processing unit, 693-pt phase AF, pose estimation | **Partial:** lightweight ROI/contrast tracking on preview frames; no hardware NPU |
| **Bracketing & HDR** | Basic AE/WB/DRO bracketing | `AlphaBracket`, `AlphaBurstScheduler`, `omega_hdr.py`, `omega_scene_modes.py` | Multi-shot HDR, Focus Bracketing | Multi-shot HDR (`ILCE-7RM6`), Focus Bracketing (up to 299 steps) | **Feasible:** manual/stepped focus & shutter bracketing with readback verification |
| **Stabilization & Motion** | 5-axis IBIS (no gyro-metadata fusion in stock app) | `AlphaMotion`, `AlphaLevelFilter`, `AlphaShutterGate`, `omega_capture_restore.py` | Active/Dynamic IBIS + gyro-assisted stabilization | 8-stop 5-axis IBIS + pixel-level gyro compensation | **Partial:** read-only motion/level gating; never command IBIS actuators |
| **Storage & Reliability** | Standard DCIM write | `AlphaSafeWrite` (temp+fsync+rename), `AlphaStagedExport`, `TiffOut.writeAtomic` | Dual CFexpress Type A / UHS-II, faster buffer clear | Dual CFexpress Type A / UHS-II, high-bandwidth 61 MP+ buffer | **Feasible:** atomic SD writes, headroom preflight, interrupted-write recovery |
| **Connectivity & Control** | PlayMemories / basic Wi-Fi | `DebugServer` (loopback `startLocalOnly`), `McpServer`, `camera_pull.py` (SHA-256 + 206 resume) | Creators' App, USB-C 10Gbps, FTP/SFTP background | Creators' App, USB-C 10Gbps, tethered 61 MP+ studio transfer | **Feasible:** token-gated loopback/LAN pull, resumable verified transfers |
| **Color & Tone** | Creative Style / Picture Profile | `AlphaRecipeStore` (64 KiB YAML), `omega_layers_color.py` (linear layers, filmic rolloff) | S-Cinetone, Creative Looks, HEIF 10-bit | S-Cinetone, Creative Looks, HEIF 10-bit, 16-bit RAW output | **Feasible:** linear DNG/TIFF masters + non-destructive recipes |

## 2. Full 5,000-Item On-Camera Improvement Catalog

See `docs/A7II_VS_A7VI_5000_IMPROVEMENTS.csv` (`OMG-A7II-0001` through `OMG-A7II-5000`) for 5,000 concrete, non-redundant engineering, performance, NEON/JNI, memory-streaming, and reliability items scoped for `OM-Kamera-A7II`.
