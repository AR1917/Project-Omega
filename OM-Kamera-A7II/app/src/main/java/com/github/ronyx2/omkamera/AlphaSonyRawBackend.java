package com.github.ronyx2.omkamera;
import com.sony.scalar.hardware.CameraSequence;
import com.sony.scalar.graphics.OptimizedImage;
/** Compile-time Sony adapter prototype. Intentionally not reachable from capture UI. */
final class AlphaSonyRawBackend implements AlphaRawPipeline.Backend<CameraSequence.RawData> {
 private final CameraSequence sequence;
 private CameraSequence.BaseDevelopFilter filter;
 private int count;
 private boolean lastSeen;
 AlphaSonyRawBackend(CameraSequence sequence) { if(sequence==null) throw new IllegalArgumentException(); this.sequence=sequence; }
 // No runtime activation until buffer lifetime, storage completion and filter semantics are validated.
 public boolean verified(){return false;}
 public void preserve(CameraSequence.RawData raw){throw new UnsupportedOperationException("Original RAW storage completion not verified");}
 public void begin(AlphaRawPipeline.Mode mode){
  if(filter!=null || mode==null) throw new IllegalStateException();
  filter=mode==AlphaRawPipeline.Mode.HDR ? new CameraSequence.HDRDevelopFilter() : new CameraSequence.RawImgAdditionNRDevelopFilter();
  if(!filter.isSupported()) throw new UnsupportedOperationException("Native filter unsupported");
 }
 public void add(CameraSequence.RawData raw,boolean last){
  if(filter==null || raw==null || lastSeen || count>=8) throw new IllegalStateException();
  if(filter instanceof CameraSequence.RawImgAdditionNRDevelopFilter) ((CameraSequence.RawImgAdditionNRDevelopFilter)filter).setLastFlag(last);
  filter.addSource(raw,false); // Candidate non-transfer flag; must be verified on hardware.
  count++; lastSeen=last;
 }
 public void developAndStore(){
  if(filter==null || count<2 || !lastSeen) throw new IllegalStateException();
  if(!filter.execute() || filter.getNumberOfOutputs()!=1) throw new IllegalStateException("Native development failed");
  OptimizedImage output=filter.getOutput();
  if(output==null) throw new IllegalStateException("No native output");
  // Do not store until asynchronous ownership and completion are established.
  throw new UnsupportedOperationException("Native output storage not validated");
 }
 public void close(){if(filter!=null){CameraSequence.BaseDevelopFilter f=filter;filter=null;f.release();}count=0;lastSeen=false;}
}
