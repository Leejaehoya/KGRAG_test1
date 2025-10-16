"""
RAG Query Module for Knowledge Graph
Converts natural language questions to Cypher queries and generates answers using LLM
"""

import os
from typing import Dict, List, Any, Optional
from openai import OpenAI
from neo4j_client import Neo4jClient
from dotenv import load_dotenv

load_dotenv()


class RAGQueryEngine:
    """RAG-based query engine for knowledge graph"""
    
    def __init__(self, neo4j_client: Neo4jClient):
        self.neo4j_client = neo4j_client
        try:
            self.openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        except Exception as e:
            print(f"Warning: Could not initialize OpenAI client: {e}")
            self.openai_client = None
        
        # Schema information for better query generation
        self.schema_info = self._get_schema_info()
    
    def _get_schema_info(self) -> str:
        """Get detailed schema information from Neo4j for better query generation"""
        try:
            node_types = self.neo4j_client.get_node_types()
            rel_types = self.neo4j_client.get_relationship_types()
            
            # Get sample properties for each node type
            sample_properties = {}
            for nt in node_types[:10]:  # Limit to first 10 node types
                try:
                    sample_query = f"MATCH (n:{nt['type']}) RETURN keys(n) as props LIMIT 1"
                    result = self.neo4j_client.execute_cypher(sample_query)
                    if result:
                        sample_properties[nt['type']] = result[0].get('props', [])
                except:
                    sample_properties[nt['type']] = []
            
            schema = "Neo4j Knowledge Graph Schema (CIM Power System Model):\n\n"
            schema += "Node Types and Properties:\n"
            for nt in node_types:
                schema += f"  - {nt['type']} (count: {nt['count']})\n"
                if nt['type'] in sample_properties and sample_properties[nt['type']]:
                    props = [p for p in sample_properties[nt['type']] if p not in ['id', 'type']][:5]  # Show first 5 properties
                    if props:
                        schema += f"    Properties: {', '.join(props)}\n"
            
            schema += "\nRelationship Types:\n"
            for rt in rel_types:
                schema += f"  - {rt['type']} (count: {rt['count']})\n"
            
            # Add Instance-Class relationship info
            schema += "\nInstance-Class Relationships:\n"
            schema += "  - All instances have :Instance label with 'type' property\n"
            schema += "  - Instances connect to Classes via INSTANCE_OF relationship\n"
            schema += "  - Example: (instance:Instance)-[:INSTANCE_OF]->(class:Class)\n"
            
            # Add common query patterns
            schema += "\nCommon Query Patterns:\n"
            schema += "  - Find instances by type: MATCH (n:Instance {type: 'VsConverter'}) RETURN n\n"
            schema += "  - Find connected instances: MATCH (n:Instance {id: '700'})-[*1..2]-(connected:Instance) RETURN connected\n"
            schema += "  - Find class of instance: MATCH (n:Instance)-[:INSTANCE_OF]->(c:Class) RETURN n, c\n"
            schema += "  - Find all instances of class: MATCH (n:Instance)-[:INSTANCE_OF]->(c:Class {name: 'VsConverter'}) RETURN n\n"
            
            return schema
        except Exception as e:
            print(f"Warning: Could not get schema info: {e}")
            return "Neo4j Knowledge Graph with CIM (Common Information Model) entities"
    
    def generate_cypher_query(self, question: str) -> str:
        """
        Generate Cypher query from natural language question
        
        Args:
            question: Natural language question
            
        Returns:
            Generated Cypher query
        """
        prompt = f"""
You are a Cypher query expert for a power system knowledge graph. 
Generate a Cypher query based on the user's question using the provided schema.

{self.schema_info}

Instructions:
1. Use the exact node types and relationship types from the schema above
2. Use the exact property names shown in the schema
3. For Korean questions, translate key terms to English (e.g., "연결된" = "connected", "장비" = "equipment")
4. Return ONLY the Cypher query, no explanations or markdown formatting
5. Use proper Cypher syntax with MATCH, WHERE, RETURN clauses

Question: {question}

Cypher Query:
"""

        if not self.openai_client:
            return None
        
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a Cypher query expert for power system knowledge graphs."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.1
            )
            
            cypher_query = response.choices[0].message.content.strip()
            if "```" in cypher_query:
                cypher_query = cypher_query.split("```")[1].strip()
                if cypher_query.startswith("cypher"):
                    cypher_query = cypher_query[6:].strip()
            
            return cypher_query
        except Exception as e:
            print(f"Error generating Cypher query: {e}")
            return None
    
    def execute_query(self, cypher_query: str) -> List[Dict]:
        """
        Execute Cypher query and return results
        
        Args:
            cypher_query: Cypher query to execute
            
        Returns:
            Query results
        """
        try:
            return self.neo4j_client.execute_cypher(cypher_query)
        except Exception as e:
            print(f"Error executing query: {e}")
            return []
    
    def generate_answer(self, question: str, query_results: List[Dict], cypher_query: str) -> str:
        """
        Generate natural language answer from query results
        
        Args:
            question: Original question
            query_results: Results from Cypher query
            cypher_query: The Cypher query that was executed
            
        Returns:
            Generated answer
        """
        # Format query results for the LLM
        results_text = self._format_results(query_results)
        
        prompt = f"""
You are an expert in power systems and electrical engineering. Answer the user's question based on the knowledge graph query results.

Question: {question}

Cypher Query Used: {cypher_query}

Query Results:
{results_text}

Provide a comprehensive answer in Korean that explains the findings from the knowledge graph. 
Include specific details from the results and explain the relationships between entities.
If no results were found, explain what the query was looking for and suggest alternative approaches.
"""

        if not self.openai_client:
            return "OpenAI API가 연결되지 않았습니다. Cypher 쿼리 결과를 직접 확인해주세요."
        
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are an expert in power systems and electrical engineering. Answer questions based on knowledge graph data in Korean."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1000,
                temperature=0.3
            )
            
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"Error generating answer: {e}")
            return "답변 생성 중 오류가 발생했습니다."
    
    def _format_results(self, results: List[Dict]) -> str:
        """Format query results for LLM consumption"""
        if not results:
            return "No results found."
        
        formatted = "Query Results:\n"
        for i, result in enumerate(results[:10]):  # Limit to first 10 results
            formatted += f"\nResult {i+1}:\n"
            for key, value in result.items():
                if isinstance(value, dict):
                    formatted += f"  {key}: {value}\n"
                else:
                    formatted += f"  {key}: {value}\n"
        
        if len(results) > 10:
            formatted += f"\n... and {len(results) - 10} more results"
        
        return formatted
    
    def query(self, question: str) -> Dict[str, Any]:
        """
        Complete RAG query pipeline
        
        Args:
            question: Natural language question
            
        Returns:
            Dictionary containing question, cypher_query, results, and answer
        """
        print(f"Processing question: {question}")
        
        # Step 1: Generate Cypher query
        cypher_query = self.generate_cypher_query(question)
        if not cypher_query:
            return {
                "question": question,
                "cypher_query": None,
                "results": [],
                "answer": "OpenAI API가 연결되지 않아 Cypher 쿼리를 생성할 수 없습니다."
            }
        
        print(f"Generated Cypher: {cypher_query}")
        
        # Step 2: Execute query
        results = self.execute_query(cypher_query)
        print(f"Found {len(results)} results")
        
        # Step 3: Generate answer
        answer = self.generate_answer(question, results, cypher_query)
        
        return {
            "question": question,
            "cypher_query": cypher_query,
            "results": results,
            "answer": answer
        }
    
    def get_sample_questions(self) -> List[str]:
        """Get sample questions for testing"""
        return [
            "VsConverter700과 연결된 모든 장비는 무엇인가요?",
            "DCSwitch200의 상태는 어떻게 되나요?",
            "전력 시스템에서 모든 터미널을 찾아주세요",
            "배터리 유닛의 용량은 얼마인가요?",
            "DC 라인 세그먼트의 길이는 얼마인가요?",
            "ACDCSoftOpenPoint의 기본 용량은 얼마인가요?",
            "모든 측정값을 보여주세요",
            "제어 명령이 있는 장비는 무엇인가요?"
        ]
