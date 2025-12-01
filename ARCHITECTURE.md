# Architecture and Design Documentation

## System Architecture

This document describes the architecture of the Multi-Tenant SaaS application built with Azure Functions and Cosmos DB.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                          Client Layer                            │
│  (Web Apps, Mobile Apps, API Clients, Third-party Integrations) │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Azure API Management                          │
│           (Optional - Rate Limiting, Auth, Monitoring)           │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Azure Functions                             │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌───────────┐ │
│  │  Tenant    │  │  Product   │  │   Order    │  │ Analytics │ │
│  │ Function   │  │ Function   │  │ Function   │  │ Function  │ │
│  └────────────┘  └────────────┘  └────────────┘  └───────────┘ │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │              Shared Libraries & Utilities                 │   │
│  │  - Cosmos Client  - Data Models  - Validation  - Utils   │   │
│  └──────────────────────────────────────────────────────────┘   │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Azure Cosmos DB                               │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌───────────┐ │
│  │  Tenants   │  │  Products  │  │   Orders   │  │ Analytics │ │
│  │ Container  │  │ Container  │  │ Container  │  │ Container │ │
│  │ (/tenantId)│  │ (/tenantId)│  │ (/tenantId)│  │(/tenantId)│ │
│  └────────────┘  └────────────┘  └────────────┘  └───────────┘ │
└─────────────────────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│              Monitoring & Observability Layer                    │
│  ┌────────────────────┐  ┌────────────────────────────────┐     │
│  │ Application        │  │  Azure Monitor & Log           │     │
│  │ Insights           │  │  Analytics                     │     │
│  └────────────────────┘  └────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. Azure Functions (Serverless Compute)

**Benefits:**
- Automatic scaling based on load
- Pay-per-execution pricing model
- Built-in high availability
- Easy deployment and management

**Functions:**

#### TenantFunction
- **Purpose:** Manage tenant lifecycle
- **Endpoints:**
  - `POST /api/tenant` - Register new tenant
  - `GET /api/tenant/{tenantId}` - Get tenant details
  - `GET /api/tenants` - List all tenants
- **Key Logic:**
  - Email validation and uniqueness check
  - Plan type validation
  - Tenant status management

#### ProductFunction
- **Purpose:** Manage product catalog per tenant
- **Endpoints:**
  - `POST /api/product` - Create product
  - `GET /api/product/{tenantId}/{productId}` - Get product
  - `GET /api/products/{tenantId}` - List products
  - `PUT /api/product` - Update product
  - `DELETE /api/product/{tenantId}/{productId}` - Delete product
- **Key Logic:**
  - Tenant isolation enforcement
  - Stock management
  - Product categorization and tagging

#### OrderFunction
- **Purpose:** Process orders and update inventory
- **Endpoints:**
  - `POST /api/order` - Create order
  - `GET /api/order/{tenantId}/{orderId}` - Get order
  - `GET /api/orders/{tenantId}` - List orders
  - `PUT /api/order/{tenantId}/{orderId}` - Update order status
- **Key Logic:**
  - Stock availability validation
  - Automatic stock deduction
  - Order status workflow
  - Revenue calculation
  - Analytics updates

#### AnalyticsFunction
- **Purpose:** Aggregate and report usage metrics
- **Endpoints:**
  - `GET /api/analytics/{tenantId}` - Get analytics
  - `POST /api/analytics/{tenantId}/refresh` - Refresh analytics
- **Key Logic:**
  - Real-time metric calculation
  - Historical data aggregation
  - Multi-dimensional reporting

### 2. Azure Cosmos DB (Multi-Tenant Data Store)

**Why Cosmos DB?**
- Global distribution capabilities
- Automatic indexing
- Multiple consistency levels
- Partition key-based scaling
- 99.999% availability SLA
- Low latency (<10ms reads, <15ms writes)

**Container Design:**

```
Tenants Container
├── Partition Key: /tenantId
├── Documents:
│   ├── id (tenant ID)
│   ├── tenantId (same as id)
│   ├── name
│   ├── email (unique)
│   ├── plan (free/basic/premium/enterprise)
│   ├── status (active/suspended/trial/cancelled)
│   ├── createdAt
│   └── metadata

Products Container
├── Partition Key: /tenantId
├── Documents:
│   ├── id (product ID)
│   ├── tenantId
│   ├── name
│   ├── description
│   ├── price
│   ├── stock
│   ├── sku
│   ├── category
│   ├── tags[]
│   └── isActive

Orders Container
├── Partition Key: /tenantId
├── Documents:
│   ├── id (order ID)
│   ├── tenantId
│   ├── productId
│   ├── quantity
│   ├── customerEmail
│   ├── status (pending/processing/completed/cancelled)
│   ├── totalAmount
│   ├── orderNumber
│   └── timestamps

Analytics Container
├── Partition Key: /tenantId
├── Documents:
│   ├── id (analytics ID)
│   ├── tenantId
│   ├── totalOrders
│   ├── totalRevenue
│   ├── totalProducts
│   ├── activeProducts
│   ├── apiCallsCount
│   └── storageUsed
```

