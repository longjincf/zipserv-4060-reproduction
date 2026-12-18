set -e
g++-12 -std=c++14 -O3 -ffp-contract=off full.cpp -o full
sha256sum full.cpp full >full.sha256
./full >full.csv
