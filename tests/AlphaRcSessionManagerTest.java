package com.github.ronyx2.omkamera;

public final class AlphaRcSessionManagerTest {
    public static void main(String[] args) {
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

        mgr.requestSingleShutter(true);
        mgr.markWriteObserved(true);
        if (mgr.getJournalState() != AlphaRcSessionManager.JournalState.VALIDATED) {
            throw new AssertionError("Expected VALIDATED journal state");
        }

        mgr.closeSafely();
        mgr.closeSafely(); // double close must be safe
        if (mgr.isPreviewActive() || mgr.getAllocatedWorkspaceBytes() != 0L) {
            throw new AssertionError("closeSafely must release preview and workspace");
        }
        System.out.println("AlphaRcSessionManagerTest passed");
    }
}
