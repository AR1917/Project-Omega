package com.github.ronyx2.omkamera;

/** Metadata-only probe. Never initializes classes or invokes native methods. */
final class AlphaNativeProbe {
    static String method(ClassLoader loader, String owner, String name, String result, String... args) {
        try {
            Class<?> c = type(loader, owner);
            Class<?>[] p = new Class<?>[args.length];
            for (int i=0;i<p.length;i++) p[i]=type(loader,args[i]);
            return c.getMethod(name,p).getReturnType()==type(loader,result) ? "declared" : "signature mismatch";
        } catch (ClassNotFoundException e) { return "class missing"; }
          catch (NoSuchMethodException e) { return "method missing"; }
          catch (LinkageError e) { return "linkage failure"; }
          catch (SecurityException e) { return "access denied"; }
    }
    private static Class<?> type(ClassLoader l,String n) throws ClassNotFoundException {
        if ("void".equals(n)) return Void.TYPE;
        if ("boolean".equals(n)) return Boolean.TYPE;
        if ("int".equals(n)) return Integer.TYPE;
        if ("long".equals(n)) return Long.TYPE;
        return Class.forName(n,false,l);
    }
    static String field(ClassLoader l,String owner,String name,String expected){
        try { return type(l,owner).getField(name).getType()==type(l,expected)?"declared":"signature mismatch"; }
        catch(ClassNotFoundException e){return "class missing";}
        catch(NoSuchFieldException e){return "field missing";}
        catch(LinkageError e){return "linkage failure";}
        catch(SecurityException e){return "access denied";}
    }
    static String report(ClassLoader l) {
        String s="com.sony.scalar.hardware.CameraSequence", raw=s+"$RawData";
        return "Native RAW metadata only; execution unverified: "
            + "open="+method(l,s,"open",s,"com.sony.scalar.hardware.CameraEx")
            + "; addSource="+method(l,s+"$BaseDevelopFilter","addSource","void",raw)
            + "; HDR="+method(l,s+"$HDRDevelopFilter","setProtectMode","void","boolean")
            + "; RAW NR="+method(l,s+"$RawRawAdditionNRDevelopFilter","setLastFlag","void","boolean")
            + "; image NR="+method(l,s+"$RawImgAdditionNRDevelopFilter","addSource","void",raw)
            + "; store RAW="+method(l,s,"storeImage","void",raw,"boolean")
            + "; release="+method(l,s,"release","void")
            + "; preview frames="+method(l,s,"getPreviewSequenceFrames","[Lcom.sony.scalar.hardware.DeviceMemory;","int")
            + "; preview info="+method(l,s,"getPreviewSequenceFrameInfo",s+"$PreviewSequenceFrameInfo")
            + "; split exposure="+method(l,s,"isSplitExposureSupported","boolean")
            + "; preview result="+method(l,s,"getPreviewPluginResult",s+"$PreviewPluginResult")
            + "; RAW info="+method(l,raw,"getRawDataInfo",s+"$RawDataInfo")
            + "; RAW valid width="+field(l,s+"$RawDataInfo","validSizeX","int")
            + "; RAW valid height="+field(l,s+"$RawDataInfo","validSizeY","int")
            + "; RAW unit offset="+field(l,s+"$RawDataInfo","unitDataOffset","long")
            + "; RAW compression="+field(l,s+"$RawDataInfo","compMode","int")
            + "; RAW encoding="+field(l,s+"$RawDataInfo","expBit","int")
            + "; RAW clipping R="+field(l,s+"$RawDataInfo","clpR","int")
            + "; RAW clipping Gb="+field(l,s+"$RawDataInfo","clpGb","int")
            + "; RAW clipping Gr="+field(l,s+"$RawDataInfo","clpGr","int")
            + "; RAW clipping B="+field(l,s+"$RawDataInfo","clpB","int")
            + "; lens info="+method(l,"com.sony.scalar.hardware.CameraEx","getLensInfo","com.sony.scalar.hardware.CameraEx$LensInfo")
            + "; lens name="+field(l,"com.sony.scalar.hardware.CameraEx$LensInfo","LensName","java.lang.String")
            + "; lens version="+field(l,"com.sony.scalar.hardware.CameraEx$LensInfo","LensVersion","int")
            + "; lens focal range="+field(l,"com.sony.scalar.hardware.CameraEx$LensInfo","FocalLength","com.sony.scalar.hardware.CameraEx$WideTele")
            + "; lens mount="+field(l,"com.sony.scalar.hardware.CameraEx$LensInfo","LensType","java.lang.String")
            + "; lens phase sensor="+field(l,"com.sony.scalar.hardware.CameraEx$LensInfo","PhaseShiftSensor","java.lang.String")
            + "; lens fixed aperture="+field(l,"com.sony.scalar.hardware.CameraEx$LensInfo","FixedAperture","boolean")
            + "; lens wide="+field(l,"com.sony.scalar.hardware.CameraEx$WideTele","wide","int")
            + "; lens tele="+field(l,"com.sony.scalar.hardware.CameraEx$WideTele","tele","int")
            + "; RAW store flag="+method(l,s+"$DefaultDevelopFilter","isRawFileStoreEnabled","boolean")
            + "; buffer size="+method(l,"com.sony.scalar.hardware.DeviceBuffer","getSize","int")
            + "; buffer read="+method(l,"com.sony.scalar.hardware.DeviceBuffer","read","int","java.nio.ByteBuffer","int","int")
            + "; memory valid="+method(l,"com.sony.scalar.hardware.DeviceMemory","isValid","boolean")
            + "; tracking listener="+method(l,"com.sony.scalar.hardware.CameraEx","setTrackingFocusListener","void","com.sony.scalar.hardware.CameraEx$TrackingFocusListener")
            + "; tracking state="+field(l,"com.sony.scalar.hardware.CameraEx$TrackingFocusInfo","state","java.lang.String")
            + "; focus area="+method(l,"com.sony.scalar.hardware.CameraEx","getFocusAreaInfos","[Lcom.sony.scalar.hardware.CameraEx$FocusAreaInfos;","int")
            + "; RAW valid X="+field(l,s+"$RawDataInfo","validOffsetX","int")
            + "; RAW valid Y="+field(l,s+"$RawDataInfo","validOffsetY","int")
            + "; tracking detected="+field(l,"com.sony.scalar.hardware.CameraEx$TrackingFocusInfo","DETECTED","java.lang.String")
            + "; tracking scanning="+field(l,"com.sony.scalar.hardware.CameraEx$TrackingFocusInfo","SCANNING","java.lang.String")
            + "; RAW canvas X="+field(l,s+"$RawDataInfo","canvasSizeX","int")
            + "; RAW canvas Y="+field(l,s+"$RawDataInfo","canvasSizeY","int")
            + "; RAW CFA="+field(l,s+"$RawDataInfo","firstColor","int")
            + "; lens ID="+field(l,"com.sony.scalar.hardware.CameraEx$LensInfo","LensId","long");
    }
}
