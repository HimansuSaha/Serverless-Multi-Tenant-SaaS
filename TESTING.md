# Testing Guide for Multi-Tenant SaaS Demo

This guide provides step-by-step instructions for testing all API endpoints.

## Prerequisites
- Azure Functions running locally or deployed to Azure
- PowerShell or curl for making HTTP requests
- Postman (optional, but recommended)

## Base URL
- Local: `http://localhost:7071/api`
- Azure: `https://your-function-app.azurewebsites.net/api`

## Testing Workflow

### 1. Register a Tenant

**Endpoint:** `POST /api/tenant`

```powershell
# PowerShell
$body = @{
    name = "Acme Corporation"
    email = "admin@acme-demo.com"
    plan = "premium"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:7071/api/tenant" -Method Post -Body $body -ContentType "application/json"
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Tenant 'Acme Corporation' registered successfully",
  "data": {
    "id": "generated-tenant-id",
    "tenantId": "generated-tenant-id",
    "name": "Acme Corporation",
    "email": "admin@acme-demo.com",
    "plan": "premium",
    "status": "active",
    "createdAt": "2025-12-01T10:30:00.000Z"
  }
}
```

**Note:** Save the `tenantId` for subsequent requests.

---

### 2. Get Tenant Details

**Endpoint:** `GET /api/tenant/{tenantId}`

```powershell
# Replace {tenantId} with your actual tenant ID
$tenantId = "your-tenant-id-here"

Invoke-RestMethod -Uri "http://localhost:7071/api/tenant/$tenantId" -Method Get
```

---

### 3. Create a Product

**Endpoint:** `POST /api/product`

```powershell
$tenantId = "your-tenant-id-here"

$body = @{
    tenantId = $tenantId
    name = "Premium Widget"
    description = "High-quality widget for professional use"
    price = 99.99
    stock = 100
    category = "Electronics"
    tags = @("widget", "premium", "bestseller")
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:7071/api/product" -Method Post -Body $body -ContentType "application/json"
```

**Note:** Save the `productId` from the response.

---

### 4. List All Products for a Tenant

**Endpoint:** `GET /api/product/{tenantId}`

```powershell
$tenantId = "your-tenant-id-here"

Invoke-RestMethod -Uri "http://localhost:7071/api/product/$tenantId" -Method Get
```

**With Filters:**
```powershell
# Filter by category
Invoke-RestMethod -Uri "http://localhost:7071/api/product/$tenantId?category=Electronics" -Method Get

# Filter by active status
Invoke-RestMethod -Uri "http://localhost:7071/api/product/$tenantId?active=true" -Method Get

# Filter by price range
Invoke-RestMethod -Uri "http://localhost:7071/api/product/$tenantId?minPrice=50&maxPrice=150" -Method Get
```

---

### 5. Update a Product

**Endpoint:** `PUT /api/product`

```powershell
$tenantId = "your-tenant-id-here"
$productId = "your-product-id-here"

$body = @{
    id = $productId
    tenantId = $tenantId
    price = 89.99
    stock = 150
    description = "Updated description with new features"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:7071/api/product" -Method Put -Body $body -ContentType "application/json"
```

---

### 6. Create an Order

**Endpoint:** `POST /api/order`

```powershell
$tenantId = "your-tenant-id-here"
$productId = "your-product-id-here"

$body = @{
    tenantId = $tenantId
    productId = $productId
    quantity = 5
    customerEmail = "customer@example.com"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:7071/api/order" -Method Post -Body $body -ContentType "application/json"
```

**Note:** Save the `orderId` from the response.

---

### 7. Get Order Details

**Endpoint:** `GET /api/order/{tenantId}/{orderId}`

```powershell
$tenantId = "your-tenant-id-here"
$orderId = "your-order-id-here"

Invoke-RestMethod -Uri "http://localhost:7071/api/order/$tenantId/$orderId" -Method Get
```

---

### 8. List All Orders for a Tenant

**Endpoint:** `GET /api/order/{tenantId}`

