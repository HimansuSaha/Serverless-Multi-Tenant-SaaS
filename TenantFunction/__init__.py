"""
Tenant Management Azure Function
Handles tenant registration and management operations.

Endpoints:
- POST /api/tenant - Register a new tenant
- GET /api/tenant/{tenantId} - Get tenant details
- GET /api/tenants - List all tenants (admin function)
"""

import logging
import azure.functions as func
from shared.cosmos_client import cosmos_client
from shared.models import Tenant, PlanType, validate_email
from shared.utils import (
    generate_id, parse_request_body, get_route_param,
    success_response, created_response, bad_request_response,
    not_found_response, server_error_response, validate_required_fields,
    sanitize_string, log_request
)

# Configure logging
logger = logging.getLogger(__name__)


def main(req: func.HttpRequest) -> func.HttpResponse:
    """
    Main entry point for the Tenant Azure Function.
    Routes requests based on HTTP method.
    """
    try:
        # Log request details for debugging
        log_request(req, "TenantFunction")
        
        # Route based on HTTP method
        if req.method == 'POST':
            return handle_create_tenant(req)
        elif req.method == 'GET':
            tenant_id = get_route_param(req, 'tenantId')
            if tenant_id:
                return handle_get_tenant(req, tenant_id)
            else:
                return handle_list_tenants(req)
        else:
            return func.HttpResponse(
                **bad_request_response(f"Method {req.method} not supported")
            )
    
    except Exception as e:
        logger.error(f"Unhandled exception: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"An unexpected error occurred: {str(e)}")
        )


def handle_create_tenant(req: func.HttpRequest) -> func.HttpResponse:
    """
    Handle POST request to create a new tenant.
    
    Required fields:
    - name: Tenant/organization name
    - email: Primary contact email
    - plan: Subscription plan (free, basic, premium, enterprise)
    """
    try:
        # Parse request body
        body = parse_request_body(req)
        if not body:
            return func.HttpResponse(
                **bad_request_response("Invalid JSON in request body")
            )
        
        # Validate required fields
        required_fields = ['name', 'email', 'plan']
        is_valid, missing_fields = validate_required_fields(body, required_fields)
        if not is_valid:
            return func.HttpResponse(
                **bad_request_response(
                    "Missing required fields",
                    {"missing_fields": missing_fields}
                )
            )
        
        # Extract and sanitize input
        name = sanitize_string(body['name'], 100)
        email = sanitize_string(body['email'].lower(), 255)
        plan = body['plan'].lower()
        
        # Validate email format
        if not validate_email(email):
            return func.HttpResponse(
                **bad_request_response("Invalid email format")
            )
        
        # Validate plan type
        valid_plans = [p.value for p in PlanType]
        if plan not in valid_plans:
            return func.HttpResponse(
                **bad_request_response(
                    f"Invalid plan type. Must be one of: {', '.join(valid_plans)}"
                )
            )
        
        # Check if email already exists
        existing_query = "SELECT * FROM c WHERE c.email = @email"
        existing_tenants = cosmos_client.query_items(
            'Tenants',
            existing_query,
            [{"name": "@email", "value": email}]
        )
        
        if existing_tenants:
            return func.HttpResponse(
                **bad_request_response(
                    "A tenant with this email already exists",
                    {"tenantId": existing_tenants[0]['id']}
                )
            )
        
        # Generate unique tenant ID
        tenant_id = generate_id()
        
        # Create tenant object
        tenant = Tenant(
            tenant_id=tenant_id,
            name=name,
            email=email,
            plan=plan
        )
        
        # Add optional metadata if provided
        if 'metadata' in body:
            tenant.metadata = body['metadata']
        
        # Save to Cosmos DB
        created_tenant = cosmos_client.create_item('Tenants', tenant.to_dict())
        
        logger.info(f"Successfully created tenant: {tenant_id}")
        
        # Return success response with tenant details
        return func.HttpResponse(
            **created_response(
                created_tenant,
                f"Tenant '{name}' registered successfully"
            )
        )
    
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        return func.HttpResponse(
            **bad_request_response(str(e))
        )
    except Exception as e:
        logger.error(f"Error creating tenant: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"Failed to create tenant: {str(e)}")
        )


def handle_get_tenant(req: func.HttpRequest, tenant_id: str) -> func.HttpResponse:
    """
    Handle GET request to retrieve tenant details by ID.
    
    Args:
        tenant_id: Unique identifier of the tenant
    """
    try:
        # Validate tenant ID
        if not tenant_id or len(tenant_id) == 0:
            return func.HttpResponse(
                **bad_request_response("Tenant ID is required")
            )
        
        # Retrieve tenant from Cosmos DB
        tenant = cosmos_client.read_item('Tenants', tenant_id, tenant_id)
        
        if not tenant:
            return func.HttpResponse(
                **not_found_response("Tenant")
            )
        
        logger.info(f"Retrieved tenant: {tenant_id}")
        
        # Return tenant details
        return func.HttpResponse(
            **success_response(tenant, "Tenant retrieved successfully")
        )
    
    except Exception as e:
        logger.error(f"Error retrieving tenant: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"Failed to retrieve tenant: {str(e)}")
        )


def handle_list_tenants(req: func.HttpRequest) -> func.HttpResponse:
    """
    Handle GET request to list all tenants.
    
    Query parameters:
    - plan: Filter by subscription plan (optional)
    - status: Filter by tenant status (optional)
    - limit: Maximum number of results (default: 100)
    """
    try:
        # Get query parameters
        plan_filter = req.params.get('plan')
        status_filter = req.params.get('status')
        limit = int(req.params.get('limit', 100))
        
        # Build query
        query = "SELECT * FROM c WHERE c.id != ''"
        parameters = []
        
        # Add plan filter if provided
        if plan_filter:
            query += " AND c.plan = @plan"
            parameters.append({"name": "@plan", "value": plan_filter.lower()})
        
        # Add status filter if provided
        if status_filter:
            query += " AND c.status = @status"
            parameters.append({"name": "@status", "value": status_filter.lower()})
        
        # Execute query
        tenants = cosmos_client.query_items('Tenants', query, parameters)
        
        # Apply limit
        tenants = tenants[:limit]
        
        logger.info(f"Retrieved {len(tenants)} tenants")
        
        # Return list of tenants
        return func.HttpResponse(
            **success_response(
                {
                    "tenants": tenants,
                    "count": len(tenants)
                },
                f"Retrieved {len(tenants)} tenant(s)"
            )
        )
    
    except ValueError as e:
        logger.error(f"Invalid query parameter: {str(e)}")
        return func.HttpResponse(
            **bad_request_response("Invalid query parameters")
        )
    except Exception as e:
        logger.error(f"Error listing tenants: {str(e)}", exc_info=True)
        return func.HttpResponse(
            **server_error_response(f"Failed to list tenants: {str(e)}")
        )
