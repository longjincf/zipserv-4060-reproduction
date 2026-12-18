set -e
mkdir -p converted
for n in 16 128;do
 cp raw/retrace$n/capture.qdstrm converted/t$n.qdstrm
 /usr/lib/nsight-systems/host-linux-x64/QdstrmImporter -i converted/t$n.qdstrm -o converted/t$n.nsys-rep
 nsys export --type sqlite -o converted/t$n.sqlite converted/t$n.nsys-rep
 sha256sum raw/retrace$n/capture.qdstrm converted/t$n.qdstrm
done
