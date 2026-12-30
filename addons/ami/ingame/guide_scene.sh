#!/bin/bash
# 説明書の場面の図を撮り直す（#1965）。ingame/guide.sh が呼ぶ（直接呼ばない。GAME_DIR・PORT は guide.sh と同じ）。
# 引数は図の名前（無ければ全部）。撮る場所・枠は ingame/guide_scene.py。撮った生の画面は work/guide_scene/。
PORT=${PORT:?PORT を指定する}
cd "$(dirname "$0")/.." || exit 1
mkdir -p work/guide_scene
plan=$(python -X utf8 ingame/guide_scene.py plan "$@") || exit 1
plan=${plan//$'\r'/}
trap 'PORT=$PORT bash -o igncr ingame/game.sh STOP' EXIT
# game.sh のログの置き場（ゲームが出力を握るので、$(...) やパイプで受けずにファイルに向ける）
while IFS='|' read -r key nut screen wait shots <&3; do
  log=work/guide_scene/$key.log
  PORT=$PORT GAME_ARGS="-screensize $screen" NUT=$nut bash -o igncr ingame/game.sh > "$log" 2>&1
  cat "$log"
  python -X utf8 ingame/guide_scene.py check "$key" "$log" || exit 1
  sleep "$wait"
  snowed=
  for s in $shots; do
    IFS=: read -r id x y zoom month snow <<< "$s"
    if [ "$snow" = 1 ] && [ -z "$snowed" ]; then
      PORT=$PORT SNOW=1 NUT=$nut bash -o igncr ingame/game.sh RUN > "$log" 2>&1
      cat "$log"
      python -X utf8 ingame/guide_scene.py check "$key" "$log" || exit 1
      snowed=1
      sleep 3
    fi
    rm -f "work/guide_scene/$id.png"
    [ "$month" = 0 ] && month=
    PORT=$PORT MONTH=$month ZOOM=$zoom OUT=work/guide_scene SPOTS="$id:$x:$y" bash -o igncr ingame/game.sh CAPTURE || exit 1
    [ -f "work/guide_scene/$id.png" ] || { echo "[guide] 撮れなかった: $id"; exit 1; }
  done
  PORT=$PORT bash -o igncr ingame/game.sh STOP || exit 1
done 3<<< "$plan"
python -X utf8 ingame/guide_scene.py draw work/guide_scene "$@"
