    int size=M_GLOBAL*N_GLOBAL;
    auto dump=[](const char* name, const __nv_bfloat16 *v,int count){
        FILE *fp=fopen(name,"wb");
        if(!fp || fwrite(v,2,count,fp)!=count || fclose(fp)) exit(71);
    };
    dump("A.bin",A_h,M_GLOBAL*K_GLOBAL);
    dump("B.bin",B_h,K_GLOBAL*N_GLOBAL);
    dump("P.bin",D_cublas_no_tc_h,size);
    dump("T.bin",D_cublas_tc_h,size);
    dump("F.bin",D_BF16TripleBitmap_h,size);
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
    dump("decoded.bin",A_h,M_GLOBAL*K_GLOBAL);
    cudaFree(decoded);
