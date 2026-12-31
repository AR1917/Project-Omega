package com.github.ronyx2.omkamera;

import java.io.File;
import java.io.FileOutputStream;

public final class AlphaRcSessionManagerTest {
    public static void main(String[] args) throws Exception {
        AlphaRcSessionManager mgr = new AlphaRcSessionManager();
        mgr.startupPreviewOnly();
        if (!mgr.isPreviewActive() || mgr.getShutterCount() != 0) {
            throw new AssertionError("Startup must open preview without firing shutter");
        }

        // MENU/BACK escape from nested state and preview
        mgr.navigateTo(AlphaRcSessionManager.UiState.STACKING);
        if (mgr.handleKeyEvent(AlphaRcSessionManager.KEY_MENU, true, false) != AlphaRcSessionManager.UiState.PREVIEW) {
            throw new AssertionError("MENU from STACKING must return to PREVIEW");
        }
        mgr.handleKeyEvent(AlphaRcSessionManager.KEY_MENU, false, false);
        if (mgr.handleKeyEvent(AlphaRcSessionManager.KEY_MENU, true, false) != AlphaRcSessionManager.UiState.EXIT) {
            throw new AssertionError("MENU from PREVIEW must exit");
        }

        // Re-init for burst & memory budget checks
        mgr.startupPreviewOnly();
        if (mgr.canStartBurst(6, 80, 100_000_000L, 10_000_000L, false)) {
            throw new AssertionError("RC burst > 5 frames must be rejected");
        }
        if (!mgr.canStartBurst(5, 80, 100_000_000L, 10_000_000L, false)) {
            throw new AssertionError("Valid 5-frame RC burst must be accepted");
        }
        if (!mgr.tryAllocateWorkspace(8L * 1024L * 1024L)) {
            throw new AssertionError("8 MiB allocation within 16 MiB budget must succeed");
        }
        if (mgr.tryAllocateWorkspace(10L * 1024L * 1024L)) {
            throw new AssertionError("Allocation exceeding 16 MiB budget must fail closed");
        }

        // Task 1: pre-shutter authorization, duplicate rejection, and real file validation
        long tx1 = mgr.authorizeShutterBeforeCapture("capture", true);
        if (tx1 <= 0L || !mgr.isShutterAuthorized(tx1)) {
            throw new AssertionError("Expected valid tx1");
        }
        if (mgr.authorizeShutterBeforeCapture("capture", true) != -1L) {
            throw new AssertionError("Outstanding shutter request must be rejected");
        }
        // "?" must never qualify as validated RAW evidence
        mgr.markWriteObserved("?");
        if (mgr.getJournalState() != AlphaRcSessionManager.JournalState.UNCERTAIN) {
            throw new AssertionError("Filename '?' must remain UNCERTAIN");
        }

        long tx2 = mgr.authorizeShutterBeforeCapture("sequence", true);
        File tmpArw = File.createTempFile("omega_test_", ".arw");
        tmpArw.deleteOnExit();
        try (FileOutputStream fos = new FileOutputStream(tmpArw)) {
            fos.write(new byte[]{1, 2, 3, 4});
        }
        mgr.markWriteObserved(tmpArw.getAbsolutePath());
        if (mgr.getJournalState() != AlphaRcSessionManager.JournalState.VALIDATED) {
            throw new AssertionError("Real non-empty .arw file must be VALIDATED");
        }

        mgr.closeSafely();
        mgr.closeSafely(); // double close must be safe
        if (mgr.isPreviewActive() || mgr.getAllocatedWorkspaceBytes() != 0L) {
            throw new AssertionError("closeSafely must release preview and workspace");
        }
        System.out.println("AlphaRcSessionManagerTest passed");
    }
}
