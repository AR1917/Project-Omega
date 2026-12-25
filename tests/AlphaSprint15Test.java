package com.github.ronyx2.omkamera;

import java.util.Arrays;

public final class AlphaSprint15Test {
    public static void main(String[] args) {
        int[] majority = new int[36];
        int[] outlier = new int[36];
        Arrays.fill(outlier, 90);
        int picked = AlphaRawStackQuality.reference(
                new int[][]{outlier, majority, majority.clone(), majority.clone()},
                new long[]{150, 100, 105, 110});
        if (picked != 3) throw new AssertionError("Prefer the sharpest frame in the agreement group");
        if (!"sampled region disagreement".equals(AlphaRawStackQuality.rejection(majority, outlier, 110, 150))) {
            throw new AssertionError("Spatial disagreement needs a distinct reason");
        }
        if (!"detail loss".equals(AlphaRawStackQuality.rejection(majority, majority, 110, 20))) {
            throw new AssertionError("Detail rejection needs a distinct reason");
        }
        System.out.println("Sprint 15 agreement reference and RAW rejection reasons passed");
    }
}
