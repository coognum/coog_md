$ErrorActionPreference = 'Stop'
$patentDoc = Get-Item -LiteralPath (Join-Path $PSScriptRoot '一种多产品Flash配置镜像生成与逐级校验加载方法及系统_20260905133941.docx')
$patentQa = Join-Path $PSScriptRoot 'qa-v2'
New-Item -ItemType Directory -Force -Path $patentQa | Out-Null
$patentPdf = Join-Path $patentQa 'review.pdf'
$patentWord = New-Object -ComObject Word.Application
$patentWord.Visible = $false
$patentWord.DisplayAlerts = 0
try {
    $patentOpen = $patentWord.Documents.Open($patentDoc.FullName, $false, $true)
    $patentOpen.Repaginate()
    $patentPages = $patentOpen.ComputeStatistics(2)
    $patentOpen.ExportAsFixedFormat($patentPdf, 17)
    Write-Output "WORD_PAGES=$patentPages"
    $patentOpen.Close(0)
} finally {
    $patentWord.Quit()
    [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($patentWord)
}
& pdftoppm -scale-to 1600 -png $patentPdf (Join-Path $patentQa 'page')
