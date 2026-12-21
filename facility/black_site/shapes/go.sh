W=$1; S=$2; shift 2; for s in $@; do timeout 280 python3 shapes.py -- $s $W $S /home/user/sh/r/$s.jpg 2>&1 | grep -E 'done|Error|line [0-9]' & done; wait
