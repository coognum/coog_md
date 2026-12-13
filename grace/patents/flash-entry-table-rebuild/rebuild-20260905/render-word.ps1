$ErrorActionPreference = 'Stop'
$patentDoc = Get-ChildItem -LiteralPath $PSScriptRoot -Filter '*.docx' | Select-Object -First 1
$patentQa = Join-Path $PSScriptRoot 'qa'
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
