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
    private int lastKeyDown = -1;
    private int shutterCount = 0;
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

    /** Sprint 1: MENU/BACK escape from every state with held-key deduplication. */
    public UiState handleKeyEvent(int keyCode, boolean isDown, boolean isRepeat) {
        if (isDown && isRepeat) {
            return uiState;
        }
        if (isDown) {
            if (lastKeyDown == keyCode) {
                return uiState;
            }
            lastKeyDown = keyCode;
            if (keyCode == KEY_MENU || keyCode == KEY_BACK) {
                if (uiState != UiState.PREVIEW) {
                    uiState = UiState.PREVIEW;
                } else {
                    uiState = UiState.EXIT;
                    previewActive = false;
                }
            } else if (keyCode == KEY_SHUTTER_HALF && previewActive && uiState == UiState.PREVIEW) {
                focusLocked = true;
                shutterArmed = true;
            }
        } else {
            if (lastKeyDown == keyCode) {
                lastKeyDown = -1;
            }
            if (keyCode == KEY_SHUTTER_HALF) {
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

    /** Sprint 2: Explicit user shutter only; never auto-retries uncertain outcomes. */
    public JournalState requestSingleShutter(boolean explicitUserAction) {
        if (!explicitUserAction || !previewActive || uiState != UiState.PREVIEW) {
            return journalState;
        }
        journalState = JournalState.AUTHORIZED;
        journalLog.add("AUTHORIZED");
        journalState = JournalState.SHUTTER_REQUESTED;
        shutterCount++;
        journalLog.add("SHUTTER_REQUESTED#" + shutterCount);
        return journalState;
    }

    public void markWriteObserved(boolean validFile) {
        if (journalState == JournalState.SHUTTER_REQUESTED || journalState == JournalState.ACKNOWLEDGED) {
            journalState = validFile ? JournalState.VALIDATED : JournalState.UNCERTAIN;
            journalLog.add(journalState.name());
        }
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

    public boolean isPreviewActive() {
        return previewActive;
    }
}
