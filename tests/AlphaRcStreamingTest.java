package com.github.ronyx2.omkamera;

public final class AlphaRcStreamingTest {
    public static void main(String[] args) {
        final int width = 6000;
        final int height = 4000;
        final int frames = 5;
        final AlphaRcSessionManager mgr = new AlphaRcSessionManager();

        // Procedural TileReader: zero full-frame arrays allocated
        AlphaRcTiledStacker.TileReader reader = new AlphaRcTiledStacker.TileReader() {
            @Override
            public void readTile(int frameIdx, int x0, int y0, int w, int h, int[] dst) {
                int shift = (frameIdx == 1) ? 2 : 0;
                for (int y = 0; y < h; y++) {
                    int gy = y0 + y - (frameIdx == 1 ? shift : 0);
                    for (int x = 0; x < w; x++) {
                        int gx = x0 + x - (frameIdx == 1 ? shift : 0);
                        if (frameIdx == 4) {
                            dst[y * w + x] = 9000; // incompatible frame -> rejected by confidence
                        } else {
                            dst[y * w + x] = 1500 + ((gx & 31) * 40) + ((gy & 31) * 30);
                        }
                    }
                }
            }
        };

        final int[] tilesWritten = {0};
        AlphaRcTiledStacker.TileWriter writer = new AlphaRcTiledStacker.TileWriter() {
            @Override
            public void writeTile(int x0, int y0, int w, int h, int[] src) {
                tilesWritten[0]++;
            }
        };

        AlphaRcTiledStacker.streamAlignAndStackBayer(
                reader, writer, frames, width, height, 256, 256, 512, 16383, 100, 4, 0.5, mgr);

        if (tilesWritten[0] <= 0) {
            throw new AssertionError("Expected tilesWritten > 0");
        }
        if (mgr.getAllocatedWorkspaceBytes() != 0L) {
            throw new AssertionError("Workspace bytes must be released to 0");
        }
        System.out.println("AlphaRcStreamingTest passed (6000x4000x5 streamed in " + tilesWritten[0] + " tiles)");
    }
}
