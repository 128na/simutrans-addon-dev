# #1103 の 4 区画（o=0・8・10・13）を、起動したゲーム（47300）に敷く
M="python -X utf8 $SIMUTRANS_DIR/.agents/skills/simutrans-mcp-gui-debug/scripts/mcp_client.py --port 47300"
source ingame/nut_lib.sh
for spec in "0 40" "8 70" "10 100" "13 130"; do
  read o y <<< "$spec"
  echo "== o=$o y=$y"
  $M --run-squirrel "$(nut_script work/1103/layout.nut "s/^local O = .*/local O = $o;/" "s/^local Y = .*/local Y = $y;/")" --timeout 200
  $M --run-squirrel "$(nut_script work/1103/trains.nut "s/^local Y = .*/local Y = $y;/")" --timeout 120
done
