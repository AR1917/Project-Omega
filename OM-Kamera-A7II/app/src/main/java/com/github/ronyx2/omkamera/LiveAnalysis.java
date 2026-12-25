package com.github.ronyx2.omkamera;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Zebra, focus peaking and the RGB histogram in software: the live view JPEG frames (640 px wide) are decoded at
 * half size on a worker thread, analysed and turned into a small transparent mask that the
 * overlay stretches over the picture. Runs only while one of the two is switched on and the
 * live view is visible; about 3–5 masks per second.
 */
public class LiveAnalysis {
    static final int SHARPNESS_SCOPE = 6;
    static final int PORTRAIT_SCOPE = 7;

    static boolean desqueezed(int scope) {
        return scope >= 3 && scope <= 5;
    }

    public interface Host {
        /** Zebra threshold as luma 0..255, 0 = off */
        int zebraLevel();
        int alphaScope();

        /** Peaking threshold for the edge strength, 0 = off */
        int peakingLevel();

        int peakingColor();

        /** RGB histogram wanted (the ILCE-6000's analyser only delivers luma) */
        boolean rgbHistogram();

        /** Analysis only in the live view (not in menus) */
        boolean liveVisible();

        void maskReady();
    }

    private final CameraSession session;
    private final Host host;
    private volatile boolean running;
    private volatile Thread thread;
    static final class Snapshot {
        final Bitmap mask; final int[] wave; final short[][] rgb;
        final AlphaPreview preview; final AlphaPhoto photo; final AlphaFocus focus; final boolean oscillation;
        final int revision, sharpness;
        final AlphaPreviewMotion motion;
        Snapshot(Bitmap m,int[] w,short[][] r,AlphaPreview p,AlphaPhoto ph,AlphaFocus f,boolean o,
                 int revision, int sharpness, AlphaPreviewMotion motion){
            mask=m;wave=w;rgb=r;preview=p;photo=ph;focus=f;oscillation=o;
            this.revision = revision;
            this.sharpness = sharpness;
            this.motion = motion;
        }
    }
    private final AlphaPreviewPublication<Snapshot> publication = new AlphaPreviewPublication<>();
    private final AtomicInteger inputRevision = new AtomicInteger();
    private volatile long lastMs;
    Snapshot snapshot(){
        Snapshot s = publication.get(android.os.SystemClock.elapsedRealtime(),
                running && host.liveVisible() && !session.isCapturing());
        return s != null && s.revision == inputRevision.get() ? s : null;
    }

    void invalidateInput() {
        inputRevision.incrementAndGet();
    }
    int[] waveform(){Snapshot s=snapshot();return s!=null && host.alphaScope()==1?s.wave:null;}
    boolean detailOscillation(){Snapshot s=snapshot();return s!=null&&s.oscillation;}
    AlphaFocus focus(){Snapshot s=snapshot();return s==null?null:s.focus;}
    AlphaPhoto photo(){Snapshot s=snapshot();return s==null?null:s.photo;}
    AlphaPreview preview(){Snapshot s=snapshot();return s==null?null:s.preview;}

    public LiveAnalysis(CameraSession session, Host host) {
        this.session = session;
        this.host = host;
    }

    public Bitmap mask() {
        Snapshot s=snapshot();return s==null?null:s.mask;
    }

    public short[][] rgb() {
        Snapshot s=snapshot();return s==null?null:s.rgb;
    }

    /** Duration of the last analysis in ms, for the log and MCP */
    public long lastMs() {
        return lastMs;
    }

    public synchronized void update() {
        boolean want = needsJpeg();
        if (want && !running) {
            running = true;
            thread = new Thread(new Runnable() {
                @Override
                public void run() {
                    loop();
                }
            }, "live-analysis");
            thread.setPriority(Thread.MIN_PRIORITY + 1);
            publication.start(thread);
            thread.start();
            Log.info("live analysis on");
        } else if (!want && running) {
            running = false;
            thread = null;
            publication.stop();
            Log.info("live analysis off");
            host.maskReady();
        }
    }

