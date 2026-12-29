package com.github.ronyx2.omkamera;

import java.util.concurrent.CountDownLatch;
import java.util.concurrent.atomic.AtomicInteger;

public final class AlphaWave4JavaTest {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    public static void main(String[] args) throws Exception {
        // #83 concurrent stress test on AlphaApiGuard rate limiter
        final AlphaApiGuard guard = new AlphaApiGuard(false, 25, 60_000L);
        final int threads = 8;
        final int perThread = 10;
        final CountDownLatch start = new CountDownLatch(1);
        final CountDownLatch done = new CountDownLatch(threads);
        final AtomicInteger allowed = new AtomicInteger();

        for (int t = 0; t < threads; t++) {
            new Thread(new Runnable() {
                @Override
                public void run() {
                    try {
                        start.await();
                        for (int i = 0; i < perThread; i++) {
                            if (guard.allowRequest(1000L, false)) {
                                allowed.incrementAndGet();
                            }
                        }
                    } catch (InterruptedException ignored) {
                    } finally {
                        done.countDown();
                    }
                }
            }).start();
        }
        start.countDown();
        done.await();
        check(allowed.get() == 25, "exact rate-limit cap enforced under concurrency");
        check(guard.rejectedCount() == (threads * perThread - 25), "rejected count exact under concurrency");

        System.out.println("AlphaWave4JavaTest passed");
    }
}
