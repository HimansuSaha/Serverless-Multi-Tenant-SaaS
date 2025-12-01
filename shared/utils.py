"""
Utility Functions
Common helper functions used across all Azure Functions.
"""

import json
import logging
import uuid
from datetime import datetime
from typing import Any, Dict

logger = logging.getLogger(__name__)


def generate_id() -> str:
    """
    Generate a unique identifier using UUID4.
    Used for creating IDs for tenants, products, orders, etc.
    
    Returns:
        String representation of a UUID
    """
    return str(uuid.uuid4())


def create_response(status_code: int, body: Any, headers: Dict[str, str] = None) -> Dict:
    """
    Create a standardized HTTP response for Azure Functions.
    
    Args:
        status_code: HTTP status code (200, 400, 404, 500, etc.)
        body: Response body (will be JSON serialized)
        headers: Optional HTTP headers
    
    Returns:
        Dictionary containing statusCode, body, and headers
    """
    default_headers = {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',  # For CORS support
        'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type, Authorization'
    }
    
    if headers:
        default_headers.update(headers)
    
    return {
        'statusCode': status_code,
        'body': json.dumps(body, ensure_ascii=False, indent=2),
        'headers': default_headers
    }


def success_response(data: Any, message: str = "Success") -> Dict:
    """
    Create a success response (HTTP 200).
    
    Args:
        data: Data to return in the response
        message: Optional success message
    
    Returns:
        Response dictionary with status 200
    """
    return create_response(200, {
        'success': True,
        'message': message,
        'data': data,
        'timestamp': datetime.utcnow().isoformat()
    })


def created_response(data: Any, message: str = "Resource created successfully") -> Dict:
    """
    Create a resource created response (HTTP 201).
    
    Args:
        data: The created resource data
        message: Optional creation message
    
    Returns:
        Response dictionary with status 201
    """
    return create_response(201, {
        'success': True,
        'message': message,
        'data': data,
        'timestamp': datetime.utcnow().isoformat()
    })


def error_response(status_code: int, error_message: str, details: Any = None) -> Dict:
    """
    Create an error response.
    
    Args:
        status_code: HTTP error status code (400, 404, 500, etc.)
        error_message: Human-readable error message
        details: Optional additional error details
    
    Returns:
        Response dictionary with error information
    """
    error_body = {
        'success': False,
        'error': error_message,
        'timestamp': datetime.utcnow().isoformat()
    }
    
    if details:
        error_body['details'] = details
    
    return create_response(status_code, error_body)


def bad_request_response(message: str, details: Any = None) -> Dict:
    """Create a 400 Bad Request response"""
    return error_response(400, message, details)


def not_found_response(resource: str = "Resource") -> Dict:
    """Create a 404 Not Found response"""
    return error_response(404, f"{resource} not found")


def server_error_response(message: str = "Internal server error") -> Dict:
    """Create a 500 Internal Server Error response"""
    return error_response(500, message)


def parse_request_body(req) -> Dict:
    """
    Parse JSON body from HTTP request.
    
    Args:
        req: Azure Functions HTTP request object
    
    Returns:
        Parsed JSON as dictionary, or None if parsing fails
    """
    try:
        body = req.get_json()
        logger.info("Successfully parsed request body")
        return body
    except ValueError as e:
        logger.error(f"Failed to parse request body: {str(e)}")
        return None


def get_query_param(req, param_name: str, default: Any = None) -> Any:
    """
    Get a query parameter from the request.
    
    Args:
        req: Azure Functions HTTP request object
        param_name: Name of the query parameter
        default: Default value if parameter is not found
    
    Returns:
        Parameter value or default
    """
    return req.params.get(param_name, default)


def get_route_param(req, param_name: str) -> str:
    """
    Get a route parameter from the request.
    
    Args:
        req: Azure Functions HTTP request object
        param_name: Name of the route parameter
    
    Returns:
        Parameter value or None
    """
    return req.route_params.get(param_name)


def validate_required_fields(data: Dict, required_fields: list) -> tuple:
    """
    Validate that all required fields are present in the data.
    
    Args:
        data: Dictionary to validate
        required_fields: List of required field names
    
    Returns:
        Tuple of (is_valid: bool, missing_fields: list)
    """
    if not data:
        return False, required_fields
    
    missing_fields = [field for field in required_fields if field not in data or data[field] is None]
    
    is_valid = len(missing_fields) == 0
    return is_valid, missing_fields


def sanitize_string(value: str, max_length: int = 255) -> str:
    """
    Sanitize a string by trimming and limiting length.
    
    Args:
        value: String to sanitize
        max_length: Maximum allowed length
    
    Returns:
        Sanitized string
    """
    if not value:
        return ""
    
    # Trim whitespace
    sanitized = value.strip()
    
    # Limit length
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length]
    
    return sanitized


def log_request(req, function_name: str):
    """
    Log incoming request details for debugging.
    
    Args:
        req: Azure Functions HTTP request object
        function_name: Name of the function handling the request
    """
    logger.info(f"=== {function_name} ===")
    logger.info(f"Method: {req.method}")
    logger.info(f"URL: {req.url}")
    logger.info(f"Headers: {dict(req.headers)}")
    logger.info(f"Params: {dict(req.params)}")


def calculate_storage_size(item: Dict) -> int:
    """
    Estimate storage size of an item in bytes.
    
    Args:
        item: Dictionary representing the item
    
    Returns:
        Approximate size in bytes
    """
    json_str = json.dumps(item)
    return len(json_str.encode('utf-8'))


def get_current_timestamp() -> str:
    """
    Get current UTC timestamp in ISO format.
    
    Returns:
        ISO formatted timestamp string
    """
    return datetime.utcnow().isoformat()


def update_analytics_counter(cosmos_client, tenant_id: str, metric: str, increment: int = 1):
    """
    Update an analytics counter for a tenant.
    This is a helper to track usage metrics.
    
    Args:
        cosmos_client: CosmosDB client instance
        tenant_id: Tenant identifier
        metric: Metric name to increment
        increment: Amount to increment by (default: 1)
    """
    try:
        # This is a simplified version - in production, you'd want atomic updates
        analytics_id = f"analytics-{tenant_id}"
        
        # Try to get existing analytics
        existing = cosmos_client.read_item('Analytics', analytics_id, tenant_id)
        
        if existing:
            # Update the metric
            if metric in existing:
                existing[metric] += increment
            existing['lastUpdated'] = get_current_timestamp()
            cosmos_client.update_item('Analytics', existing)
        
        logger.info(f"Updated analytics for tenant {tenant_id}: {metric} += {increment}")
    except Exception as e:
        # Don't fail the main operation if analytics update fails
        logger.warning(f"Failed to update analytics: {str(e)}")
