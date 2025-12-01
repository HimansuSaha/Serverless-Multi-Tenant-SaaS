"""
Order Management Azure Function
Handles order creation and management.

Endpoints:
- POST /api/order - Create a new order
- GET /api/order/{tenantId}/{orderId} - Get order details
- GET /api/orders/{tenantId} - List tenant's orders
- PUT /api/order/{tenantId}/{orderId}/status - Update order status
"""

import logging
import azure.functions as func
from shared.cosmos_client import cosmos_client
from shared.models import Order, OrderStatus, validate_quantity
from shared.utils import (
    generate_id, parse_request_body, get_route_param,
    success_response, created_response, bad_request_response,
    not_found_response, server_error_response, validate_required_fields,
    sanitize_string, log_request, get_current_timestamp
)

# Configure logging
logger = logging.getLogger(__name__)


def main(req: func.HttpRequest) -> func.HttpResponse:
    """
    Main entry point for the Order Azure Function.
    Routes requests based on HTTP method.
    """
    try:
        # Log request details for debugging
        log_request(req, "OrderFunction")
        
        # Route based on HTTP method
        if req.method == 'POST':
            return handle_create_order(req)
        elif req.method == 'GET':
            tenant_id = get_route_param(req, 'tenantId')
            order_id = get_route_param(req, 'orderId')
            
            if tenant_id and order_id:
                return handle_get_order(req, tenant_id, order_id)
            elif tenant_id:
                return handle_list_orders(req, tenant_id)
            else:
                return func.HttpResponse(
                    **bad_request_response("Tenant ID is required")
                )
        elif req.method == 'PUT':
            tenant_id = get_route_param(req, 'tenantId')
            order_id = get_route_param(req, 'orderId')
            
            if not tenant_id or not order_id:
                return func.HttpResponse(
                    **bad_request_response("Tenant ID and Order ID are required")
                )
            
            return handle_update_order_status(req, tenant_id, order_id)
        else:
            return func.HttpResponse(
                **bad_request_response(f"Method {req.method} not supported")
            )
    
    except Exception as e:
        logger.error(f"Unhandled exception: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"An unexpected error occurred: {str(e)}")
        )


def handle_create_order(req: func.HttpRequest) -> func.HttpResponse:
    """
    Handle POST request to create a new order.
    
    Required fields:
    - tenantId: Owner tenant's ID
    - productId: Product being ordered
    - quantity: Number of items
    - customerEmail: Customer's email address
    """
    try:
        # Parse request body
        body = parse_request_body(req)
        if not body:
            return func.HttpResponse(
                **bad_request_response("Invalid JSON in request body")
            )
        
        # Validate required fields
        required_fields = ['tenantId', 'productId', 'quantity', 'customerEmail']
        is_valid, missing_fields = validate_required_fields(body, required_fields)
        if not is_valid:
            return func.HttpResponse(
                **bad_request_response(
                    "Missing required fields",
                    {"missing_fields": missing_fields}
                )
            )
        
        # Extract and sanitize input
        tenant_id = sanitize_string(body['tenantId'])
        product_id = sanitize_string(body['productId'])
        quantity = int(body['quantity'])
        customer_email = sanitize_string(body['customerEmail'].lower(), 255)
        
        # Validate quantity
        if not validate_quantity(quantity):
            return func.HttpResponse(
                **bad_request_response("Quantity must be greater than 0")
            )
        
        # Verify tenant exists
        tenant = cosmos_client.read_item('Tenants', tenant_id, tenant_id)
        if not tenant:
            return func.HttpResponse(
                **not_found_response("Tenant")
            )
        
        # Verify product exists and belongs to this tenant
        product = cosmos_client.read_item('Products', product_id, tenant_id)
        if not product:
            return func.HttpResponse(
                **not_found_response("Product")
            )
        
        # Check if product is active
        if not product.get('isActive', True):
            return func.HttpResponse(
                **bad_request_response("Product is not available for purchase")
            )
        
        # Check stock availability
        available_stock = product.get('stock', 0)
        if available_stock < quantity:
            return func.HttpResponse(
                **bad_request_response(
                    f"Insufficient stock. Available: {available_stock}, Requested: {quantity}"
                )
            )
        
        # Generate unique order ID
        order_id = generate_id()
        
        # Create order object
        order = Order(
            order_id=order_id,
            tenant_id=tenant_id,
            product_id=product_id,
            quantity=quantity,
            customer_email=customer_email
        )
        
        # Calculate total amount
        product_price = product.get('price', 0.0)
        order.totalAmount = product_price * quantity
        
        # Save order to Cosmos DB
        created_order = cosmos_client.create_item('Orders', order.to_dict())
        
        # Update product stock (deduct ordered quantity)
        product['stock'] = available_stock - quantity
        product['updatedAt'] = get_current_timestamp()
        cosmos_client.update_item('Products', product)
        
        # Update analytics (increment order count and revenue)
        try:
            update_tenant_analytics(tenant_id, order.totalAmount)
        except Exception as e:
            logger.warning(f"Failed to update analytics: {str(e)}")
        
        logger.info(f"Successfully created order: {order_id} for tenant: {tenant_id}")
        
        # Return success response with order details
        return func.HttpResponse(
            **created_response(
                created_order,
                f"Order created successfully. Order number: {order.orderNumber}"
            )
        )
    
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        return func.HttpResponse(
            **bad_request_response(f"Invalid data: {str(e)}")
        )
    except Exception as e:
        logger.error(f"Error creating order: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"Failed to create order: {str(e)}")
        )


