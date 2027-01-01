package com.github.ronyx2.omkamera;

import java.io.File;
import java.io.RandomAccessFile;

public class OmegaRound5Test {
    private static int checks = 0;

    private static void check(boolean ok, String name) {
        if (!ok) throw new AssertionError(name);
        checks++;
        System.out.println("PASS: " + name);
    }

    public static void main(String[] args) throws Exception {
        File dir = new File(args[0]);
        check(dir.mkdir(), "Create isolated test directory");

        AlphaRcSessionManager missing =
                new AlphaRcSessionManager();
        missing.requirePersistentJournal();
        missing.startupPreviewOnly();

        check(missing.isCaptureBlocked(),
                "Missing required journal blocks capture");

        check(missing.authorizeShutterBeforeCapture(
                "test", true) == -1L,
                "Missing journal rejects authorization");

        AlphaRcCaptureJournal journal =
                new AlphaRcCaptureJournal(dir);

        check(!journal.hasUnresolvedCapture(),
                "Fresh journal has no pending capture");

        AlphaRcSessionManager mgr =
                new AlphaRcSessionManager();

        mgr.requirePersistentJournal();
        mgr.attachJournal(journal);
        mgr.startupPreviewOnly();

        check(!mgr.isCaptureBlocked(),
                "Fresh attached journal available");

        long tx = mgr.authorizeShutterBeforeCapture(
                "test", true);

        check(tx > 0, "First authorization succeeds");

        check(journal.hasUnresolvedCapture(),
                "Persistent marker exists");

        check(!journal.begin(tx + 1),
                "Duplicate marker creation rejected");

        check(mgr.authorizeShutterBeforeCapture(
                "retry", true) == -1L,
                "Duplicate capture rejected");

        mgr.closeSafely();

        check(journal.hasUnresolvedCapture(),
                "Closing preserves pending evidence");

        AlphaRcSessionManager restarted =
                new AlphaRcSessionManager();

        restarted.requirePersistentJournal();
        restarted.attachJournal(
                new AlphaRcCaptureJournal(dir));
        restarted.startupPreviewOnly();

        check(restarted.isCaptureBlocked(),
                "Restart detects unresolved capture");

        check(restarted.authorizeShutterBeforeCapture(
                "retry", true) == -1L,
                "Restart rejects duplicate capture");

        File marker = new File(
                dir, "omega_capture_pending.v1");

        RandomAccessFile f =
                new RandomAccessFile(marker, "r");

        try {
            check(f.readInt() == 0x4F4D4547,
                    "Journal magic valid");
            check(f.readInt() == 1,
                    "Journal version valid");
            check(f.readLong() == tx,
                    "Transaction identity preserved");
        } finally {
            f.close();
        }

        File corrupt = new File(dir, "corrupt");
        check(corrupt.mkdir(), "Create corrupt-marker fixture");
        check(new File(corrupt,
                "omega_capture_pending.v1").createNewFile(),
                "Create empty pending marker");

        check(new AlphaRcCaptureJournal(corrupt)
                .hasUnresolvedCapture(),
                "Empty marker remains fail-closed");

        System.out.println(
                "ROUND 5: " + checks + " checks passed");
    }
}
