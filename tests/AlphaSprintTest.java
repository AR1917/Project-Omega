package com.github.ronyx2.omkamera;
import java.util.*;
public class AlphaSprintTest {
 static int n;static void check(boolean b){if(!b)throw new AssertionError("check "+(n+1));n++;}
 public static void main(String[] args){
  AlphaPreviewPublication<String> p=new AlphaPreviewPublication<>();Object a=new Object(),b=new Object();p.start(a);
  check(p.publish(a,100,110,"a"));check("a".equals(p.get(1099,true)));check(p.get(1100,true)==null);check(p.get(99,true)==null);check(p.get(110,false)==null);check(!p.publish(a,100,120,"duplicate"));p.start(b);check(!p.publish(a,200,201,"old"));check(p.publish(b,200,201,"new"));p.clear(a);check("new".equals(p.get(202,true)));p.stop();check(!p.publish(b,300,301,"late"));check(p.get(301,true)==null);
  int[] px=new int[16];Arrays.fill(px,0xff000000);px[5]=0xffff0000;check(AlphaPreview.measure(px,4,4).red==62);
  AlphaFocusAssist f=new AlphaFocusAssist();check(!f.update(new AlphaFocus(new int[1],9,0),0));check(!f.update(new AlphaFocus(null,0,0),0));
  AlphaAfRequest af=new AlphaAfRequest();long token=af.begin();af.cancel();check(!af.accept(token));check(af.accept(af.begin()));
  LinkedHashMap<String,String> plan=new LinkedHashMap<>();plan.put("iso","200");plan.put("shutter","fast");
  for(int fault=0;fault<4;fault++){final int mode=fault;Map<String,String> state=new HashMap<>();state.put("iso","100");state.put("shutter","slow");AlphaMultiRestore.Backend backend=new AlphaMultiRestore.Backend(){public String read(String k){return state.get(k);}public void write(String k,String v)throws Exception{if(mode==3&&v.equals("100"))throw new Exception();state.put(k,v);if(mode==1&&v.equals("fast"))throw new Exception();}};
   AlphaMultiRestore.Result r=AlphaMultiRestore.run(backend,plan,()->{if(mode==2)throw new java.util.concurrent.CancellationException();});check(r.completed==(mode==0||mode==3));check(r.restored==(mode!=3));check(state.get("shutter").equals("slow"));}
  System.out.println("AlphaSprintTest: "+n+" checks passed");
 }
}
