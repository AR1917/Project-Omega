package com.github.ronyx2.omkamera;

import android.content.Context;

public final class RootShell {
    public static final boolean LOADED = false;

    private RootShell() {}

    public static String[] names() {
        return new String[0];
    }

    public static String title(String name) {
        return name;
    }

    public static String status() {
        return "Disabled for safety";
    }

    public static synchronized String run(
            Context ctx, String name, long timeoutMs) {
        return "Fehler: Root access disabled";
    }
}
