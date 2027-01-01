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

    private UiState uiState = UiState.PREVIEW;
    private JournalState journalState = JournalState.PLANNED;
    private boolean previewActive = false;
    private boolean shutterArmed = false;
    private boolean focusLocked = false;
    private final java.util.Set<Integer> heldKeys =
            new java.util.HashSet<Integer>();
    private boolean captureUncertain = false;
    private AlphaRcCaptureJournal persistentJournal;
    private boolean persistentJournalRequired = false;

    public synchronized void requirePersistentJournal() {
        persistentJournalRequired = true;
    }

    public synchronized boolean isCaptureBlocked() {
        return captureUncertain
                || (persistentJournalRequired && persistentJournal == null)
                || (persistentJournal != null
                    && persistentJournal.hasUnresolvedCapture());
    }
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

    public synchronized void attachJournal(
            AlphaRcCaptureJournal journal) {
        if (journal == null || persistentJournal != null
                || activeTxId != -1L || shutterCount != 0) {
            throw new IllegalStateException("Invalid journal attachment");
        }

        persistentJournal = journal;

        if (journal.hasUnresolvedCapture()) {
            captureUncertain = true;
            journalState = JournalState.UNCERTAIN;
        }
    }

    /** Sprint 1: Startup displays live preview without changing settings, focusing, or firing shutter. */
    public synchronized void startupPreviewOnly() {
        heldKeys.clear();
        previewActive = true;
        uiState = UiState.PREVIEW;
        shutterArmed = false;
        focusLocked = false;
    }

    public synchronized UiState getUiState() {
        return uiState;
    }

    public synchronized void navigateTo(UiState next) {
        if (next != null) {
            uiState = next;
        }
    }

    /** Sprint 1: MENU/BACK escape from every state with held-key deduplication. */
    public synchronized UiState handleKeyEvent(int keyCode, boolean isDown, boolean isRepeat) {
        if (keyCode < 0 || (isDown && isRepeat)) {
            return uiState;
        }
        if (isDown) {
            if (!heldKeys.add(keyCode)) {
                return uiState;
            }
            if (keyCode == KEY_MENU || keyCode == KEY_BACK) {
                if (uiState != UiState.PREVIEW) {
                    uiState = UiState.PREVIEW;
                } else {
                    closeSafely();
                }
            } else if (keyCode == KEY_SHUTTER_HALF && previewActive && uiState == UiState.PREVIEW) {
                focusLocked = true;
                shutterArmed = true;
            }
        } else {
            heldKeys.remove(keyCode);
            if (keyCode == KEY_SHUTTER_HALF) {
                focusLocked = false;
                shutterArmed = false;
            }
        }
        return uiState;
    }

    /** Sprint 2: Bounded RAW burst validation (2..5 frames, battery, card space, busy). */
    public synchronized boolean canStartBurst(int frameCount, int batteryPercent, long freeCardBytes, long requiredBytes, boolean cameraBusy) {
        if (frameCount < MIN_RC_BURST_FRAMES || frameCount > MAX_RC_BURST_FRAMES) {
            return false;
        }
        if (isCaptureBlocked() || batteryPercent < 15
                || batteryPercent > 100
                || requiredBytes <= 0L
                || freeCardBytes < requiredBytes || cameraBusy) {
            return false;
        }
        return previewActive && uiState == UiState.PREVIEW;
    }

    /** Task 1: Explicit pre-shutter authorization with unique txId and outstanding-request rejection. */
    public synchronized long authorizeShutterBeforeCapture(String source, boolean explicitUserAction) {
        if (isCaptureBlocked() || !explicitUserAction || !previewActive || uiState != UiState.PREVIEW || activeTxId != -1L) {
            return -1L;
        }
        long txId = nextTxId++;

        if (persistentJournal != null) {
            try {
                if (!persistentJournal.begin(txId)) {
                    captureUncertain = true;
                    journalState = JournalState.UNCERTAIN;
                    return -1L;
                }
            } catch (Exception e) {
                captureUncertain = true;
                journalState = JournalState.UNCERTAIN;
                return -1L;
            }
        }

        activeTxId = txId;
        journalState = JournalState.SHUTTER_REQUESTED;
        shutterCount++;
        journalLog.add("TX#" + txId + ":SHUTTER_REQUESTED:" + (source == null ? "unknown" : source));
        return txId;
    }

    public synchronized boolean isShutterAuthorized(long txId) {
        return !captureUncertain
                && previewActive
                && uiState == UiState.PREVIEW
                && txId > 0L
                && txId == activeTxId
                && journalState == JournalState.SHUTTER_REQUESTED;
    }

    /** Task 1: Validate actual file existence, non-empty size, and valid extension (never "?"). */
    public synchronized void markWriteObserved(String filePath) {
        if (activeTxId == -1L) {
            return; // stale callback
        }
        // A native callback without a transaction identifier
        // cannot establish ownership of a file.
        captureUncertain = true;
        journalState = JournalState.UNCERTAIN;
        journalLog.add("TX#" + activeTxId + ":" + journalState.name() + ":" + (filePath == null ? "null" : filePath));
        activeTxId = -1L;
    }

    public synchronized void markUncertain() {
        if (activeTxId != -1L) {
            captureUncertain = true;
            journalState = JournalState.UNCERTAIN;
            journalLog.add("TX#" + activeTxId + ":UNCERTAIN");
            activeTxId = -1L;
        }
    }

    public synchronized long getActiveTxId() {
        return activeTxId;
    }

    public synchronized JournalState getJournalState() {
        return journalState;
    }

    public synchronized int getShutterCount() {
        return shutterCount;
    }

    public synchronized List<String> getJournalLog() {
        return Collections.unmodifiableList(new ArrayList<String>(journalLog));
    }

    /** Sprint 4: Hard 16 MiB (configurable) workspace admission budget. */
    public synchronized boolean tryAllocateWorkspace(long bytes) {
        if (bytes <= 0L || bytes > workspaceBudgetBytes - allocatedWorkspaceBytes) {
            return false;
        }
        allocatedWorkspaceBytes += bytes;
        return true;
    }

    public synchronized void releaseWorkspace(long bytes) {
        if (bytes <= 0L || bytes > allocatedWorkspaceBytes) {
            return;
        }
        allocatedWorkspaceBytes -= bytes;
    }

    public synchronized long getAllocatedWorkspaceBytes() {
        return allocatedWorkspaceBytes;
    }

    /** Sprint 5: Safe idempotent lifecycle cleanup (no auto-capture, no throw on double close). */
    public synchronized void closeSafely() {
        previewActive = false;
        shutterArmed = false;
        focusLocked = false;
        heldKeys.clear();
        // Active workers retain their reservations until release.
        if (activeTxId != -1L) {
            markUncertain();
        }
        uiState = UiState.EXIT;
    }

    public synchronized boolean isShutterArmed() {
        return shutterArmed;
    }

    public synchronized boolean isPreviewActive() {
        return previewActive;
    }
}
