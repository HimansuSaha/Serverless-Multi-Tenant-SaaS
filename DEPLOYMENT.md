# Deployment Guide

This guide walks you through deploying the Multi-Tenant SaaS application to Azure.

## Prerequisites

1. **Azure Account**: [Create a free account](https://azure.microsoft.com/free/)
2. **Azure CLI**: [Install Azure CLI](https://docs.microsoft.com/cli/azure/install-azure-cli)
3. **Azure Functions Core Tools**: [Install Core Tools](https://docs.microsoft.com/azure/azure-functions/functions-run-local)
4. **Python 3.8+**: [Download Python](https://www.python.org/downloads/)

## Step 1: Install Dependencies

```powershell
# Install Python dependencies
pip install -r requirements.txt

# Verify Azure CLI installation
az --version

# Verify Azure Functions Core Tools
func --version
```

## Step 2: Login to Azure

```powershell
# Login to your Azure account
az login

# Set your subscription (if you have multiple)
az account set --subscription "Your-Subscription-Name"

# Verify your subscription
az account show
```

## Step 3: Create Azure Resources

### 3.1 Create Resource Group

```powershell
# Set variables
$resourceGroup = "MultiTenantSaaS-RG"
$location = "eastus"

# Create resource group
az group create --name $resourceGroup --location $location
```

### 3.2 Create Storage Account

Azure Functions requires a storage account for internal operations.

```powershell
$storageAccount = "multitenantstorage123"  # Must be globally unique

az storage account create `
  --name $storageAccount `
  --resource-group $resourceGroup `
  --location $location `
  --sku Standard_LRS
```

### 3.3 Create Cosmos DB Account

```powershell
$cosmosAccount = "multitenantcosmosdb"  # Must be globally unique

# Create Cosmos DB account (this may take 5-10 minutes)
az cosmosdb create `
  --name $cosmosAccount `
  --resource-group $resourceGroup `
  --locations regionName=$location failoverPriority=0 `
  --default-consistency-level Session

# Get Cosmos DB connection details
$cosmosEndpoint = az cosmosdb show `
  --name $cosmosAccount `
  --resource-group $resourceGroup `
  --query documentEndpoint `
  --output tsv

$cosmosKey = az cosmosdb keys list `
  --name $cosmosAccount `
  --resource-group $resourceGroup `
  --query primaryMasterKey `
  --output tsv

Write-Host "Cosmos DB Endpoint: $cosmosEndpoint"
Write-Host "Cosmos DB Key: $cosmosKey"
```

### 3.4 Create Cosmos DB Database and Containers

```powershell
$databaseName = "MultiTenantSaaS"

# Create database
az cosmosdb sql database create `
  --account-name $cosmosAccount `
  --resource-group $resourceGroup `
  --name $databaseName

# Create Tenants container
az cosmosdb sql container create `
  --account-name $cosmosAccount `
  --resource-group $resourceGroup `
  --database-name $databaseName `
  --name Tenants `
  --partition-key-path "/tenantId" `
  --throughput 400

# Create Products container
az cosmosdb sql container create `
  --account-name $cosmosAccount `
  --resource-group $resourceGroup `
  --database-name $databaseName `
  --name Products `
  --partition-key-path "/tenantId" `
  --throughput 400

# Create Orders container
az cosmosdb sql container create `
  --account-name $cosmosAccount `
  --resource-group $resourceGroup `
  --database-name $databaseName `
  --name Orders `
  --partition-key-path "/tenantId" `
  --throughput 400

# Create Analytics container
az cosmosdb sql container create `
  --account-name $cosmosAccount `
  --resource-group $resourceGroup `
  --database-name $databaseName `
  --name Analytics `
  --partition-key-path "/tenantId" `
  --throughput 400
```

### 3.5 Create Function App

```powershell
$functionApp = "multitenantfunctions123"  # Must be globally unique

# Create Function App (Python 3.9 on Linux)
az functionapp create `
  --name $functionApp `
  --resource-group $resourceGroup `
  --storage-account $storageAccount `
  --consumption-plan-location $location `
  --runtime python `
  --runtime-version 3.9 `
  --functions-version 4 `
  --os-type Linux
```

## Step 4: Configure Function App Settings

```powershell
# Set Cosmos DB connection settings
az functionapp config appsettings set `
  --name $functionApp `
  --resource-group $resourceGroup `
  --settings `
    "COSMOS_DB_ENDPOINT=$cosmosEndpoint" `
    "COSMOS_DB_KEY=$cosmosKey" `
    "COSMOS_DB_DATABASE=MultiTenantSaaS" `
    "TENANT_CONTAINER=Tenants" `
    "PRODUCT_CONTAINER=Products" `
    "ORDER_CONTAINER=Orders" `
    "ANALYTICS_CONTAINER=Analytics"

# Enable Application Insights (optional but recommended)
az monitor app-insights component create `
  --app multitenantinsights `
  --location $location `
  --resource-group $resourceGroup `
  --application-type web

$instrumentationKey = az monitor app-insights component show `
  --app multitenantinsights `
  --resource-group $resourceGroup `
  --query instrumentationKey `
  --output tsv

az functionapp config appsettings set `
  --name $functionApp `
  --resource-group $resourceGroup `
  --settings "APPINSIGHTS_INSTRUMENTATIONKEY=$instrumentationKey"
```

## Step 5: Deploy Function App

```powershell
# Navigate to your project directory
cd "c:\Users\v-hsaha\OneDrive - Microsoft\Desktop\Makeathon19\Self Dev\New folder"

# Deploy to Azure
func azure functionapp publish $functionApp --python
```

This command will:
- Package your functions
- Upload to Azure
- Install Python dependencies
- Configure the runtime

## Step 6: Verify Deployment

```powershell
# Get Function App URL
$functionUrl = az functionapp show `
  --name $functionApp `
  --resource-group $resourceGroup `
  --query defaultHostName `
  --output tsv

Write-Host "Your Function App is deployed at: https://$functionUrl"

# Test the deployment
$testUrl = "https://$functionUrl/api/tenant"
Write-Host "Test endpoint: $testUrl"
```

## Step 7: Test Your Deployed Functions

```powershell
# Get function key for authentication
$functionKey = az functionapp keys list `
  --name $functionApp `
  --resource-group $resourceGroup `
  --query functionKeys `
  --output json | ConvertFrom-Json

# Test tenant creation
$body = @{
    name = "Test Tenant"
    email = "test@example.com"
    plan = "premium"
} | ConvertTo-Json

Invoke-RestMethod `
  -Uri "https://$functionUrl/api/tenant?code=$($functionKey.default)" `
  -Method Post `
  -Body $body `
  -ContentType "application/json"
```

## Step 8: Enable CORS (For Web Clients)

```powershell
# Allow requests from your web application
az functionapp cors add `
  --name $functionApp `
  --resource-group $resourceGroup `
  --allowed-origins "https://yourdomain.com"

# For development, you can allow all origins (NOT recommended for production)
az functionapp cors add `
  --name $functionApp `
  --resource-group $resourceGroup `
  --allowed-origins "*"
```

## Step 9: Configure Custom Domain (Optional)

```powershell
# Add custom domain
az functionapp config hostname add `
  --webapp-name $functionApp `
  --resource-group $resourceGroup `
  --hostname "api.yourdomain.com"

# Enable HTTPS
az functionapp update `
  --name $functionApp `
  --resource-group $resourceGroup `
  --set httpsOnly=true
```

## Step 10: Set Up Monitoring

### Enable Diagnostic Logs

```powershell
# Create Log Analytics workspace
az monitor log-analytics workspace create `
  --resource-group $resourceGroup `
  --workspace-name multitenantlogs

$workspaceId = az monitor log-analytics workspace show `
  --resource-group $resourceGroup `
  --workspace-name multitenantlogs `
  --query id `
  --output tsv

# Enable diagnostic settings
az monitor diagnostic-settings create `
  --name FunctionLogs `
  --resource "/subscriptions/YOUR-SUBSCRIPTION-ID/resourceGroups/$resourceGroup/providers/Microsoft.Web/sites/$functionApp" `
  --workspace $workspaceId `
  --logs '[{"category":"FunctionAppLogs","enabled":true}]' `
  --metrics '[{"category":"AllMetrics","enabled":true}]'
```

### Set Up Alerts

```powershell
# Create alert for function failures
az monitor metrics alert create `
  --name FunctionFailureAlert `
  --resource-group $resourceGroup `
  --scopes "/subscriptions/YOUR-SUBSCRIPTION-ID/resourceGroups/$resourceGroup/providers/Microsoft.Web/sites/$functionApp" `
  --condition "count Http5xx > 10" `
  --window-size 5m `
  --evaluation-frequency 1m `
  --action-group-id "/subscriptions/YOUR-SUBSCRIPTION-ID/resourceGroups/$resourceGroup/providers/microsoft.insights/actionGroups/YourActionGroup"
```

## Deployment Checklist

- [ ] Azure resources created
- [ ] Cosmos DB containers created with correct partition keys
- [ ] Function App deployed successfully
- [ ] Application settings configured
- [ ] CORS enabled (if needed)
- [ ] Application Insights enabled
- [ ] Monitoring and alerts configured
- [ ] Functions tested with sample requests
- [ ] Documentation updated with URLs and credentials

## Cost Optimization

### Development/Testing
- Use Azure Functions Consumption Plan (pay per execution)
- Start with 400 RU/s for Cosmos DB
- Enable autoscaling after understanding usage patterns

### Production
- Consider Azure Functions Premium Plan for better performance
- Enable Cosmos DB autoscale (400-4000 RU/s)
- Set up budget alerts in Azure Cost Management
- Use reserved capacity for predictable workloads

## Updating Your Deployment

When you make code changes:

```powershell
# Deploy updates
func azure functionapp publish $functionApp --python

# Or use continuous deployment from GitHub
az functionapp deployment source config `
  --name $functionApp `
  --resource-group $resourceGroup `
  --repo-url "https://github.com/yourusername/yourrepo" `
  --branch main `
  --manual-integration
```

## Rollback Strategy

```powershell
# List deployment slots
az functionapp deployment slot list `
  --name $functionApp `
  --resource-group $resourceGroup

# Swap slots (if using deployment slots)
az functionapp deployment slot swap `
  --name $functionApp `
  --resource-group $resourceGroup `
  --slot staging `
  --target-slot production
```

## Clean Up Resources

When you're done with the demo:

```powershell
# Delete entire resource group (removes all resources)
az group delete --name $resourceGroup --yes --no-wait
```

## Troubleshooting

### Function App Won't Start
- Check Application Insights for errors
- Verify all environment variables are set correctly
- Check that Python version matches (3.9)

### Cosmos DB Connection Issues
- Verify endpoint and key are correct
- Check firewall rules in Cosmos DB
- Ensure Function App has network access to Cosmos DB

### Deployment Fails
- Check Azure Functions Core Tools version
- Verify Python dependencies are compatible
- Review deployment logs in Azure Portal

## Security Considerations

1. **Function Keys**: Store function keys securely
2. **Cosmos DB Keys**: Rotate keys regularly
3. **Managed Identity**: Consider using managed identity instead of connection strings
4. **API Management**: Add Azure API Management for production
5. **Authentication**: Implement Azure AD B2C for tenant authentication

## Next Steps

- Set up CI/CD pipeline with GitHub Actions or Azure DevOps
- Implement rate limiting per tenant
- Add Redis cache for frequently accessed data
- Set up automated backups for Cosmos DB
- Implement data retention policies
- Add comprehensive logging and monitoring