## Multi-Tenancy Strategy

### Shared Database, Partitioned by Tenant

**Approach:** All tenants share the same Cosmos DB containers, but data is partitioned by `tenantId`.

**Advantages:**
- ✅ Cost-effective (shared infrastructure)
- ✅ Easy to manage and maintain
- ✅ Efficient resource utilization
- ✅ Scales horizontally automatically
- ✅ Simple backup and recovery

**Data Isolation Mechanisms:**

1. **Partition Key:** Every container uses `/tenantId` as the partition key
2. **Query Filtering:** All queries include `tenantId` in WHERE clause
3. **Validation:** Every API request validates tenant ownership
4. **Error Handling:** Cross-tenant access returns 404 Not Found

**Example Query Pattern:**
```sql
SELECT * FROM c 
WHERE c.tenantId = @tenantId 
  AND c.id = @productId
```

## Security Architecture

### 1. API Security
- **Function-level Authorization:** Azure Functions use function keys
- **HTTPS Enforcement:** All communication encrypted in transit
- **CORS Configuration:** Controlled cross-origin access

### 2. Data Security
- **Encryption at Rest:** Cosmos DB automatically encrypts all data
- **Encryption in Transit:** TLS 1.2+ for all connections
- **Key Management:** Azure Key Vault for secrets (recommended)

### 3. Tenant Isolation
- **Logical Isolation:** Partition keys prevent cross-tenant queries
- **Access Control:** Tenant ID validation on every request
- **Audit Logging:** All operations logged with tenant context

### 4. Future Security Enhancements
- Implement Azure AD B2C for tenant authentication
- Add OAuth 2.0 token validation
- Implement row-level security policies
- Add rate limiting per tenant
- Enable Azure API Management for additional security

## Scalability Design

### 1. Compute Scaling (Azure Functions)
- **Automatic Scaling:** Functions scale based on load
- **Consumption Plan:** 0 to 200 instances automatically
- **Cold Start Mitigation:** Premium plan option for always-warm instances

### 2. Database Scaling (Cosmos DB)
- **Partition-Based Scaling:** Data distributed across physical partitions
- **Throughput Scaling:** Start with 400 RU/s, autoscale to 4000+ RU/s
- **Global Distribution:** Deploy to multiple regions if needed

### 3. Scaling Limits
- Single partition: Up to 20 GB and 10,000 RU/s
- Database: Unlimited partitions, unlimited storage
- Recommend: Monitor per-tenant growth and implement quotas

## Performance Optimization

### 1. Query Optimization
```csharp
// ✅ Good: Query with partition key
SELECT * FROM c 
WHERE c.tenantId = 'tenant123' 
  AND c.status = 'active'

// ❌ Bad: Cross-partition query
SELECT * FROM c 
WHERE c.email = 'user@example.com'
```

### 2. Indexing Strategy
- Cosmos DB automatically indexes all properties
- For production, customize index policy for specific queries
- Exclude unnecessary fields from indexing

### 3. Caching Strategy (Future Enhancement)
```
┌────────────┐      ┌────────────┐      ┌────────────┐
│   Client   │ ───> │ Redis Cache│ ───> │ Cosmos DB  │
└────────────┘      └────────────┘      └────────────┘
                         │
                         └─> Cache Hit: Return immediately
                         └─> Cache Miss: Query Cosmos DB
```

## Data Flow Examples

### Example 1: Create Order Flow

```
1. Client sends POST request to /api/order
   ├── Request body: {tenantId, productId, quantity, customerEmail}
   │
2. OrderFunction receives request
   ├── Validate required fields
   ├── Verify tenant exists
   ├── Check product exists and belongs to tenant
   ├── Validate stock availability
   │
3. Process order
   ├── Generate order ID
   ├── Calculate total amount
   ├── Create order document in Cosmos DB
   │
4. Update inventory
   ├── Decrement product stock
   ├── Update product in Cosmos DB
   │
5. Update analytics
   ├── Increment order count
   ├── Add to total revenue
   │
6. Return success response
   └── Response: {success: true, data: {...}}
```

### Example 2: Multi-Tenant Query Flow

