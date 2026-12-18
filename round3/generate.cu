#include "utils.h"
int main(int argc,char** argv){
 const int m=4096;
 std::vector<__nv_bfloat16> a(m*m), b(m*128);
 for(int i=1;i<argc;i++){
  int n=atoi(argv[i]);
  if(n<64 || n>128)return 2;
  init_host_matrices_bf16(a.data(),b.data(),m,m,n);
  auto put=[](std::string name,const void* x,int len){
   FILE *fp=fopen(name.c_str(),"wb");
   if(!fp || fwrite(x,2,len,fp)!=len || fclose(fp))exit(3);
  };
  if(i==1)put("ref/A.bin",a.data(),m*m);
  put("ref/B"+std::to_string(n)+".bin",b.data(),m*n);
 }
}
