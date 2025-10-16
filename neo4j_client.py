"""
Neo4j Client for Knowledge Graph operations
Handles connection, node/relationship creation, and batch operations
"""

import os
from typing import Dict, List, Any, Optional
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()


class Neo4jClient:
    """Neo4j client for knowledge graph operations"""
    
    def __init__(self):
        self.uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        self.user = os.getenv("NEO4J_USER", "neo4j")
        self.password = os.getenv("NEO4J_PASSWORD", "password")
        self.driver = None
    
    def connect(self):
        """Connect to Neo4j database"""
        try:
            self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
            # Test connection
            with self.driver.session() as session:
                result = session.run("RETURN 1")
                result.single()
            print("Successfully connected to Neo4j")
        except Exception as e:
            print(f"Failed to connect to Neo4j: {e}")
            raise
    
    def close(self):
        """Close Neo4j connection"""
        if self.driver:
            self.driver.close()
    
    def clear_database(self):
        """Clear only Instance nodes and their relationships, preserve Class nodes"""
        with self.driver.session() as session:
            session.run("MATCH (n:Instance) DETACH DELETE n")
        print("Instance data cleared, Class definitions preserved")
    
    def batch_create_nodes(self, entities: List[Dict]) -> int:
        """
        Create multiple instance nodes and connect them to their classes
        
        Args:
            entities: List of entity dictionaries
            
        Returns:
            Number of successfully created nodes
        """
        success_count = 0
        
        with self.driver.session() as session:
            for entity in entities:
                try:
                    node_id = entity["id"]
                    node_type = entity["type"]
                    properties = entity["properties"].copy()
                    properties["id"] = node_id
                    properties["type"] = node_type
                    
                    # 1. Create Instance node
                    query = """
                    MERGE (n:Instance {id: $id})
                    SET n += $properties
                    RETURN n
                    """
                    
                    session.run(query, id=node_id, properties=properties)
                    
                    # 2. Create Class node if it doesn't exist
                    class_create_query = """
                    MERGE (c:Class {name: $type})
                    SET c.id = $type
                    RETURN c
                    """
                    
                    session.run(class_create_query, type=node_type)
                    
                    # 3. Connect Instance to Class
                    class_connect_query = """
                    MATCH (n:Instance {id: $id})
                    MATCH (c:Class {name: $type})
                    MERGE (n)-[:INSTANCE_OF]->(c)
                    RETURN n, c
                    """
                    
                    session.run(class_connect_query, id=node_id, type=node_type)
                    success_count += 1
                except Exception as e:
                    print(f"Error creating node {entity['id']}: {e}")
        
        print(f"Created {success_count}/{len(entities)} instance nodes with class connections")
        return success_count
    
    def batch_create_relationships(self, relationships: List[Dict]) -> int:
        """
        Create multiple relationships between Instance nodes
        
        Args:
            relationships: List of relationship dictionaries
            
        Returns:
            Number of successfully created relationships
        """
        success_count = 0
        
        with self.driver.session() as session:
            for rel in relationships:
                try:
                    source_id = rel["source_id"]
                    target_id = rel["target_id"]
                    rel_type = rel["type"]
                    properties = rel["properties"]
                    
                    query = f"""
                    MATCH (a:Instance {{id: $source_id}}), (b:Instance {{id: $target_id}})
                    MERGE (a)-[r:{rel_type}]->(b)
                    SET r += $properties
                    RETURN r
                    """
                    
                    result = session.run(query, 
                                       source_id=source_id, 
                                       target_id=target_id, 
                                       properties=properties)
                    if result.single():
                        success_count += 1
                except Exception as e:
                    print(f"Error creating relationship {rel['source_id']}->{rel['target_id']}: {e}")
        
        print(f"Created {success_count}/{len(relationships)} instance relationships")
        return success_count
    
    def execute_cypher(self, query: str, parameters: Dict = None) -> List[Dict]:
        """
        Execute a Cypher query and return results
        
        Args:
            query: Cypher query string
            parameters: Query parameters
            
        Returns:
            List of result records
        """
        with self.driver.session() as session:
            result = session.run(query, parameters or {})
            return [record.data() for record in result]
    
    def get_node_count(self) -> int:
        """Get total number of nodes in the database"""
        result = self.execute_cypher("MATCH (n) RETURN count(n) as count")
        return result[0]["count"] if result else 0
    
    def get_relationship_count(self) -> int:
        """Get total number of relationships in the database"""
        result = self.execute_cypher("MATCH ()-[r]->() RETURN count(r) as count")
        return result[0]["count"] if result else 0
    
    def get_node_types(self) -> List[Dict]:
        """Get list of node types and their counts"""
        query = """
        MATCH (n)
        RETURN labels(n)[0] as type, count(n) as count
        ORDER BY count DESC
        """
        return self.execute_cypher(query)
    
    def get_relationship_types(self) -> List[Dict]:
        """Get list of relationship types and their counts"""
        query = """
        MATCH ()-[r]->()
        RETURN type(r) as type, count(r) as count
        ORDER BY count DESC
        """
        return self.execute_cypher(query)
    


