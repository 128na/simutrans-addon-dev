<#
.SYNOPSIS
  iss の .ai を、Illustrator の COM 経由で iss_ai_layers.jsx に流し、レイヤーの木と絵を書き出す。

.DESCRIPTION
  画面のクリックやキー入力はしない。.ai は保存しない（jsx が DONOTSAVECHANGES で閉じる）。
  Illustrator は共有の道具なので、1 つずつ流し、終わってから次を流す。
  すでに開いている書類があれば（ほかの人の作業中）、閉じるまで待つ。

.PARAMETER SrcDir
  .ai のあるフォルダ（iss の src/ai）。
.PARAMETER OutRoot
  書き出し先の親フォルダ。<OutRoot>/<.ai の名前（拡張子なし）>/ に書く。
.PARAMETER Name
  対象の .ai の名前（拡張子なし）。省略すると SrcDir の全部。
.PARAMETER MaxPx
  PNG の長辺の上限（既定 4096）。
.PARAMETER NoPdf
  PDF を書かない（PNG だけ）。
.PARAMETER Force
  書き出し済み（tree.json に errors の欄がある）でも流し直す。
.PARAMETER WaitSec
  ほかの書類が開いているときの待ち時間の上限（秒）。

.EXAMPLE
  powershell -File tools/illustrator/export_iss_ai.ps1 -SrcDir <iss の src/ai> -OutRoot <参照資料のフォルダ> -Name util_round_about
#>
param(
  [Parameter(Mandatory = $true)][string]$SrcDir,
  [Parameter(Mandatory = $true)][string]$OutRoot,
  [string[]]$Name = @(),
  [int]$MaxPx = 4096,
  [switch]$NoPdf,
  [switch]$Force,
  [int]$WaitSec = 600
)

$ErrorActionPreference = "Stop"
$jsx = (Resolve-Path (Join-Path $PSScriptRoot "iss_ai_layers.jsx")).Path -replace "\\", "/"
$SrcDir = (Resolve-Path $SrcDir).Path
New-Item -ItemType Directory -Force $OutRoot | Out-Null
$OutRoot = (Resolve-Path $OutRoot).Path
$tmp = Join-Path ([IO.Path]::GetTempPath()) "iss_ai_entry"
New-Item -ItemType Directory -Force $tmp | Out-Null

$files = if ($Name.Count -gt 0) { $Name | ForEach-Object { Get-Item (Join-Path $SrcDir "$_.ai") } }
         else { Get-ChildItem $SrcDir -Filter *.ai | Sort-Object Name }

$app = New-Object -ComObject Illustrator.Application

foreach ($f in $files) {
  $stem = $f.BaseName
  $out = Join-Path $OutRoot $stem
  $tree = Join-Path $out "tree.json"
  if ((Test-Path $tree) -and -not $Force) {
    # 最後まで書けた（errors が空）ものだけ飛ばす。errors に中身があれば流し直す
    if (Select-String -Path $tree -Pattern '"errors":\s*\[\]' -Quiet) { Write-Host "skip $stem (done)"; continue }
  }
  # ほかの書類が開いていれば待つ
  $t0 = Get-Date
  while ($app.Documents.Count -gt 0) {
    if (((Get-Date) - $t0).TotalSeconds -gt $WaitSec) { throw "Illustrator に書類が開いたまま（$WaitSec 秒待った）" }
    Start-Sleep -Seconds 5
  }
  $entry = Join-Path $tmp "$stem.jsx"
  $aiPath = $f.FullName -replace "\\", "/"
  $outPath = $out -replace "\\", "/"
  $pdf = if ($NoPdf) { "false" } else { "true" }
  $body = @"
var ISS_AI = "$aiPath";
var ISS_OUT = "$outPath";
var ISS_MAXPX = $MaxPx;
var ISS_PDF = $pdf;
`$.evalFile(new File("$jsx"));
"@
  [IO.File]::WriteAllText($entry, $body, (New-Object Text.UTF8Encoding $true))
  $sw = [Diagnostics.Stopwatch]::StartNew()
  $null = $app.DoJavaScriptFile($entry)
  $sw.Stop()
  $n = (Get-ChildItem $out -Filter "layer_*.png" -ErrorAction SilentlyContinue | Measure-Object).Count
  Write-Host ("done {0}: {1:N0}s, layer png {2}" -f $stem, $sw.Elapsed.TotalSeconds, $n)
}
