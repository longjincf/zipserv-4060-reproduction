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
int main(int argc,char** argv){
 constexpr int m=4096;
 int n=stoi(argv[1]);string dir=string(argv[2])+"/";
 auto b=readbf(dir+"B.bin",n*m);
 string file="ref/R"+to_string(n)+".f64";
 vector<double> ref(n*m);
 FILE* fp=fopen(file.c_str(),"rb");
 if(fp){
  if(fread(ref.data(),8,n*m,fp)!=n*m || fgetc(fp)!=EOF) return 5;
  fclose(fp);
 }else{
  auto a=readbf("ref/A.bin",m*m);
  for(int j=0;j<n;j++)for(int i=0;i<m;i++){
   double acc=0;
   for(int k=0;k<m;k++)acc+=a[i*m+k]*b[j*m+k];
   ref[j*m+i]=acc;
  }
  fp=fopen(file.c_str(),"wb");
  if(!fp || fwrite(ref.data(),8,n*m,fp)!=n*m || fclose(fp))return 6;
 }
 bool pass=true;
 puts("pair,count,over,near,zero,maxabs,maxrel,stock");
 auto compare=[&](string key,const vector<double>& x,const vector<double>& y){
  int over=0,near=0,zero=0,stock=0;double ma=0,mr=0;
  for(int i=0;i<n*m;i++){
   if(!isfinite(y[i]))exit(7);
   double e=abs(x[i]-y[i]),v=abs(y[i]);
   over+=e>2e-5+0.01*v;near+=v<2e-5;zero+=v==0;
   stock+=v?e/v>1e-4:e!=0;
   ma=max(ma,e);if(v)mr=max(mr,e/v);
  }
  printf("%s,%d,%d,%d,%d,%.17g,%.17g,%d\n",key.c_str(),m*n,over,near,zero,ma,mr,stock);
  pass &= over==0;
 };
 auto p=readbf(dir+"P.bin",n*m),t=readbf(dir+"T.bin",n*m),f=readbf(dir+"F.bin",n*m);
 compare("TP",t,p);compare("FP",f,p);compare("FT",f,t);
 compare("P64",p,ref);compare("T64",t,ref);compare("F64",f,ref);
 return pass?0:8;
}
