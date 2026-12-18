#include <cupti.h>
#include <cstdio>
#include <cstdlib>
#include <atomic>
static std::atomic<size_t> lost{0};
static void require_cupti(CUptiResult status){
 if(status!=CUPTI_SUCCESS){const char *reason=nullptr;cuptiGetResultString(status,&reason);fprintf(stderr,"CUPTI %d %s\n",int(status),reason?reason:"");exit(82);}
}
static void CUPTIAPI provide(uint8_t** buf,size_t* size,size_t* max){
 *size=4*1024*1024;*buf=(uint8_t*)malloc(*size);*max=0;
}
static void CUPTIAPI consume(CUcontext ctx,uint32_t stream,uint8_t* buf,size_t size,size_t valid){
 CUpti_Activity *item=nullptr;
 while(valid){
  auto code=cuptiActivityGetNextRecord(buf,valid,&item);
  if(code==CUPTI_ERROR_MAX_LIMIT_REACHED)break;
  require_cupti(code);
  if(item->kind==CUPTI_ACTIVITY_KIND_CONCURRENT_KERNEL){
   auto k=(CUpti_ActivityKernel9*)item;
   fprintf(stderr,"GPU,%u,%lu,%lu,%u,%d,%d,%d,%d,%d,%d,%d,%d,%d,%s\n",k->deviceId,(unsigned long)k->start,(unsigned long)k->end,k->correlationId,k->gridX,k->gridY,k->dynamicSharedMemory,k->registersPerThread,k->blockX,k->blockY,k->blockZ,k->staticSharedMemory,k->localMemoryPerThread,k->name);
  }
 }
 size_t drop=0;require_cupti(cuptiActivityGetNumDroppedRecords(ctx,stream,&drop));lost+=drop;free(buf);
}
static void start_trace(){
 require_cupti(cuptiActivityRegisterCallbacks(provide,consume));
 require_cupti(cuptiActivityEnable(CUPTI_ACTIVITY_KIND_CONCURRENT_KERNEL));
}
static void end_trace(){
 require_cupti(cuptiActivityFlushAll(0));
 fprintf(stderr,"DROPPED,%zu\n",lost.load());
}
