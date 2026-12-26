// Xiaomi 12X / psyche - optional preview distortion algorithm compatibility.
// On this kernel the optional DSP preview correction is unavailable.
// Tell the CHI node to use its native pass-through, including the original
// stride, acquire/release fences and image copy. No pixel buffers are mapped.
// This DSO is only for the preview consumer. Still capture is a distinct DSO.
#include <errno.h>
#include <android/log.h>
struct PreviewLDCLaunchParams;
struct PreviewLDCInitParams;
struct PreviewLDCProParams;
void MIALGO_PreviewLDCVersionGet() {}
int MIALGO_PreviewLDCInitWhenLaunch(void **ctx, PreviewLDCLaunchParams *) {
    if (ctx) *ctx = nullptr;
    __android_log_write(ANDROID_LOG_INFO, "PsycheLDC", "Preview using CHI uncorrected path");
    return -ENOTSUP;
}
int MIALGO_PreviewLDCInitEachPic(void **, PreviewLDCInitParams *) { return -ENOTSUP; }
int MIALGO_PreviewLDCProc(void **, PreviewLDCProParams *) { return -ENOTSUP; }
int MIALGO_PreviewLDCDestoryEachPic(void **) { return 0; }
int MIALGO_PreviewLDCDestoryWhenClose(void **ctx) {
    if (ctx) *ctx = nullptr;
    return 0;
}