```
Tenant A requests products:
GET /api/product/tenant-A-id

1. ProductFunction extracts tenant-A-id from URL
2. Query: SELECT * FROM c WHERE c.tenantId = 'tenant-A-id'
3. Cosmos DB returns only Tenant A's products
4. Result: [Product1, Product2, Product3] ✅

Tenant A tries to access Tenant B's product:
GET /api/product/tenant-A-id/tenant-B-product-id

1. ProductFunction queries with partition key: tenant-A-id
2. Query: READ product 'tenant-B-product-id' IN PARTITION 'tenant-A-id'
3. Cosmos DB finds no match (wrong partition)
4. Result: 404 Not Found ✅ (Tenant isolation working)
```

## Cost Analysis

### Estimated Monthly Costs (USD)

**Scenario 1: Development/Testing**
- Azure Functions Consumption: $0 (1M free executions)
- Cosmos DB (400 RU/s): ~$23.40
- Storage (10 GB): ~$2.50
- **Total: ~$26/month**

**Scenario 2: Small Production (10 tenants, 1000 requests/day)**
- Azure Functions: ~$5
- Cosmos DB (400 RU/s autoscale): ~$30
- Application Insights: ~$5
- **Total: ~$40/month**

**Scenario 3: Medium Production (100 tenants, 50,000 requests/day)**
- Azure Functions Premium: ~$150
- Cosmos DB (4000 RU/s autoscale): ~$200
- Application Insights: ~$20
- API Management: ~$50
- **Total: ~$420/month**

**Scenario 4: Large Production (1000+ tenants, 1M requests/day)**
- Azure Functions Premium (multiple instances): ~$500
- Cosmos DB (20,000+ RU/s): ~$1,200
- Application Insights: ~$100
- API Management Premium: ~$2,700
- **Total: ~$4,500/month**

### Cost Optimization Tips
1. Start with Consumption plan and autoscaling
2. Monitor RU/s usage and adjust throughput
3. Use serverless Cosmos DB for unpredictable workloads
4. Implement caching to reduce database calls
5. Archive old data to cheaper storage (Azure Blob)

## Monitoring and Observability

### Key Metrics to Monitor

**Application Metrics:**
- Function execution count
- Function execution duration
- Success/failure rates
- Exception rates

**Database Metrics:**
- Request Units consumed
- Storage usage per tenant
- Query latency
- Throttling events (429 errors)

**Business Metrics:**
- Active tenants
- Orders per tenant
- Revenue per tenant
- API usage per tenant

### Logging Strategy

```javascript
// Every function logs:
- Timestamp
- Tenant ID
- Operation type
- Request parameters
- Execution duration
- Success/failure status
- Error details (if applicable)
```

## Disaster Recovery

### Backup Strategy
- **Cosmos DB:** Automatic continuous backups (every 4 hours)
- **Retention:** 30 days by default
- **Point-in-time Restore:** Available for last 30 days

### High Availability
- **Functions:** Built-in redundancy across availability zones
- **Cosmos DB:** Multi-region replication option
- **RTO:** < 5 minutes (Recovery Time Objective)
- **RPO:** < 1 hour (Recovery Point Objective)

## Future Enhancements

### Phase 2 Enhancements
1. **Advanced Authentication**
   - Azure AD B2C integration
   - JWT token validation
   - API key per tenant

2. **Rate Limiting**
   - Per-tenant API quotas
   - Throttling based on plan type
   - Usage alerts

3. **Caching Layer**
   - Azure Redis Cache
   - Cache tenant metadata
   - Cache popular products

4. **Advanced Analytics**
   - Real-time dashboards
   - Predictive analytics
   - Anomaly detection

5. **Data Export**
   - Tenant data export API
   - GDPR compliance features
   - Data portability

### Phase 3 Enhancements
1. **Global Distribution**
   - Multi-region deployment
   - Geographic load balancing
   - Data residency compliance

2. **Advanced Multi-Tenancy**
   - Tenant customization
   - White-labeling support
   - Custom domains per tenant

3. **Integration Ecosystem**
   - Webhooks for events
   - Third-party integrations
   - GraphQL API option

## Conclusion

This architecture provides a solid foundation for a scalable, multi-tenant SaaS application. The combination of Azure Functions and Cosmos DB offers:

- ✅ Serverless benefits (no server management)
- ✅ Automatic scaling
- ✅ Cost-effective pay-per-use model
- ✅ Global distribution capabilities
- ✅ Strong tenant isolation
- ✅ Enterprise-grade security
- ✅ High availability and disaster recovery

The modular design allows for easy extension and enhancement as the application grows.
