$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$project=Split-Path (Split-Path $root -Parent) -Parent
$target=Join-Path $project 'OUTPUT\Bao_cao_tuan_9.docx'
$userDoc=$null;$userApp=$null;$visible=$false;$selection=0;$zoom=100
try {
    try { $userDoc=[Runtime.InteropServices.Marshal]::BindToMoniker($target) } catch { $userDoc=$null }
    if ($userDoc) {
        if ($userDoc.FullName -ne $target) { throw 'Unexpected Word document' }
        if (-not $userDoc.Saved) { throw 'The report has unsaved user edits; refusing to discard them' }
        $userApp=$userDoc.Application;$visible=$userApp.Visible
        if ($visible) { $selection=$userApp.Selection.Start;$zoom=$userApp.ActiveWindow.View.Zoom.Percentage }
        $userDoc.Close($false)
        [Runtime.InteropServices.Marshal]::ReleaseComObject($userDoc) | Out-Null
        $userDoc=$null
    }
    & python (Join-Path $root 'publish.py')
    if ($LASTEXITCODE -ne 0) { throw 'Publication checks failed' }
} finally {
    if ($userApp) {
        if ($visible) {
            $reopened=$userApp.Documents.Open($target,$false,$false)
            $reopened.Activate()
            $position=[Math]::Min($selection,$reopened.Content.End-1)
            $userApp.Selection.SetRange($position,$position)
            $userApp.ActiveWindow.View.Zoom.Percentage=$zoom
        } elseif ($userApp.Documents.Count -eq 0) { $userApp.Quit() }
        [Runtime.InteropServices.Marshal]::ReleaseComObject($userApp) | Out-Null
    }
}
