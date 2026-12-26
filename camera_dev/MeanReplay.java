package com.github.ronyx2.omkamera;

import java.io.File;
import java.util.ArrayList;
import java.util.List;

/** Host replay of the camera Java path. Arguments are a new DNG and synthetic input paths. */
public final class MeanReplay {
    public static void main(String[] args) throws Exception {
        RawFile.useNative = false;
        File output = new File(args[0]);
        List<File> inputs = new ArrayList<File>();
        final List<String[]> rejected = new ArrayList<String[]>();
        for (int i = 1; i < args.length; i++) inputs.add(new File(args[i]));
        RawTools.Rows rows = RawTools.combine(inputs, RawTools.Mode.MEAN, new RawTools.Progress() {
            public boolean step(int done, int total) { return true; }
            public void rejected(File f, String reason) { rejected.add(new String[]{f.getName(), reason}); }
        });
        try {
            rows.trackMerge();
            RawTools.writeDng(output, rows, null, "ALPHA replay", null, null);
            AlphaMergeReport.Result report = rows.mergeResult();
            if (report == null) throw new AssertionError("No complete report");
            report.save(output, rows.meta().file.getName(), rows.frameCount(), inputs.size(), rejected);
        } finally {
            rows.close();
        }
    }
}
