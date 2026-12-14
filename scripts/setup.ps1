$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
$target = Join-Path $project '.env'
if (Test-Path -LiteralPath $target) {
    Write-Host 'Da co .env. Giu nguyen cau hinh.'
    exit 0
}
$rng = [Security.Cryptography.RandomNumberGenerator]::Create()
function New-Password {
    $buf = New-Object byte[] 24
    $rng.GetBytes($buf)
    [Convert]::ToBase64String($buf)
}
try {
    @(
        'POSTGRES_USER=odoo'
        ('POSTGRES_PASSWORD=' + (New-Password))
        ('PARKING_ADMIN_PASSWORD=' + (New-Password))
        'PARKING_SEED_DEMO=0'
        ('PARKING_DEMO_PASSWORD=' + (New-Password))
        'PARKING_PORT=8069'
    ) | Set-Content -LiteralPath $target -Encoding ascii
} finally {
    $rng.Dispose()
}
Write-Host 'Da tao .env cuc bo.'
