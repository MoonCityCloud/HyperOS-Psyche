package com.xiaomi.compat.camera2;

import android.hardware.camera2.CaptureRequest;
import android.hardware.camera2.impl.CameraMetadataNative;
import android.hardware.camera2.params.*;
import java.util.Set;

/** Binary interface for the stock psyche 4.5 camera on the API 37 camera framework. */
public class CameraConstructCompat {
    public static boolean isAndroidU() {
        return android.os.Build.VERSION.SDK_INT >= 34;
    }

    public static CaptureRequest.Builder getCaptureRequestBuilder(
            CameraMetadataNative metadata, boolean reprocess, int sessionId,
            String logicalId, Set<String> physicalIds) {
        return new CaptureRequest.Builder(metadata, reprocess, sessionId, logicalId, physicalIds);
    }

    public static StreamConfigurationMap getStreamConfigurationMap(
            StreamConfiguration[] regular, StreamConfigurationDuration[] min, StreamConfigurationDuration[] stall,
            StreamConfiguration[] depth, StreamConfigurationDuration[] depthMin, StreamConfigurationDuration[] depthStall,
            StreamConfiguration[] dynamic, StreamConfigurationDuration[] dynamicMin, StreamConfigurationDuration[] dynamicStall,
            StreamConfiguration[] heic, StreamConfigurationDuration[] heicMin, StreamConfigurationDuration[] heicStall,
            HighSpeedVideoConfiguration[] video, ReprocessFormatsMap reprocess, boolean listHighResolution) {
        // The old camera supplies neither HEIC Ultra HDR nor JPEG/R. Leave both absent.
        return new StreamConfigurationMap(regular, min, stall, depth, depthMin, depthStall,
                dynamic, dynamicMin, dynamicStall, heic, heicMin, heicStall,
                null, null, null, null, null, null, video, reprocess, listHighResolution);
    }
}