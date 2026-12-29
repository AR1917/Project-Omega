package com.github.ronyx2.omkamera;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;

public final class AlphaGroupsCDTest {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    public static void main(String[] args) throws Exception {
        // #35 adaptive wheel step acceleration
        check(AlphaWheelGuard.stepForInterval(25L) == 5, "very fast spin accelerates to 5");
        check(AlphaWheelGuard.stepForInterval(60L) == 3, "fast spin accelerates to 3");
        check(AlphaWheelGuard.stepForInterval(100L) == 2, "medium spin accelerates to 2");
        check(AlphaWheelGuard.stepForInterval(200L) == 1, "slow spin stays at 1");

        // #41 level filter smoothing
        AlphaLevelFilter level = new AlphaLevelFilter(0.25);
        level.update(0.0, 0.0);
        level.update(10.0, -4.0);
        check(Math.abs(level.pitchDeg() - 2.5) < 1e-9, "low-pass pitch smoothing");
        check(Math.abs(level.rollDeg() - (-1.0)) < 1e-9, "low-pass roll smoothing");
        level.reset();
        level.update(5.0, 2.0);
        check(Math.abs(level.pitchDeg() - 5.0) < 1e-9, "reset re-initializes filter");
        boolean rejectedNaN = false;
        try {
            level.update(Double.NaN, 1.0);
        } catch (IllegalArgumentException expected) {
            rejectedNaN = true;
        }
        check(rejectedNaN && Math.abs(level.pitchDeg() - 5.0) < 1e-9, "NaN rejected without latching filter");
        boolean rejectedInf = false;
        try {
            level.update(1.0, Double.POSITIVE_INFINITY);
        } catch (IllegalArgumentException expected) {
            rejectedInf = true;
        }
        check(rejectedInf && Math.abs(level.rollDeg() - 2.0) < 1e-9, "Infinity rejected without latching filter");

        // #42 hyperfocal & DoF
        double h = AlphaHyperfocal.hyperfocalMeters(50.0, 8.0, AlphaHyperfocal.FULL_FRAME_COC_MM);
        check(h > 10.0 && h < 11.0, "50mm f/8 hyperfocal ~10.47m");
        AlphaHyperfocal.Dof dof = AlphaHyperfocal.compute(50.0, 8.0, h, AlphaHyperfocal.FULL_FRAME_COC_MM);
        check(Double.isInfinite(dof.farMeters), "focusing at hyperfocal reaches infinity");
        check(dof.nearMeters > h * 0.45 && dof.nearMeters < h * 0.55, "near limit ~half hyperfocal");

        // #36 recipe YAML round-trip
        Map<String, String> recipe = new LinkedHashMap<String, String>();
        recipe.put("name", "Portra Proxy");
        recipe.put("style", "portrait");
        recipe.put("saturation", "-1");
        recipe.put("unsafe_register", "0xDEAD");
        String yaml = AlphaRecipeStore.toYaml(recipe);
        check(!yaml.contains("unsafe_register"), "unknown keys stripped from YAML");
        Map<String, String> parsed = AlphaRecipeStore.parseYaml(yaml);
        check("Portra Proxy".equals(parsed.get("name")) && "-1".equals(parsed.get("saturation")), "recipe round-trips cleanly");

        // #50, #51, #53 API guard & schema
        AlphaApiGuard guard = new AlphaApiGuard(true, 2, 1000L);
        check(AlphaApiGuard.isMutatingPath("/api/shoot"), "shoot is mutating");
        check(!AlphaApiGuard.isMutatingPath("/api/media"), "media is read-only");
        check(!guard.allowRequest(100L, true), "read-only mode blocks mutating endpoint");
        check(guard.allowRequest(100L, false), "first read allowed");
        check(guard.allowRequest(200L, false), "second read allowed");
        check(!guard.allowRequest(300L, false), "third read rate-limited");
        check(guard.allowRequest(1200L, false), "window resets cleanly");
        check(AlphaApiGuard.errorJson("rate_limited").contains("\"schema\":1"), "schema version included");

        // #55, #56 safe atomic write
        File tmpDir = File.createTempFile("omega_safe_", "");
        tmpDir.delete();
        tmpDir.mkdirs();
        try {
            File target = new File(tmpDir, "state.json");
            byte[] data = "{\"ok\":true}".getBytes(StandardCharsets.UTF_8);
            AlphaSafeWrite.writeAtomic(target, data, 0L);
            check(target.isFile() && target.length() == data.length, "atomic write creates file cleanly");
            check(!new File(tmpDir, ".state.json.tmp").exists(), "temp file removed after atomic rename");
        } finally {
            File[] kids = tmpDir.listFiles();
            if (kids != null) {
                for (File k : kids) {
                    k.delete();
                }
            }
            tmpDir.delete();
        }

        System.out.println("AlphaGroupsCDTest passed");
    }
}
