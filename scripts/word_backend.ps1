param(
    [Parameter(Mandatory = $true)][ValidateSet('docx-to-pdf', 'pdf-to-docx')][string]$Operation,
    [Parameter(Mandatory = $true)][string]$Source,
    [Parameter(Mandatory = $true)][string]$Output
)

$ErrorActionPreference = 'Stop'
$word = $null
$document = $null
$ownsApplication = $false
$confirm = $false
$readOnly = $true
$addToRecent = $false
$saveChanges = 0
$docxFormat = 16
try {
    $word = New-Object -ComObject Word.Application
    if ($word.Documents.Count -ne 0) { throw 'Word automation connected to an instance with open documents.' }
    $ownsApplication = $true
    $word.Visible = $false
    $word.DisplayAlerts = 0
    # Disable execution of macros from user-supplied documents.
    $word.AutomationSecurity = 3
    $document = $word.Documents.Open([ref]$Source, [ref]$confirm, [ref]$readOnly, [ref]$addToRecent)
    if ($Operation -eq 'docx-to-pdf') {
        $document.ExportAsFixedFormat($Output, 17)
    } else {
        $document.SaveAs2([ref]$Output, [ref]$docxFormat)
    }
} finally {
    if ($null -ne $document) {
        $document.Close([ref]$saveChanges)
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($document)
    }
    if ($null -ne $word) {
        if ($ownsApplication) { $word.Quit([ref]$saveChanges) }
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($word)
    }
}
