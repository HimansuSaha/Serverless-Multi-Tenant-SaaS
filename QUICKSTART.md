# Quick Start Guide

Get your Multi-Tenant SaaS application running in 10 minutes!

## Prerequisites Check

Before you begin, ensure you have:
- [ ] Windows 10/11 with PowerShell
- [ ] Python 3.8 or higher installed
- [ ] Azure account (free tier is sufficient)
- [ ] Internet connection

## Step 1: Install Required Tools (5 minutes)

### Install Python (if not already installed)
1. Download Python from https://www.python.org/downloads/
2. Run installer and check "Add Python to PATH"
3. Verify installation:
```powershell
python --version
```

### Install Azure Functions Core Tools
```powershell
# Using npm (if you have Node.js)
npm install -g azure-functions-core-tools@4

# OR using Chocolatey
choco install azure-functions-core-tools

# OR using direct installer
# Download from: https://go.microsoft.com/fwlink/?linkid=2174087
```

Verify installation:
```powershell
func --version
```

### Install Azure CLI
```powershell
# Using MSI installer
# Download from: https://aka.ms/installazurecliwindows

# Verify installation
az --version
```

## Step 2: Set Up Azure Cosmos DB (3 minutes)

### Option A: Use Azure Portal (Recommended for beginners)

1. **Login to Azure Portal:** https://portal.azure.com
2. **Create Cosmos DB:**
   - Click "Create a resource"
   - Search for "Azure Cosmos DB"
   - Select "Azure Cosmos DB for NoSQL"
   - Click "Create"

3. **Configure Cosmos DB:**
   - Resource Group: Create new → `MultiTenantSaaS-RG`
   - Account Name: `multitenantdb-[your-initials]` (must be globally unique)
   - Location: Choose nearest region (e.g., `East US`)
   - Capacity mode: `Provisioned throughput`
   - Apply Free Tier: `Yes` (if available)
   - Click "Review + create" → "Create"

4. **Wait for deployment** (2-3 minutes)

5. **Create Database and Containers:**
   - Go to your Cosmos DB account
   - Click "Data Explorer"
   - Click "New Database"
     - Database id: `MultiTenantSaaS`
     - Click "OK"
   
   - Create containers (repeat for each):
     - Click "New Container"
     - Database: `Use existing` → `MultiTenantSaaS`
     - Container id: `Tenants`
     - Partition key: `/tenantId`
     - Throughput: `400` (Manual)
     - Click "OK"
   
   - Repeat for: `Products`, `Orders`, `Analytics`

6. **Get Connection Details:**
   - In Cosmos DB account, go to "Keys"
   - Copy:
     - URI (endpoint)
     - PRIMARY KEY

### Option B: Use Azure CLI (Faster for experienced users)

```powershell
# Login
az login

# Set variables
$resourceGroup = "MultiTenantSaaS-RG"
$location = "eastus"
$accountName = "multitenantdb-demo"

# Create resource group
az group create --name $resourceGroup --location $location

# Create Cosmos DB account
az cosmosdb create `
  --name $accountName `
  --resource-group $resourceGroup `
  --default-consistency-level Session

# Create database
az cosmosdb sql database create `
  --account-name $accountName `
  --resource-group $resourceGroup `
  --name MultiTenantSaaS

# Create containers
$containers = @("Tenants", "Products", "Orders", "Analytics")
foreach ($container in $containers) {
    az cosmosdb sql container create `
      --account-name $accountName `
      --resource-group $resourceGroup `
      --database-name MultiTenantSaaS `
      --name $container `
      --partition-key-path "/tenantId" `
      --throughput 400
}

# Get connection details
$endpoint = az cosmosdb show --name $accountName --resource-group $resourceGroup --query documentEndpoint -o tsv
$key = az cosmosdb keys list --name $accountName --resource-group $resourceGroup --query primaryMasterKey -o tsv

Write-Host "Endpoint: $endpoint"
Write-Host "Key: $key"
```

## Step 3: Configure the Application (1 minute)

1. **Navigate to project folder:**
```powershell
cd "c:\Users\v-hsaha\OneDrive - Microsoft\Desktop\Makeathon19\Self Dev\New folder"
```

2. **Edit `local.settings.json`:**

Open the file and replace the placeholder values:

```json
{
  "IsEncrypted": false,
  "Values": {
    "AzureWebJobsStorage": "UseDevelopmentStorage=true",
    "FUNCTIONS_WORKER_RUNTIME": "python",
    "COSMOS_DB_ENDPOINT": "https://your-account.documents.azure.com:443/",
    "COSMOS_DB_KEY": "your-primary-key-here",
    "COSMOS_DB_DATABASE": "MultiTenantSaaS"
  }
}
```

Replace:
- `https://your-account.documents.azure.com:443/` with your Cosmos DB URI
- `your-primary-key-here` with your PRIMARY KEY

