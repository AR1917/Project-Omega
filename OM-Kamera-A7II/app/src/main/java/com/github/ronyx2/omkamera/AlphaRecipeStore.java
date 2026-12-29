package com.github.ronyx2.omkamera;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Safe non-destructive custom look/recipe YAML serializer & parser (#36).
 * Only stores user-facing creative parameters; never writes undocumented camera registers.
 */
public final class AlphaRecipeStore {
    private static final String[] ALLOWED_KEYS = new String[] {
        "name", "style", "saturation", "contrast", "sharpness", "white_balance", "exposure_ev"
    };

    private AlphaRecipeStore() {
    }

    public static String toYaml(Map<String, String> recipe) {
        StringBuilder sb = new StringBuilder();
        for (String key : ALLOWED_KEYS) {
            String value = recipe.get(key);
            if (value != null) {
                String safe = value.replace("\n", " ").replace("\r", " ").trim();
                sb.append(key).append(": ").append(safe).append('\n');
            }
        }
        return sb.toString();
    }

    public static Map<String, String> parseYaml(String text) {
        if (text == null) {
            return Collections.emptyMap();
        }
        Map<String, String> out = new LinkedHashMap<String, String>();
        String[] lines = text.split("\\r?\\n");
        for (String raw : lines) {
            String line = raw.trim();
            if (line.length() == 0 || line.startsWith("#")) {
                continue;
            }
            int colon = line.indexOf(':');
            if (colon <= 0) {
                continue;
            }
            String key = line.substring(0, colon).trim();
            String val = line.substring(colon + 1).trim();
            if (isAllowed(key)) {
                out.put(key, val);
            }
        }
        return Collections.unmodifiableMap(out);
    }

    private static boolean isAllowed(String key) {
        for (String allowed : ALLOWED_KEYS) {
            if (allowed.equals(key)) {
                return true;
            }
        }
        return false;
    }
}
