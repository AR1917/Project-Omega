package com.github.ronyx2.omkamera;
public class AlphaNativeProbeTest {
    public static class Fixture { static { if (true) throw new AssertionError("must not initialize"); } public void set(boolean b) {} }
    static void check(boolean b) { if (!b) throw new AssertionError(); }
    public static void main(String[] a) {
        ClassLoader l=AlphaNativeProbeTest.class.getClassLoader(); String f=Fixture.class.getName();
        check(AlphaNativeProbe.method(l,f,"set","void","boolean").equals("declared"));
        check(AlphaNativeProbe.method(l,f,"set","boolean","boolean").equals("signature mismatch"));
        check(AlphaNativeProbe.method(l,f,"absent","void").equals("method missing"));
        check(AlphaNativeProbe.method(l,"missing.Example","set","void").equals("class missing"));
        check(AlphaNativeProbe.report(l).contains("execution unverified"));
        check(AlphaNativeProbe.report(l).contains("RAW NR=class missing"));
        System.out.println("6 native metadata probe checks passed");
    }
}