## Step 4: Install Python Dependencies (1 minute)

```powershell
# Install required packages
pip install -r requirements.txt
```

## Step 5: Run the Application Locally (30 seconds)

```powershell
# Start Azure Functions
func start
```

You should see output like:
```
Functions:
    AnalyticsFunction: [GET,POST] http://localhost:7071/api/analytics/{tenantId}
    OrderFunction: [GET,POST,PUT] http://localhost:7071/api/order/{tenantId?}/{orderId?}
    ProductFunction: [GET,POST,PUT,DELETE] http://localhost:7071/api/product/{tenantId?}/{productId?}
    TenantFunction: [GET,POST] http://localhost:7071/api/tenant/{tenantId?}
```

✅ **Your application is now running!**

## Step 6: Test the Application (2 minutes)

### Quick Test

Open a new PowerShell window and run:

```powershell
# Create a tenant
$body = @{
    name = "Test Company"
    email = "test@example.com"
    plan = "premium"
} | ConvertTo-Json

$response = Invoke-RestMethod -Uri "http://localhost:7071/api/tenant" -Method Post -Body $body -ContentType "application/json"
$response | ConvertTo-Json
```

You should see a success response with your tenant details!

### Run Complete Test Suite

In a new PowerShell window:

```powershell
# Run the comprehensive test script
.\test-demo.ps1
```

This will:
- Create tenants
- Add products
- Process orders
- Generate analytics
- Test multi-tenancy isolation

## What's Next?

### Explore the API
- Open `TESTING.md` for detailed API examples
- Try creating products and orders
- View analytics for your tenants

### Deploy to Azure
- Follow `DEPLOYMENT.md` to deploy to Azure
- Access your functions from anywhere

### Learn the Architecture
- Read `ARCHITECTURE.md` to understand the design
- Learn about multi-tenancy patterns
- Explore scalability concepts

## Troubleshooting

### Issue: "func is not recognized"
**Solution:** Azure Functions Core Tools not installed or not in PATH
- Reinstall Azure Functions Core Tools
- Restart PowerShell

### Issue: "Import azure.functions could not be resolved"
**Solution:** Python dependencies not installed
```powershell
pip install -r requirements.txt
```

### Issue: "Cosmos DB credentials not configured"
**Solution:** Check `local.settings.json`
- Verify COSMOS_DB_ENDPOINT is correct
- Verify COSMOS_DB_KEY is correct
- Ensure no extra spaces or quotes

### Issue: "Failed to initialize Cosmos DB client"
**Solution:** Network or authentication issue
- Check your internet connection
- Verify Cosmos DB account is running in Azure Portal
- Try regenerating the key in Azure Portal

### Issue: Functions start but return 500 errors
**Solution:** Check function logs
- Look at the console output for Python errors
- Verify Cosmos DB containers exist
- Check container names match configuration

### Issue: "Container not found"
**Solution:** Create missing containers
- Go to Azure Portal → Cosmos DB → Data Explorer
- Create containers: Tenants, Products, Orders, Analytics
- Use partition key: `/tenantId`

## Quick Commands Reference

```powershell
# Start functions locally
func start

# Install dependencies
pip install -r requirements.txt

# Run tests
.\test-demo.ps1

# Deploy to Azure
func azure functionapp publish YourFunctionAppName

# View logs
func logs --name YourFunctionAppName

# Check Python version
python --version

# Check Azure CLI
az --version

# Check Functions Core Tools
func --version
```

## Testing Checklist

- [ ] Functions start without errors
- [ ] Can create a tenant
- [ ] Can create a product
- [ ] Can create an order
- [ ] Stock decreases after order
- [ ] Analytics show correct data
- [ ] Multi-tenancy isolation works

## Success! 🎉

You now have a fully functional multi-tenant SaaS application running locally!

### What You've Accomplished:
✅ Set up Azure Cosmos DB
✅ Configured serverless functions
✅ Implemented multi-tenant data isolation
✅ Created a scalable API
✅ Tested the complete workflow

### Next Steps:
1. **Customize:** Add your own features
2. **Deploy:** Push to Azure for production
3. **Scale:** Handle thousands of tenants
4. **Monitor:** Set up Application Insights
5. **Secure:** Add authentication and authorization

## Need Help?

- **Documentation:** Check the `/docs` folder
- **Architecture:** Read `ARCHITECTURE.md`
- **Testing:** See `TESTING.md`
- **Deployment:** Follow `DEPLOYMENT.md`
- **Issues:** Check logs in console output

## Resources

- [Azure Functions Documentation](https://docs.microsoft.com/azure/azure-functions/)
- [Cosmos DB Documentation](https://docs.microsoft.com/azure/cosmos-db/)
- [Multi-Tenancy Patterns](https://docs.microsoft.com/azure/architecture/guide/multitenant/overview)
- [Python Best Practices](https://docs.python.org/3/tutorial/)

Happy coding! 🚀
