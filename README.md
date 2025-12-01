# Serverless Multi-Tenant SaaS Demo

## Overview
This demo showcases how to build a scalable, multi-tenant SaaS application using Azure Functions and Cosmos DB. It demonstrates key concepts like tenant isolation, data partitioning, and serverless architecture patterns.

## Architecture
- **Azure Functions**: Serverless compute for API endpoints
- **Cosmos DB**: Multi-tenant data storage with partition keys
- **Multi-Tenancy Pattern**: Shared database with tenant isolation

## Features
- ✅ Tenant registration and management
- ✅ Tenant-isolated data operations (CRUD)
- ✅ Product inventory management per tenant
- ✅ Order processing system
- ✅ Usage analytics per tenant
- ✅ RESTful API design

## Prerequisites
- Azure Account (Free tier is sufficient)
- Python 3.8 or higher
- Azure Functions Core Tools
- VS Code with Azure Functions extension (recommended)

## Project Structure
```
├── TenantFunction/          # Tenant management endpoints
├── ProductFunction/         # Product CRUD operations
├── OrderFunction/          # Order processing
├── AnalyticsFunction/      # Usage analytics
├── shared/                 # Shared utilities and models
├── local.settings.json     # Local configuration
└── requirements.txt        # Python dependencies
```

## Setup Instructions

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Azure Cosmos DB
1. Create a Cosmos DB account in Azure Portal
2. Create a database named: `MultiTenantSaaS`
3. Create containers:
   - `Tenants` (Partition Key: `/tenantId`)
   - `Products` (Partition Key: `/tenantId`)
   - `Orders` (Partition Key: `/tenantId`)
   - `Analytics` (Partition Key: `/tenantId`)

### 3. Update Configuration
Edit `local.settings.json` with your Cosmos DB connection details:
```json
{
  "IsEncrypted": false,
  "Values": {
    "AzureWebJobsStorage": "UseDevelopmentStorage=true",
    "FUNCTIONS_WORKER_RUNTIME": "python",
    "COSMOS_DB_ENDPOINT": "your-cosmos-db-endpoint",
    "COSMOS_DB_KEY": "your-cosmos-db-key",
    "COSMOS_DB_DATABASE": "MultiTenantSaaS"
  }
}
```

### 4. Run Locally
```bash
func start
```

## API Endpoints

### Tenant Management
- `POST /api/tenant` - Register new tenant
- `GET /api/tenant/{tenantId}` - Get tenant details
- `GET /api/tenants` - List all tenants

### Product Management
- `POST /api/product` - Create product (requires tenant ID)
- `GET /api/product/{tenantId}/{productId}` - Get product
- `GET /api/products/{tenantId}` - List tenant products
- `PUT /api/product` - Update product
- `DELETE /api/product/{tenantId}/{productId}` - Delete product

### Order Management
- `POST /api/order` - Create order
- `GET /api/order/{tenantId}/{orderId}` - Get order
- `GET /api/orders/{tenantId}` - List tenant orders

### Analytics
- `GET /api/analytics/{tenantId}` - Get tenant usage analytics

## Testing the Demo

### Step 1: Register a Tenant
```bash
curl -X POST http://localhost:7071/api/tenant \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Acme Corporation",
    "email": "admin@acme-example.com",
    "plan": "premium"
  }'
```

### Step 2: Create a Product
```bash
curl -X POST http://localhost:7071/api/product \
  -H "Content-Type: application/json" \
  -d '{
    "tenantId": "your-tenant-id",
    "name": "Widget Pro",
    "description": "Professional widget",
    "price": 99.99,
    "stock": 100
  }'
```

### Step 3: Create an Order
```bash
curl -X POST http://localhost:7071/api/order \
  -H "Content-Type: application/json" \
  -d '{
    "tenantId": "your-tenant-id",
    "productId": "your-product-id",
    "quantity": 5,
    "customerEmail": "customer@example.com"
  }'
```

## Multi-Tenancy Concepts Demonstrated

### 1. Data Isolation
Each tenant's data is isolated using partition keys in Cosmos DB, ensuring one tenant cannot access another's data.

### 2. Scalability
- Azure Functions automatically scale based on load
- Cosmos DB partitioning enables horizontal scaling
- Each tenant can scale independently

### 3. Cost Efficiency
- Pay only for actual usage with serverless
- Shared infrastructure reduces costs
- Cosmos DB's Request Units (RU) are shared efficiently

### 4. Security
- Tenant ID validation on every request
- Data partitioning prevents cross-tenant access
- API key authentication (production should use Azure AD)

## Best Practices Implemented

1. **Partition Key Strategy**: Using `tenantId` as partition key ensures tenant isolation
2. **Error Handling**: Comprehensive error handling with proper HTTP status codes
3. **Logging**: Detailed logging for debugging and monitoring
4. **Validation**: Input validation to prevent bad data
5. **Idempotency**: Safe retry mechanisms for operations

## Deployment to Azure

```bash
# Create Azure resources
az group create --name MultiTenantSaaS-RG --location eastus

# Deploy function app
func azure functionapp publish YourFunctionAppName
```

## Monitoring

Use Azure Application Insights to monitor:
- Request rates per tenant
- Error rates and exceptions
- Performance metrics
- Custom analytics events

## Cost Considerations

- **Azure Functions**: Free tier includes 1M executions/month
- **Cosmos DB**: Start with 400 RU/s (can autoscale)
- Estimated cost for small deployment: $25-50/month

## Next Steps

1. Add authentication with Azure AD B2C
2. Implement rate limiting per tenant
3. Add caching with Azure Redis
4. Implement tenant-specific customization
5. Add automated testing
6. Set up CI/CD pipeline

## Learning Resources

- [Azure Functions Documentation](https://docs.microsoft.com/azure/azure-functions/)
- [Cosmos DB Multi-Tenancy](https://docs.microsoft.com/azure/cosmos-db/multi-tenant)
- [Serverless Best Practices](https://docs.microsoft.com/azure/architecture/best-practices/serverless)

## License
MIT License - Feel free to use for learning and commercial purposes.

## Support
This is a demo project for educational purposes. For production use, consider additional security, monitoring, and compliance requirements.
