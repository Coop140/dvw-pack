W=$1; S=$2; shift 2; for s in $@; do timeout 500 python3 site.py -- $s $W $S /home/user/sh/r/s_$s.jpg 2>&1 | grep -E '^done|^built|Error:|line [0-9]' & done; wait
