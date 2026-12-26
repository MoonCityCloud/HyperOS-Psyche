// Xiaomi 12X (psyche), Android IVibrator AIDL v2 over the Linux 6.18 AW8697 driver.
// The 12X factory RAM table is converted to short RTP packets at build time.
// No permanent changes to the motor, calibration, boost voltage or resonance.
#include <android/binder_ibinder.h>
#include <android/binder_parcel.h>
#include <android/binder_status.h>
#include <android/log.h>
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>
#include "waves28.h"

extern binder_status_t AServiceManager_addService(AIBinder*,const char*);
extern bool ABinderProcess_setThreadPoolMaxThreadCount(uint32_t);
extern void ABinderProcess_joinThreadPool(void);
extern void ABinderProcess_startThreadPool(void);
extern void AIBinder_markVintfStability(AIBinder*);
#define LOG(prio,...) __android_log_print(ANDROID_LOG_##prio,"PsycheTouch",__VA_ARGS__)
#define AW_STOP _IO('A',1)
#define AW_GAIN _IOW('A',2,uint32_t)
#define AW_FREQ _IOR('A',3,uint32_t)
#define AW_RATE _IOW('A',5,uint32_t)
#define LED "/sys/class/leds/vibrator/"
#define SERVICE "android.hardware.vibrator.IVibrator"
#define NUM(a) (sizeof(a)/sizeof(*(a)))
#define LIMIT 16
#define CHECK(a) do{ binder_status_t rc_=(a); if(rc_!=STATUS_OK) return rc_; }while(0)
typedef struct { int wave, delay, duration; float scale; } Step;
typedef struct { Step steps[LIMIT]; int size; AIBinder *callback; } Job;
static AIBinder_Class *callbackClass;
static int fd=-1;
static uint32_t f0=1700;
static pthread_mutex_t mu=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t cv;
static uint64_t generation;
static Job pending;
static float amplitude=1;
static bool dry, motorActive, timedLed;
static unsigned simulated,finished;
static bool ready(void) {
    if(dry || fd>=0)return true;
    int d=open("/dev/awinic_haptic",O_RDWR|O_CLOEXEC);
    if(d<0)return false;
    uint32_t rate=24000,hz=0;
    if(ioctl(d,AW_FREQ,&hz) || hz<1200 || hz>2500 || ioctl(d,AW_RATE,&rate)){
        LOG(ERROR,"AW8697 setup failed %d",errno);close(d);return false;
    }
    f0=hz;fd=d;
    LOG(INFO,"AW8697 ready f0=%u/10 Hz, 24 kHz, 12X stock table v2 (%zu entries)",f0,NUM(waves));
    return true;
}
static int knob(const char *node,unsigned val) {
    if(dry)return 0;
    int f=open(node,O_WRONLY|O_CLOEXEC);
    if(f<0)return -1;
    char buf[20];int n=snprintf(buf,sizeof(buf),"%u",val);
    bool ok=write(f,buf,n)==n;close(f);return ok?0:-1;
}
// The kernel transient trigger restores the inverse level at expiry. Its zero
// initial state would turn the motor on after timeout. Never arm it that way.
static bool timedReady(void) {
    if(dry)return true;
    if(knob(LED "state",1))return false;
    int check=open(LED "state",O_RDONLY|O_CLOEXEC);
    if(check<0)return false;
    char c=0;bool ok=read(check,&c,1)==1 && c=='1';
    close(check);
    return ok;
}
static bool probeNode(const char *node) {
    int f=open(node,O_WRONLY|O_CLOEXEC);
    if(f<0)return false;
    close(f);return true;
}
static void *checkAfterBoot(void *unused) {
    (void)unused;
    // One readiness record after the device nodes are published. No activation.
    sleep(75);
    pthread_mutex_lock(&mu);
    bool online=ready();
    bool state=!motorActive && timedReady();
    bool timeout=probeNode(LED "duration"),trigger=probeNode(LED "activate");
    LOG(INFO,"12X readiness RTP=%d f0=%u state=%d duration=%d activate=%d busy=%d",
            online,f0,state,timeout,trigger,motorActive);
    pthread_mutex_unlock(&mu);
    return NULL;
}
static unsigned level(float a) {
    if(a<=0)return 0;
    return (unsigned)(8+88*fminf(1,a));
}
static void gain(float a) {
    if(dry)return;
    uint32_t value=level(a);
    if(fd<0 || ioctl(fd,AW_GAIN,&value))knob(LED "gain",value);
}
static void stopLocked(void) {
    generation++;
    if(pending.callback)AIBinder_decStrong(pending.callback);
    pending=(Job){0};
    if(motorActive && !dry) {
        if(timedLed)knob(LED "activate",0);
        if(fd>=0)ioctl(fd,AW_STOP);
    }
    pthread_cond_broadcast(&cv);
}
static int millis(int wave) {return wave<0?0:(waves[wave].size+23)/24;}
static Step touch(int wave,float scale) {return (Step){wave,0,millis(wave),scale};}
// Effects requested by Android. IDs are zero-based indices into the 12X table.
static Job effect(int id,int strength) {
    Job job={0};
    if(strength<0 || strength>2)return job;
    float s=(float[]){.48f,.76f,1.f}[strength];
    int wave;
    switch(id) {
        case 0: wave=OEM_LONG_PRESS;break;
        case 1: wave=OEM_TAP_NORMAL;break;
        case 2: wave=OEM_PICKUP;break;
        case 3: wave=OEM_TAP_NORMAL;break;
        case 4: wave=OEM_HOLD;break;
        case 5: wave=OEM_DOWN;break;
        case 6: wave=OEM_POPUP_NORMAL;break;
        case 7: wave=OEM_FLICK_LIGHT;break;
        case 8: wave=OEM_MESH_HEAVY;break;
        case 9: wave=OEM_SWITCH;break;
        case 21: wave=OEM_SCROLL_EDGE;s*=.53f;break;
        default:return job;
    }
    job.steps[job.size++]=touch(wave,s);
    if(id==1){job.steps[1]=touch(wave,s*.83f);job.steps[1].delay=50;job.size++;}
    return job;
}
static Step primitive(int id,float scale) {
    const int map[]={-1,OEM_TAP_NORMAL,OEM_HOLD,OEM_SWITCH,OEM_PICKUP,
                     OEM_HOLD,OEM_DOWN,OEM_FLICK_LIGHT,OEM_SCROLL_EDGE};
    if(id==7 || id==8)scale*=.65f;
    return touch(map[id],scale);
}
static int total(const Job *j) {
    int ms=0;
    for(int i=0;i<j->size;i++)ms+=j->steps[i].duration+j->steps[i].delay;
    return ms;
}
static bool waitLocked(uint64_t token,int ms) {
    if(ms<=0)return generation==token;
    struct timespec until;clock_gettime(CLOCK_MONOTONIC,&until);
    until.tv_sec+=ms/1000;until.tv_nsec+=(ms%1000)*1000000L;
    if(until.tv_nsec>=1000000000L){until.tv_nsec-=1000000000L;until.tv_sec++;}
    while(token==generation) {
        int rc=pthread_cond_timedwait(&cv,&mu,&until);
        if(rc==ETIMEDOUT)break;
        if(rc && rc!=EINTR)return false;
    }
    return token==generation;
}
static void complete(AIBinder *cb) {
    if(!cb)return;
    if(AIBinder_associateClass(cb,callbackClass)) {
        AParcel *in=NULL,*out=NULL;
        if(AIBinder_prepareTransaction(cb,&in)==STATUS_OK) {
            binder_status_t rc=AIBinder_transact(cb,1,&in,&out,FLAG_ONEWAY);
            if(rc!=STATUS_OK)LOG(WARN,"completion callback %d",rc);
        }
        if(out)AParcel_delete(out);
    }
    AIBinder_decStrong(cb);
}
static void *worker(void *unused) {
    (void)unused;
    pthread_mutex_lock(&mu);
    for(;;) {
        while(!pending.size)pthread_cond_wait(&cv,&mu);
        Job job=pending; pending=(Job){0}; uint64_t token=generation;
        for(int i=0;i<job.size && token==generation;i++) {
            Step s=job.steps[i];
            if(!waitLocked(token,s.delay))break;
            if(!s.duration)continue;
            if(s.scale==0) {waitLocked(token,s.duration); continue;}
            bool online=ready(),ok=false;
            gain(amplitude*s.scale);motorActive=true;
            if(dry) {
                simulated++;waitLocked(token,s.duration);ok=true;
            } else if(s.wave>=0 && online) {
                // One worker owns the FIFO. Each click fits in one hardware buffer.
                int len=waves[s.wave].size;
                pthread_mutex_unlock(&mu);
                ssize_t n=write(fd,waves[s.wave].pcm,len);
                pthread_mutex_lock(&mu);
                ok=n==len;
                if(!ok && token==generation)LOG(WARN,"RTP result %zd/%d",n,len);
            }
            if(!ok && token==generation) {
                timedLed=timedReady() && !knob(LED "duration",s.duration) && !knob(LED "activate",1);
                if(!timedLed)LOG(WARN,"timed actuator not armed %d",errno);
                waitLocked(token,s.duration);
                if(timedLed)knob(LED "activate",0);
                timedLed=false;
            }
            motorActive=false;
        }
        bool done=token==generation;
        if(done){finished++;pthread_cond_broadcast(&cv);}
        pthread_mutex_unlock(&mu);
        if(done)complete(job.callback);
        else if(job.callback)AIBinder_decStrong(job.callback);
        pthread_mutex_lock(&mu);
    }
    return NULL;
}
static void submit(Job job) {
    pthread_mutex_lock(&mu);stopLocked();amplitude=1.f;pending=job;
    pthread_cond_broadcast(&cv);pthread_mutex_unlock(&mu);
}
static binder_status_t header(AParcel *out,int exc) {
    AStatus *s=exc ? AStatus_fromExceptionCode(exc) : AStatus_newOk();
    binder_status_t r=AParcel_writeStatusHeader(out,s);AStatus_delete(s);return r;
}
static binder_status_t integer(AParcel *out,int val) {
    CHECK(header(out,0));return AParcel_writeInt32(out,val);
}
static binder_status_t parseCompose(const AParcel *in, Job *job) {
    int32_t n;
    CHECK(AParcel_readInt32(in,&n));
    if(n<1||n>LIMIT)return STATUS_BAD_VALUE;
    for(int i=0;i<n;++i) {
        int32_t start=AParcel_getDataPosition(in),len,delay,id;float s;
        CHECK(AParcel_readInt32(in,&len));
        if(len<16 || len>AParcel_getDataSize(in)-start)return STATUS_BAD_VALUE;
        CHECK(AParcel_readInt32(in,&delay));CHECK(AParcel_readInt32(in,&id));
        CHECK(AParcel_readFloat(in,&s));
        if(delay<0||delay>1000||id<0||id>8||!isfinite(s)||s<0||s>1)return STATUS_BAD_VALUE;
        job->steps[i]=primitive(id,s);job->steps[i].delay=delay;
        CHECK(AParcel_setDataPosition(in,start+len));
    }
    job->size=n;return STATUS_OK;
}
static binder_status_t transact(AIBinder *binder,transaction_code_t code,const AParcel *in,AParcel *out) {
    (void)binder;
    static const int32_t effects[]={0,1,2,3,4,5,6,7,8,9,21},prims[]={0,1,2,3,4,5,6,7,8};
    int32_t value;int8_t strength;float amp;Job job={0};
    switch(code) {
        case 1: return integer(out,1|2|4|32|128);
        case 2:
            pthread_mutex_lock(&mu);stopLocked();pthread_mutex_unlock(&mu);
            return header(out,0);
        case 3:
            CHECK(AParcel_readInt32(in,&value));
            if(value<1||value>600000)return header(out,EX_ILLEGAL_ARGUMENT);
            job.size=1;
            // Exact timed drive for notifications and calls. Short key pulses use factory PCM.
            job.steps[0]=(Step){-1,0,value,1.f};
            if(value>=millis(OEM_FLICK_LIGHT)&&value<=30) {
                job.steps[0]=touch(OEM_FLICK_LIGHT,.62f);
                int pause=value-job.steps[0].duration;
                if(pause>0){job.size=2;job.steps[1]=(Step){-1,pause,0,0};}
            }
            break;
        case 4:
            CHECK(AParcel_readInt32(in,&value));CHECK(AParcel_readByte(in,&strength));
            job=effect(value,strength);
            if(!job.size)return header(out,EX_UNSUPPORTED_OPERATION);
            break;
        case 5: CHECK(header(out,0));return AParcel_writeInt32Array(out,effects,NUM(effects));
        case 6:
            CHECK(AParcel_readFloat(in,&amp));
            if(!isfinite(amp)||amp<=0||amp>1)return header(out,EX_ILLEGAL_ARGUMENT);
            pthread_mutex_lock(&mu);amplitude=amp;
            if(motorActive)gain(amp);
            pthread_mutex_unlock(&mu);
            return header(out,0);
        case 8: return integer(out,1000);
        case 9: return integer(out,LIMIT);
        case 10: CHECK(header(out,0));return AParcel_writeInt32Array(out,prims,NUM(prims));
        case 11:
            CHECK(AParcel_readInt32(in,&value));
            if(value<0||value>8)return header(out,EX_UNSUPPORTED_OPERATION);
            return integer(out,primitive(value,1).duration);
        case 12:
            if(parseCompose(in,&job)!=STATUS_OK)return header(out,EX_ILLEGAL_ARGUMENT);
            break;
        case 16:
            pthread_mutex_lock(&mu);amp=f0/10.f;pthread_mutex_unlock(&mu);
            CHECK(header(out,0));return AParcel_writeFloat(out,amp);
        case 16777214: CHECK(header(out,0));return AParcel_writeString(out,API_HASH,40);
        case 16777215: return integer(out,2);
        default:
            if(code<=24)return header(out,EX_UNSUPPORTED_OPERATION);
            return STATUS_UNKNOWN_TRANSACTION;
    }
    CHECK(AParcel_readStrongBinder(in,&job.callback));
    int length=total(&job);
    submit(job);
    return code==4 ? integer(out,length) : header(out,0);
}
static void *create(void *data) {return data;}
static void destroy(void *data) {(void)data;}
static binder_status_t ignore(AIBinder *o,transaction_code_t t,const AParcel *p,AParcel *r) {
    (void)o;(void)t;(void)p;(void)r;return STATUS_UNKNOWN_TRANSACTION;
}
static void startWorker(void) {
    pthread_condattr_t a;pthread_condattr_init(&a);
    if(pthread_condattr_setclock(&a,CLOCK_MONOTONIC)||pthread_cond_init(&cv,&a))abort();
    pthread_condattr_destroy(&a);
    pthread_t t;
    if(pthread_create(&t,NULL,worker,NULL))abort();
    pthread_detach(t);
}
static int selfTest(AIBinder *binder) {
    // Never open the driver or publish a service while running the self-test.
    if(!dry||fd!=-1)return 1;
    for(int i=0;i<22;i++)for(int j=0;j<3;j++) {
        Job a=effect(i,j);
        if((i<=9||i==21)!=(a.size!=0))return 2;
        if(total(&a)>100)return 3;
        // Xiaomi uses the stock table indices directly. Android double click is two taps.
        if(i<=9 && i!=1 && (a.size!=1 || a.steps[0].wave!=i))return 9;
        if(i==9 && total(&a)!=13)return 10;
    }
    for(int i=0;i<9;++i)if(primitive(i,1).duration>30)return 4;
    for(int i=0;i<11;++i)if(waves[i].size<=0||waves[i].size>2048)return 5;
    if(level(1)>96||level(0)!=0||level(.3f)>=level(.9f))return 6;
    Job hold={.steps={{-1,0,5000,1}},.size=1};submit(hold);
    usleep(20000);
    // Exercise the same parcel wire format and cancellation handling as the live service.
    int codes[]={1,2,3,4,5,6,8,9,10,11,12,16,16777214,16777215};
    for(unsigned i=0;i<NUM(codes);i++) {
        int code=codes[i];AParcel *in=NULL,*out=NULL;
        CHECK(AIBinder_prepareTransaction(binder,&in));
        if(code==3)CHECK(AParcel_writeInt32(in,120));
        if(code==4) {CHECK(AParcel_writeInt32(in,9));CHECK(AParcel_writeByte(in,1));}
        if(code==6)CHECK(AParcel_writeFloat(in,.68f));
        if(code==11)CHECK(AParcel_writeInt32(in,1));
        if(code==12) {
            CHECK(AParcel_writeInt32(in,2));
            for(int k=0;k<2;k++) {
                CHECK(AParcel_writeInt32(in,16));CHECK(AParcel_writeInt32(in,5));
                CHECK(AParcel_writeInt32(in,k==0?1:7));CHECK(AParcel_writeFloat(in,.75f));
            }
        }
        if(code==3||code==4||code==12)CHECK(AParcel_writeStrongBinder(in,NULL));
        CHECK(AIBinder_transact(binder,code,&in,&out,0));
        AStatus *r=NULL;CHECK(AParcel_readStatusHeader(out,&r));
        if(!AStatus_isOk(r))return 7;
        AStatus_delete(r);AParcel_delete(out);
    }
    usleep(180000);
    pthread_mutex_lock(&mu);
    bool pass=fd<0 && !motorActive && !pending.size && finished && simulated>=2;
    printf("Silent: 11 waves, OEM switch=9/13ms, 11 effects x 3 strengths, 9 primitives, %zu Binder calls, finished=%u simulated=%u fd=%d status=%s\n",NUM(codes),finished,simulated,fd,pass?"OK":"FAIL");
    pthread_mutex_unlock(&mu);return pass?0:8;
}
int main(int argc,char **argv) {
    dry=argc==2&&!strcmp(argv[1],"--self-test");
    if(argc>1&&!dry)return 2;
    callbackClass=AIBinder_Class_define(SERVICE "Callback",create,destroy,ignore);
    AIBinder_Class *iface=AIBinder_Class_define(SERVICE,create,destroy,transact);
    if(!callbackClass||!iface)return 3;
    AIBinder *binder=AIBinder_new(iface,&mu);
    if(!binder)return 4;
    AIBinder_markVintfStability(binder);
    startWorker();
    if(dry)return selfTest(binder);
    pthread_mutex_lock(&mu);
    if(!ready())LOG(WARN,"AW8697 not ready, retry on demand errno=%d",errno);
    pthread_t t;
    if(!pthread_create(&t,NULL,checkAfterBoot,NULL))pthread_detach(t);
    pthread_mutex_unlock(&mu);
    ABinderProcess_setThreadPoolMaxThreadCount(2);
    ABinderProcess_startThreadPool();
    int rc=AServiceManager_addService(binder,SERVICE "/default");
    if(rc!=STATUS_OK){LOG(ERROR,"Registration failed %d",rc);return 5;}
    LOG(INFO,"12X IVibrator v2 registered");
    ABinderProcess_joinThreadPool();
    return 0;
}
