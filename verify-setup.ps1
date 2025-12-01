# Setup Verification Script
# This script checks if your environment is properly configured

Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║     Multi-Tenant SaaS - Environment Verification           ║" -ForegroundColor Green
Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor Green

$allChecks = @()

# Check 1: Python Installation
Write-Host "`n[1/8] Checking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    if ($pythonVersion -match "Python 3\.[8-9]|Python 3\.1[0-9]") {
        Write-Host "✓ Python installed: $pythonVersion" -ForegroundColor Green
        $allChecks += $true
    } else {
        Write-Host "✗ Python 3.8+ required. Found: $pythonVersion" -ForegroundColor Red
        $allChecks += $false
    }
} catch {
    Write-Host "✗ Python not found. Please install Python 3.8+" -ForegroundColor Red
    $allChecks += $false
}

# Check 2: Azure Functions Core Tools
Write-Host "`n[2/8] Checking Azure Functions Core Tools..." -ForegroundColor Yellow
try {
    $funcVersion = func --version 2>&1
    if ($funcVersion) {
        Write-Host "✓ Azure Functions Core Tools installed: v$funcVersion" -ForegroundColor Green
        $allChecks += $true
    } else {
        Write-Host "✗ Azure Functions Core Tools not found" -ForegroundColor Red
        $allChecks += $false
    }
} catch {
    Write-Host "✗ Azure Functions Core Tools not installed" -ForegroundColor Red
    Write-Host "  Install from: https://go.microsoft.com/fwlink/?linkid=2174087" -ForegroundColor Gray
    $allChecks += $false
}

# Check 3: Azure CLI
Write-Host "`n[3/8] Checking Azure CLI..." -ForegroundColor Yellow
try {
    $azVersion = az --version 2>&1 | Select-String "azure-cli"
    if ($azVersion) {
        Write-Host "✓ Azure CLI installed: $($azVersion -replace '.*azure-cli\s+', '')" -ForegroundColor Green
        $allChecks += $true
    } else {
        Write-Host "⚠ Azure CLI not found (optional for local dev)" -ForegroundColor Yellow
        $allChecks += $true
    }
} catch {
    Write-Host "⚠ Azure CLI not installed (optional for local development)" -ForegroundColor Yellow
    $allChecks += $true
}

# Check 4: Project Files
Write-Host "`n[4/8] Checking project files..." -ForegroundColor Yellow
$requiredFiles = @(
    "requirements.txt",
    "host.json",
    "local.settings.json",
    "shared\cosmos_client.py",
    "shared\models.py",
    "shared\utils.py"
)

$missingFiles = @()
foreach ($file in $requiredFiles) {
    if (-not (Test-Path $file)) {
        $missingFiles += $file
    }
}

if ($missingFiles.Count -eq 0) {
    Write-Host "✓ All required project files present" -ForegroundColor Green
    $allChecks += $true
} else {
    Write-Host "✗ Missing files:" -ForegroundColor Red
    $missingFiles | ForEach-Object { Write-Host "  - $_" -ForegroundColor Red }
    $allChecks += $false
}

# Check 5: Python Dependencies
Write-Host "`n[5/8] Checking Python dependencies..." -ForegroundColor Yellow
try {
    $pipList = pip list 2>&1
    $requiredPackages = @("azure-functions", "azure-cosmos")
    $missingPackages = @()
    
    foreach ($package in $requiredPackages) {
        if ($pipList -notmatch $package) {
            $missingPackages += $package
        }
    }
    
    if ($missingPackages.Count -eq 0) {
        Write-Host "✓ All Python dependencies installed" -ForegroundColor Green
        $allChecks += $true
    } else {
        Write-Host "✗ Missing packages:" -ForegroundColor Red
        $missingPackages | ForEach-Object { Write-Host "  - $_" -ForegroundColor Red }
        Write-Host "  Run: pip install -r requirements.txt" -ForegroundColor Yellow
        $allChecks += $false
    }
} catch {
    Write-Host "✗ Unable to check Python packages" -ForegroundColor Red
    $allChecks += $false
}

