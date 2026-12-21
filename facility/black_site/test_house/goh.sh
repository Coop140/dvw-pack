W=$1; S=$2; shift 2; for s in $@; do timeout 400 python3 house.py -- $s $W $S /home/user/sh/r/h_$s.jpg 2>&1 | grep -E 'done|Error:|line [0-9]' & done; wait
