# Battery, Thermal & Card-Throughput Profiling Protocol (#99)

Use this protocol when validating physical ILCE-7M2 (firmware 4.01) performance
for extended bursts, Holy Grail time-lapses, or Wi-Fi RAW transfers.

- **Battery baseline:** Record starting/ending mV via `AlphaBurstReadiness` before and after a 20-frame burst and a 10-minute Wi-Fi transfer.
- **Thermal margin:** Monitor camera body temperature during sustained capture and pause cleanly if Sony firmware reports thermal warnings.
- **SD write throughput:** Measure wall-clock time to flush 8 uncompressed 14-bit ARWs and confirm free-space headroom remains above 64 MiB.
- **Wi-Fi transfer throughput:** Pull 1 full ARW via `camera_pull.py` and verify `/api/sha256` match, `Range` resume after intentional disconnect, and zero file modification on the card.
