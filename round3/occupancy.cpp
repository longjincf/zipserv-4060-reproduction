#include <cuda.h>
#include <cstdio>
#include <cstdlib>
static void ck(CUresult code){if(code!=CUDA_SUCCESS){const char* msg;cuGetErrorString(code,&msg);fprintf(stderr,"%d %s\n",int(code),msg);exit(1);}}
int main(int argc,char**argv){
 if(argc!=4)return 2;
 ck(cuInit(0));CUdevice device;ck(cuDeviceGet(&device,0)); CUcontext ctx;ck(cuDevicePrimaryCtxRetain(&ctx,device));ck(cuCtxSetCurrent(ctx));
 CUmodule mod;ck(cuModuleLoad(&mod,argv[1]));CUfunction f;ck(cuModuleGetFunction(&f,mod,argv[2]));
 int bytes=atoi(argv[3]),regs,local,sm,blocks,zero,limit,at;
 ck(cuFuncSetAttribute(f,CU_FUNC_ATTRIBUTE_MAX_DYNAMIC_SHARED_SIZE_BYTES,bytes));
 ck(cuFuncGetAttribute(&regs,CU_FUNC_ATTRIBUTE_NUM_REGS,f));
 ck(cuFuncGetAttribute(&local,CU_FUNC_ATTRIBUTE_LOCAL_SIZE_BYTES,f));
 ck(cuDeviceGetAttribute(&sm,CU_DEVICE_ATTRIBUTE_MULTIPROCESSOR_COUNT,device));
 ck(cuDeviceGetAttribute(&limit,CU_DEVICE_ATTRIBUTE_MAX_THREADS_PER_MULTIPROCESSOR,device));
 ck(cuOccupancyMaxActiveBlocksPerMultiprocessor(&blocks,f,128,bytes));
 ck(cuOccupancyMaxActiveBlocksPerMultiprocessor(&zero,f,128,0));
 ck(cuOccupancyMaxActiveBlocksPerMultiprocessor(&at,f,128,44480));
 printf("%d,%d,%d,%d,%d,%d,%d\n",regs,local,sm,limit,blocks,zero,at);
 ck(cuModuleUnload(mod));ck(cuDevicePrimaryCtxRelease(device));
}