    private boolean needsJpeg() {
        int scope = host.alphaScope();
        return host.zebraLevel() > 0 || host.peakingLevel() > 0 || host.rgbHistogram()
                || (scope > 0 && scope <= SHARPNESS_SCOPE);
    }

    public synchronized void stop() {
        running = false;
        thread = null;
        publication.stop();
    }

    private void loop() {
        BitmapFactory.Options opt = new BitmapFactory.Options();
        opt.inSampleSize = 2;
        opt.inPreferredConfig = Bitmap.Config.ARGB_8888;
        BitmapFactory.Options bounds = new BitmapFactory.Options();
        bounds.inJustDecodeBounds = true;
        int[] px = null;
        int[] out = null;
        int[] previous = null;
        int previousW=0, previousH=0;
        int previousRevision = -1;
        long previousAt=0;
        int count = 0;
        AlphaFocusAssist assist = new AlphaFocusAssist();
        AlphaSharpness sharpnessHistory = new AlphaSharpness();
        Thread me = Thread.currentThread();
        while (running && thread == me) {
            long t0 = android.os.SystemClock.elapsedRealtime();
            if (!needsJpeg()) {
                // Nothing left to do, e.g. the camera started delivering colour histograms itself
                synchronized (this) {
                    if (thread == me) {
                        running = false;
                        thread = null;
                        publication.stop();
                    }
                }
                break;
            }
            if (!host.liveVisible() || session.isCapturing()) {
                previous=null;
                assist.reset();
                publication.clear(me);
                host.maskReady();
                sleep(300);
                continue;
            }
            int revision = inputRevision.get();
            byte[] jpeg = session.liveFrame();
            long received = android.os.SystemClock.elapsedRealtime();
            if (!AlphaPreviewBudget.jpegAllowed(jpeg)) {
                publication.clear(me); previous=null; assist.reset();
                sleep(200);
                continue;
            }
            bounds.outWidth = bounds.outHeight = -1;
            BitmapFactory.decodeByteArray(jpeg, 0, jpeg.length, bounds);
            if (!AlphaPreviewBudget.allowsSource(bounds.outWidth,bounds.outHeight,opt.inSampleSize)) {
                publication.clear(me); previous=null; assist.reset(); sleep(200); continue;
            }
            Bitmap b = BitmapFactory.decodeByteArray(jpeg, 0, jpeg.length, opt);
            if (b == null) {
                publication.clear(me); previous=null; assist.reset();
                sleep(200);
                continue;
            }
            int w = b.getWidth(), h = b.getHeight();
            if (!AlphaPreviewBudget.allows(w,h)) {
                b.recycle(); publication.clear(me); previous=null; assist.reset(); sleep(200); continue;
            }
            if (px == null || px.length != w * h) {
                px = new int[w * h];
                out = new int[w * h];
            }
            b.getPixels(px, 0, w, 0, 0, w, h);
            b.recycle();
            short[][] rgb = host.rgbHistogram() ? histogram(px) : null;
            int zebra = host.zebraLevel(), peak = host.peakingLevel();
            Bitmap m = null;
            int scope=host.alphaScope();
            if (scope==2) {
                for(int i=0;i<px.length;i++)out[i]=AlphaCinema.falseColor(px[i]);
                m=Bitmap.createBitmap(out,w,h,Bitmap.Config.ARGB_8888);
            } else if(desqueezed(scope)){
                m=Bitmap.createBitmap(px,w,h,Bitmap.Config.ARGB_8888);
            } else if (zebra > 0 || peak > 0) {
                analyse(px, out, w, h, zebra, AlphaFocusAssist.threshold(px,w,h,peak), host.peakingColor());
                m = Bitmap.createBitmap(out, w, h, Bitmap.Config.ARGB_8888);
            }
            if (!running || thread != me) {
                break;
            }
            // The previous mask is left to the GC: the overlay may still be drawing it
            int[] wave=scope==1?AlphaCinema.waveform(px,w,h):null;
            boolean continuous = revision == previousRevision
                    && AlphaFocusAssist.continuous(previous != null, previousW, previousH, w, h, previousAt, received);
            if (!continuous) assist.reset();
            AlphaPhoto photo = AlphaPhoto.measure(px,w,h,continuous ? previous:null);
            int sharpness = sharpnessHistory.update(
                    scope == SHARPNESS_SCOPE ? AlphaSharpness.measure(px, w, h) : -1, continuous);
            long interval = received - previousAt;
            AlphaPreviewMotion motion = scope == SHARPNESS_SCOPE && continuous && interval >= 20 && interval <= 500
                    ? AlphaPreviewMotion.measure(previous, px, w, h) : null;
            if(previous==null || previous.length!=px.length)previous=new int[px.length];
            System.arraycopy(px,0,previous,0,px.length);
            previousW=w;previousH=h;previousAt=received;previousRevision=revision;
            AlphaFocus focus = w>=9 && h>=9 ? AlphaFocus.measure(px,w,h) : null;
            boolean detailOscillation=assist.update(focus,photo.change);
            AlphaPreview preview = AlphaPreview.measure(px,w,h);
            if (host.liveVisible() && !session.isCapturing() && revision == inputRevision.get()) {
                publication.publish(me, received, android.os.SystemClock.elapsedRealtime(),
                        new Snapshot(m, wave, rgb, preview, photo, focus, detailOscillation, revision, sharpness, motion));
            } else { publication.clear(me); previous=null; assist.reset(); }
            host.maskReady();
            lastMs = android.os.SystemClock.elapsedRealtime() - t0;
            if (count++ == 0) {
                Log.info("live analysis " + w + "x" + h + " in " + lastMs + " ms");
            }
            long rest = AlphaCapturePlan.interval((int)Math.min(1000,lastMs)) - lastMs;
            if (rest > 0) {
                sleep(rest);
            }
        }
        publication.clear(me);
        host.maskReady();
    }

