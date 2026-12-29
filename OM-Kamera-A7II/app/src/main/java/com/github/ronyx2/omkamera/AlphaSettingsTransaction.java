package com.github.ronyx2.omkamera;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Reversible multi-key settings transaction: backup -> write -> read-back verify -> rollback on mismatch.
 *
 * Mirrors the safety contract recommended by PMCA-RE RELOADED and extends AlphaRestoreGuard
 * for multi-parameter updates without touching undocumented Sony APIs directly.
 */
public final class AlphaSettingsTransaction {
    public interface Store {
        String read(String key) throws Exception;
        void write(String key, String value) throws Exception;
    }

    public interface DeletableStore extends Store {
        void delete(String key) throws Exception;
    }

    public static final class Record {
        public final String key;
        public final String previousValue;
        public final String requestedValue;
        public final String verifiedValue;
        public final boolean verified;

        Record(String key, String previousValue, String requestedValue, String verifiedValue, boolean verified) {
            this.key = key;
            this.previousValue = previousValue;
            this.requestedValue = requestedValue;
            this.verifiedValue = verifiedValue;
            this.verified = verified;
        }
    }

    public static final class Result {
        public final boolean committed;
        public final boolean rolledBackCleanly;
        public final String error;
        public final List<Record> records;

        Result(boolean committed, boolean rolledBackCleanly, String error, List<Record> records) {
            this.committed = committed;
            this.rolledBackCleanly = rolledBackCleanly;
            this.error = error;
            this.records = Collections.unmodifiableList(new ArrayList<Record>(records));
        }
    }

    private AlphaSettingsTransaction() {
    }

    /**
     * Apply a batch of key/value updates atomically (best-effort with verified rollback).
     * Every key is backed up before any write, every write is read back and compared,
     * and any failure rolls back all written keys in reverse order and verifies restoration.
     */
    public static Result apply(Store store, Map<String, String> updates) {
        if (store == null || updates == null) {
            return new Result(false, true, "null store or updates", Collections.<Record>emptyList());
        }
        Map<String, String> backup = new LinkedHashMap<String, String>();
        List<String> written = new ArrayList<String>();
        List<Record> records = new ArrayList<Record>();

        // 1. Snapshot all target keys before making any change
        for (String key : updates.keySet()) {
            if (key == null || updates.get(key) == null) {
                return new Result(false, true, "null key or value", records);
            }
            try {
                String prev = store.read(key);
                if (prev == null && !(store instanceof DeletableStore)) {
                    return new Result(false, true, "absent key requires DeletableStore for rollback: " + key, records);
                }
                backup.put(key, prev);
            } catch (Exception e) {
                return new Result(false, true, "backup failed for " + key + ": " + e.getMessage(), records);
            }
        }

        // 2. Write and read-back verify each key
        try {
            for (Map.Entry<String, String> entry : updates.entrySet()) {
                String key = entry.getKey();
                String requested = entry.getValue();
                String previous = backup.get(key);
                written.add(key);
                store.write(key, requested);
                String observed = store.read(key);
                boolean ok = requested.equals(observed);
                records.add(new Record(key, previous, requested, observed, ok));
                if (!ok) {
                    throw new IllegalStateException("read-back mismatch for " + key);
                }
            }
            return new Result(true, false, null, records);
        } catch (Exception e) {
            boolean allRestored = rollback(store, backup, written);
            return new Result(false, allRestored, e.getMessage(), records);
        }
    }

    /** Restore a previously captured snapshot map in reverse key order and verify each read-back. */
    public static boolean rollback(Store store, Map<String, String> backup, List<String> writtenOrder) {
        boolean allOk = true;
        for (int i = writtenOrder.size() - 1; i >= 0; i--) {
            String key = writtenOrder.get(i);
            String original = backup.get(key);
            try {
                if (original == null) {
                    if (store instanceof DeletableStore) {
                        ((DeletableStore) store).delete(key);
                        if (store.read(key) != null) {
                            allOk = false;
                        }
                    } else {
                        allOk = false;
                    }
                    continue;
                }
                store.write(key, original);
                if (!original.equals(store.read(key))) {
                    allOk = false;
                }
            } catch (Exception e) {
                allOk = false;
            }
        }
        return allOk;
    }
}