# Check 6: Configuration File
Write-Host "`n[6/8] Checking configuration..." -ForegroundColor Yellow
try {
    if (Test-Path "local.settings.json") {
        $config = Get-Content "local.settings.json" | ConvertFrom-Json
        $endpoint = $config.Values.COSMOS_DB_ENDPOINT
        $key = $config.Values.COSMOS_DB_KEY
        
        if ($endpoint -match "your-cosmosdb-account" -or $key -match "your-cosmosdb-primary-key") {
            Write-Host "⚠ Configuration needs to be updated" -ForegroundColor Yellow
            Write-Host "  Please update COSMOS_DB_ENDPOINT and COSMOS_DB_KEY in local.settings.json" -ForegroundColor Gray
            $allChecks += $false
        } else {
            Write-Host "✓ Configuration file looks good" -ForegroundColor Green
            $allChecks += $true
        }
    } else {
        Write-Host "✗ local.settings.json not found" -ForegroundColor Red
        $allChecks += $false
    }
} catch {
    Write-Host "✗ Error reading configuration file" -ForegroundColor Red
    $allChecks += $false
}

# Check 7: Function Directories
Write-Host "`n[7/8] Checking Azure Functions..." -ForegroundColor Yellow
$functionDirs = @("TenantFunction", "ProductFunction", "OrderFunction", "AnalyticsFunction")
$missingFunctions = @()

foreach ($dir in $functionDirs) {
    if (-not (Test-Path $dir)) {
        $missingFunctions += $dir
    }
}

if ($missingFunctions.Count -eq 0) {
    Write-Host "✓ All Azure Functions present" -ForegroundColor Green
    $allChecks += $true
} else {
    Write-Host "✗ Missing functions:" -ForegroundColor Red
    $missingFunctions | ForEach-Object { Write-Host "  - $_" -ForegroundColor Red }
    $allChecks += $false
}

# Check 8: Network Connectivity
Write-Host "`n[8/8] Checking network connectivity..." -ForegroundColor Yellow
try {
    $response = Test-NetConnection -ComputerName "documents.azure.com" -Port 443 -WarningAction SilentlyContinue
    if ($response.TcpTestSucceeded) {
        Write-Host "✓ Network connectivity to Azure OK" -ForegroundColor Green
        $allChecks += $true
    } else {
        Write-Host "⚠ Cannot reach Azure services (check firewall)" -ForegroundColor Yellow
        $allChecks += $false
    }
} catch {
    Write-Host "⚠ Unable to test network connectivity" -ForegroundColor Yellow
    $allChecks += $true
}

# Summary
Write-Host "`n╔════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║                    Verification Summary                    ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan

$passedChecks = ($allChecks | Where-Object { $_ -eq $true }).Count
$totalChecks = $allChecks.Count
$percentage = [math]::Round(($passedChecks / $totalChecks) * 100)

Write-Host "`nPassed: $passedChecks / $totalChecks checks ($percentage%)" -ForegroundColor $(if ($percentage -eq 100) { "Green" } elseif ($percentage -ge 75) { "Yellow" } else { "Red" })

if ($percentage -eq 100) {
    Write-Host "`n✓ Your environment is ready! 🎉" -ForegroundColor Green
    Write-Host "`nNext steps:" -ForegroundColor Cyan
    Write-Host "  1. Run: func start" -ForegroundColor White
    Write-Host "  2. Run: .\test-demo.ps1" -ForegroundColor White
    Write-Host "  3. Read: README.md for detailed information" -ForegroundColor White
} elseif ($percentage -ge 75) {
    Write-Host "`n⚠ Your environment is mostly ready" -ForegroundColor Yellow
    Write-Host "  Fix the issues marked with ✗ above" -ForegroundColor Yellow
} else {
    Write-Host "`n✗ Your environment needs setup" -ForegroundColor Red
    Write-Host "  Please follow the QUICKSTART.md guide" -ForegroundColor Red
}

Write-Host "`n" -NoNewline

# Additional helpful information
Write-Host "═══════════════════════════════════════════════════════════" -ForegroundColor Gray
Write-Host "Quick Fix Commands:" -ForegroundColor Cyan
Write-Host "  Install Python packages:  pip install -r requirements.txt" -ForegroundColor White
Write-Host "  Start application:        func start" -ForegroundColor White
Write-Host "  Run tests:                .\test-demo.ps1" -ForegroundColor White
Write-Host "═══════════════════════════════════════════════════════════" -ForegroundColor Gray

# Save results to file
$results = @{
    timestamp = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    passed = $passedChecks
    total = $totalChecks
    percentage = $percentage
} | ConvertTo-Json

$results | Out-File -FilePath "verification-results.json" -Encoding UTF8
Write-Host "`nResults saved to: verification-results.json" -ForegroundColor Gray
