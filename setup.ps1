# Forward arguments unchanged to the same installer used by setup.sh.
$installer = Join-Path $PSScriptRoot 'scripts/setup.py'
foreach ($candidate in 'py', 'python', 'python3') {
    $python = Get-Command $candidate -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($null -eq $python) { continue }
    $prefix = @()
    if ($candidate -eq 'py') { $prefix = @('-3') }
    & $python.Source @prefix -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>$null
    if ($LASTEXITCODE -eq 0) {
        & $python.Source @prefix $installer @args
        exit $LASTEXITCODE
    }
}
[Console]::Error.WriteLine('Astra setup requires Python 3.11 or newer to preserve your TOML settings.')
exit 1
