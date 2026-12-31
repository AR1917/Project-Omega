package com.github.ronyx2.omkamera;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Consolidated RC1 camera-side session, control, bounded-burst, memory-budget,
 * and lifecycle manager for Sony ILCE-7M2 (API 10+ / Java 8 compatible).
 */
public final class AlphaRcSessionManager {

    public enum UiState {
        PREVIEW, MENU, STACKING, DIAGNOSTICS, EXIT
    }

    public enum JournalState {
        PLANNED, AUTHORIZED, SHUTTER_REQUESTED, ACKNOWLEDGED, UNCERTAIN,
        WRITE_OBSERVED, VALIDATED, MANIFEST_COMMITTED, STAGED,
        OUTPUT_VERIFIED, PUBLISHED, CANCELLED
    }

    public static final int MIN_RC_BURST_FRAMES = 2;
    public static final int MAX_RC_BURST_FRAMES = 5;
    public static final long DEFAULT_WORKSPACE_BUDGET_BYTES = 16L * 1024L * 1024L;

    public static final int KEY_MENU = 82;
    public static final int KEY_BACK = 4;
    public static final int KEY_SHUTTER_HALF = 1001;
    public static final int KEY_SHUTTER_FULL = 1002;
    public static final int SCAN_MENU = 514;
    public static final int SCAN_SHUTTER_HALF = 517;
    public static final int SCAN_SHUTTER_FULL = 518;

    private UiState uiState = UiState.PREVIEW;
    private JournalState journalState = JournalState.PLANNED;
    private boolean previewActive = false;
    private boolean shutterArmed = false;
    private boolean focusLocked = false;
    private int lastKeyDown = -1;
    private int shutterCount = 0;
    private long nextTxId = 1L;
    private long activeTxId = -1L;
    private long allocatedWorkspaceBytes = 0L;
    private final long workspaceBudgetBytes;
    private final List<String> journalLog = new ArrayList<String>();

    public AlphaRcSessionManager() {
        this(DEFAULT_WORKSPACE_BUDGET_BYTES);
    }

    public AlphaRcSessionManager(long workspaceBudgetBytes) {
        if (workspaceBudgetBytes <= 0L) {
            throw new IllegalArgumentException("workspaceBudgetBytes must be positive");
        }
        this.workspaceBudgetBytes = workspaceBudgetBytes;
    }

    /** Sprint 1: Startup displays live preview without changing settings, focusing, or firing shutter. */
    public void startupPreviewOnly() {
        previewActive = true;
        uiState = UiState.PREVIEW;
        shutterArmed = false;
        focusLocked = false;
    }

    public UiState getUiState() {
        return uiState;
    }

    public void navigateTo(UiState next) {
        if (next != null) {
            uiState = next;
        }
    }

    public UiState handleScanOrKeyEvent(int keyCode, int scanCode, boolean isDown, boolean isRepeat) {
        int effective = (scanCode == SCAN_MENU || scanCode == SCAN_SHUTTER_HALF || scanCode == SCAN_SHUTTER_FULL)
                ? scanCode : keyCode;
        return handleKeyEvent(effective, isDown, isRepeat);
    }

    /** Sprint 1: MENU/BACK escape from every state with held-key deduplication. */
    public UiState handleKeyEvent(int keyCode, boolean isDown, boolean isRepeat) {
        if (isDown && isRepeat) {
            return uiState;
        }
        boolean isMenuOrBack = (keyCode == KEY_MENU || keyCode == KEY_BACK || keyCode == SCAN_MENU);
        boolean isHalfShutter = (keyCode == KEY_SHUTTER_HALF || keyCode == SCAN_SHUTTER_HALF);
        if (isDown) {
            if (lastKeyDown == keyCode) {
                return uiState;
            }
            lastKeyDown = keyCode;
            if (isMenuOrBack) {
                if (uiState != UiState.PREVIEW) {
                    uiState = UiState.PREVIEW;
                } else {
                    uiState = UiState.EXIT;
                    previewActive = false;
                }
            } else if (isHalfShutter && previewActive && uiState == UiState.PREVIEW) {
                focusLocked = true;
                shutterArmed = true;
            }
        } else {
            if (lastKeyDown == keyCode) {
                lastKeyDown = -1;
            }
            if (isHalfShutter) {
                focusLocked = false;
                shutterArmed = false;
            }
        }
        return uiState;
    }

