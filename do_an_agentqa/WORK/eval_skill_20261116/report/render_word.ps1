$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$path = Join-Path $root 'Bao_cao_tuan_9.docx'
$pdf = Join-Path $root 'Bao_cao_tuan_9.pdf'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$doc = $null
try {
    Write-Output 'Opening staged document in Word'
    $doc = $word.Documents.Open($path,$false,$false,$false)
    Write-Output 'Updating fields and pagination'
    $doc.Fields.Update() | Out-Null
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
    $doc.Repaginate()
    if ($doc.InlineShapes.Count -ne 56) { throw 'Expected 56 images' }
    if ($doc.Tables.Count -ne 20) { throw 'Expected 20 tables' }
    $pages=$doc.ComputeStatistics(2)
    $summary=@{pages=$pages;images=$doc.InlineShapes.Count;tables=$doc.Tables.Count;toc=$doc.TablesOfContents.Count;method='Microsoft Word SaveAs2 PDF'}
    $doc.Save()
    $summary | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $root 'word-render.json') -Encoding UTF8
    Write-Output 'Exporting PDF'
    $doc.SaveAs2($pdf,17)
    $summary | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $root 'word-render.json') -Encoding UTF8
    Write-Output "PASS: $pages pages; 56 images; 20 tables"
} finally {
    if ($doc) { $doc.Close($false) }
    $word.Quit()
    [Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
