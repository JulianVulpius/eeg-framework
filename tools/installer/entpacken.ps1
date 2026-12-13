param(
    [Parameter(Mandatory = $true)][string]$Archive,
    [Parameter(Mandatory = $true)][string]$Target,
    [switch]$WithoutLabRecorder
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$root = [System.IO.Path]::GetFullPath($Target).TrimEnd('\') + '\'
$zip = [System.IO.Compression.ZipFile]::OpenRead($Archive)
try {
    foreach ($entry in $zip.Entries) {
        $name = $entry.FullName.Replace('\', '/')
        if ($WithoutLabRecorder -and $name.StartsWith('tools/LabRecorder/', [StringComparison]::OrdinalIgnoreCase)) { continue }
        $path = [System.IO.Path]::GetFullPath([System.IO.Path]::Combine($root, $name))
        if (-not $path.StartsWith($root, [StringComparison]::OrdinalIgnoreCase)) { throw "Unsafe entry: $name" }
        if ($name.EndsWith('/')) {
            [System.IO.Directory]::CreateDirectory($path) | Out-Null
            continue
        }
        [System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($path)) | Out-Null
        [System.IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $path, $true)
    }
}
finally {
    $zip.Dispose()
}
exit 0
