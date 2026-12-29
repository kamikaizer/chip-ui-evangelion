#!/bin/bash
export DISPLAY=:0 XAUTHORITY=/home/chip/.Xauthority SDL_VIDEODRIVER=x11
PID=/tmp/ph.pid
case "$1" in
  start)
    [ -f $PID ] && kill -9 $(cat $PID) 2>/dev/null
    setsid bash -c "echo \$\$ > /tmp/ph.pid; exec python2 /home/chip/psyhome.py >/tmp/ph.out 2>/tmp/ph.err" </dev/null >/dev/null 2>&1 &
    sleep 1; echo started ;;
  stop)
    [ -f $PID ] && kill -9 $(cat $PID) 2>/dev/null; rm -f $PID; echo stopped ;;
esac
