"""
KG Updater node: extracts entities and relationships from documents
"""
import os
from typing import Dict, Any, List
from langchain_perplexity import ChatPerplexity
from langchain.prompts import ChatPromptTemplate
import json
from dotenv import load_dotenv
load_dotenv()

class KnowledgeGraphManager:
    """Manages knowledge graph operations"""
    
    def __init__(self, uri: str = None, user: str = None, password: str = None):
        self.uri = uri
        self.driver = None
        
        # Only initialize Neo4j if credentials provided
        if uri and user and password:
            try:
                from neo4j import GraphDatabase
                self.driver = GraphDatabase.driver(uri, auth=(user, password))
                print("Connected to Neo4j")
            except ImportError:
                print("Neo4j driver not installed. Install with: pip install neo4j")
            except Exception as e:
                print(f"Could not connect to Neo4j: {e}")
        else:
            print("Neo4j not configured (optional)")
        
    def close(self):
        if self.driver:
            self.driver.close()
        
    def create_entity(self, entity_type: str, name: str, properties: Dict = None):
        """Create or merge an entity"""
        if not self.driver:
            return
            
        with self.driver.session() as session:
            try:
                query = f"""
                MERGE (e:{entity_type} {{name: $name}})
                SET e += $properties
                RETURN e
                """
                session.run(query, name=name, properties=properties or {})
            except Exception as e:
                print(f"Error creating entity: {e}")
    
    def create_relationship(self, from_entity: str, relation: str, to_entity: str):
        """Create relationship between entities"""
        if not self.driver:
            return
            
        with self.driver.session() as session:
            try:
                # Sanitize relation name for Cypher
                relation_safe = relation.replace(" ", "_").replace("-", "_").upper()
                
                query = f"""
                MATCH (a {{name: $from_entity}})
                MATCH (b {{name: $to_entity}})
                MERGE (a)-[r:`{relation_safe}`]->(b)
                RETURN r
                """
                session.run(query, from_entity=from_entity, to_entity=to_entity)
            except Exception as e:
                print(f"Error creating relationship: {e}")
    
    def query_graph(self, cypher_query: str) -> List[Dict]:
        """Execute Cypher query"""
        if not self.driver:
            return []
            
        with self.driver.session() as session:
            try:
                result = session.run(cypher_query)
                return [dict(record) for record in result]
            except Exception as e:
                print(f"Error querying graph: {e}")
                return []


def extract_entities_from_docs(docs: List[Dict], llm: ChatPerplexity) -> Dict[str, Any]:
    """Extract structured entities using LLM"""
    
    if not docs:
        return {"entities": [], "relationships": []}
    
    extraction_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert at extracting scientific entities from research documents.
        Extract key concepts, methods, datasets, and metrics.
        Return ONLY valid JSON, no additional text."""),
        ("user", """From these research excerpts, extract:
        1. Concepts (theories, ideas)
        2. Methods (techniques, algorithms)
        3. Datasets (data sources)
        4. Metrics (evaluation measures)
        5. Relationships (implies, contradicts, uses_dataset, evaluated_on)
        
        Documents:
        {docs}
        
        Return JSON format:
        {{
          "entities": [
            {{"type": "Concept", "name": "transformer architecture", "properties": {{"domain": "NLP"}}}},
            {{"type": "Method", "name": "attention mechanism", "properties": {{}}}}
          ],
          "relationships": [
            {{"from": "transformer architecture", "relation": "uses", "to": "attention mechanism"}}
          ]
        }}
        
        Return ONLY the JSON, nothing else.
        """)
    ])
    
    chain = extraction_prompt | llm
    
    # Combine doc contents (limit to avoid token limits)
    doc_texts = []
    for i, d in enumerate(docs[:5]):  # Only use first 5 docs
        content = d.get('content', '')[:500]  # First 500 chars
        source = d.get('source', 'unknown')
        doc_texts.append(f"[Doc {i+1} - {source}]\n{content}")
    
    doc_text = "\n\n".join(doc_texts)
    
    try:
        response = chain.invoke({"docs": doc_text})
        content = response.content.strip()
        
        # Remove markdown code blocks if present
        if content.startswith("```") and content.endswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        
        extracted = json.loads(content.strip())
        
        # Validate structure
        if not isinstance(extracted, dict):
            return {"entities": [], "relationships": []}
        
        entities = extracted.get("entities", [])
        relationships = extracted.get("relationships", [])
        
        return {
            "entities": entities if isinstance(entities, list) else [],
            "relationships": relationships if isinstance(relationships, list) else []
        }
        
    except json.JSONDecodeError as e:
        print(f"JSON parsing error: {e}")
        print(f"Response content: {response.content[:200]}")
        return {"entities": [], "relationships": []}
    except Exception as e:
        print(f"Error extracting entities: {e}")
        return {"entities": [], "relationships": []}


def kg_updater_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """LangGraph node for KG updating"""
    docs = state.get("retrieved_docs", [])
    
    print(f"\n=== KNOWLEDGE GRAPH UPDATER NODE ===")
    print(f"Processing {len(docs)} documents")
    
    if not docs:
        print("No documents to process")
        return {
            "kg_entities": [],
            "messages": ["No documents available for entity extraction"]
        }
    
    try:
        llm = ChatPerplexity(model="sonar-pro", temperature=0)
        
        # Extract entities
        extracted = extract_entities_from_docs(docs, llm)
        
        entities = extracted.get("entities", [])
        relationships = extracted.get("relationships", [])
        
        print(f"Extracted {len(entities)} entities and {len(relationships)} relationships")
        
        # Update Neo4j (if configured)
        neo4j_uri = os.getenv("NEO4J_URI")
        neo4j_user = os.getenv("NEO4J_USER", "neo4j")
        neo4j_password = os.getenv("NEO4J_PASSWORD", "")
        
        kg = KnowledgeGraphManager(neo4j_uri, neo4j_user, neo4j_password)
        
        # Add entities to graph
        for entity in entities:
            entity_type = entity.get("type", "Entity")
            entity_name = entity.get("name", "")
            entity_props = entity.get("properties", {})
            
            if entity_name:
                kg.create_entity(entity_type, entity_name, entity_props)
        
        # Add relationships to graph
        for rel in relationships:
            from_entity = rel.get("from", "")
            relation = rel.get("relation", "")
            to_entity = rel.get("to", "")
            
            if from_entity and to_entity and relation:
                kg.create_relationship(from_entity, relation, to_entity)
        
        kg.close()
        
        return {
            "kg_entities": entities,
            "messages": [f"Extracted {len(entities)} entities and {len(relationships)} relationships"]
        }
        
    except Exception as e:
        print(f"Error in KG updater node: {e}")
        import traceback
        traceback.print_exc()
        return {
            "kg_entities": [],
            "messages": [f"Error in KG update: {str(e)}"]
        }
