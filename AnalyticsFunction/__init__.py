"""
Analytics Azure Function
Provides usage analytics and metrics for tenants.

Endpoints:
- GET /api/analytics/{tenantId} - Get tenant analytics
- POST /api/analytics/{tenantId}/refresh - Refresh analytics data
"""

import logging
import azure.functions as func
from shared.cosmos_client import cosmos_client
from shared.models import Analytics
from shared.utils import (
    generate_id, get_route_param, success_response,
    bad_request_response, not_found_response, server_error_response,
    log_request, get_current_timestamp
)

# Configure logging
logger = logging.getLogger(__name__)


def main(req: func.HttpRequest) -> func.HttpResponse:
    """
    Main entry point for the Analytics Azure Function.
    Routes requests based on HTTP method.
    """
    try:
        # Log request details for debugging
        log_request(req, "AnalyticsFunction")
        
        # Get tenant ID from route
        tenant_id = get_route_param(req, 'tenantId')
        
        if not tenant_id:
            return func.HttpResponse(
                **bad_request_response("Tenant ID is required")
            )
        
        # Route based on HTTP method
        if req.method == 'GET':
            return handle_get_analytics(req, tenant_id)
        elif req.method == 'POST':
            # POST endpoint to refresh/recalculate analytics
            return handle_refresh_analytics(req, tenant_id)
        else:
            return func.HttpResponse(
                **bad_request_response(f"Method {req.method} not supported")
            )
    
    except Exception as e:
        logger.error(f"Unhandled exception: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"An unexpected error occurred: {str(e)}")
        )


def handle_get_analytics(req: func.HttpRequest, tenant_id: str) -> func.HttpResponse:
    """
    Handle GET request to retrieve analytics for a tenant.
    
    Args:
        tenant_id: Tenant's unique identifier
    
    Returns comprehensive analytics including:
    - Total orders and revenue
    - Product inventory statistics
    - Recent activity metrics
    - Storage usage
    """
    try:
        # Verify tenant exists
        tenant = cosmos_client.read_item('Tenants', tenant_id, tenant_id)
        if not tenant:
            return func.HttpResponse(
                **not_found_response("Tenant")
            )
        
        # Try to get existing analytics
        analytics_id = f"analytics-{tenant_id}"
        analytics = cosmos_client.read_item('Analytics', analytics_id, tenant_id)
        
        if not analytics:
            # If analytics don't exist, calculate them now
            logger.info(f"Analytics not found for tenant {tenant_id}, calculating...")
            analytics = calculate_analytics(tenant_id)
        
        # Get additional real-time metrics
        # Count total and active products
        products_query = "SELECT * FROM c WHERE c.tenantId = @tenantId"
        products = cosmos_client.query_items(
            'Products',
            products_query,
            [{"name": "@tenantId", "value": tenant_id}],
            partition_key=tenant_id
        )
        
        total_products = len(products)
        active_products = sum(1 for p in products if p.get('isActive', True))
        total_stock = sum(p.get('stock', 0) for p in products)
        
        # Count orders by status
        orders_query = "SELECT * FROM c WHERE c.tenantId = @tenantId"
        orders = cosmos_client.query_items(
            'Orders',
            orders_query,
            [{"name": "@tenantId", "value": tenant_id}],
            partition_key=tenant_id
        )
        
        total_orders = len(orders)
        pending_orders = sum(1 for o in orders if o.get('status') == 'pending')
        completed_orders = sum(1 for o in orders if o.get('status') == 'completed')
        total_revenue = sum(o.get('totalAmount', 0) for o in orders)
        
        # Calculate average order value
        avg_order_value = total_revenue / total_orders if total_orders > 0 else 0
        
        # Build comprehensive analytics response
        analytics_response = {
            "tenantId": tenant_id,
            "tenantName": tenant.get('name'),
            "plan": tenant.get('plan'),
            "lastUpdated": get_current_timestamp(),
            
            # Order metrics
            "orders": {
                "total": total_orders,
                "pending": pending_orders,
                "completed": completed_orders,
                "cancelled": sum(1 for o in orders if o.get('status') == 'cancelled'),
                "totalRevenue": round(total_revenue, 2),
                "averageOrderValue": round(avg_order_value, 2)
            },
            
            # Product metrics
            "products": {
                "total": total_products,
                "active": active_products,
                "inactive": total_products - active_products,
                "totalStock": total_stock,
                "lowStock": sum(1 for p in products if p.get('stock', 0) < 10)
            },
            
            # Resource usage
            "usage": {
                "apiCallsCount": analytics.get('apiCallsCount', 0) if analytics else 0,
                "storageUsed": analytics.get('storageUsed', 0) if analytics else 0
            },
            
            # Tenant information
            "account": {
                "status": tenant.get('status'),
                "createdAt": tenant.get('createdAt'),
                "memberSince": calculate_days_since(tenant.get('createdAt'))
            }
        }
        
        logger.info(f"Retrieved analytics for tenant: {tenant_id}")
        
        # Return analytics
        return func.HttpResponse(
            **success_response(
                analytics_response,
                "Analytics retrieved successfully"
            )
        )
    
    except Exception as e:
        logger.error(f"Error retrieving analytics: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"Failed to retrieve analytics: {str(e)}")
        )


