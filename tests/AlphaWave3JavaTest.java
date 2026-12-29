package com.github.ronyx2.omkamera;

import java.util.Collections;
import java.util.Map;

public final class AlphaWave3JavaTest {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    public static void main(String[] args) {
        // #60 error catalog
        String err = AlphaErrorCatalog.json(AlphaErrorCatalog.INVALID_PATH);
        check(err.contains("\"schema\":1") && err.contains("\"invalid_path\""), "error catalog formats schema v1 json");

        // #52 ETag helper
        String e1 = AlphaMediaIndex.etagFor(Collections.<AlphaMediaIndex.MediaPair>emptyList());
        String e2 = AlphaMediaIndex.etagFor(Collections.<AlphaMediaIndex.MediaPair>emptyList());
        check(e1.startsWith("W/\"") && e1.equals(e2), "empty media ETag deterministic");

        // #83 edge cases for recipe parser & API guard
        Map<String, String> empty = AlphaRecipeStore.parseYaml("# comment only\n\nbadline\n");
        check(empty.isEmpty(), "comment-only recipe returns empty map");
        check(AlphaApiGuard.errorJson("a\"b").contains("a_b"), "quotes sanitized in error JSON");

        System.out.println("AlphaWave3JavaTest passed");
    }
}
