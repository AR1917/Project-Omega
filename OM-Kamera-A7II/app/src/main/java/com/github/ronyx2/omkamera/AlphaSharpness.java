package com.github.ronyx2.omkamera;

/** Relative central edge sharpness measured on a processed preview. */
final class AlphaSharpness {
    private AlphaSharpness() {}

    static int measure(int[] pixels, int width, int height) {
        if (pixels == null || width < 18 || height < 18 || (long) width * height != pixels.length) {
            return -1;
        }
        long fine = 0;
        long coarse = 0;
        int edges = 0;
        for (int y = height / 3; y < height - height / 3; y++) {
            for (int x = width / 3; x < width - width / 3; x++) {
                int i = y * width + x;
                for (int axis = 0; axis < 2; axis++) {
                    int step = axis == 0 ? 1 : width;
                    int left = AlphaLimits.luma(pixels[i - 3 * step]);
                    int right = AlphaLimits.luma(pixels[i + 3 * step]);
                    int broad = right - left;
                    if (Math.abs(broad) < 24 || left < 8 || left > 247 || right < 8 || right > 247) {
                        continue;
                    }
                    int narrow = AlphaLimits.luma(pixels[i + step]) - AlphaLimits.luma(pixels[i - step]);
                    if (broad * narrow < 0) {
                        continue; // Opposing gradients are a poor model of a single edge.
                    }
                    int bounded = Math.min(Math.abs(narrow), Math.abs(broad));
                    fine += bounded * bounded;
                    coarse += broad * broad;
                    edges++;
                }
            }
        }
        return edges >= 16 ? (int) Math.round(100 * Math.sqrt((double) fine / coarse)) : -1;
    }
}
