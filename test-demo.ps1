# Complete Multi-Tenant SaaS Demo Test Script
# This script tests all endpoints in sequence

# Configuration
$baseUrl = "http://localhost:7071/api"
$global:tenantId = $null
$global:productIds = @()
$global:orderIds = @()

# Helper function to display results
function Show-Result {
    param(
        [string]$Title,
        [object]$Response
    )
    Write-Host "`n=== $Title ===" -ForegroundColor Cyan
    $Response | ConvertTo-Json -Depth 10 | Write-Host
}

# Helper function for error handling
function Invoke-SafeRequest {
    param(
        [string]$Uri,
        [string]$Method,
        [string]$Body = $null
    )
    
    try {
        if ($Body) {
            $response = Invoke-RestMethod -Uri $Uri -Method $Method -Body $Body -ContentType "application/json" -ErrorAction Stop
        } else {
            $response = Invoke-RestMethod -Uri $Uri -Method $Method -ErrorAction Stop
        }
        return @{
            Success = $true
            Data = $response
        }
    }
    catch {
        Write-Host "Error: $($_.Exception.Message)" -ForegroundColor Red
        return @{
            Success = $false
            Error = $_.Exception.Message
        }
    }
}

Write-Host "╔══════════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║   Multi-Tenant SaaS Application - Complete Test Suite   ║" -ForegroundColor Green
Write-Host "╚══════════════════════════════════════════════════════════╝" -ForegroundColor Green

# Test 1: Create First Tenant
Write-Host "`n[Test 1] Creating Tenant 1..." -ForegroundColor Yellow
$tenant1Body = @{
    name = "Acme Corporation"
    email = "admin@acme-demo.com"
    plan = "premium"
    metadata = @{
        industry = "Technology"
        employees = 500
    }
} | ConvertTo-Json

$result = Invoke-SafeRequest -Uri "$baseUrl/tenant" -Method "Post" -Body $tenant1Body
if ($result.Success) {
    $global:tenantId = $result.Data.data.id
    Show-Result "Tenant 1 Created" $result.Data
    Write-Host "✓ Tenant ID: $global:tenantId" -ForegroundColor Green
} else {
    Write-Host "✗ Failed to create tenant" -ForegroundColor Red
    exit
}

# Test 2: Create Second Tenant (to test isolation)
Write-Host "`n[Test 2] Creating Tenant 2 (for isolation testing)..." -ForegroundColor Yellow
$tenant2Body = @{
    name = "Beta Solutions"
    email = "admin@beta-demo.com"
    plan = "basic"
} | ConvertTo-Json

$result = Invoke-SafeRequest -Uri "$baseUrl/tenant" -Method "Post" -Body $tenant2Body
if ($result.Success) {
    $tenant2Id = $result.Data.data.id
    Show-Result "Tenant 2 Created" $result.Data
    Write-Host "✓ Tenant 2 ID: $tenant2Id" -ForegroundColor Green
}

# Test 3: Get Tenant Details
Write-Host "`n[Test 3] Retrieving Tenant 1 Details..." -ForegroundColor Yellow
$result = Invoke-SafeRequest -Uri "$baseUrl/tenant/$global:tenantId" -Method "Get"
if ($result.Success) {
    Show-Result "Tenant Details" $result.Data
    Write-Host "✓ Tenant retrieved successfully" -ForegroundColor Green
}

# Test 4: List All Tenants
Write-Host "`n[Test 4] Listing All Tenants..." -ForegroundColor Yellow
$result = Invoke-SafeRequest -Uri "$baseUrl/tenant" -Method "Get"
if ($result.Success) {
    Show-Result "All Tenants" $result.Data
    Write-Host "✓ Found $($result.Data.data.count) tenant(s)" -ForegroundColor Green
}

# Test 5: Create Multiple Products
Write-Host "`n[Test 5] Creating Products for Tenant 1..." -ForegroundColor Yellow
$products = @(
    @{ name = "Premium Widget"; description = "High-end widget with advanced features"; price = 149.99; stock = 50; category = "Electronics" },
    @{ name = "Standard Widget"; description = "Basic widget for everyday use"; price = 49.99; stock = 100; category = "Electronics" },
    @{ name = "Pro Gadget"; description = "Professional-grade gadget"; price = 299.99; stock = 25; category = "Professional" },
    @{ name = "Starter Kit"; description = "Everything you need to get started"; price = 79.99; stock = 75; category = "Bundles" }
)

foreach ($prod in $products) {
    $productBody = @{
        tenantId = $global:tenantId
        name = $prod.name
        description = $prod.description
        price = $prod.price
        stock = $prod.stock
        category = $prod.category
        tags = @("demo", "test", "featured")
    } | ConvertTo-Json
    
    $result = Invoke-SafeRequest -Uri "$baseUrl/product" -Method "Post" -Body $productBody
    if ($result.Success) {
        $global:productIds += $result.Data.data.id
        Write-Host "✓ Created: $($prod.name) [ID: $($result.Data.data.id)]" -ForegroundColor Green
    }
}

