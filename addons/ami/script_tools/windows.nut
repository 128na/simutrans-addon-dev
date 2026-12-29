// ---- 名前で絞り込める窓を開く部分（script_tools/windows.nut。#1851）----
// 標準の pak128 のメニューには、架線などの way に重ねる物・停留所と駅の建物・標識と信号の窓が無い（docs/reference/script-api.md の 22 節）。
// 道具を選んだだけで開き、地図は押さない。init が false を返すので、ふつうの道具を選んでいれば変わらない。
// ただし本体は 1 クリックのスクリプトツールを 1 つの実体に読み込むので、直前がスクリプトツールだと、選択中の実体がこの道具に替わる。
// そのまま地図を押したときは work の文で知らせる
function init(player)
{
	foreach (nr in [38, 39, 40]) gui.open_dialog_tool(nr)
	return false
}

function work(player, pos, flags) { return "窓を開くための道具です。置くときは、置く道具を選び直してください" }
function exit(player) { return true }
