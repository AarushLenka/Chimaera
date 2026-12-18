#!/usr/bin/env bash
set -euo pipefail
cd /home/aarushlenka/GitRepos/Chimaera
rtk proxy test ! -e scoping/8x4/runs/g7b-fanout-antenna
rtk proxy test ! -e scoping/8x4/runs/g7b-recovery/launch.id
rtk proxy sha256sum -c --quiet scoping/8x4/runs/g7-investigation/{baseline,eco,interrupted}.sha256 scoping/8x4/runs/g7b-recovery/inputs.sha256
rtk proxy docker run -d --name chimaera-g7b-2 --network none --user 1000:1000 --cpus=10 --memory=16g -v "$PWD":/work:ro -w /work -v "$PWD/scoping/8x4/runs":/work/scoping/8x4/runs:rw ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a python3 -B /work/scoping/8x4/checks/run-antenna-eco.py --flow ClassicFanout --pdk-root /work/.local-cmos5l/pdk --pdk ihp-sg13cmos5l --manual-pdk --design-dir /work/scoping/8x4 /work/scoping/8x4/config-g2-fanout8.json --run-tag g7b-fanout-antenna -j 10 -F OpenROAD.GlobalRouting -c RUN_POST_GRT_DESIGN_REPAIR=false -i /work/scoping/8x4/runs/eco-pre-route7/eco-state.json > scoping/8x4/runs/g7b-recovery/launch.id
rtk proxy cat scoping/8x4/runs/g7b-recovery/launch.id
