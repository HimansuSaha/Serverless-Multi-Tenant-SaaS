"""
Product Management Azure Function
Handles CRUD operations for tenant products.

Endpoints:
- POST /api/product - Create a new product
- GET /api/product/{tenantId}/{productId} - Get product details
- GET /api/products/{tenantId} - List tenant's products
- PUT /api/product - Update a product
- DELETE /api/product/{tenantId}/{productId} - Delete a product
"""

import logging
import azure.functions as func
from shared.cosmos_client import cosmos_client
from shared.models import Product, validate_price, validate_tenant_id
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
    Main entry point for the Product Azure Function.
    Routes requests based on HTTP method.
    """
    try:
        # Log request details for debugging
        log_request(req, "ProductFunction")
        
        # Route based on HTTP method
        if req.method == 'POST':
            return handle_create_product(req)
        elif req.method == 'GET':
            tenant_id = get_route_param(req, 'tenantId')
            product_id = get_route_param(req, 'productId')
            
            if tenant_id and product_id:
                return handle_get_product(req, tenant_id, product_id)
            elif tenant_id:
                return handle_list_products(req, tenant_id)
            else:
                return func.HttpResponse(
                    **bad_request_response("Tenant ID is required")
                )
        elif req.method == 'PUT':
            return handle_update_product(req)
        elif req.method == 'DELETE':
            tenant_id = get_route_param(req, 'tenantId')
            product_id = get_route_param(req, 'productId')
            
            if not tenant_id or not product_id:
                return func.HttpResponse(
                    **bad_request_response("Tenant ID and Product ID are required")
                )
            
            return handle_delete_product(req, tenant_id, product_id)
        else:
            return func.HttpResponse(
                **bad_request_response(f"Method {req.method} not supported")
            )
    
    except Exception as e:
        logger.error(f"Unhandled exception: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"An unexpected error occurred: {str(e)}")
        )


def handle_create_product(req: func.HttpRequest) -> func.HttpResponse:
    """
    Handle POST request to create a new product.
    
    Required fields:
    - tenantId: Owner tenant's ID
    - name: Product name
    - description: Product description
    - price: Unit price
    - stock: Available quantity
    """
    try:
        # Parse request body
        body = parse_request_body(req)
        if not body:
            return func.HttpResponse(
                **bad_request_response("Invalid JSON in request body")
            )
        
        # Validate required fields
        required_fields = ['tenantId', 'name', 'description', 'price', 'stock']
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
        name = sanitize_string(body['name'], 200)
        description = sanitize_string(body['description'], 1000)
        price = float(body['price'])
        stock = int(body['stock'])
        
        # Validate tenant exists
        if not validate_tenant_id(tenant_id):
            return func.HttpResponse(
                **bad_request_response("Invalid tenant ID")
            )
        
        # Verify tenant exists
        tenant = cosmos_client.read_item('Tenants', tenant_id, tenant_id)
        if not tenant:
            return func.HttpResponse(
                **not_found_response("Tenant")
            )
        
        # Validate price and stock
        if not validate_price(price):
            return func.HttpResponse(
                **bad_request_response("Price must be greater than 0")
            )
        
        if stock < 0:
            return func.HttpResponse(
                **bad_request_response("Stock cannot be negative")
            )
        
        # Generate unique product ID
        product_id = generate_id()
        
        # Create product object
        product = Product(
            product_id=product_id,
            tenant_id=tenant_id,
            name=name,
            description=description,
            price=price,
            stock=stock
        )
        
        # Add optional fields if provided
        if 'category' in body:
            product.category = sanitize_string(body['category'], 100)
        
        if 'tags' in body and isinstance(body['tags'], list):
            product.tags = [sanitize_string(tag, 50) for tag in body['tags'][:10]]
        
        # Save to Cosmos DB
        created_product = cosmos_client.create_item('Products', product.to_dict())
        
        logger.info(f"Successfully created product: {product_id} for tenant: {tenant_id}")
        
        # Return success response with product details
        return func.HttpResponse(
            **created_response(
                created_product,
                f"Product '{name}' created successfully"
            )
        )
    
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        return func.HttpResponse(
            **bad_request_response(f"Invalid data: {str(e)}")
        )
    except Exception as e:
        logger.error(f"Error creating product: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"Failed to create product: {str(e)}")
        )


def handle_get_product(req: func.HttpRequest, tenant_id: str, product_id: str) -> func.HttpResponse:
    """
    Handle GET request to retrieve product details.
    
    Args:
        tenant_id: Tenant's unique identifier
        product_id: Product's unique identifier
    """
    try:
        # Retrieve product from Cosmos DB
        # Note: Using tenantId as partition key ensures tenant isolation
        product = cosmos_client.read_item('Products', product_id, tenant_id)
        
        if not product:
            return func.HttpResponse(
                **not_found_response("Product")
            )
        
        logger.info(f"Retrieved product: {product_id} for tenant: {tenant_id}")
        
        # Return product details
        return func.HttpResponse(
            **success_response(product, "Product retrieved successfully")
        )
    
    except Exception as e:
        logger.error(f"Error retrieving product: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"Failed to retrieve product: {str(e)}")
        )


def handle_list_products(req: func.HttpRequest, tenant_id: str) -> func.HttpResponse:
    """
    Handle GET request to list all products for a tenant.
    
    Args:
        tenant_id: Tenant's unique identifier
    
    Query parameters:
    - category: Filter by category (optional)
    - active: Filter by active status (optional)
    - minPrice: Minimum price filter (optional)
    - maxPrice: Maximum price filter (optional)
    """
    try:
        # Build query to get all products for this tenant
        query = "SELECT * FROM c WHERE c.tenantId = @tenantId"
        parameters = [{"name": "@tenantId", "value": tenant_id}]
        
        # Add optional filters
        category_filter = req.params.get('category')
        if category_filter:
            query += " AND c.category = @category"
            parameters.append({"name": "@category", "value": category_filter})
        
        active_filter = req.params.get('active')
        if active_filter:
            is_active = active_filter.lower() == 'true'
            query += " AND c.isActive = @isActive"
            parameters.append({"name": "@isActive", "value": is_active})
        
        # Execute query with partition key for better performance
        products = cosmos_client.query_items(
            'Products',
            query,
            parameters,
            partition_key=tenant_id
        )
        
        # Apply price filters in code (if needed)
        min_price = req.params.get('minPrice')
        max_price = req.params.get('maxPrice')
        
        if min_price or max_price:
            filtered_products = []
            for product in products:
                price = product.get('price', 0)
                if min_price and price < float(min_price):
                    continue
                if max_price and price > float(max_price):
                    continue
                filtered_products.append(product)
            products = filtered_products
        
        logger.info(f"Retrieved {len(products)} products for tenant: {tenant_id}")
        
        # Return list of products
        return func.HttpResponse(
            **success_response(
                {
                    "products": products,
                    "count": len(products),
                    "tenantId": tenant_id
                },
                f"Retrieved {len(products)} product(s)"
            )
        )
    
    except Exception as e:
        logger.error(f"Error listing products: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"Failed to list products: {str(e)}")
        )


def handle_update_product(req: func.HttpRequest) -> func.HttpResponse:
    """
    Handle PUT request to update a product.
    
    Required fields:
    - id: Product ID
    - tenantId: Tenant ID
    
    Optional fields (any fields to update):
    - name, description, price, stock, category, tags, isActive
    """
    try:
        # Parse request body
        body = parse_request_body(req)
        if not body:
            return func.HttpResponse(
                **bad_request_response("Invalid JSON in request body")
            )
        
        # Validate required fields
        required_fields = ['id', 'tenantId']
        is_valid, missing_fields = validate_required_fields(body, required_fields)
        if not is_valid:
            return func.HttpResponse(
                **bad_request_response(
                    "Missing required fields",
                    {"missing_fields": missing_fields}
                )
            )
        
        product_id = body['id']
        tenant_id = body['tenantId']
        
        # Retrieve existing product
        existing_product = cosmos_client.read_item('Products', product_id, tenant_id)
        if not existing_product:
            return func.HttpResponse(
                **not_found_response("Product")
            )
        
        # Update fields if provided
        if 'name' in body:
            existing_product['name'] = sanitize_string(body['name'], 200)
        
        if 'description' in body:
            existing_product['description'] = sanitize_string(body['description'], 1000)
        
        if 'price' in body:
            price = float(body['price'])
            if not validate_price(price):
                return func.HttpResponse(
                    **bad_request_response("Price must be greater than 0")
                )
            existing_product['price'] = price
        
        if 'stock' in body:
            stock = int(body['stock'])
            if stock < 0:
                return func.HttpResponse(
                    **bad_request_response("Stock cannot be negative")
                )
            existing_product['stock'] = stock
        
        if 'category' in body:
            existing_product['category'] = sanitize_string(body['category'], 100)
        
        if 'tags' in body and isinstance(body['tags'], list):
            existing_product['tags'] = [sanitize_string(tag, 50) for tag in body['tags'][:10]]
        
        if 'isActive' in body:
            existing_product['isActive'] = bool(body['isActive'])
        
        # Update timestamp
        existing_product['updatedAt'] = get_current_timestamp()
        
        # Save updated product
        updated_product = cosmos_client.update_item('Products', existing_product)
        
        logger.info(f"Successfully updated product: {product_id}")
        
        # Return success response
        return func.HttpResponse(
            **success_response(updated_product, "Product updated successfully")
        )
    
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        return func.HttpResponse(
            **bad_request_response(f"Invalid data: {str(e)}")
        )
    except Exception as e:
        logger.error(f"Error updating product: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"Failed to update product: {str(e)}")
        )


def handle_delete_product(req: func.HttpRequest, tenant_id: str, product_id: str) -> func.HttpResponse:
    """
    Handle DELETE request to delete a product.
    
    Args:
        tenant_id: Tenant's unique identifier
        product_id: Product's unique identifier
    """
    try:
        # Delete product from Cosmos DB
        cosmos_client.delete_item('Products', product_id, tenant_id)
        
        logger.info(f"Successfully deleted product: {product_id} for tenant: {tenant_id}")
        
        # Return success response
        return func.HttpResponse(
            **success_response(
                {"productId": product_id, "tenantId": tenant_id},
                "Product deleted successfully"
            )
        )
    
    except ValueError as e:
        # Product not found
        return func.HttpResponse(
            **not_found_response("Product")
        )
    except Exception as e:
        logger.error(f"Error deleting product: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"Failed to delete product: {str(e)}")
        )