```powershell
$tenantId = "your-tenant-id-here"

Invoke-RestMethod -Uri "http://localhost:7071/api/order/$tenantId" -Method Get
```

**With Filters:**
```powershell
# Filter by status
Invoke-RestMethod -Uri "http://localhost:7071/api/order/$tenantId?status=completed" -Method Get

# Filter by customer email
Invoke-RestMethod -Uri "http://localhost:7071/api/order/$tenantId?customerEmail=customer@example.com" -Method Get
```

---

### 9. Update Order Status

**Endpoint:** `PUT /api/order/{tenantId}/{orderId}`

```powershell
$tenantId = "your-tenant-id-here"
$orderId = "your-order-id-here"

$body = @{
    status = "completed"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:7071/api/order/$tenantId/$orderId" -Method Put -Body $body -ContentType "application/json"
```

---

### 10. Get Tenant Analytics

**Endpoint:** `GET /api/analytics/{tenantId}`

```powershell
$tenantId = "your-tenant-id-here"

Invoke-RestMethod -Uri "http://localhost:7071/api/analytics/$tenantId" -Method Get
```

---

### 11. Refresh Analytics

**Endpoint:** `POST /api/analytics/{tenantId}/refresh`

```powershell
$tenantId = "your-tenant-id-here"

Invoke-RestMethod -Uri "http://localhost:7071/api/analytics/$tenantId/refresh" -Method Post
```

---

### 12. Delete a Product

**Endpoint:** `DELETE /api/product/{tenantId}/{productId}`

```powershell
$tenantId = "your-tenant-id-here"
$productId = "your-product-id-here"

Invoke-RestMethod -Uri "http://localhost:7071/api/product/$tenantId/$productId" -Method Delete
```

---

## Complete Test Scenario Script

Here's a complete PowerShell script that tests the entire workflow:

```powershell
# Complete Multi-Tenant SaaS Demo Test Script

$baseUrl = "http://localhost:7071/api"

Write-Host "=== Testing Multi-Tenant SaaS Application ===" -ForegroundColor Cyan

# 1. Create Tenant
Write-Host "`n1. Creating tenant..." -ForegroundColor Yellow
$tenantBody = @{
    name = "Demo Tech Company"
    email = "demo@techcompany.com"
    plan = "premium"
} | ConvertTo-Json

$tenant = Invoke-RestMethod -Uri "$baseUrl/tenant" -Method Post -Body $tenantBody -ContentType "application/json"
$tenantId = $tenant.data.id
Write-Host "Created tenant with ID: $tenantId" -ForegroundColor Green

# 2. Create Products
Write-Host "`n2. Creating products..." -ForegroundColor Yellow
$products = @(
    @{ name = "Product A"; price = 49.99; stock = 50 },
    @{ name = "Product B"; price = 99.99; stock = 30 },
    @{ name = "Product C"; price = 149.99; stock = 20 }
)

$productIds = @()
foreach ($prod in $products) {
    $productBody = @{
        tenantId = $tenantId
        name = $prod.name
        description = "Description for $($prod.name)"
        price = $prod.price
        stock = $prod.stock
    } | ConvertTo-Json
    
    $product = Invoke-RestMethod -Uri "$baseUrl/product" -Method Post -Body $productBody -ContentType "application/json"
    $productIds += $product.data.id
    Write-Host "Created product: $($prod.name)" -ForegroundColor Green
}

# 3. List Products
Write-Host "`n3. Listing all products..." -ForegroundColor Yellow
$allProducts = Invoke-RestMethod -Uri "$baseUrl/product/$tenantId" -Method Get
Write-Host "Found $($allProducts.data.count) products" -ForegroundColor Green

# 4. Create Orders
Write-Host "`n4. Creating orders..." -ForegroundColor Yellow
foreach ($productId in $productIds) {
    $orderBody = @{
        tenantId = $tenantId
        productId = $productId
        quantity = 3
        customerEmail = "customer@example.com"
    } | ConvertTo-Json
    
    $order = Invoke-RestMethod -Uri "$baseUrl/order" -Method Post -Body $orderBody -ContentType "application/json"
    Write-Host "Created order: $($order.data.orderNumber)" -ForegroundColor Green
}

