"""
Minimal ECS (Entity-Component-System) implementation.

No Bevy dependency — just enough to demonstrate the pattern:
- Entities are lightweight IDs (integers)
- Components are plain data structs
- Systems are functions that query entities by their components
"""

from dataclasses import dataclass, field
from typing import Dict, List, Type, Any, Optional, Set
from copy import deepcopy


@dataclass
class Parent:
    """Marks an entity as having a parent in the hierarchy"""
    entity: int


@dataclass
class Children:
    """Marks an entity as having child entities"""
    entities: List[int] = field(default_factory=list)


class World:
    """The ECS world stores entities and their components"""

    def __init__(self):
        self._next_entity_id: int = 0
        # component_type -> {entity_id -> component_instance}
        self._components: Dict[Type, Dict[int, Any]] = {}
        # entity_id -> set of component types (for fast existence checks)
        self._entity_components: Dict[int, Set[Type]] = {}

    def spawn(self, *components) -> int:
        """Create a new entity with the given components"""
        entity = self._next_entity_id
        self._next_entity_id += 1
        self._entity_components[entity] = set()

        for comp in components:
            self.attach(entity, comp)

        return entity

    def attach(self, entity: int, component) -> None:
        """Attach a component to an existing entity"""
        comp_type = type(component)
        if comp_type not in self._components:
            self._components[comp_type] = {}
        self._components[comp_type][entity] = component
        self._entity_components[entity].add(comp_type)

    def remove(self, entity: int, comp_type: Type) -> None:
        """Remove a component from an entity"""
        if comp_type in self._components and entity in self._components[comp_type]:
            del self._components[comp_type][entity]
            self._entity_components[entity].discard(comp_type)

    def get(self, entity: int, comp_type: Type) -> Optional[Any]:
        """Get a component from an entity (or None if not present)"""
        return self._components.get(comp_type, {}).get(entity)

    def has(self, entity: int, comp_type: Type) -> bool:
        """Check if an entity has a component"""
        return comp_type in self._entity_components.get(entity, set())

    def query(self, *comp_types: Type) -> List[int]:
        """Find all entities that have ALL the given component types"""
        if not comp_types:
            return list(self._entity_components.keys())

        # Start with entities that have the first component type
        first_type = comp_types[0]
        candidates = set(self._components.get(first_type, {}).keys())

        # Intersect with entities that have each subsequent type
        for ct in comp_types[1:]:
            candidates &= set(self._components.get(ct, {}).keys())

        return sorted(candidates)

    def query_with(self, *comp_types: Type) -> List[tuple]:
        """Find entities and return (entity_id, component1, component2, ...)"""
        results = []
        for entity in self.query(*comp_types):
            comps = tuple(self.get(entity, ct) for ct in comp_types)
            results.append((entity, *comps))
        return results

    def despawn(self, entity: int) -> None:
        """Remove an entity and all its components"""
        for comp_type in list(self._entity_components.get(entity, set())):
            self.remove(entity, comp_type)
        del self._entity_components[entity]

    def all_entities(self) -> List[int]:
        """List all living entities"""
        return list(self._entity_components.keys())

    def snapshot(self) -> Dict:
        """Serialize the entire world to a dict (for export/import)"""
        result = {"entities": []}
        for entity in self.all_entities():
            entity_data = {"id": entity, "components": {}}
            for ct in self._entity_components[entity]:
                comp = self.get(entity, ct)
                entity_data["components"][ct.__name__] = self._serialize_component(comp)
            result["entities"].append(entity_data)
        return result

    def _serialize_component(self, comp) -> Any:
        """Serialize a single component"""
        if hasattr(comp, "__dataclass_fields__"):
            return {k: deepcopy(v) for k, v in comp.__dict__.items()}
        return str(comp)

    def __repr__(self):
        return f"World(entities={len(self.all_entities())}, component_types={list(self._components.keys())})"
