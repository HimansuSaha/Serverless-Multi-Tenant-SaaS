"""
Cosmos DB Client Manager
This module provides a singleton client for connecting to Azure Cosmos DB.
It manages database and container connections used across all functions.
"""

import os
import logging
from azure.cosmos import CosmosClient, PartitionKey, exceptions

# Configure logging for debugging
logger = logging.getLogger(__name__)


class CosmosDBClient:
    """
    Singleton class to manage Cosmos DB connections.
    This ensures we reuse connections across function invocations for better performance.
    """
    
    _instance = None
    _client = None
    _database = None
    
    def __new__(cls):
        """Singleton pattern - only create one instance"""
        if cls._instance is None:
            cls._instance = super(CosmosDBClient, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize Cosmos DB client with configuration from environment variables"""
        if self._client is None:
            try:
                # Read connection details from environment variables
                endpoint = os.environ.get('COSMOS_DB_ENDPOINT')
                key = os.environ.get('COSMOS_DB_KEY')
                database_name = os.environ.get('COSMOS_DB_DATABASE', 'MultiTenantSaaS')
                
                if not endpoint or not key:
                    raise ValueError("Cosmos DB credentials not configured in environment variables")
                
                # Create Cosmos DB client
                self._client = CosmosClient(endpoint, key)
                
                # Get database reference (create if it doesn't exist)
                self._database = self._client.get_database_client(database_name)
                
                logger.info(f"Successfully connected to Cosmos DB: {database_name}")
                
            except Exception as e:
                logger.error(f"Failed to initialize Cosmos DB client: {str(e)}")
                raise
    
    def get_container(self, container_name: str, partition_key: str = '/tenantId'):
        """
        Get a container client for the specified container.
        
        Args:
            container_name: Name of the container (e.g., 'Tenants', 'Products')
            partition_key: Partition key path (default: '/tenantId' for multi-tenancy)
        
        Returns:
            Container client object for performing CRUD operations
        """
        try:
            # Get or create container with the specified partition key
            container = self._database.get_container_client(container_name)
            return container
        except exceptions.CosmosResourceNotFoundError:
            logger.warning(f"Container '{container_name}' not found. Creating it now...")
            # If container doesn't exist, create it
            container = self._database.create_container(
                id=container_name,
                partition_key=PartitionKey(path=partition_key)
            )
            logger.info(f"Created container: {container_name}")
            return container
        except Exception as e:
            logger.error(f"Error accessing container '{container_name}': {str(e)}")
            raise
    
    def create_item(self, container_name: str, item: dict):
        """
        Create a new item in the specified container.
        
        Args:
            container_name: Name of the container
            item: Dictionary containing the item data
        
        Returns:
            The created item with system properties added by Cosmos DB
        """
        try:
            container = self.get_container(container_name)
            created_item = container.create_item(body=item)
            logger.info(f"Created item in '{container_name}' with id: {item.get('id')}")
            return created_item
        except exceptions.CosmosResourceExistsError:
            logger.error(f"Item with id '{item.get('id')}' already exists")
            raise ValueError(f"Item with id '{item.get('id')}' already exists")
        except Exception as e:
            logger.error(f"Error creating item: {str(e)}")
            raise
    
    def read_item(self, container_name: str, item_id: str, partition_key: str):
        """
        Read a single item by its ID and partition key.
        
        Args:
            container_name: Name of the container
            item_id: Unique identifier of the item
            partition_key: Partition key value (usually tenantId)
        
        Returns:
            The item if found, None otherwise
        """
        try:
            container = self.get_container(container_name)
            item = container.read_item(item=item_id, partition_key=partition_key)
            logger.info(f"Read item '{item_id}' from '{container_name}'")
            return item
        except exceptions.CosmosResourceNotFoundError:
            logger.warning(f"Item '{item_id}' not found in '{container_name}'")
            return None
        except Exception as e:
            logger.error(f"Error reading item: {str(e)}")
            raise
    
    def query_items(self, container_name: str, query: str, parameters: list = None, partition_key: str = None):
        """
        Query items using SQL-like syntax.
        
        Args:
            container_name: Name of the container
            query: SQL query string (e.g., "SELECT * FROM c WHERE c.tenantId = @tenantId")
            parameters: List of parameter dictionaries for parameterized queries
            partition_key: Optional partition key to limit query scope (improves performance)
        
        Returns:
            List of items matching the query
        """
        try:
            container = self.get_container(container_name)
            
            # Prepare query parameters
            query_params = []
            if parameters:
                query_params = parameters
            
            # Execute query with optional partition key for better performance
            if partition_key:
                items = list(container.query_items(
                    query=query,
                    parameters=query_params,
                    partition_key=partition_key,
                    enable_cross_partition_query=False
                ))
            else:
                items = list(container.query_items(
                    query=query,
                    parameters=query_params,
                    enable_cross_partition_query=True
                ))
            
            logger.info(f"Query returned {len(items)} items from '{container_name}'")
            return items
        except Exception as e:
            logger.error(f"Error querying items: {str(e)}")
            raise
    
    def update_item(self, container_name: str, item: dict):
        """
        Update (replace) an existing item.
        
        Args:
            container_name: Name of the container
            item: Complete item dictionary with updated values
        
        Returns:
            The updated item
        """
        try:
            container = self.get_container(container_name)
            updated_item = container.replace_item(item=item['id'], body=item)
            logger.info(f"Updated item '{item['id']}' in '{container_name}'")
            return updated_item
        except exceptions.CosmosResourceNotFoundError:
            logger.error(f"Item '{item.get('id')}' not found for update")
            raise ValueError(f"Item '{item.get('id')}' not found")
        except Exception as e:
            logger.error(f"Error updating item: {str(e)}")
            raise
    
    def delete_item(self, container_name: str, item_id: str, partition_key: str):
        """
        Delete an item by its ID and partition key.
        
        Args:
            container_name: Name of the container
            item_id: Unique identifier of the item
            partition_key: Partition key value (usually tenantId)
        """
        try:
            container = self.get_container(container_name)
            container.delete_item(item=item_id, partition_key=partition_key)
            logger.info(f"Deleted item '{item_id}' from '{container_name}'")
        except exceptions.CosmosResourceNotFoundError:
            logger.warning(f"Item '{item_id}' not found for deletion")
            raise ValueError(f"Item '{item_id}' not found")
        except Exception as e:
            logger.error(f"Error deleting item: {str(e)}")
            raise


# Export singleton instance for easy import
cosmos_client = CosmosDBClient()