# 5. List Orders
Write-Host "`n5. Listing all orders..." -ForegroundColor Yellow
$allOrders = Invoke-RestMethod -Uri "$baseUrl/order/$tenantId" -Method Get
Write-Host "Found $($allOrders.data.count) orders" -ForegroundColor Green
Write-Host "Total Revenue: `$$($allOrders.data.summary.totalRevenue)" -ForegroundColor Green

# 6. Get Analytics
Write-Host "`n6. Fetching analytics..." -ForegroundColor Yellow
$analytics = Invoke-RestMethod -Uri "$baseUrl/analytics/$tenantId" -Method Get
Write-Host "Total Orders: $($analytics.data.orders.total)" -ForegroundColor Green
Write-Host "Total Revenue: `$$($analytics.data.orders.totalRevenue)" -ForegroundColor Green
Write-Host "Total Products: $($analytics.data.products.total)" -ForegroundColor Green

Write-Host "`n=== Test Complete ===" -ForegroundColor Cyan
```

Save this as `test-demo.ps1` and run it with:
```powershell
.\test-demo.ps1
```

---

## Testing with cURL (Linux/Mac)

If you're on Linux or Mac, here are equivalent curl commands:

```bash
# Create Tenant
curl -X POST http://localhost:7071/api/tenant \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Acme Corporation",
    "email": "admin@acme-demo.com",
    "plan": "premium"
  }'

# Create Product
curl -X POST http://localhost:7071/api/product \
  -H "Content-Type: application/json" \
  -d '{
    "tenantId": "your-tenant-id",
    "name": "Premium Widget",
    "description": "High-quality widget",
    "price": 99.99,
    "stock": 100
  }'

# Create Order
curl -X POST http://localhost:7071/api/order \
  -H "Content-Type: application/json" \
  -d '{
    "tenantId": "your-tenant-id",
    "productId": "your-product-id",
    "quantity": 5,
    "customerEmail": "customer@example.com"
  }'

# Get Analytics
curl -X GET http://localhost:7071/api/analytics/your-tenant-id
```

---

## Expected Behaviors

### Multi-Tenancy Isolation
- Tenant A cannot access Tenant B's products or orders
- All queries are scoped by `tenantId`
- Partition keys ensure data isolation

### Stock Management
- Creating an order reduces product stock automatically
- Orders fail if insufficient stock is available

### Analytics
- Analytics are updated when orders are created
- Can be manually refreshed via POST endpoint

---

## Troubleshooting

### Common Issues

**Issue:** "Cosmos DB credentials not configured"
- **Solution:** Update `local.settings.json` with your Cosmos DB connection details

**Issue:** "Tenant not found"
- **Solution:** Verify the tenant ID is correct and the tenant exists

**Issue:** "Insufficient stock"
- **Solution:** Check product stock levels and reduce order quantity

**Issue:** Import errors (azure.functions, azure.cosmos)
- **Solution:** Run `pip install -r requirements.txt` to install dependencies

---

## Additional Test Cases

### Test Multi-Tenancy Isolation
Create two tenants and verify that:
1. Tenant A cannot see Tenant B's products
2. Queries with wrong tenant ID return empty results
3. Cross-tenant operations fail with "not found" errors

### Test Concurrent Orders
Create multiple orders simultaneously to test:
1. Stock is correctly decremented
2. No race conditions occur
3. Analytics are properly updated

### Test Edge Cases
- Create order with quantity = 0 (should fail)
- Create product with negative price (should fail)
- Create tenant with invalid email (should fail)
- Update non-existent product (should fail)

---

## Performance Testing

Use tools like Apache JMeter or Azure Load Testing to simulate:
- Multiple concurrent tenants
- High order volume
- Burst traffic patterns

Monitor:
- Azure Functions execution time
- Cosmos DB Request Units (RU) consumption
- Function scaling behavior
