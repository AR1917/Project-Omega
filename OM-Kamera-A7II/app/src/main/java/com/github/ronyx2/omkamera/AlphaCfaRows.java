package com.github.ronyx2.omkamera;
/** Experimental row-based CFA calibration and directional green interpolation.
 * Caller supplies measured residual dark/bias values and black-corrected samples.
 * No native calls, no writes to original RAW, not connected to RawFile yet. */
public final class AlphaCfaRows {
    private AlphaCfaRows() {}
    public static void correct(int[] source, int[] dark, int[] columnBias, int rowBias, int limit, int[] out) {
        if(source==null || dark==null || columnBias==null || out==null || source.length!=dark.length || source.length!=columnBias.length || source.length!=out.length || out==source || out==dark || out==columnBias || limit<1 || limit>65535) throw new IllegalArgumentException("row geometry");
        for(int x=0;x<source.length;x++) {
            long v=(long)source[x]-dark[x]-columnBias[x]-rowBias;
            out[x]=(int)Math.max(0,Math.min(limit,v));
        }
    }
    /** At a red/blue site, estimate green from the less variable direction.
     * Five rows are not required: immediate green neighbors suffice for this prototype.
     * Edges use caller-supplied valid green neighbors; this method handles interior only. */
    public static int green(int left,int right,int up,int down) {
        if(Math.min(Math.min(left,right),Math.min(up,down))<0 || Math.max(Math.max(left,right),Math.max(up,down))>65535) throw new IllegalArgumentException("sample range");
        int h=Math.abs(left-right),v=Math.abs(up-down);
        if(h<v) return (left+right+1)/2;
        if(v<h) return (up+down+1)/2;
        return (left+right+up+down+2)/4;
    }
}
