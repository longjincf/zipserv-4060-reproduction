// For 64 < N < 80, all but the final 16 columns are present.
// Every copy writes 16 bytes, with hardware zero-fill for missing rows.
__device__ __forceinline__ void R3Copy80(__nv_bfloat16* dst,
    const __nv_bfloat16* src,int stride,int n,bool valid=true) {
    if(!valid)return;
    const int col=threadIdx.x%8;
    #pragma unroll
    for(int i=0;i<5;i++) {
        int row=threadIdx.x/8+16*i;
        int size=row<n?16:0;
        auto from=src+((row<n)?row:0)*stride+8*col;
        unsigned to=__cvta_generic_to_shared(dst+row*64+8*((row&7)^col));
        asm volatile("cp.async.cg.shared.global [%0], [%1], 16, %2;\n"
            ::"r"(to),"l"(from),"r"(size):"memory");
    }
}
// Three 96x32 BF16 slabs. Slab 0 is reused after all warps have read
// K=0:32. Slabs 1 and 2 ping-pong K=32:64 across adjacent K tiles.
__device__ __forceinline__ void R3Half(__nv_bfloat16* dst,
    const __nv_bfloat16* src,int stride,bool valid=true) {
    if(!valid)return;
    int col=threadIdx.x%4;
    #pragma unroll
    for(int i=0;i<3;i++) {
        int row=threadIdx.x/4+32*i;
        cp_async<16>(dst+row*32+8*((row&3)^col),src+row*stride+8*col,true);
    }
}
template<class C>
__device__ __forceinline__ void R3Slice(uint32_t (*a)[4],uint32_t (*b)[4],
    const uint8_t* sign,const __nv_bfloat16* full,const uint64_t* b1,
    const uint64_t* b2,const uint64_t* b3,uint8_t exp,int& hi,int& lo,
    __nv_bfloat16* slab,int,int,int s) {
    LoadBF16FragWithTripleBitmap_SingleRow(a[s&1],sign,full,b1,b2,b3,exp,hi,lo,s);
    int lane=threadIdx.x%32;
    int row=(lane%8)+8*(lane/16);
    int col=2*(s&1)+((lane/8)&1);
    auto ptr=slab+row*32+8*(col^(row&3));
    unsigned address=__cvta_generic_to_shared(ptr);
    #pragma unroll
    for(int j=0;j<6;j++){
        auto r=b[j+6*(s&1)];
        asm volatile("ldmatrix.sync.aligned.x4.m8n8.shared.b16 {%0,%1,%2,%3}, [%4];\n"
            :"=r"(r[0]),"=r"(r[1]),"=r"(r[2]),"=r"(r[3]):"r"(address+j*1024));
    }
}
