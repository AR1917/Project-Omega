package com.github.ronyx2.omkamera;

import java.io.File;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.Random;

/** An odd sensor displacement must remain a safe single-frame fallback until CFA reconstruction is proven. */
public final class AlphaOddShiftDiagnosisTest {
    public static void main(String[] args) throws Exception {
        Path root = Files.createTempDirectory("alpha-odd-diagnosis");
        RawFile.useNative = false;
        try {
            Random random = new Random(2401);
            int[][] scene = new int[102][102];
            for (int[] row : scene) for (int x = 0; x < row.length; x++) row[x] = 2000 + random.nextInt(5000);
            File[] files = new File[2];
            for (int shift = 0; shift <= 1; shift++) {
                byte[] data = Arrays.copyOf(AlphaSprint8Test.fixture(0x02010100, 256, 1, 42, 1000), 256 + 20000);
                ByteBuffer b = ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);
                b.putInt(74, 100);
                b.putInt(86, 100);
                b.putInt(134, 20000);
                b.position(256);
                for (int y = 0; y < 100; y++) for (int x = 0; x < 100; x++) {
                    b.putShort((short) (scene[y + shift][x + shift] + 100 * ((y & 1) * 2 + (x & 1))));
                }
                files[shift] = AlphaSprint8Test.write(root, "shift" + shift + ".ARW", data);
            }
            RawTools.Rows rows = RawTools.combine(Arrays.asList(files), RawTools.Mode.MEAN);
            try {
                if (rows.frameCount() != 1) throw new AssertionError("Odd-shift CFA phases were combined");
            } finally {
                rows.close();
            }
            System.out.println("Odd-pixel RAW translation safely rejected pending CFA reconstruction");
        } finally {
            for (File file : root.toFile().listFiles()) Files.delete(file.toPath());
            Files.delete(root);
        }
    }
}
