package com.github.ronyx2.omkamera;

import java.io.File;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.Random;

public final class AlphaSprint16Test {
    private static final int SIZE = 100;
    private static final int STRIDE = 104;

    private static byte[] frame(int[][] scene, int dx, int dy, int offset) {
        byte[] data = Arrays.copyOf(AlphaSprint8Test.fixture(0x02010100, 256, 1, 42, 1000),
                256 + SIZE * SIZE * 2);
        ByteBuffer bytes = ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);
        bytes.putInt(66 + 8, SIZE);
        bytes.putInt(66 + 12 + 8, SIZE);
        bytes.putInt(66 + 5 * 12 + 8, SIZE * SIZE * 2);
        bytes.position(256);
        for (int y = 0; y < SIZE; y++) {
            for (int x = 0; x < SIZE; x++) {
                int phase = (y & 1) * 2 + (x & 1);
                bytes.putShort((short) (scene[(y + dy) / 2][(x + dx) / 2] + 170 * phase + offset));
            }
        }
        return data;
    }

    public static void main(String[] args) throws Exception {
        Path root = Files.createTempDirectory("alpha-s16");
        RawFile.useNative = false;
        try {
            Random random = new Random(16);
            int[][] scene = new int[STRIDE / 2][STRIDE / 2];
            for (int[] row : scene) {
                for (int x = 0; x < row.length; x++) row[x] = 1200 + random.nextInt(6000);
            }
            byte[] a = frame(scene, 0, 0, 0);
            byte[] b = frame(scene, 2, 2, 96);
            File first = AlphaSprint8Test.write(root, "reference.ARW", a);
            File second = AlphaSprint8Test.write(root, "shifted.ARW", b);
            RawTools.Rows rows = RawTools.combine(Arrays.asList(first, second), RawTools.Mode.MEAN);
            try {
                if (rows.frameCount() != 2) throw new AssertionError("Even shift should be recovered");
                boolean original = rows.meta().file.equals(first);
                byte[] chosen = original ? a : b;
                ByteBuffer source = ByteBuffer.wrap(chosen).order(ByteOrder.LITTLE_ENDIAN);
                int[] row = new int[SIZE];
                for (int y = 0; y < SIZE; y++) {
                    rows.row(y, row);
                    for (int x = 0; x < SIZE; x++) {
                        boolean overlap = original ? x >= 2 && y >= 2 : x < SIZE - 2 && y < SIZE - 2;
                        int expected = (source.getShort(256 + 2 * (y * SIZE + x)) & 65535)
                                + (overlap ? (original ? 48 : -48) : 0);
                        if (row[x] != expected) throw new AssertionError("Bayer phase or overlap mismatch");
                    }
                }
            } finally {
                rows.close();
            }
            File odd = AlphaSprint8Test.write(root, "odd.ARW", frame(scene, 3, 3, 0));
            RawTools.Rows fallback = RawTools.combine(Arrays.asList(first, odd), RawTools.Mode.MEAN);
            try {
                if (fallback.frameCount() != 1) throw new AssertionError("Unresolved shift should fall back");
            } finally {
                fallback.close();
            }
            System.out.println("Sprint 16 Bayer-aligned averaging, edge preservation and unresolved shifts passed");
        } finally {
            for (File file : root.toFile().listFiles()) Files.delete(file.toPath());
            Files.delete(root);
        }
    }
}