def handle_refresh_analytics(req: func.HttpRequest, tenant_id: str) -> func.HttpResponse:
    """
    Handle POST request to refresh/recalculate analytics for a tenant.
    This is useful for manually triggering analytics updates.
    
    Args:
        tenant_id: Tenant's unique identifier
    """
    try:
        # Verify tenant exists
        tenant = cosmos_client.read_item('Tenants', tenant_id, tenant_id)
        if not tenant:
            return func.HttpResponse(
                **not_found_response("Tenant")
            )
        
        # Recalculate analytics
        logger.info(f"Refreshing analytics for tenant: {tenant_id}")
        analytics = calculate_analytics(tenant_id)
        
        # Return updated analytics
        return func.HttpResponse(
            **success_response(
                analytics,
                "Analytics refreshed successfully"
            )
        )
    
    except Exception as e:
        logger.error(f"Error refreshing analytics: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"Failed to refresh analytics: {str(e)}")
        )


def calculate_analytics(tenant_id: str) -> dict:
    """
    Calculate analytics from scratch for a tenant.
    This aggregates data from all related collections.
    
    Args:
        tenant_id: Tenant's unique identifier
    
    Returns:
        Dictionary containing calculated analytics
    """
    try:
        # Query all products for this tenant
        products_query = "SELECT * FROM c WHERE c.tenantId = @tenantId"
        products = cosmos_client.query_items(
            'Products',
            products_query,
            [{"name": "@tenantId", "value": tenant_id}],
            partition_key=tenant_id
        )
        
        total_products = len(products)
        active_products = sum(1 for p in products if p.get('isActive', True))
        
        # Query all orders for this tenant
        orders_query = "SELECT * FROM c WHERE c.tenantId = @tenantId"
        orders = cosmos_client.query_items(
            'Orders',
            orders_query,
            [{"name": "@tenantId", "value": tenant_id}],
            partition_key=tenant_id
        )
        
        total_orders = len(orders)
        total_revenue = sum(o.get('totalAmount', 0) for o in orders)
        
        # Calculate storage usage (approximate)
        import json
        storage_used = 0
        for product in products:
            storage_used += len(json.dumps(product).encode('utf-8'))
        for order in orders:
            storage_used += len(json.dumps(order).encode('utf-8'))
        
        # Convert to KB
        storage_used_kb = storage_used // 1024
        
        # Create or update analytics record
        analytics_id = f"analytics-{tenant_id}"
        
        try:
            # Try to get existing analytics
            existing_analytics = cosmos_client.read_item('Analytics', analytics_id, tenant_id)
            
            # Update existing record
            existing_analytics['totalOrders'] = total_orders
            existing_analytics['totalRevenue'] = round(total_revenue, 2)
            existing_analytics['totalProducts'] = total_products
            existing_analytics['activeProducts'] = active_products
            existing_analytics['storageUsed'] = storage_used_kb
            existing_analytics['lastUpdated'] = get_current_timestamp()
            
            updated_analytics = cosmos_client.update_item('Analytics', existing_analytics)
            return updated_analytics
        
        except:
            # Create new analytics record
            new_analytics = Analytics(analytics_id, tenant_id)
            new_analytics.totalOrders = total_orders
            new_analytics.totalRevenue = round(total_revenue, 2)
            new_analytics.totalProducts = total_products
            new_analytics.activeProducts = active_products
            new_analytics.storageUsed = storage_used_kb
            
            created_analytics = cosmos_client.create_item('Analytics', new_analytics.to_dict())
            return created_analytics
    
    except Exception as e:
        logger.error(f"Error calculating analytics: {str(e)}")
        raise


def calculate_days_since(iso_timestamp: str) -> int:
    """
    Calculate number of days since a given timestamp.
    
    Args:
        iso_timestamp: ISO format timestamp string
    
    Returns:
        Number of days (integer)
    """
    try:
        from datetime import datetime
        created_date = datetime.fromisoformat(iso_timestamp.replace('Z', '+00:00'))
        current_date = datetime.utcnow()
        delta = current_date - created_date
        return delta.days
    except:
        return 0
