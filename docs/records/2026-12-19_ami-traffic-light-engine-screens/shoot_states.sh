#!/bin/bash
# #824: 信号の状態 0〜3 ごとに、自作の十字と pak128 の十字を撮る（状態は撮る前後に読む）
S=C:/Users/ichik/AppData/Local/Temp/claude/69d9c8f9ee54a34a/f8380e89-cc05-4f0b-a935-267438ef0380/scratchpad/tl824
cd E:/addon_dev/simutrans-addon-dev/.claude/worktrees/issue-862-shoot-relpath-aef6bc/addons/ami || exit 1
mkdir -p $S/states
for target in 2 3 0 1; do
  for i in $(seq 1 90); do
    PORT=47400 NUT=$S/tl_probe2.nut timeout 20 bash -o igncr ingame/game.sh RUN > $S/p.out 2>&1
    st=$(grep -o 'state=[0-9]' $S/p.out | head -1 | cut -d= -f2)
    if [ "$st" = "$target" ]; then
      PORT=47400 OUT=$S/states ZOOM=3 WAIT=0.1 SPOTS="S${target}_X:27:37" timeout 30 bash -o igncr ingame/game.sh CAPTURE >> $S/states.log 2>&1
      PORT=47400 NUT=$S/tl_probe2.nut timeout 20 bash -o igncr ingame/game.sh RUN > $S/p2.out 2>&1
      echo "target=$target before=$(cat $S/p.out | tr -d '\r') after=$(cat $S/p2.out | tr -d '\r')" >> $S/states.log
      break
    fi
    sleep 0.2
  done
done
echo done >> $S/states.log
