    // Supplemental, paired launch interventions on one 64-column problem.
    if(N_GLOBAL!=64 || M_GLOBAL!=4096 || K_GLOBAL!=4096 || SPLIT_K!=1)return 80;
    auto ck=[](cudaError_t c){if(c!=cudaSuccess){fprintf(stderr,"CUDA %s\n",cudaGetErrorString(c));exit(81);}};
    auto drv=[](CUresult c){if(c!=CUDA_SUCCESS){const char* s=nullptr;cuGetErrorString(c,&s);fprintf(stderr,"driver %d %s\n",int(c),s?s:"");exit(82);}};
    CUmodule mod;
    drv(cuModuleLoad(&mod,"../../fused.cubin"));
    __nv_bfloat16 *wideB=nullptr,*wideD=nullptr;
    ck(cudaMalloc(&wideB,4096*128*2));ck(cudaMalloc(&wideD,4096*128*2));
    ck(cudaMemset(wideB,0,4096*128*2));
    ck(cudaMemcpy(wideB,B,4096*64*2,cudaMemcpyDeviceToDevice));
    std::vector<__nv_bfloat16> verifyB(4096*128);
    ck(cudaMemcpy(verifyB.data(),wideB,4096*128*2,cudaMemcpyDeviceToHost));
    if(memcmp(verifyB.data(),B_h,4096*64*2))return 83;
    for(int j=4096*64;j<4096*128;j++)if(static_cast<__nv_bfloat16_raw>(verifyB[j]).x!=0)return 84;
    dump("padded.bin",verifyB.data(),4096*128);
    FILE* table=fopen("control.csv","w");
    if(!table)return 85;
    fprintf(table,"seq,variant,N,W,shared,regs,static,local,blocks,blocks_no_dynamic,ms\n");
    std::ifstream config("order.txt");
    if(!config)return 86;
    int seq=0,nc,w,sh;
    std::string tag,branch;
    while(config>>tag>>branch>>nc>>w>>sh){
      bool blas=(branch=="T");
      CUfunction fun=nullptr;
      int regs=0,sm=0,local=0,blocks=0,nodyn=0;
      if(!blas){
        std::string symbol="_Z31BF16TripleBitmap_MM_Kernel_"+branch+"I28TilingConfigBF16TripleBitmapILi4ELi1ELi"+std::to_string(w/16)+"ELi0EEEvPKhPK13__nv_bfloat16PKmS8_S8_PKiSA_iihS6_PS4_iiii";
        drv(cuModuleGetFunction(&fun,mod,symbol.c_str()));
        drv(cuFuncSetAttribute(fun,CU_FUNC_ATTRIBUTE_MAX_DYNAMIC_SHARED_SIZE_BYTES,sh));
        drv(cuFuncGetAttribute(&regs,CU_FUNC_ATTRIBUTE_NUM_REGS,fun));
        drv(cuFuncGetAttribute(&sm,CU_FUNC_ATTRIBUTE_SHARED_SIZE_BYTES,fun));
        drv(cuFuncGetAttribute(&local,CU_FUNC_ATTRIBUTE_LOCAL_SIZE_BYTES,fun));
        drv(cuOccupancyMaxActiveBlocksPerMultiprocessor(&blocks,fun,128,sh));
        drv(cuOccupancyMaxActiveBlocksPerMultiprocessor(&nodyn,fun,128,0));
      }
      void* args[]={&sign_mantissa_gpu,&compressed_full_gpu,&bitmap1_gpu,&bitmap2_gpu,&bitmap3_gpu,
       &TileOffsets_median_gpu,&TileOffsets_global_gpu,&max_high_freq_count,&max_full_count,
       &start_exp,&wideB,&wideD,&M_GLOBAL,&nc,&K_GLOBAL,&SPLIT_K};
      ck(cudaMemset(wideD,0xff,4096*128*2));
      double sum=0;
      for(int iteration=-30;iteration<400;iteration++){
        if(iteration>=0){flush_l2_cache();ck(cudaEventRecord(start));}
        if(blas){
          checkCublasError(cublasGemmEx(handle,CUBLAS_OP_T,CUBLAS_OP_N,m,nc,k,&alpha,A,CUDA_R_16BF,k,
              wideB,CUDA_R_16BF,k,&beta,wideD,CUDA_R_16BF,m,CUDA_R_32F,CuBlasALG),__LINE__);
        }else{
          drv(cuLaunchKernel(fun,1,64,1,128,1,1,sh,nullptr,args,nullptr));
        }
        if(iteration>=0){
          ck(cudaEventRecord(stop));ck(cudaEventSynchronize(stop));float ms=0;
          ck(cudaEventElapsedTime(&ms,start,stop));sum+=ms;
        }
      }
      ck(cudaMemcpy(snapshot.data(),wideD,2*4096*nc,cudaMemcpyDeviceToHost));
      dump((tag+".bin").c_str(),snapshot.data(),4096*nc);
      fprintf(table,"%d,%s,%d,%d,%d,%d,%d,%d,%d,%d,%.10f\n",seq++,tag.c_str(),nc,w,sh,regs,sm,local,blocks,nodyn,sum/400);
      fflush(table);
    }
    fclose(table);
    ck(cudaFree(wideB));ck(cudaFree(wideD));drv(cuModuleUnload(mod));
