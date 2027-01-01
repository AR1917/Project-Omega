package com.github.ronyx2.omkamera;

public final class AlphaRcSuperResTest {
    public static void main(String[] args) {
        AlphaRcSessionManager mgr = new AlphaRcSessionManager();
        // Reject lack of subpixel diversity
        boolean rejected = false;
        try {
            AlphaRcComputationalModes.reconstructSuperResTiled(
                    null, null, 4, 16, 16, 2.0,
                    new double[][]{{0, 0}, {0, 0}, {0, 0}, {0, 0}}, 8, 8, 16383, mgr);
        } catch (IllegalStateException expected) {
            rejected = true;
        }
        if (!rejected) {
            throw new AssertionError("Expected SR to reject zero subpixel diversity");
        }

        // Accept diverse subpixel shifts for 2x tiled reconstruction
        AlphaRcTiledStacker.TileReader reader = new AlphaRcTiledStacker.TileReader() {
            @Override
            public void readTile(int frameIdx, int x0, int y0, int w, int h, int[] dst) {
                for (int i = 0; i < w * h; i++) dst[i] = 2000;
            }
        };
        final int[] tiles = {0};
        AlphaRcTiledStacker.TileWriter writer = new AlphaRcTiledStacker.TileWriter() {
            @Override
            public void writeTile(int x0, int y0, int w, int h, int[] src) {
                tiles[0]++;
            }
        };
        AlphaRcComputationalModes.reconstructSuperResTiled(
                reader, writer, 4, 16, 16, 2.0,
                new double[][]{{0.0, 0.0}, {0.0, 0.5}, {0.5, 0.0}, {0.5, 0.5}}, 8, 8, 16383, mgr);
        if (tiles[0] != 4) {
            throw new AssertionError("Expected 4 tiles written, got " + tiles[0]);
        }
        System.out.println("AlphaRcSuperResTest passed");
    }
}