def handle_get_order(req: func.HttpRequest, tenant_id: str, order_id: str) -> func.HttpResponse:
    """
    Handle GET request to retrieve order details.
    
    Args:
        tenant_id: Tenant's unique identifier
        order_id: Order's unique identifier
    """
    try:
        # Retrieve order from Cosmos DB
        # Note: Using tenantId as partition key ensures tenant isolation
        order = cosmos_client.read_item('Orders', order_id, tenant_id)
        
        if not order:
            return func.HttpResponse(
                **not_found_response("Order")
            )
        
        # Optionally, enrich with product details
        product_id = order.get('productId')
        if product_id:
            try:
                product = cosmos_client.read_item('Products', product_id, tenant_id)
                if product:
                    order['productDetails'] = {
                        'name': product.get('name'),
                        'sku': product.get('sku'),
                        'price': product.get('price')
                    }
            except Exception as e:
                logger.warning(f"Could not fetch product details: {str(e)}")
        
        logger.info(f"Retrieved order: {order_id} for tenant: {tenant_id}")
        
        # Return order details
        return func.HttpResponse(
            **success_response(order, "Order retrieved successfully")
        )
    
    except Exception as e:
        logger.error(f"Error retrieving order: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"Failed to retrieve order: {str(e)}")
        )


def handle_list_orders(req: func.HttpRequest, tenant_id: str) -> func.HttpResponse:
    """
    Handle GET request to list all orders for a tenant.
    
    Args:
        tenant_id: Tenant's unique identifier
    
    Query parameters:
    - status: Filter by order status (optional)
    - customerEmail: Filter by customer email (optional)
    - limit: Maximum number of results (default: 100)
    """
    try:
        # Build query to get all orders for this tenant
        query = "SELECT * FROM c WHERE c.tenantId = @tenantId"
        parameters = [{"name": "@tenantId", "value": tenant_id}]
        
        # Add optional filters
        status_filter = req.params.get('status')
        if status_filter:
            query += " AND c.status = @status"
            parameters.append({"name": "@status", "value": status_filter.lower()})
        
        customer_email_filter = req.params.get('customerEmail')
        if customer_email_filter:
            query += " AND c.customerEmail = @customerEmail"
            parameters.append({"name": "@customerEmail", "value": customer_email_filter.lower()})
        
        # Add ordering (most recent first)
        query += " ORDER BY c.createdAt DESC"
        
        # Execute query with partition key for better performance
        orders = cosmos_client.query_items(
            'Orders',
            query,
            parameters,
            partition_key=tenant_id
        )
        
        # Apply limit
        limit = int(req.params.get('limit', 100))
        orders = orders[:limit]
        
        logger.info(f"Retrieved {len(orders)} orders for tenant: {tenant_id}")
        
        # Calculate summary statistics
        total_revenue = sum(order.get('totalAmount', 0) for order in orders)
        status_counts = {}
        for order in orders:
            status = order.get('status', 'unknown')
            status_counts[status] = status_counts.get(status, 0) + 1
        
        # Return list of orders with summary
        return func.HttpResponse(
            **success_response(
                {
                    "orders": orders,
                    "count": len(orders),
                    "tenantId": tenant_id,
                    "summary": {
                        "totalRevenue": total_revenue,
                        "statusBreakdown": status_counts
                    }
                },
                f"Retrieved {len(orders)} order(s)"
            )
        )
    
    except Exception as e:
        logger.error(f"Error listing orders: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"Failed to list orders: {str(e)}")
        )


