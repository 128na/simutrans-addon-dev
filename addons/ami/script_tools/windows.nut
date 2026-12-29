// ---- 名前で絞り込める窓を開く部分（script_tools/windows.nut。#1851）----
// 標準の pak128 のメニューには、架線などの way に重ねる物・停留所と駅の建物・標識と信号の窓が無い（docs/reference/script-api.md の 22 節）。
// 道具を選んだだけで開き、地図は押さない。init が false を返すので、選んでいた道具は変わらない。3 つの窓は同じ場所に重なって開く
function init(player)
{
	foreach (nr in [38, 39, 40]) gui.open_dialog_tool(nr)
	return false
}

function work(player, pos, flags) { return null }
function exit(player) { return true }
