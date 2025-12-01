"""
Data Models
This module defines the data structures used throughout the application.
These models ensure data consistency and provide validation.
"""

from datetime import datetime
from typing import Optional, List
from enum import Enum


class PlanType(str, Enum):
    """Subscription plan types for tenants"""
    FREE = "free"
    BASIC = "basic"
    PREMIUM = "premium"
    ENTERPRISE = "enterprise"


class TenantStatus(str, Enum):
    """Status of a tenant account"""
    ACTIVE = "active"
    SUSPENDED = "suspended"
    TRIAL = "trial"
    CANCELLED = "cancelled"


class OrderStatus(str, Enum):
    """Status of an order"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class Tenant:
    """
    Tenant represents a customer/organization in the multi-tenant system.
    Each tenant has isolated data and resources.
    """
    
    def __init__(self, tenant_id: str, name: str, email: str, plan: str = PlanType.FREE):
        self.id = tenant_id  # Unique identifier for the tenant
        self.tenantId = tenant_id  # Partition key (same as id for tenants)
        self.name = name  # Organization/customer name
        self.email = email  # Primary contact email
        self.plan = plan  # Subscription plan type
        self.status = TenantStatus.ACTIVE  # Account status
        self.createdAt = datetime.utcnow().isoformat()  # Registration timestamp
        self.updatedAt = datetime.utcnow().isoformat()  # Last update timestamp
        self.metadata = {}  # Additional custom properties
    
    def to_dict(self):
        """Convert tenant object to dictionary for Cosmos DB storage"""
        return {
            'id': self.id,
            'tenantId': self.tenantId,
            'name': self.name,
            'email': self.email,
            'plan': self.plan,
            'status': self.status,
            'createdAt': self.createdAt,
            'updatedAt': self.updatedAt,
            'metadata': self.metadata
        }


class Product:
    """
    Product represents an item in a tenant's inventory.
    Each product belongs to exactly one tenant.
    """
    
    def __init__(self, product_id: str, tenant_id: str, name: str, 
                 description: str, price: float, stock: int = 0):
        self.id = product_id  # Unique product identifier
        self.tenantId = tenant_id  # Partition key - ensures tenant isolation
        self.name = name  # Product name
        self.description = description  # Product description
        self.price = price  # Unit price
        self.stock = stock  # Available quantity
        self.sku = f"PRD-{product_id[:8]}"  # Stock Keeping Unit
        self.isActive = True  # Whether product is available for sale
        self.createdAt = datetime.utcnow().isoformat()
        self.updatedAt = datetime.utcnow().isoformat()
        self.category = "General"  # Product category
        self.tags = []  # Searchable tags
    
    def to_dict(self):
        """Convert product object to dictionary for Cosmos DB storage"""
        return {
            'id': self.id,
            'tenantId': self.tenantId,
            'name': self.name,
            'description': self.description,
            'price': self.price,
            'stock': self.stock,
            'sku': self.sku,
            'isActive': self.isActive,
            'createdAt': self.createdAt,
            'updatedAt': self.updatedAt,
            'category': self.category,
            'tags': self.tags
        }


class Order:
    """
    Order represents a customer purchase.
    Each order belongs to exactly one tenant.
    """
    
    def __init__(self, order_id: str, tenant_id: str, product_id: str, 
                 quantity: int, customer_email: str):
        self.id = order_id  # Unique order identifier
        self.tenantId = tenant_id  # Partition key - ensures tenant isolation
        self.productId = product_id  # Reference to product
        self.quantity = quantity  # Number of items ordered
        self.customerEmail = customer_email  # Customer's email
        self.status = OrderStatus.PENDING  # Current order status
        self.totalAmount = 0.0  # Total order value (calculated later)
        self.createdAt = datetime.utcnow().isoformat()
        self.updatedAt = datetime.utcnow().isoformat()
        self.processedAt = None  # When order was processed
        self.orderNumber = f"ORD-{order_id[:12]}"  # Human-readable order number
    
    def to_dict(self):
        """Convert order object to dictionary for Cosmos DB storage"""
        return {
            'id': self.id,
            'tenantId': self.tenantId,
            'productId': self.productId,
            'quantity': self.quantity,
            'customerEmail': self.customerEmail,
            'status': self.status,
            'totalAmount': self.totalAmount,
            'createdAt': self.createdAt,
            'updatedAt': self.updatedAt,
            'processedAt': self.processedAt,
            'orderNumber': self.orderNumber
        }


class Analytics:
    """
    Analytics tracks usage metrics for each tenant.
    Used for monitoring, billing, and insights.
    """
    
    def __init__(self, analytics_id: str, tenant_id: str):
        self.id = analytics_id  # Unique analytics record identifier
        self.tenantId = tenant_id  # Partition key - ensures tenant isolation
        self.totalOrders = 0  # Count of orders placed
        self.totalRevenue = 0.0  # Sum of all order values
        self.totalProducts = 0  # Count of products in catalog
        self.activeProducts = 0  # Count of active products
        self.apiCallsCount = 0  # Number of API calls made
        self.storageUsed = 0  # Storage in KB
        self.lastUpdated = datetime.utcnow().isoformat()
        self.period = "current"  # Period identifier (current, monthly, yearly)
    
    def to_dict(self):
        """Convert analytics object to dictionary for Cosmos DB storage"""
        return {
            'id': self.id,
            'tenantId': self.tenantId,
            'totalOrders': self.totalOrders,
            'totalRevenue': self.totalRevenue,
            'totalProducts': self.totalProducts,
            'activeProducts': self.activeProducts,
            'apiCallsCount': self.apiCallsCount,
            'storageUsed': self.storageUsed,
            'lastUpdated': self.lastUpdated,
            'period': self.period
        }


def validate_email(email: str) -> bool:
    """
    Simple email validation.
    For production, use a more robust validation library.
    """
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_tenant_id(tenant_id: str) -> bool:
    """Validate tenant ID format"""
    return bool(tenant_id and len(tenant_id) > 0)


def validate_price(price: float) -> bool:
    """Validate that price is positive"""
    return price > 0


def validate_quantity(quantity: int) -> bool:
    """Validate that quantity is positive"""
    return quantity > 0
