// Supplemental offline reference on the measurement host, after all GPU work.
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include <string>
#include <stdexcept>
using namespace std;
vector<double> readbf(string path,int size){
 FILE* f=fopen(path.c_str(),"rb");
 vector<uint16_t> a(size);
 if(!f || fread(a.data(),2,size,f)!=size || fgetc(f)!=EOF)throw runtime_error(path);
 fclose(f);
 vector<double> out(size);
 for(int i=0;i<size;i++){
  uint32_t u=uint32_t(a[i])<<16;float x;memcpy(&x,&u,4);
  if(!isfinite(x))throw runtime_error("nonfinite");
  out[i]=x;
 }
 return out;
}
int main(){
 puts("N,path,elements,over,max_abs,max_rel_nonzero,near,zero,index_maxrel,ref_maxrel,abs_at_maxrel");
 constexpr int m=4096;
 for(int n:{8,16,32,64,128,256}){
  string dir="raw/d"+to_string(n)+"/";
  auto a=readbf(dir+"A.bin",m*m),b=readbf(dir+"B.bin",n*m);
  vector<double> ref(n*m);
  for(int j=0;j<n;j++)for(int i=0;i<m;i++){
   double acc=0;
   for(int k=0;k<m;k++)acc+=a[i*m+k]*b[j*m+k];
   ref[j*m+i]=acc;
  }
  for(char name:string("PTF")){
   auto x=readbf(dir+name+".bin",m*n);
   int worst=0,over=0,near=0,zero=0;double ma=0,mr=0;
   for(int i=0;i<n*m;i++){
    double e=abs(x[i]-ref[i]),v=abs(ref[i]);
    over+=e>2e-5+0.01*v;near+=v<2e-5;zero+=v==0;
    ma=max(ma,e);if(v && e/v>mr){mr=e/v;worst=i;}
   }
   printf("%d,%c,%d,%d,%.12g,%.12g,%d,%d,%d,%.14g,%.14g\n",n,name,n*m,over,ma,mr,near,zero,worst,ref[worst],abs(x[worst]-ref[worst]));
  }
 }
}
