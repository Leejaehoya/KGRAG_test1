"""
Main Application for Neo4j Knowledge Graph RAG System
Orchestrates the entire pipeline: RDF parsing, Neo4j ingestion, and RAG querying
"""

import os
import sys
from typing import List, Dict, Any
from rdf_parser import CIMRDFParser
from neo4j_client import Neo4jClient
from rag_query import RAGQueryEngine


class KG_RAG_System:
    """Main application class for Knowledge Graph RAG system"""
    
    def __init__(self):
        self.parser = CIMRDFParser()
        self.neo4j_client = Neo4jClient()
        self.rag_engine = None
        
    def setup(self):
        """Initialize the system"""
        print("Setting up Knowledge Graph RAG System...")
        
        # Connect to Neo4j
        try:
            self.neo4j_client.connect()
            print("✓ Connected to Neo4j")
        except Exception as e:
            print(f"✗ Failed to connect to Neo4j: {e}")
            return False
        
        # Initialize RAG engine
        self.rag_engine = RAGQueryEngine(self.neo4j_client)
        print("✓ RAG engine initialized")
        
        return True
    
    def ingest_data(self, contents_dir: str = "contents", clear_existing: bool = True):
        """
        Ingest RDF/XML data into Neo4j
        
        Args:
            contents_dir: Directory containing RDF/XML files
            clear_existing: Whether to clear existing data
        """
        print(f"\nIngesting data from {contents_dir}...")
        
        if not os.path.exists(contents_dir):
            print(f"✗ Directory {contents_dir} not found")
            return False
        
        # Clear existing data if requested
        if clear_existing:
            print("Clearing existing data...")
            self.neo4j_client.clear_database()
        
        # Parse RDF/XML files
        print("Parsing RDF/XML files...")
        entities, relationships = self.parser.parse_directory(contents_dir)
        
        if not entities:
            print("✗ No entities found in RDF files")
            return False
        
        print(f"Found {len(entities)} entities and {len(relationships)} relationships")
        
        # Ingest entities
        print("Creating nodes in Neo4j...")
        node_count = self.neo4j_client.batch_create_nodes(entities)
        
        # Ingest relationships
        print("Creating relationships in Neo4j...")
        rel_count = self.neo4j_client.batch_create_relationships(relationships)
        
        print(f"✓ Data ingestion complete: {node_count} nodes, {rel_count} relationships")
        return True
    
    def interactive_query(self):
        """Start interactive query session"""
        if not self.rag_engine:
            print("✗ RAG engine not initialized")
            return
        
        print("\n" + "="*60)
        print("Knowledge Graph RAG System - Interactive Query Mode")
        print("="*60)
        print("Type your questions in Korean or English.")
        print("Type 'help' for sample questions, 'quit' to exit.")
        print("="*60)
        
        while True:
            try:
                question = input("\n질문을 입력하세요: ").strip()
                
                if question.lower() in ['quit', 'exit', 'q']:
                    print("Goodbye!")
                    break
                
                if question.lower() == 'help':
                    self._show_help()
                    continue
                
                if not question:
                    continue
                
                # Process the question
                result = self.rag_engine.query(question)
                
                # Display results
                print(f"\n답변: {result['answer']}")
                
                if result['cypher_query']:
                    print(f"\n사용된 Cypher 쿼리: {result['cypher_query']}")
                
                if result['results']:
                    print(f"\n검색된 결과 수: {len(result['results'])}")
                
            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {e}")
    
    def _show_help(self):
        """Show help and sample questions"""
        print("\nSample Questions:")
        sample_questions = self.rag_engine.get_sample_questions()
        for i, q in enumerate(sample_questions, 1):
            print(f"  {i}. {q}")
        
        print("\nCommands:")
        print("  help - Show this help")
        print("  quit/exit/q - Exit the program")
    
    def run_demo(self):
        """Run a demonstration with sample queries"""
        if not self.rag_engine:
            print("✗ RAG engine not initialized")
            return
        
        print("\n" + "="*60)
        print("Running Knowledge Graph RAG Demo")
        print("="*60)
        
        demo_questions = [
            "VsConverter700과 연결된 모든 장비는 무엇인가요?",
            "DCSwitch200의 상태는 어떻게 되나요?",
            "전력 시스템에서 모든 터미널을 찾아주세요",
            "배터리 유닛의 용량은 얼마인가요?"
        ]
        
        for i, question in enumerate(demo_questions, 1):
            print(f"\n--- Demo Query {i} ---")
            print(f"Question: {question}")
            
            result = self.rag_engine.query(question)
            print(f"Answer: {result['answer']}")
            
            if result['cypher_query']:
                print(f"Cypher: {result['cypher_query']}")
            
            print("-" * 40)
    
    def show_statistics(self):
        """Show database statistics"""
        print("\n" + "="*40)
        print("Knowledge Graph Statistics")
        print("="*40)
        
        try:
            node_count = self.neo4j_client.get_node_count()
            rel_count = self.neo4j_client.get_relationship_count()
            
            print(f"Total Nodes: {node_count}")
            print(f"Total Relationships: {rel_count}")
            
            print("\nNode Types:")
            node_types = self.neo4j_client.get_node_types()
            for nt in node_types:
                print(f"  {nt['type']}: {nt['count']}")
            
            print("\nRelationship Types:")
            rel_types = self.neo4j_client.get_relationship_types()
            for rt in rel_types:
                print(f"  {rt['type']}: {rt['count']}")
                
        except Exception as e:
            print(f"Error getting statistics: {e}")
    
    def cleanup(self):
        """Clean up resources"""
        if self.neo4j_client:
            self.neo4j_client.close()


def main():
    """Main entry point"""
    print("Neo4j Knowledge Graph RAG System")
    print("================================")
    
    # Check if .env file exists
    if not os.path.exists('.env'):
        print("Warning: .env file not found. Please create one with your Neo4j and OpenAI credentials.")
        print("Example .env content:")
        print("NEO4J_URI=bolt://localhost:7687")
        print("NEO4J_USER=neo4j")
        print("NEO4J_PASSWORD=your_password")
        print("OPENAI_API_KEY=your_api_key")
        return
    
    system = KG_RAG_System()
    
    try:
        # Setup system
        if not system.setup():
            return
        
        # Show current statistics
        system.show_statistics()
        
        # Check if we need to ingest data
        node_count = system.neo4j_client.get_node_count()
        if node_count == 0:
            print("\nNo data found in Neo4j. Starting data ingestion...")
            if not system.ingest_data():
                return
        else:
            print(f"\nFound {node_count} nodes in Neo4j. Skipping data ingestion.")
            print("Use 'python main.py --ingest' to re-ingest data.")
        
        # Show updated statistics
        system.show_statistics()
        
        # Check command line arguments
        if len(sys.argv) > 1:
            if sys.argv[1] == '--ingest':
                print("\nRe-ingesting data...")
                system.ingest_data()
                system.show_statistics()
            elif sys.argv[1] == '--demo':
                system.run_demo()
            else:
                print(f"Unknown argument: {sys.argv[1]}")
                print("Available arguments: --ingest, --demo")
        else:
            # Start interactive mode
            system.interactive_query()
    
    except KeyboardInterrupt:
        print("\nProgram interrupted by user")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        system.cleanup()


if __name__ == "__main__":
    main()