# Test 6: List All Products
Write-Host "`n[Test 6] Listing All Products for Tenant 1..." -ForegroundColor Yellow
$result = Invoke-SafeRequest -Uri "$baseUrl/product/$global:tenantId" -Method "Get"
if ($result.Success) {
    Show-Result "All Products" $result.Data
    Write-Host "✓ Found $($result.Data.data.count) product(s)" -ForegroundColor Green
}

# Test 7: Get Specific Product
Write-Host "`n[Test 7] Getting Specific Product Details..." -ForegroundColor Yellow
if ($global:productIds.Count -gt 0) {
    $result = Invoke-SafeRequest -Uri "$baseUrl/product/$global:tenantId/$($global:productIds[0])" -Method "Get"
    if ($result.Success) {
        Show-Result "Product Details" $result.Data
        Write-Host "✓ Product retrieved successfully" -ForegroundColor Green
    }
}

# Test 8: Update Product
Write-Host "`n[Test 8] Updating Product..." -ForegroundColor Yellow
if ($global:productIds.Count -gt 0) {
    $updateBody = @{
        id = $global:productIds[0]
        tenantId = $global:tenantId
        price = 139.99
        stock = 60
        description = "UPDATED: High-end widget with advanced features and new improvements"
    } | ConvertTo-Json
    
    $result = Invoke-SafeRequest -Uri "$baseUrl/product" -Method "Put" -Body $updateBody
    if ($result.Success) {
        Show-Result "Updated Product" $result.Data
        Write-Host "✓ Product updated successfully" -ForegroundColor Green
    }
}

# Test 9: Filter Products by Category
Write-Host "`n[Test 9] Filtering Products by Category..." -ForegroundColor Yellow
$result = Invoke-SafeRequest -Uri "$baseUrl/product/$global:tenantId`?category=Electronics" -Method "Get"
if ($result.Success) {
    Show-Result "Filtered Products (Electronics)" $result.Data
    Write-Host "✓ Found $($result.Data.data.count) product(s) in Electronics" -ForegroundColor Green
}

# Test 10: Create Multiple Orders
Write-Host "`n[Test 10] Creating Orders..." -ForegroundColor Yellow
$customers = @("alice@customer.com", "bob@customer.com", "charlie@customer.com")

for ($i = 0; $i -lt [Math]::Min($global:productIds.Count, 3); $i++) {
    $orderBody = @{
        tenantId = $global:tenantId
        productId = $global:productIds[$i]
        quantity = (Get-Random -Minimum 1 -Maximum 5)
        customerEmail = $customers[$i % $customers.Count]
    } | ConvertTo-Json
    
    $result = Invoke-SafeRequest -Uri "$baseUrl/order" -Method "Post" -Body $orderBody
    if ($result.Success) {
        $global:orderIds += $result.Data.data.id
        Write-Host "✓ Created Order: $($result.Data.data.orderNumber) for $($customers[$i % $customers.Count])" -ForegroundColor Green
        Write-Host "  Amount: `$$($result.Data.data.totalAmount)" -ForegroundColor Cyan
    }
}

# Test 11: List All Orders
Write-Host "`n[Test 11] Listing All Orders for Tenant 1..." -ForegroundColor Yellow
$result = Invoke-SafeRequest -Uri "$baseUrl/order/$global:tenantId" -Method "Get"
if ($result.Success) {
    Show-Result "All Orders" $result.Data
    Write-Host "✓ Found $($result.Data.data.count) order(s)" -ForegroundColor Green
    Write-Host "  Total Revenue: `$$($result.Data.data.summary.totalRevenue)" -ForegroundColor Cyan
}

# Test 12: Get Specific Order
Write-Host "`n[Test 12] Getting Specific Order Details..." -ForegroundColor Yellow
if ($global:orderIds.Count -gt 0) {
    $result = Invoke-SafeRequest -Uri "$baseUrl/order/$global:tenantId/$($global:orderIds[0])" -Method "Get"
    if ($result.Success) {
        Show-Result "Order Details" $result.Data
        Write-Host "✓ Order retrieved successfully" -ForegroundColor Green
    }
}

# Test 13: Update Order Status
Write-Host "`n[Test 13] Updating Order Status..." -ForegroundColor Yellow
if ($global:orderIds.Count -gt 0) {
    $statusBody = @{
        status = "completed"
    } | ConvertTo-Json
    
    $result = Invoke-SafeRequest -Uri "$baseUrl/order/$global:tenantId/$($global:orderIds[0])" -Method "Put" -Body $statusBody
    if ($result.Success) {
        Show-Result "Updated Order" $result.Data
        Write-Host "✓ Order status updated to: completed" -ForegroundColor Green
    }
}

# Test 14: Filter Orders by Status
Write-Host "`n[Test 14] Filtering Orders by Status..." -ForegroundColor Yellow
$result = Invoke-SafeRequest -Uri "$baseUrl/order/$global:tenantId`?status=completed" -Method "Get"
if ($result.Success) {
    Show-Result "Completed Orders" $result.Data
    Write-Host "✓ Found $($result.Data.data.count) completed order(s)" -ForegroundColor Green
}