    /** Sprint 2: Bounded RAW burst validation (2..5 frames, battery, card space, busy). */
    public boolean canStartBurst(int frameCount, int batteryPercent, long freeCardBytes, long requiredBytes, boolean cameraBusy) {
        if (frameCount < MIN_RC_BURST_FRAMES || frameCount > MAX_RC_BURST_FRAMES) {
            return false;
        }
        if (batteryPercent < 15 || freeCardBytes < requiredBytes || cameraBusy) {
            return false;
        }
        return previewActive && uiState == UiState.PREVIEW;
    }

    /** Task 1: Explicit pre-shutter authorization with unique txId and outstanding-request rejection. */
    public synchronized long authorizeShutterBeforeCapture(String source, boolean explicitUserAction) {
        if (!explicitUserAction || !previewActive || uiState != UiState.PREVIEW || activeTxId != -1L) {
            return -1L;
        }
        long txId = nextTxId++;
        activeTxId = txId;
        journalState = JournalState.SHUTTER_REQUESTED;
        shutterCount++;
        journalLog.add("TX#" + txId + ":SHUTTER_REQUESTED:" + (source == null ? "unknown" : source));
        return txId;
    }

    public synchronized boolean isShutterAuthorized(long txId) {
        return txId > 0L && txId == activeTxId && journalState == JournalState.SHUTTER_REQUESTED;
    }

    /** Task 1: Validate actual file existence, non-empty size, and valid extension (never "?"). */
    public synchronized void markWriteObserved(String filePath) {
        if (activeTxId == -1L) {
            return; // stale callback
        }
        boolean valid = false;
        if (filePath != null && !filePath.isEmpty() && !"?".equals(filePath)) {
            java.io.File f = new java.io.File(filePath);
            if (f.isFile() && f.length() > 0L) {
                String lower = filePath.toLowerCase();
                valid = lower.endsWith(".arw") || lower.endsWith(".jpg") || lower.endsWith(".jpeg");
            }
        }
        journalState = valid ? JournalState.VALIDATED : JournalState.UNCERTAIN;
        journalLog.add("TX#" + activeTxId + ":" + journalState.name() + ":" + (filePath == null ? "null" : filePath));
        activeTxId = -1L;
    }

    public synchronized void markUncertain() {
        if (activeTxId != -1L) {
            journalState = JournalState.UNCERTAIN;
            journalLog.add("TX#" + activeTxId + ":UNCERTAIN");
            activeTxId = -1L;
        }
    }

    public long getActiveTxId() {
        return activeTxId;
    }

    public JournalState getJournalState() {
        return journalState;
    }

    public int getShutterCount() {
        return shutterCount;
    }

    public List<String> getJournalLog() {
        return Collections.unmodifiableList(journalLog);
    }

    /** Sprint 4: Hard 16 MiB (configurable) workspace admission budget. */
    public boolean tryAllocateWorkspace(long bytes) {
        if (bytes <= 0L || allocatedWorkspaceBytes + bytes > workspaceBudgetBytes) {
            return false;
        }
        allocatedWorkspaceBytes += bytes;
        return true;
    }

    public void releaseWorkspace(long bytes) {
        allocatedWorkspaceBytes = Math.max(0L, allocatedWorkspaceBytes - Math.max(0L, bytes));
    }

    public long getAllocatedWorkspaceBytes() {
        return allocatedWorkspaceBytes;
    }

    /** Sprint 5: Safe idempotent lifecycle cleanup (no auto-capture, no throw on double close). */
    public void closeSafely() {
        previewActive = false;
        shutterArmed = false;
        focusLocked = false;
        lastKeyDown = -1;
        allocatedWorkspaceBytes = 0L;
        if (journalState == JournalState.SHUTTER_REQUESTED) {
            journalState = JournalState.CANCELLED;
            journalLog.add("CANCELLED");
        }
        uiState = UiState.EXIT;
    }

    public boolean isShutterArmed() {
        return shutterArmed;
    }

    public boolean isPreviewActive() {
        return previewActive;
    }
}
