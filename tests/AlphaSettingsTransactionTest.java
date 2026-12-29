package com.github.ronyx2.omkamera;

import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;

public final class AlphaSettingsTransactionTest {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    private static final class MemoryStore implements AlphaSettingsTransaction.Store {
        final Map<String, String> data = new HashMap<String, String>();
        String rejectReadbackFor;

        @Override
        public String read(String key) {
            return data.get(key);
        }

        @Override
        public void write(String key, String value) {
            if (key.equals(rejectReadbackFor)) {
                data.put(key, "CORRUPTED");
                return;
            }
            data.put(key, value);
        }
    }

    public static void main(String[] args) {
        MemoryStore store = new MemoryStore();
        store.data.put("iso", "100");
        store.data.put("ev", "0");

        Map<String, String> okUpdates = new LinkedHashMap<String, String>();
        okUpdates.put("iso", "400");
        okUpdates.put("ev", "-1");
        AlphaSettingsTransaction.Result ok = AlphaSettingsTransaction.apply(store, okUpdates);
        check(ok.committed, "commit succeeds when read-back matches");
        check(ok.records.size() == 2, "two records captured");
        check("400".equals(store.data.get("iso")) && "-1".equals(store.data.get("ev")), "values updated");

        // Trigger read-back mismatch on second key and verify rollback restores first key
        store.rejectReadbackFor = "ev";
        Map<String, String> failUpdates = new LinkedHashMap<String, String>();
        failUpdates.put("iso", "800");
        failUpdates.put("ev", "+2");
        AlphaSettingsTransaction.Result fail = AlphaSettingsTransaction.apply(store, failUpdates);
        check(!fail.committed, "commit fails on read-back mismatch");
        check(!fail.rolledBackCleanly, "rollback reports unrecoverable corrupted key");
        check("400".equals(store.data.get("iso")), "first key rolled back cleanly to previous value");

        // Now allow rollback and verify clean restoration on write exception
        store.rejectReadbackFor = null;
        final MemoryStore throwing = new MemoryStore();
        throwing.data.put("a", "1");
        throwing.data.put("b", "2");
        AlphaSettingsTransaction.Store flaky = new AlphaSettingsTransaction.Store() {
            private int calls = 0;

            @Override
            public String read(String key) {
                return throwing.read(key);
            }

            @Override
            public void write(String key, String value) throws Exception {
                calls++;
                if (calls == 2) {
                    throw new IllegalStateException("simulated write failure");
                }
                throwing.write(key, value);
            }
        };
        Map<String, String> flakeUpdates = new LinkedHashMap<String, String>();
        flakeUpdates.put("a", "10");
        flakeUpdates.put("b", "20");
        AlphaSettingsTransaction.Result flakyRes = AlphaSettingsTransaction.apply(flaky, flakeUpdates);
        check(!flakyRes.committed, "commit fails on exception");
        check(flakyRes.rolledBackCleanly, "clean rollback after exception");
        check("1".equals(throwing.data.get("a")) && "2".equals(throwing.data.get("b")), "both keys intact");

        // Absent key on non-deletable Store is rejected upfront without leaving dangling keys
        Map<String, String> absentUpdates = new LinkedHashMap<String, String>();
        absentUpdates.put("new_key", "val");
        AlphaSettingsTransaction.Result absentPlain = AlphaSettingsTransaction.apply(store, absentUpdates);
        check(!absentPlain.committed && !store.data.containsKey("new_key"), "plain store rejects absent key upfront");

        // Absent key on DeletableStore is deleted cleanly on rollback
        final MemoryStore backing = new MemoryStore();
        backing.data.put("existing", "1");
        AlphaSettingsTransaction.DeletableStore deletable = new AlphaSettingsTransaction.DeletableStore() {
            private int writes = 0;
            @Override public String read(String key) { return backing.read(key); }
            @Override public void write(String key, String value) throws Exception {
                writes++;
                if (writes == 2) {
                    throw new IllegalStateException("fail on second key");
                }
                backing.write(key, value);
            }
            @Override public void delete(String key) { backing.data.remove(key); }
        };
        Map<String, String> delUpdates = new LinkedHashMap<String, String>();
        delUpdates.put("brand_new", "99");
        delUpdates.put("existing", "2");
        AlphaSettingsTransaction.Result delRes = AlphaSettingsTransaction.apply(deletable, delUpdates);
        check(!delRes.committed && delRes.rolledBackCleanly, "DeletableStore rolls back absent key cleanly");
        check(!backing.data.containsKey("brand_new") && "1".equals(backing.data.get("existing")), "new key deleted and existing intact");

        System.out.println("AlphaSettingsTransactionTest passed");
    }
}
