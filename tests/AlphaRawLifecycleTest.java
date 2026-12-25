package com.github.ronyx2.omkamera;
import java.util.*;
public class AlphaRawLifecycleTest {
    static void check(boolean b) { if(!b) throw new AssertionError(); }
    public static void main(String[] args) {
        List<Object> freed=new ArrayList<>(); Object a=new Object(), b=new Object(), c=new Object();
        AlphaRawLifecycle<Object> x=new AlphaRawLifecycle<>(3,freed::add);
        check(!x.ready()); check(!x.accept(null,true)); check(x.accept(a,true));
        check(!x.accept(a,true)); check(x.accept(b,false)&&x.ready());
        check(x.accept(c,true)&&!x.accept(new Object(),true));
        x.close(); check(freed.equals(Arrays.asList(c,a))); x.close();
        check(freed.size()==2&&!x.ready()&&!x.accept(b,true));
        AlphaRawLifecycle<Object> y=new AlphaRawLifecycle<>(2,v->{freed.add(v); if(v==b) throw new IllegalStateException();});
        y.accept(a,true); y.accept(b,true); boolean failed=false;
        try {y.close();} catch(IllegalStateException e){failed=true;}
        check(failed&&freed.subList(2,4).equals(Arrays.asList(b,a))); y.close();
        check(freed.size()==4&&y.count()==0);
        System.out.println("10 RAW lifecycle checks passed");
    }
}
