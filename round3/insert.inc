    int size=M_GLOBAL*N_GLOBAL;
    auto dump=[](const char* name, const __nv_bfloat16 *v,int count){
        FILE *fp=fopen(name,"wb");
        if(!fp || fwrite(v,2,count,fp)!=count || fclose(fp)) exit(71);
    };
    const int asize=M_GLOBAL*K_GLOBAL, bsize=K_GLOBAL*N_GLOBAL;
    std::vector<__nv_bfloat16> snapshot(asize);
    auto matched=[&](const char* path, __nv_bfloat16* host, __nv_bfloat16* device,int count){
      FILE* fp=fopen(path,"rb");
      if(!fp || fread(snapshot.data(),2,count,fp)!=count || fgetc(fp)!=EOF || fclose(fp))return false;
      if(memcmp(snapshot.data(),host,2*count))return false;
      if(cudaMemcpy(snapshot.data(),device,2*count,cudaMemcpyDeviceToHost)!=cudaSuccess)return false;
      return !memcmp(snapshot.data(),host,2*count);
    };
    std::string bp="../../ref/B"+std::to_string(N_GLOBAL)+".bin";
    if(!matched("../../ref/A.bin",A_h,A,asize)||!matched(bp.c_str(),B_h,B,bsize))return 75;
    printf("INPUT_HOST_DEVICE_MATCH %d %d\n",asize,bsize);
    auto checked=[&](const char* path,__nv_bfloat16* host,__nv_bfloat16* device){
      if(cudaMemcpy(snapshot.data(),device,2*size,cudaMemcpyDeviceToHost)!=cudaSuccess || memcmp(snapshot.data(),host,2*size))exit(77);
      dump(path,host,size);
    };
    dump("B.bin",B_h,K_GLOBAL*N_GLOBAL);
    checked("P.bin",D_cublas_no_tc_h,D_cublas_no_tc);
    checked("T.bin",D_cublas_tc_h,D_cublas_tc);
    checked("F.bin",D_BF16TripleBitmap_h,D_BF16TripleBitmap);
    __nv_bfloat16 *decoded=nullptr;
    if(cudaMalloc(&decoded,2*M_GLOBAL*K_GLOBAL)!=cudaSuccess) return 72;
    cudaDeviceProp prop;
    cudaGetDeviceProperties(&prop,0);
    printf("SMEM_CAP %zu\n",prop.sharedMemPerBlockOptin);
    auto status=BF16TripleBitmap_Decompress_API(0,sign_mantissa_gpu,compressed_full_gpu,
      bitmap1_gpu,bitmap2_gpu,bitmap3_gpu,TileOffsets_median_gpu,TileOffsets_global_gpu,
      max_high_freq_count,max_full_count,start_exp,decoded,M_GLOBAL,K_GLOBAL);
    if(status!=cudaSuccess || cudaDeviceSynchronize()!=cudaSuccess ||
       cudaMemcpy(A_h,decoded,2*M_GLOBAL*K_GLOBAL,cudaMemcpyDeviceToHost)!=cudaSuccess) return 73;
    if(!matched("../../ref/A.bin",A_h,decoded,asize))return 76;
    printf("DECODE_EXACT %d SM_COUNT %d MAX_THREADS_SM %d\n",asize,prop.multiProcessorCount,prop.maxThreadsPerMultiProcessor);
    cudaFree(decoded);