# Test 15: Get Analytics
Write-Host "`n[Test 15] Fetching Tenant Analytics..." -ForegroundColor Yellow
$result = Invoke-SafeRequest -Uri "$baseUrl/analytics/$global:tenantId" -Method "Get"
if ($result.Success) {
    Show-Result "Analytics" $result.Data
    Write-Host "✓ Analytics Summary:" -ForegroundColor Green
    Write-Host "  - Total Orders: $($result.Data.data.orders.total)" -ForegroundColor Cyan
    Write-Host "  - Total Revenue: `$$($result.Data.data.orders.totalRevenue)" -ForegroundColor Cyan
    Write-Host "  - Total Products: $($result.Data.data.products.total)" -ForegroundColor Cyan
    Write-Host "  - Active Products: $($result.Data.data.products.active)" -ForegroundColor Cyan
}

# Test 16: Refresh Analytics
Write-Host "`n[Test 16] Refreshing Analytics..." -ForegroundColor Yellow
$result = Invoke-SafeRequest -Uri "$baseUrl/analytics/$global:tenantId/refresh" -Method "Post"
if ($result.Success) {
    Show-Result "Refreshed Analytics" $result.Data
    Write-Host "✓ Analytics refreshed successfully" -ForegroundColor Green
}

# Test 17: Test Multi-Tenancy Isolation
Write-Host "`n[Test 17] Testing Multi-Tenancy Isolation..." -ForegroundColor Yellow
Write-Host "Attempting to access Tenant 1's products using Tenant 2's ID..." -ForegroundColor Gray
if ($global:productIds.Count -gt 0) {
    $result = Invoke-SafeRequest -Uri "$baseUrl/product/$tenant2Id/$($global:productIds[0])" -Method "Get"
    if (-not $result.Success -or $result.Data.success -eq $false) {
        Write-Host "✓ Multi-tenancy isolation working correctly - access denied" -ForegroundColor Green
    } else {
        Write-Host "✗ WARNING: Multi-tenancy isolation may be compromised!" -ForegroundColor Red
    }
}

# Test 18: Test Stock Depletion
Write-Host "`n[Test 18] Testing Stock Management..." -ForegroundColor Yellow
if ($global:productIds.Count -gt 0) {
    # Get current stock
    $result = Invoke-SafeRequest -Uri "$baseUrl/product/$global:tenantId/$($global:productIds[0])" -Method "Get"
    if ($result.Success) {
        $currentStock = $result.Data.data.stock
        Write-Host "Current stock: $currentStock" -ForegroundColor Cyan
        
        # Try to order more than available
        $orderBody = @{
            tenantId = $global:tenantId
            productId = $global:productIds[0]
            quantity = $currentStock + 10
            customerEmail = "test@customer.com"
        } | ConvertTo-Json
        
        $result = Invoke-SafeRequest -Uri "$baseUrl/order" -Method "Post" -Body $orderBody
        if (-not $result.Success) {
            Write-Host "✓ Stock validation working - order rejected for insufficient stock" -ForegroundColor Green
        }
    }
}

# Test 19: Delete Product
Write-Host "`n[Test 19] Deleting a Product..." -ForegroundColor Yellow
if ($global:productIds.Count -gt 3) {
    $productToDelete = $global:productIds[3]
    $result = Invoke-SafeRequest -Uri "$baseUrl/product/$global:tenantId/$productToDelete" -Method "Delete"
    if ($result.Success) {
        Show-Result "Deleted Product" $result.Data
        Write-Host "✓ Product deleted successfully" -ForegroundColor Green
    }
}

# Test 20: Test Error Handling
Write-Host "`n[Test 20] Testing Error Handling..." -ForegroundColor Yellow
Write-Host "Testing invalid tenant ID..." -ForegroundColor Gray
$result = Invoke-SafeRequest -Uri "$baseUrl/tenant/invalid-id-12345" -Method "Get"
if (-not $result.Success -or $result.Data.success -eq $false) {
    Write-Host "✓ Error handling working correctly" -ForegroundColor Green
}

# Summary
Write-Host "`n╔══════════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║                     Test Summary                         ║" -ForegroundColor Green
Write-Host "╚══════════════════════════════════════════════════════════╝" -ForegroundColor Green

Write-Host "`nTest Results:" -ForegroundColor Cyan
Write-Host "  Tenant ID: $global:tenantId" -ForegroundColor White
Write-Host "  Products Created: $($global:productIds.Count)" -ForegroundColor White
Write-Host "  Orders Created: $($global:orderIds.Count)" -ForegroundColor White

Write-Host "`nAll tests completed!" -ForegroundColor Green
Write-Host "Check the console output above for detailed results." -ForegroundColor Yellow

# Optional: Export test data
$testData = @{
    tenantId = $global:tenantId
    productIds = $global:productIds
    orderIds = $global:orderIds
    timestamp = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
} | ConvertTo-Json

$testData | Out-File -FilePath "test-results.json" -Encoding UTF8
Write-Host "`nTest data saved to: test-results.json" -ForegroundColor Cyan
