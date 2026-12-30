package com.github.ronyx2.omkamera;

import java.util.ArrayList;

/** Host contract test for AlphaRawPipeline.runWithReadiness integration. */
public final class AlphaPipelineWiringTest {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    public static void main(String[] args) throws Exception {
        final int[] calls = new int[1];
        AlphaRawPipeline.Backend<String> backend = new AlphaRawPipeline.Backend<String>() {
            @Override public boolean verified() { return true; }
            @Override public void preserve(String raw) { calls[0]++; }
            @Override public void begin(AlphaRawPipeline.Mode mode) {}
            @Override public void add(String raw, boolean last) {}
            @Override public void developAndStore() {}
            @Override public void close() {}
        };
        ArrayList<String> frames = new ArrayList<String>();
        frames.add("f1.ARW");
        frames.add("f2.ARW");

        // Blocked on thermal limit before backend is touched
        boolean blocked = false;
        try {
            AlphaRawPipeline.runWithReadiness(backend, AlphaRawPipeline.Mode.NR, frames,
                    512L * 1024L * 1024L, 7400, 24L * 1024L * 1024L, 62, 55, 50L, 200L);
        } catch (IllegalStateException expected) {
            blocked = expected.getMessage().contains("thermal_limit");
        }
        check(blocked && calls[0] == 0, "over-temp blocks pipeline before backend calls");

        // Passes cleanly when storage, battery, thermal, and latency are healthy
        AlphaRawPipeline.runWithReadiness(backend, AlphaRawPipeline.Mode.NR, frames,
                512L * 1024L * 1024L, 7400, 24L * 1024L * 1024L, 42, 55, 50L, 200L);
        check(calls[0] == 2, "healthy readiness allows pipeline execution");

        System.out.println("AlphaPipelineWiringTest passed");
    }
}