def handle_update_order_status(req: func.HttpRequest, tenant_id: str, order_id: str) -> func.HttpResponse:
    """
    Handle PUT request to update order status.
    
    Args:
        tenant_id: Tenant's unique identifier
        order_id: Order's unique identifier
    
    Required fields:
    - status: New status (pending, processing, completed, cancelled, failed)
    """
    try:
        # Parse request body
        body = parse_request_body(req)
        if not body:
            return func.HttpResponse(
                **bad_request_response("Invalid JSON in request body")
            )
        
        # Validate required fields
        if 'status' not in body:
            return func.HttpResponse(
                **bad_request_response("Status is required")
            )
        
        new_status = body['status'].lower()
        
        # Validate status value
        valid_statuses = [s.value for s in OrderStatus]
        if new_status not in valid_statuses:
            return func.HttpResponse(
                **bad_request_response(
                    f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
                )
            )
        
        # Retrieve existing order
        existing_order = cosmos_client.read_item('Orders', order_id, tenant_id)
        if not existing_order:
            return func.HttpResponse(
                **not_found_response("Order")
            )
        
        old_status = existing_order.get('status')
        
        # Update order status
        existing_order['status'] = new_status
        existing_order['updatedAt'] = get_current_timestamp()
        
        # If status is completed, set processedAt timestamp
        if new_status == OrderStatus.COMPLETED:
            existing_order['processedAt'] = get_current_timestamp()
        
        # Save updated order
        updated_order = cosmos_client.update_item('Orders', existing_order)
        
        logger.info(f"Updated order {order_id} status from '{old_status}' to '{new_status}'")
        
        # Return success response
        return func.HttpResponse(
            **success_response(
                updated_order,
                f"Order status updated from '{old_status}' to '{new_status}'"
            )
        )
    
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        return func.HttpResponse(
            **bad_request_response(f"Invalid data: {str(e)}")
        )
    except Exception as e:
        logger.error(f"Error updating order status: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"Failed to update order status: {str(e)}")
        )


def update_tenant_analytics(tenant_id: str, order_amount: float):
    """
    Update analytics counters for a tenant.
    This tracks order count and revenue.
    
    Args:
        tenant_id: Tenant's unique identifier
        order_amount: Amount of the order
    """
    analytics_id = f"analytics-{tenant_id}"
    
    try:
        # Try to get existing analytics
        analytics = cosmos_client.read_item('Analytics', analytics_id, tenant_id)
        
        if analytics:
            # Update existing analytics
            analytics['totalOrders'] = analytics.get('totalOrders', 0) + 1
            analytics['totalRevenue'] = analytics.get('totalRevenue', 0.0) + order_amount
            analytics['lastUpdated'] = get_current_timestamp()
            cosmos_client.update_item('Analytics', analytics)
        else:
            # Create new analytics record
            from shared.models import Analytics
            new_analytics = Analytics(analytics_id, tenant_id)
            new_analytics.totalOrders = 1
            new_analytics.totalRevenue = order_amount
            cosmos_client.create_item('Analytics', new_analytics.to_dict())
        
        logger.info(f"Updated analytics for tenant: {tenant_id}")
    
    except Exception as e:
        logger.error(f"Error updating analytics: {str(e)}")
        raise
