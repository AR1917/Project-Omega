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


        // Uncertain capture must block subsequent requests.
        if (mgr.authorizeShutterBeforeCapture("retry", true) != -1L) {
            throw new AssertionError("Uncertain capture must block retry");
        }

        // Independent test session, not a recovery operation.
        AlphaRcSessionManager fresh = new AlphaRcSessionManager();
        fresh.startupPreviewOnly();

        long tx2 = fresh.authorizeShutterBeforeCapture("sequence", true);
        if (tx2 <= 0L) {
            throw new AssertionError("Independent session authorization failed");
        }

        File tmpArw = File.createTempFile("omega_test_", ".arw");
        tmpArw.deleteOnExit();

        try (FileOutputStream fos = new FileOutputStream(tmpArw)) {
            fos.write(new byte[]{1, 2, 3, 4});
        }

        fresh.markWriteObserved(tmpArw.getAbsolutePath());

        if (fresh.getJournalState()
                != AlphaRcSessionManager.JournalState.UNCERTAIN) {
            throw new AssertionError(
                "Fake ARW and uncorrelated callback must remain UNCERTAIN");
        }

        if (fresh.authorizeShutterBeforeCapture("retry", true) != -1L) {
            throw new AssertionError("Uncertain capture retry accepted");
        }

        mgr.closeSafely();
        mgr.closeSafely();

        long reserved = 8L * 1024L * 1024L;

        if (mgr.isPreviewActive()
                || mgr.getAllocatedWorkspaceBytes() != reserved) {
            throw new AssertionError(
                "Close must preserve outstanding worker reservation");
        }

        mgr.releaseWorkspace(Long.MAX_VALUE);

        if (mgr.getAllocatedWorkspaceBytes() != reserved) {
            throw new AssertionError("Excessive release corrupted accounting");
        }

        mgr.releaseWorkspace(reserved);

        if (mgr.getAllocatedWorkspaceBytes() != 0L) {
            throw new AssertionError("Worker release failed");
        }

        System.out.println("AlphaRcSessionManagerTest passed");
    }
}
