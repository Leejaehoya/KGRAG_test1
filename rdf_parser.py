"""
RDF/XML Parser for CIM (Common Information Model) files
Extracts entities and relationships from CIM RDF/XML files
"""

import os
import re
from typing import Dict, List, Tuple, Any
from rdflib import Graph, Namespace, RDF, RDFS
from rdflib.namespace import NamespaceManager
import xml.etree.ElementTree as ET


class CIMRDFParser:
    """Parser for CIM RDF/XML files"""
    
    def __init__(self):
        self.cim_ns = Namespace("http://iec.ch/TC57/1999/rdf-schema-extensions-19990926#")
        self.rdf_ns = Namespace("http://www.w3.org/1999/02/22-rdf-syntax-ns#")
        self.rdfs_ns = Namespace("http://www.w3.org/2000/01/rdf-schema#")
        
        # CIM class mappings
        self.cim_classes = {
            str(self.cim_ns.ConnectivityNode): "ConnectivityNode",
            str(self.cim_ns.Terminal): "Terminal",
            str(self.cim_ns.VsConverter): "VsConverter",
            str(self.cim_ns.ACDCConverterDCTerminal): "ACDCConverterDCTerminal",
            str(self.cim_ns.DCBusbar): "DCBusbar",
            str(self.cim_ns.DCNode): "DCNode",
            str(self.cim_ns.DCTerminal): "DCTerminal",
            str(self.cim_ns.DCSwitch): "DCSwitch",
            str(self.cim_ns.DCEnergyConsumer): "DCEnergyConsumer",
            str(self.cim_ns.DCLineSegment): "DCLineSegment",
            str(self.cim_ns.PerLengthDCLineParameter): "PerLengthDCLineParameter",
            str(self.cim_ns.DCJunction): "DCJunction",
            str(self.cim_ns.DCPowerElectronicsConnection): "DCPowerElectronicsConnection",
            str(self.cim_ns.BatteryUnit): "BatteryUnit",
            str(self.cim_ns.ACDCSoftOpenPoint): "ACDCSoftOpenPoint",
            str(self.cim_ns.DCDCSoftOpenPoint): "DCDCSoftOpenPoint",
            str(self.cim_ns.Command): "Command",
            str(self.cim_ns.Analog): "Analog",
            str(self.cim_ns.Discrete): "Discrete",
            str(self.cim_ns.AnalogValue): "AnalogValue",
            str(self.cim_ns.DiscreteValue): "DiscreteValue",
            str(self.cim_ns.SetPoint): "SetPoint"
        }
        
        # Property mappings for relationships
        self.relationship_properties = {
            str(self.cim_ns["Terminal.ConnectivityNode"]): "CONNECTED_TO",
            str(self.cim_ns["Terminal.ConductingEquipment"]): "BELONGS_TO",
            str(self.cim_ns["DCBaseTerminal.DCNode"]): "CONNECTED_TO",
            str(self.cim_ns["DCBaseTerminal.DCConductingEquipment"]): "BELONGS_TO",
            str(self.cim_ns["DCLineSegment.PerLengthParameter"]): "HAS_PARAMETER",
            str(self.cim_ns["PowerElectronicsUnit.DCPowerElectronicsConnection"]): "BELONGS_TO",
            str(self.cim_ns["Control.PowerSystemResource"]): "CONTROLS",
            str(self.cim_ns["Command.PowerSystemResource"]): "CONTROLS",
            str(self.cim_ns["Analog.Terminal"]): "MEASURES",
            str(self.cim_ns["Discrete.Terminal"]): "MEASURES",
            str(self.cim_ns["AnalogValue.Analog"]): "HAS_VALUE",
            str(self.cim_ns["DiscreteValue.Discrete"]): "HAS_VALUE"
        }
    
    def parse_file(self, file_path: str) -> Tuple[List[Dict], List[Dict]]:
        """
        Parse a single RDF/XML file and extract entities and relationships
        
        Args:
            file_path: Path to the RDF/XML file
            
        Returns:
            Tuple of (entities, relationships)
        """
        graph = Graph()
        # Parse with relaxed mode to handle invalid NCName IDs
        try:
            graph.parse(file_path, format="xml")
        except Exception as e:
            print(f"  Warning: RDF parsing error for {file_path}: {e}")
            # Try parsing as plain XML and extract manually
            return self._parse_xml_manually(file_path)
        
        entities = []
        relationships = []
        
        # Extract entities (nodes)
        for subject, predicate, obj in graph:
            if predicate == RDF.type and str(obj) in self.cim_classes:
                entity = self._extract_entity(graph, subject, str(obj))
                if entity:
                    entities.append(entity)
        
        # Extract relationships
        for subject, predicate, obj in graph:
            if str(predicate) in self.relationship_properties:
                relationship = self._extract_relationship(
                    subject, predicate, obj, str(predicate)
                )
                if relationship:
                    relationships.append(relationship)
        
        return entities, relationships
    
    def _extract_entity(self, graph: Graph, subject: Any, class_name: str) -> Dict:
        """Extract entity properties from RDF graph"""
        entity = {
            "id": str(subject).split("#")[-1],  # Extract ID from URI
            "type": class_name,  # 속성으로 저장
            "label": "Instance",  # Neo4j 레이블
            "properties": {}
        }
        
        # Extract all properties for this subject
        for s, p, o in graph.triples((subject, None, None)):
            if s == subject and p != RDF.type:
                prop_name = str(p).split("#")[-1].split(".")[-1]
                value = str(o)
                
                # Convert numeric values
                if value.replace(".", "").replace("-", "").isdigit():
                    try:
                        if "." in value:
                            value = float(value)
                        else:
                            value = int(value)
                    except ValueError:
                        pass
                
                entity["properties"][prop_name] = value
        
        return entity
    
    def _extract_relationship(self, subject: Any, predicate: Any, obj: Any, pred_uri: str) -> Dict:
        """Extract relationship information"""
        rel_type = self.relationship_properties[pred_uri]
        
        # Extract IDs from URIs
        source_id = str(subject).split("#")[-1]
        target_id = str(obj).split("#")[-1]
        
        return {
            "source_id": source_id,
            "target_id": target_id,
            "type": rel_type,
            "properties": {}
        }
    
    def parse_directory(self, directory_path: str) -> Tuple[List[Dict], List[Dict]]:
        """
        Parse all RDF/XML files in a directory
        
        Args:
            directory_path: Path to directory containing RDF/XML files
            
        Returns:
            Tuple of (all_entities, all_relationships)
        """
        all_entities = []
        all_relationships = []
        
        for filename in os.listdir(directory_path):
            if filename.endswith('.xml'):
                file_path = os.path.join(directory_path, filename)
                print(f"Parsing {filename}...")
                
                try:
                    entities, relationships = self.parse_file(file_path)
                    all_entities.extend(entities)
                    all_relationships.extend(relationships)
                    print(f"  Found {len(entities)} entities and {len(relationships)} relationships")
                except Exception as e:
                    print(f"  Error parsing {filename}: {e}")
        
        return all_entities, all_relationships
    
    def _parse_xml_manually(self, file_path: str) -> Tuple[List[Dict], List[Dict]]:
        """
        Manually parse XML file when RDF parsing fails
        
        Args:
            file_path: Path to the XML file
            
        Returns:
            Tuple of (entities, relationships)
        """
        entities = []
        relationships = []
        
        try:
            tree = ET.parse(file_path)
            root = tree.getroot()
            
            # Find all CIM elements
            for elem in root.iter():
                if elem.tag.startswith('{http://iec.ch/TC57/1999/rdf-schema-extensions-19990926#}'):
                    entity = self._extract_entity_from_xml(elem)
                    if entity:
                        entities.append(entity)
                
                # Extract relationships from child elements
                source_id = elem.get('{http://www.w3.org/1999/02/22-rdf-syntax-ns#}ID', '')
                if source_id:
                    for child in elem:
                        # Check if this child element represents a relationship
                        # Look for rdf:resource attribute (both formats)
                        target_id = None
                        if '{http://www.w3.org/1999/02/22-rdf-syntax-ns#}resource' in child.attrib:
                            target_id = child.attrib['{http://www.w3.org/1999/02/22-rdf-syntax-ns#}resource']
                        elif 'rdf:resource' in child.attrib:
                            target_id = child.attrib['rdf:resource']
                        
                        if target_id:
                            if target_id.startswith('#'):
                                target_id = target_id[1:]
                            
                            rel_type = self._get_relationship_type_from_tag(child.tag)
                            if rel_type and target_id:
                                relationships.append({
                                    'source_id': source_id,
                                    'target_id': target_id,
                                    'type': rel_type,
                                    'properties': {}
                                })
        
        except Exception as e:
            print(f"  Error in manual XML parsing: {e}")
        
        return entities, relationships
    
    def _extract_entity_from_xml(self, elem) -> Dict:
        """Extract entity from XML element"""
        # Get the tag name without namespace
        tag_name = elem.tag.split('}')[-1] if '}' in elem.tag else elem.tag
        
        # Get ID
        entity_id = elem.get('{http://www.w3.org/1999/02/22-rdf-syntax-ns#}ID', '')
        if not entity_id:
            return None
        
        entity = {
            'id': entity_id,
            'type': tag_name,  # 속성으로 저장
            'label': 'Instance',  # Neo4j 레이블
            'properties': {}
        }
        
        # Extract properties from attributes
        for attr_name, attr_value in elem.attrib.items():
            if not attr_name.startswith('{http://www.w3.org/1999/02/22-rdf-syntax-ns#}'):
                prop_name = attr_name.split('.')[-1] if '.' in attr_name else attr_name
                value = attr_value
                
                # Convert numeric values
                if value.replace('.', '').replace('-', '').isdigit():
                    try:
                        if '.' in value:
                            value = float(value)
                        else:
                            value = int(value)
                    except ValueError:
                        pass
                
                entity['properties'][prop_name] = value
        
        # Extract properties from child elements
        for child in elem:
            if child.text and child.text.strip():
                prop_name = child.tag.split('.')[-1] if '.' in child.tag else child.tag.split('}')[-1]
                value = child.text.strip()
                
                # Convert numeric values
                if value.replace('.', '').replace('-', '').isdigit():
                    try:
                        if '.' in value:
                            value = float(value)
                        else:
                            value = int(value)
                    except ValueError:
                        pass
                
                entity['properties'][prop_name] = value
        
        return entity
    
    def _get_relationship_type_from_attr(self, attr_name: str) -> str:
        """Get relationship type from attribute name"""
        if 'ConnectivityNode' in attr_name or 'DCNode' in attr_name:
            return 'CONNECTED_TO'
        elif 'ConductingEquipment' in attr_name or 'DCPowerElectronicsConnection' in attr_name:
            return 'BELONGS_TO'
        elif 'PerLengthParameter' in attr_name:
            return 'HAS_PARAMETER'
        elif 'PowerSystemResource' in attr_name:
            return 'CONTROLS'
        elif 'Terminal' in attr_name:
            return 'MEASURES'
        elif 'Analog' in attr_name or 'Discrete' in attr_name:
            return 'HAS_VALUE'
        return None
    
    def _get_relationship_type_from_tag(self, tag: str) -> str:
        """Get relationship type from XML tag name"""
        tag_name = tag.split('}')[-1] if '}' in tag else tag
        
        if 'ConnectivityNode' in tag_name or 'DCNode' in tag_name:
            return 'CONNECTED_TO'
        elif 'ConductingEquipment' in tag_name or 'DCPowerElectronicsConnection' in tag_name:
            return 'BELONGS_TO'
        elif 'PerLengthParameter' in tag_name:
            return 'HAS_PARAMETER'
        elif 'PowerSystemResource' in tag_name:
            return 'CONTROLS'
        elif 'Terminal' in tag_name:
            return 'MEASURES'
        elif 'Analog' in tag_name or 'Discrete' in tag_name:
            return 'HAS_VALUE'
        return None


