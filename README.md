# Neo4j Knowledge Graph RAG System

A Knowledge Graph RAG (Retrieval-Augmented Generation) system that parses CIM (Common Information Model) RDF/XML files, stores them in Neo4j as a knowledge graph, and enables natural language querying using LLM.

## Features

- **RDF/XML Parsing**: Parses CIM standard RDF/XML files to extract entities and relationships
- **Neo4j Integration**: Stores parsed data as nodes and relationships in Neo4j graph database
- **RAG Querying**: Converts natural language questions to Cypher queries and generates comprehensive answers
- **Interactive Interface**: Command-line interface for querying the knowledge graph
- **Demo Mode**: Pre-built demonstration queries

## Architecture

```
RDF/XML Files → RDF Parser → Neo4j Database → RAG Engine → Natural Language Answers
```

### Components

1. **rdf_parser.py**: Parses CIM RDF/XML files and extracts entities/relationships
2. **neo4j_client.py**: Handles Neo4j database operations (CRUD, queries)
3. **rag_query.py**: Converts natural language to Cypher and generates answers using OpenAI
4. **main.py**: Main application orchestrating the entire pipeline

## Installation

1. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up Neo4j**:
   - Install Neo4j Desktop or Neo4j Community Edition
   - Start Neo4j server (default: bolt://localhost:7687)
   - Note your username and password

3. **Set up OpenAI API**:
   - Get an API key from OpenAI
   - Add it to your environment

4. **Configure environment**:
   Create a `.env` file in the project root:
   ```
   NEO4J_URI=bolt://localhost:7687
   NEO4J_USER=neo4j
   NEO4J_PASSWORD=your_password
   OPENAI_API_KEY=your_openai_api_key
   ```

## Usage

### Basic Usage

```bash
python main.py
```

This will:
1. Connect to Neo4j
2. Check if data exists, if not, ingest RDF/XML files from `contents/` directory
3. Start interactive query mode

### Command Line Options

```bash
# Re-ingest data
python main.py --ingest

# Run demo queries
python main.py --demo
```

### Interactive Query Mode

Once started, you can ask questions in Korean or English:

```
질문을 입력하세요: VsConverter700과 연결된 모든 장비는 무엇인가요?
```

### Sample Questions

- "VsConverter700과 연결된 모든 장비는 무엇인가요?"
- "DCSwitch200의 상태는 어떻게 되나요?"
- "전력 시스템에서 모든 터미널을 찾아주세요"
- "배터리 유닛의 용량은 얼마인가요?"
- "DC 라인 세그먼트의 길이는 얼마인가요?"

## Data Model

### Node Types (CIM Classes)

- **ConnectivityNode**: AC connectivity nodes
- **DCNode**: DC connectivity nodes
- **Terminal**: AC terminals
- **DCTerminal**: DC terminals
- **VsConverter**: Voltage source converters
- **DCSwitch**: DC switches
- **DCEnergyConsumer**: DC energy consumers
- **DCLineSegment**: DC line segments
- **BatteryUnit**: Battery units
- **ACDCSoftOpenPoint**: AC-DC soft open points
- **DCDCSoftOpenPoint**: DC-DC soft open points
- And more...

### Relationship Types

- **CONNECTED_TO**: Terminal to connectivity nodes
- **BELONGS_TO**: Terminal to conducting equipment
- **HAS_PARAMETER**: Line segments to parameters
- **CONTROLS**: Commands/setpoints to power system resources
- **MEASURES**: Measurements to terminals
- **HAS_VALUE**: Values to measurements

## Example Cypher Queries

```cypher
// Find all equipment connected to VsConverter700
MATCH (v:VsConverter {id: '700'})-[*1..2]-(connected)
RETURN connected

// Find all DC switches and their states
MATCH (s:DCSwitch)
RETURN s.id, s.open, s.normalOpen

// Find all terminals in the system
MATCH (t:Terminal)
RETURN t

// Find battery units and their capacities
MATCH (b:BatteryUnit)
RETURN b.id, b.ratedE
```

## File Structure

```
kg_rag_jh/
├── main.py                 # Main application
├── rdf_parser.py          # RDF/XML parser
├── neo4j_client.py        # Neo4j client
├── rag_query.py           # RAG query engine
├── requirements.txt       # Python dependencies
├── .env                   # Environment configuration
├── README.md              # This file
└── contents/              # RDF/XML files directory
    ├── DCNetworkTopology_reply.xml
    ├── DCNetworkTopology_GDB_get.xml
    ├── Switch_control.xml
    └── ...
```

## Troubleshooting

### Common Issues

1. **Neo4j Connection Error**:
   - Ensure Neo4j is running
   - Check connection details in `.env`
   - Verify firewall settings

2. **OpenAI API Error**:
   - Check API key in `.env`
   - Ensure sufficient API credits
   - Verify internet connection

3. **RDF Parsing Error**:
   - Check XML file format
   - Ensure files are valid RDF/XML
   - Check file permissions

### Debug Mode

To debug specific components:

```python
# Test RDF parser
python rdf_parser.py

# Test Neo4j client
python neo4j_client.py

# Test RAG engine
python rag_query.py
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Acknowledgments

- CIM (Common Information Model) standard by IEC TC57
- Neo4j graph database
- OpenAI GPT models
- RDFLib for RDF processing