    /**
     * Zebra: diagonal stripes where the luma is above the level. Peaking: pixels whose
     * horizontal plus vertical difference of the luma exceeds the threshold.
     */
    static void analyse(int[] px, int[] out, int w, int h, int zebra, int peak, int peakColor) {
        for (int y = 0; y < h; y++) {
            int row = y * w;
            for (int x = 0; x < w; x++) {
                int i = row + x;
                int c = px[i];
                int gradient = 0;
                if (peak > 0 && x > 0 && y > 0 && x < w - 1 && y < h - 1) {
                    int gx = luma(px[i + 1]) - luma(px[i - 1]);
                    int gy = luma(px[i + w]) - luma(px[i - w]);
                    gradient = AlphaCinema.edge(px,i,w);
                }
                out[i] = AlphaLimits.overlay(c, x, y, zebra, peak, peakColor, gradient);
            }
        }
    }

    /** 128 bins per channel, like the camera's own luma histogram */
    static short[][] histogram(int[] px) {
        int[] r = new int[128], g = new int[128], b = new int[128];
        for (int c : px) {
            r[(c >> 17) & 0x7F]++;
            g[(c >> 9) & 0x7F]++;
            b[(c >> 1) & 0x7F]++;
        }
        // Scale into the short range the overlay expects
        int max = 1;
        for (int i = 0; i < 128; i++) {
            max = Math.max(max, Math.max(r[i], Math.max(g[i], b[i])));
        }
        short[][] out = new short[3][128];
        for (int i = 0; i < 128; i++) {
            out[0][i] = (short) (r[i] * 30000L / max);
            out[1][i] = (short) (g[i] * 30000L / max);
            out[2][i] = (short) (b[i] * 30000L / max);
        }
        return out;
    }

    private static int luma(int c) {
        return (((c >> 16) & 0xFF) * 77 + ((c >> 8) & 0xFF) * 150 + (c & 0xFF) * 29) >> 8;
    }

    private static void sleep(long ms) {
        try {
            Thread.sleep(ms);
        } catch (InterruptedException ignored) {
        }
    }
}
