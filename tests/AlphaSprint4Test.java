package com.github.ronyx2.omkamera;
import java.util.*;
public class AlphaSprint4Test {
 static int n; static void check(boolean b){if(!b)throw new AssertionError("check "+(n+1));n++;}
 public static void main(String[] args){
  check(AlphaPreviewBudget.allowsSource(2048,2048,2));check(!AlphaPreviewBudget.allowsSource(2049,2048,2));check(!AlphaPreviewBudget.allowsSource(-1,100,2));check(!AlphaPreviewBudget.allowsSource(Integer.MAX_VALUE,1,2));check(!AlphaPreviewBudget.allowsSource(640,480,1));check(AlphaPreviewBudget.allowsSource(641,481,2));
  AlphaPreviewPublication<String> p=new AlphaPreviewPublication<>();Object token=new Object();p.start(token);check(p.publish(token,100,101,"a"));p.clear(token);check(!p.publish(token,99,102,"old"));check(!p.publish(token,100,102,"duplicate"));check(p.publish(token,101,102,"new"));p.stop();p.start(token);check(p.publish(token,1,2,"restart"));
  check(AlphaFocusAssist.continuous(true,640,480,640,480,10,1009));check(!AlphaFocusAssist.continuous(true,640,480,640,480,10,1010));check(!AlphaFocusAssist.continuous(false,640,480,640,480,10,11));check(!AlphaFocusAssist.continuous(true,640,480,480,640,10,11));check(!AlphaFocusAssist.continuous(true,640,480,640,480,10,9));
  LinkedHashMap<String,String> plan=new LinkedHashMap<>();plan.put("iso","200");plan.put("shutter","fast");Map<String,String> state=new HashMap<>();state.put("iso","100");state.put("shutter","slow");List<String> writes=new ArrayList<>();
  AlphaMultiRestore.Result r=AlphaMultiRestore.run(new AlphaMultiRestore.Backend(){public String read(String k){return state.get(k);}public void write(String k,String v)throws Exception{writes.add(k+":"+v);state.put(k,v);if(v.equals("200"))throw new Exception("partial write");}},plan,()->{throw new AssertionError("work should not run");});
  check(!r.completed);check(r.restored);check(writes.equals(Arrays.asList("iso:200","iso:100")));check(state.get("shutter").equals("slow"));
  String report=AlphaNativeProbe.report(AlphaSprint4Test.class.getClassLoader());check(report.contains("RAW compression="));check(report.contains("RAW clipping Gb="));check(report.contains("lens focal range="));check(report.contains("lens version="));
  System.out.println("AlphaSprint4Test: "+n+" checks passed");
 }
}
